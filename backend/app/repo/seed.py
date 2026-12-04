"""Deterministic data shown when judges first open the demo."""

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.models import (
    Action,
    ActionHistoryEvent,
    ActionKind,
    ActionSourceType,
    ActionStatus,
    ActorType,
    AlertStatus,
    AlertType,
    BoundingBox,
    NewActionHistory,
    NewAlert,
    NewMood,
    Observation,
    ObservationType,
    ResultSource,
    Room,
    RoomZone,
    Scan,
    SourceKind,
)

DEMO_SENIOR_ID = "demo-senior"
DEMO_SENIOR_NAME = "Margaret"
DEMO_CREATED_AT = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)

DEMO_PENDING_ACTION_ID = UUID("00000000-0000-4000-8000-000000000001")
DEMO_RESOLVED_ACTION_ID = UUID("00000000-0000-4000-8000-000000000002")
DEMO_VERIFIED_ACTION_ID = UUID("00000000-0000-4000-8000-000000000003")
DEMO_ROOM_ID = UUID("00000000-0000-4000-8000-000000000101")
DEMO_CLUTTERED_SCAN_ID = UUID("00000000-0000-4000-8000-000000000201")
DEMO_SAFE_SCAN_ID = UUID("00000000-0000-4000-8000-000000000202")

# Closed registry used until real Scam checks and Observations exist in Tasks 6/8.
# Public Action creation may reference these deterministic suggestions only.
DEMO_ACTION_SOURCE_KINDS: dict[str, ActionKind] = {
    "demo-observation-loose-rug": ActionKind.HAZARD,
    "demo-observation-hallway-cable": ActionKind.HAZARD,
    "demo-scam-check-bank-message": ActionKind.SCAM,
    "demo-observation-open-candidate": ActionKind.HAZARD,
    "demo-scam-open-candidate": ActionKind.SCAM,
}


@dataclass(frozen=True)
class DemoActionSeed:
    """One fixed Action and its complete valid history."""

    action: Action
    history: tuple[NewActionHistory, ...]


@dataclass(frozen=True)
class DemoScanSeed:
    """One fixed demo Scan and its pinned Observations."""

    scan: Scan
    observations: tuple[Observation, ...]


def _fingerprint(
    observation_type: ObservationType,
    position: RoomZone,
    bbox: BoundingBox,
) -> str:
    value = (
        f"{observation_type.value}|{position.value}|"
        f"{bbox.x1}|{bbox.y1}|{bbox.x2}|{bbox.y2}"
    )
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def demo_room() -> Room:
    return Room(
        id=DEMO_ROOM_ID,
        senior_id=DEMO_SENIOR_ID,
        name="Living room",
        created_at=DEMO_CREATED_AT - timedelta(days=8),
        is_seed=True,
    )


