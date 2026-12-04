"""Storage boundary for Guardian Circle domain data."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.models import (
    Action,
    ActionHistory,
    ActionKind,
    ActionStatus,
    ActorType,
    Alert,
    IdempotencyRecord,
    Mood,
    NewAction,
    NewAlert,
    NewMood,
    NewScamCheck,
    Observation,
    Room,
    Scan,
    ScanDetail,
    ScamCheck,
    Senior,
)


class ActionPersistenceConflict(RuntimeError):
    """The persisted Action no longer has the expected state."""


class ActionPersistenceNotFound(LookupError):
    """The Action disappeared before an atomic mutation completed."""


class Repository(Protocol):
    """Persistence operations used by API and domain services."""

    def initialize(self) -> None: ...

    def get_senior(self) -> Senior | None: ...

    def get_alert_by_idempotency_key(self, key: str) -> Alert | None: ...

    def add_alert(self, alert: NewAlert) -> Alert: ...

    def list_alerts(self, limit: int = 50) -> list[Alert]: ...

    def add_mood(self, mood: NewMood) -> Mood: ...

    def list_moods(self, limit: int = 14) -> list[Mood]: ...

    def add_room(self, room: Room) -> Room: ...

    def get_room(self, room_id: UUID) -> Room | None: ...

    def list_rooms(self) -> list[Room]: ...

    def add_scan(
        self, scan: Scan, observations: list[Observation]
    ) -> ScanDetail: ...

    def get_scan(self, scan_id: UUID) -> ScanDetail | None: ...

    def list_room_scans(self, room_id: UUID) -> list[Scan]: ...

    def get_observation(self, observation_id: UUID) -> Observation | None: ...

    def get_scam_check(self, check_id: UUID) -> ScamCheck | None: ...

    def add_scam_check(self, check: NewScamCheck) -> ScamCheck: ...

    def get_action(self, action_id: UUID) -> Action | None: ...

    def list_actions(
        self,
        status: ActionStatus | None = None,
        kind: ActionKind | None = None,
        limit: int = 100,
    ) -> list[Action]: ...

    def list_action_history(self, action_id: UUID) -> list[ActionHistory]: ...

    def get_idempotency_record(
        self, endpoint: str, key: str
    ) -> IdempotencyRecord | None: ...

    def create_action(
        self,
        action: NewAction,
        actor_type: ActorType,
        endpoint: str,
        idempotency_key: str,
    ) -> Action: ...

    def transition_action(
        self,
        action_id: UUID,
        expected_status: ActionStatus,
        to_status: ActionStatus,
        actor_type: ActorType,
        assignee: str | None,
        note: str | None,
        evidence_scan_id: str | None,
        updated_at: datetime,
        endpoint: str,
        idempotency_key: str,
    ) -> Action: ...

    def record_verification_failed(
        self,
        action_id: UUID,
        evidence_scan_id: UUID,
        updated_at: datetime,
        endpoint: str,
        idempotency_key: str,
    ) -> Action: ...

    def seed_demo(self) -> None: ...

    def reset_demo(self) -> None: ...
