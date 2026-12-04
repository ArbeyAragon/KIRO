"""Closed-loop Action state machine and human-oversight rules."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.models import (
    Action,
    ActionDetail,
    ActionKind,
    ActionSourceType,
    ActionStatus,
    ActorType,
    NewAction,
    ScamRisk,
)
from app.repo import (
    ActionPersistenceConflict,
    ActionPersistenceNotFound,
    Repository,
)
from app.repo.seed import DEMO_ACTION_SOURCE_KINDS

ALLOWED_TRANSITIONS: dict[ActionStatus, frozenset[ActionStatus]] = {
    ActionStatus.DETECTED: frozenset(
        {ActionStatus.CONFIRMED, ActionStatus.DISMISSED}
    ),
    ActionStatus.CONFIRMED: frozenset({ActionStatus.ASSIGNED}),
    ActionStatus.ASSIGNED: frozenset({ActionStatus.RESOLVED}),
    ActionStatus.RESOLVED: frozenset({ActionStatus.VERIFIED}),
    ActionStatus.VERIFIED: frozenset(),
    ActionStatus.DISMISSED: frozenset(),
}

HUMAN_ACTORS = frozenset({ActorType.SENIOR, ActorType.CAREGIVER})
_OFFICIAL_CHANNEL_MARKERS = (
    "official website",
    "official app",
    "bank app",
    "number on the card",
    "number on my card",
    "account statement",
    "bank statement",
    "visited the branch",
    "in person at the branch",
)


class ActionServiceError(RuntimeError):
    """Base class for public Action domain failures."""


class ActionNotFoundError(ActionServiceError):
    """An Action or its required source does not exist."""


class ActionConflictError(ActionServiceError):
    """A requested transition violates the Action contract."""


class ActionService:
    """Apply all Action creation and state-transition rules."""

    def __init__(self, repository: Repository) -> None:
        self._repository = repository

    def create_action(
        self,
        *,
        source_type: ActionSourceType,
        source_id: str,
        title: str,
        actor_type: ActorType,
        idempotency_key: str,
    ) -> Action:
        endpoint = "POST /api/actions"
        replay = self._replayed_action(endpoint, idempotency_key)
        if replay is not None:
            return replay

        if actor_type not in HUMAN_ACTORS:
            raise ActionConflictError(
                "A human actor must explicitly create an Action."
            )
        action_kind = self._validated_source_kind(source_type, source_id)
        senior = self._repository.get_senior()
        if senior is None:
            raise ActionNotFoundError("Demo Senior not found.")

        created_at = datetime.now(timezone.utc)
        action = NewAction(
            senior_id=senior.id,
            kind=action_kind,
            source_type=source_type,
            source_id=source_id.strip(),
            title=title.strip(),
            created_at=created_at,
            updated_at=created_at,
        )
        return self._repository.create_action(
            action,
            actor_type,
            endpoint,
            idempotency_key,
        )

    def list_actions(
        self,
        *,
        status: ActionStatus | None = None,
        kind: ActionKind | None = None,
    ) -> list[Action]:
        return self._repository.list_actions(status=status, kind=kind)

    def get_action_detail(self, action_id: UUID) -> ActionDetail:
        action = self._repository.get_action(action_id)
        if action is None:
            raise ActionNotFoundError("Action not found.")
        return ActionDetail(
            **action.model_dump(),
            history=self._repository.list_action_history(action_id),
        )

    def transition_action(
        self,
        *,
        action_id: UUID,
        to_status: ActionStatus,
        actor_type: ActorType,
        assignee: str | None,
        note: str | None,
        idempotency_key: str,
    ) -> Action:
        endpoint = f"POST /api/actions/{action_id}/transition"
        replay = self._replayed_action(endpoint, idempotency_key)
        if replay is not None:
            return replay

        action = self._repository.get_action(action_id)
        if action is None:
            raise ActionNotFoundError("Action not found.")
        if to_status not in ALLOWED_TRANSITIONS[action.status]:
            raise ActionConflictError(
                f"Action cannot transition from {action.status.value} "
                f"to {to_status.value}."
            )

        normalized_note = note.strip() if note and note.strip() else None
        normalized_assignee = action.assignee

        if to_status in {
            ActionStatus.CONFIRMED,
            ActionStatus.DISMISSED,
            ActionStatus.ASSIGNED,
            ActionStatus.RESOLVED,
        } and actor_type not in HUMAN_ACTORS:
            raise ActionConflictError(
                "This transition requires a human actor."
            )

        if to_status is ActionStatus.ASSIGNED:
            normalized_assignee = assignee.strip() if assignee else None
            if not normalized_assignee:
                raise ActionConflictError(
                    "An assignee is required before an Action can be assigned."
                )

        if to_status is ActionStatus.VERIFIED:
            if action.kind is ActionKind.HAZARD:
                raise ActionConflictError(
                    "Hazard verification requires qualifying re-scan evidence."
                )
            if actor_type is not ActorType.CAREGIVER:
                raise ActionConflictError(
                    "Scam verification requires a Caregiver actor."
                )
            if not self._describes_official_channel(normalized_note):
                raise ActionConflictError(
                    "Scam verification requires a note describing the "
                    "official channel used."
                )

        updated_at = datetime.now(timezone.utc)
        if updated_at <= action.updated_at:
            updated_at = action.updated_at + timedelta(microseconds=1)
        try:
            return self._repository.transition_action(
                action.id,
                action.status,
                to_status,
                actor_type,
                normalized_assignee,
                normalized_note,
                None,
                updated_at,
                endpoint,
                idempotency_key,
            )
        except ActionPersistenceNotFound as exc:
            raise ActionNotFoundError("Action not found.") from exc
        except ActionPersistenceConflict as exc:
            raise ActionConflictError(
                "Action state changed before this transition completed."
            ) from exc

    def _replayed_action(self, endpoint: str, key: str) -> Action | None:
        record = self._repository.get_idempotency_record(endpoint, key)
        if record is None:
            return None
        if record.resource_type != "action":
            raise RuntimeError(
                "Stored idempotency response is not an Action resource."
            )
        return Action.model_validate_json(record.response_json)

    def _validated_source_kind(
        self,
        source_type: ActionSourceType,
        source_id: str,
    ) -> ActionKind:
        normalized_id = source_id.strip()
        if source_type is ActionSourceType.DEMO:
            kind = DEMO_ACTION_SOURCE_KINDS.get(normalized_id)
            if kind is not None:
                return kind
        if source_type is ActionSourceType.OBSERVATION:
            try:
                observation_id = UUID(normalized_id)
            except ValueError:
                observation_id = None
            observation = (
                self._repository.get_observation(observation_id)
                if observation_id is not None
                else None
            )
            if observation is not None:
                return ActionKind.HAZARD
        if source_type is ActionSourceType.SCAM_CHECK:
            try:
                check_id = UUID(normalized_id)
            except ValueError:
                check_id = None
            check = (
                self._repository.get_scam_check(check_id)
                if check_id is not None
                else None
            )
            if check is not None and check.risk is ScamRisk.HIGH:
                return ActionKind.SCAM
        raise ActionNotFoundError(
            "The referenced source could not be validated."
        )

    @staticmethod
    def _describes_official_channel(note: str | None) -> bool:
        if note is None or len(note) < 10:
            return False
        normalized = note.casefold()
        return any(marker in normalized for marker in _OFFICIAL_CHANNEL_MARKERS)