def demo_scans() -> list[DemoScanSeed]:
    source = ResultSource(kind=SourceKind.MOCK, label="Demo result")
    definitions = [
        (ObservationType.LOOSE_RUG, 4, RoomZone.FLOOR_CENTER, (170, 620, 610, 900), "Secure or remove the loose rug."),
        (ObservationType.CLUTTER, 3, RoomZone.FLOOR_LEFT, (20, 560, 250, 920), "Clear a wide walking path."),
        (ObservationType.CABLE, 3, RoomZone.FLOOR_BACK, (520, 680, 940, 790), "Move or cover the cable."),
        (ObservationType.POOR_LIGHTING, 2, RoomZone.WALL_RIGHT, (720, 40, 980, 390), "Add a brighter, easy-to-reach light."),
        (ObservationType.UNSTABLE_FURNITURE, 3, RoomZone.WALL_LEFT, (40, 180, 330, 680), "Check and stabilize the furniture."),
    ]
    cluttered: list[Observation] = []
    for index, (kind, severity, position, coords, fix) in enumerate(definitions, start=1):
        bbox = BoundingBox(x1=coords[0], y1=coords[1], x2=coords[2], y2=coords[3])
        cluttered.append(
            Observation(
                id=UUID(f"00000000-0000-4000-8000-{300 + index:012d}"),
                scan_id=DEMO_CLUTTERED_SCAN_ID,
                type=kind,
                severity=severity,
                position=position,
                bbox=bbox,
                fix=fix,
                fingerprint=_fingerprint(kind, position, bbox),
            )
        )
    safe_box = BoundingBox(x1=700, y1=50, x2=980, y2=370)
    safe = Observation(
        id=UUID("00000000-0000-4000-8000-000000000401"),
        scan_id=DEMO_SAFE_SCAN_ID,
        type=ObservationType.POOR_LIGHTING,
        severity=1,
        position=RoomZone.WALL_BACK,
        bbox=safe_box,
        fix="Consider adding a little more light.",
        fingerprint=_fingerprint(
            ObservationType.POOR_LIGHTING, RoomZone.WALL_BACK, safe_box
        ),
    )
    return [
        DemoScanSeed(
            scan=Scan(
                id=DEMO_CLUTTERED_SCAN_ID,
                room_id=DEMO_ROOM_ID,
                image_path="mock://room_cluttered",
                open_observations_index=51,
                source=source,
                created_at=DEMO_CREATED_AT - timedelta(days=7),
            ),
            observations=tuple(cluttered),
        ),
        DemoScanSeed(
            scan=Scan(
                id=DEMO_SAFE_SCAN_ID,
                room_id=DEMO_ROOM_ID,
                previous_scan_id=DEMO_CLUTTERED_SCAN_ID,
                image_path="mock://room_safe",
                open_observations_index=2,
                source=source,
                created_at=DEMO_CREATED_AT - timedelta(days=1),
            ),
            observations=(safe,),
        ),
    ]


def demo_moods() -> list[NewMood]:
    """Return a fixed seven-day mood trend."""

    values = [4, 3, 4, 5, 3, 4, 4]
    return [
        NewMood(
            senior_id=DEMO_SENIOR_ID,
            value=value,
            created_at=DEMO_CREATED_AT - timedelta(days=6 - index),
            is_seed=True,
        )
        for index, value in enumerate(values)
    ]


def demo_alerts() -> list[NewAlert]:
    """Return varied fixed alerts for the caregiver dashboard."""

    entries = [
        (
            AlertType.UNSAFE_HOME,
            "A room scan found several fall hazards.",
            AlertStatus.NEW,
            timedelta(days=4, hours=2),
        ),
        (
            AlertType.LOW_MOOD,
            "Margaret reported a very low mood.",
            AlertStatus.ACKNOWLEDGED,
            timedelta(days=3, hours=1),
        ),
        (
            AlertType.SCAM_HIGH,
            "A message was marked as a high scam risk.",
            AlertStatus.ACKNOWLEDGED,
            timedelta(days=2, hours=3),
        ),
        (
            AlertType.SOS,
            "Margaret sent an SOS alert.",
            AlertStatus.ACKNOWLEDGED,
            timedelta(days=1, hours=2),
        ),
        (
            AlertType.UNSAFE_HOME,
            "A recent room scan needs review.",
            AlertStatus.NEW,
            timedelta(hours=3),
        ),
    ]
    return [
        NewAlert(
            senior_id=DEMO_SENIOR_ID,
            type=alert_type,
            message=message,
            status=status,
            created_at=DEMO_CREATED_AT - age,
            is_seed=True,
        )
        for alert_type, message, status, age in entries
    ]


def _history_entry(
    action_id: UUID,
    event: ActionHistoryEvent,
    from_status: ActionStatus | None,
    to_status: ActionStatus,
    actor_type: ActorType,
    created_at: datetime,
    note: str | None = None,
) -> NewActionHistory:
    return NewActionHistory(
        action_id=action_id,
        event=event,
        from_status=from_status,
        to_status=to_status,
        actor_type=actor_type,
        note=note,
        created_at=created_at,
    )


def demo_actions() -> list[DemoActionSeed]:
    """Return fixed Pending, Resolved and Verified Action examples."""

    pending_created = DEMO_CREATED_AT - timedelta(hours=10)
    pending = Action(
        id=DEMO_PENDING_ACTION_ID,
        senior_id=DEMO_SENIOR_ID,
        kind=ActionKind.HAZARD,
        source_type=ActionSourceType.DEMO,
        source_id="demo-observation-loose-rug",
        title="Review the loose living-room rug",
        status=ActionStatus.DETECTED,
        created_at=pending_created,
        updated_at=pending_created,
    )

    resolved_created = DEMO_CREATED_AT - timedelta(days=4)
    resolved_updated = resolved_created + timedelta(hours=6)
    resolved = Action(
        id=DEMO_RESOLVED_ACTION_ID,
        senior_id=DEMO_SENIOR_ID,
        kind=ActionKind.HAZARD,
        source_type=ActionSourceType.DEMO,
        source_id="demo-observation-hallway-cable",
        title="Remove the cable from the hallway",
        status=ActionStatus.RESOLVED,
        assignee="Alex",
        created_at=resolved_created,
        updated_at=resolved_updated,
    )
    resolved_history = (
        _history_entry(
            resolved.id,
            ActionHistoryEvent.CREATED,
            None,
            ActionStatus.DETECTED,
            ActorType.SENIOR,
            resolved_created,
        ),
        _history_entry(
            resolved.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.DETECTED,
            ActionStatus.CONFIRMED,
            ActorType.CAREGIVER,
            resolved_created + timedelta(hours=1),
        ),
        _history_entry(
            resolved.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.CONFIRMED,
            ActionStatus.ASSIGNED,
            ActorType.CAREGIVER,
            resolved_created + timedelta(hours=2),
            "Assigned to Alex.",
        ),
        _history_entry(
            resolved.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.ASSIGNED,
            ActionStatus.RESOLVED,
            ActorType.SENIOR,
            resolved_updated,
            "The cable was moved away from the walkway.",
        ),
    )

    verified_created = DEMO_CREATED_AT - timedelta(days=7)
    verified_updated = verified_created + timedelta(days=1)
    verified = Action(
        id=DEMO_VERIFIED_ACTION_ID,
        senior_id=DEMO_SENIOR_ID,
        kind=ActionKind.SCAM,
        source_type=ActionSourceType.DEMO,
        source_id="demo-scam-check-bank-message",
        title="Check the suspicious bank message",
        status=ActionStatus.VERIFIED,
        assignee="Jordan",
        created_at=verified_created,
        updated_at=verified_updated,
    )
    verified_history = (
        _history_entry(
            verified.id,
            ActionHistoryEvent.CREATED,
            None,
            ActionStatus.DETECTED,
            ActorType.SENIOR,
            verified_created,
        ),
        _history_entry(
            verified.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.DETECTED,
            ActionStatus.CONFIRMED,
            ActorType.CAREGIVER,
            verified_created + timedelta(hours=1),
        ),
        _history_entry(
            verified.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.CONFIRMED,
            ActionStatus.ASSIGNED,
            ActorType.CAREGIVER,
            verified_created + timedelta(hours=2),
            "Assigned to Jordan.",
        ),
        _history_entry(
            verified.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.ASSIGNED,
            ActionStatus.RESOLVED,
            ActorType.CAREGIVER,
            verified_created + timedelta(hours=4),
            "No details were shared with the sender.",
        ),
        _history_entry(
            verified.id,
            ActionHistoryEvent.STATUS_CHANGED,
            ActionStatus.RESOLVED,
            ActionStatus.VERIFIED,
            ActorType.CAREGIVER,
            verified_updated,
            "Called the bank using the number on its official website.",
        ),
    )

    return [
        DemoActionSeed(
            action=pending,
            history=(
                _history_entry(
                    pending.id,
                    ActionHistoryEvent.CREATED,
                    None,
                    ActionStatus.DETECTED,
                    ActorType.SENIOR,
                    pending_created,
                ),
            ),
        ),
        DemoActionSeed(action=resolved, history=resolved_history),
        DemoActionSeed(action=verified, history=verified_history),
    ]
