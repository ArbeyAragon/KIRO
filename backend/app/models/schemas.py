"""Core Guardian Circle domain schemas."""

from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class AlertType(StrEnum):
    """Alert categories visible to caregivers."""

    SOS = "sos"
    LOW_MOOD = "low_mood"
    SCAM_HIGH = "scam_high"
    UNSAFE_HOME = "unsafe_home"


class AlertStatus(StrEnum):
    """Caregiver acknowledgement state."""

    NEW = "new"
    ACKNOWLEDGED = "acknowledged"


class ActionKind(StrEnum):
    """Concern represented by an Action."""

    HAZARD = "hazard"
    SCAM = "scam"


class ActionSourceType(StrEnum):
    """Persisted source reference for an Action."""

    OBSERVATION = "observation"
    SCAM_CHECK = "scam_check"
    DEMO = "demo"


class ActionStatus(StrEnum):
    """Ordered closed-loop Action states."""

    DETECTED = "detected"
    CONFIRMED = "confirmed"
    ASSIGNED = "assigned"
    RESOLVED = "resolved"
    VERIFIED = "verified"
    DISMISSED = "dismissed"


class ActorType(StrEnum):
    """Actors allowed to appear in the Action audit trail."""

    SENIOR = "senior"
    CAREGIVER = "caregiver"
    SYSTEM_RESCAN = "system_rescan"


class ActionHistoryEvent(StrEnum):
    """Append-only events retained in Action history."""

    CREATED = "created"
    STATUS_CHANGED = "status_changed"
    VERIFICATION_FAILED = "verification_failed"


class Senior(BaseModel):
    """The single Senior represented by the MVP."""

    id: str
    name: str
    created_at: datetime
    demo: bool = True


class NewAlert(BaseModel):
    """Fields accepted when a domain service creates an alert."""

    senior_id: str
    type: AlertType
    message: str = Field(min_length=1, max_length=500)
    status: AlertStatus = AlertStatus.NEW
    created_at: datetime
    is_seed: bool = False
    idempotency_key: str | None = Field(default=None, max_length=128)


class Alert(NewAlert):
    """Persisted caregiver alert."""

    id: int


class NewMood(BaseModel):
    """Fields accepted for a mood check-in."""

    senior_id: str
    value: int = Field(ge=1, le=5)
    created_at: datetime
    is_seed: bool = False


class Mood(NewMood):
    """Persisted mood check-in."""

    id: int


class NewAction(BaseModel):
    """Validated fields used to persist a new Action."""

    senior_id: str
    kind: ActionKind
    source_type: ActionSourceType
    source_id: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=200)
    status: ActionStatus = ActionStatus.DETECTED
    assignee: str | None = Field(default=None, min_length=1, max_length=100)
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def require_aware_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Action timestamps must include a timezone.")
        return value.astimezone(timezone.utc)


class Action(NewAction):
    """Persisted human-tracked work."""

    id: UUID


class NewActionHistory(BaseModel):
    """Fields appended to the immutable Action history."""

    action_id: UUID
    event: ActionHistoryEvent
    from_status: ActionStatus | None = None
    to_status: ActionStatus
    actor_type: ActorType
    note: str | None = Field(default=None, min_length=1, max_length=1000)
    evidence_scan_id: str | None = Field(default=None, max_length=200)
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def require_aware_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("History timestamps must include a timezone.")
        return value.astimezone(timezone.utc)


class ActionHistory(NewActionHistory):
    """One persisted Action audit entry."""

    id: int


class ActionDetail(Action):
    """An Action together with its complete ordered history."""

    history: list[ActionHistory]


class IdempotencyRecord(BaseModel):
    """Original mutation response retained for safe retries."""

    endpoint: str
    key: str
    resource_type: str
    resource_id: str
    response_json: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def require_aware_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Idempotency timestamps must include a timezone.")
        return value.astimezone(timezone.utc)


class Language(StrEnum):
    """Supported result languages."""

    EN = "en"
    ES = "es"


class SourceKind(StrEnum):
    """Honest provenance for any AI-shaped result."""

    MOCK = "mock"
    REAL = "real"
    FALLBACK = "fallback"


class ResultSource(BaseModel):
    """Provenance rendered beside every analysis result."""

    kind: SourceKind
    label: str
    message: str | None = None
    model_id: str | None = None


class ScamRisk(StrEnum):
    """Bounded Scam Shield risk levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ScamModelOutput(BaseModel):
    """Strict state-free output accepted from a Scam explainer."""

    risk: ScamRisk
    warning_signs: list[str] = Field(default_factory=list, max_length=10)
    recommended_action: str = Field(min_length=1, max_length=500)

    @field_validator("warning_signs")
    @classmethod
    def require_nonempty_warning_text(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if len(cleaned) != len(values):
            raise ValueError("Warning signs must contain non-empty text.")
        return cleaned


class NewScamCheck(BaseModel):
    """Privacy-minimized persisted Scam Shield analysis."""

    input_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    excerpt: str = Field(max_length=200)
    risk: ScamRisk
    rule_hits: list[str]
    summary: str = Field(min_length=1, max_length=500)
    warning_signs: list[str]
    recommended_action: str = Field(min_length=1, max_length=500)
    source: ResultSource
    created_at: datetime


class ScamCheck(NewScamCheck):
    """Persisted Scam Shield result."""

    id: UUID


class ScamCheckResponse(BaseModel):
    """Public Scam Shield response without private hashes or excerpts."""

    id: UUID
    risk: ScamRisk
    rule_hits: list[str]
    summary: str
    warning_signs: list[str]
    recommended_action: str
    source: ResultSource


class RoomZone(StrEnum):
    """Coarse location used only by the approximate room layout."""

    FLOOR_CENTER = "floor_center"
    FLOOR_LEFT = "floor_left"
    FLOOR_RIGHT = "floor_right"
    FLOOR_BACK = "floor_back"
    WALL_LEFT = "wall_left"
    WALL_RIGHT = "wall_right"
    WALL_BACK = "wall_back"
    DOORWAY = "doorway"
    STAIRS = "stairs"


class ObservationType(StrEnum):
    """Normalized room Observation categories."""

    LOOSE_RUG = "loose_rug"
    CLUTTER = "clutter"
    CABLE = "cable"
    POOR_LIGHTING = "poor_lighting"
    UNSTABLE_FURNITURE = "unstable_furniture"
    OTHER = "other"


class BoundingBox(BaseModel):
    """Normalized image coordinates with positive area."""

    x1: int = Field(ge=0, le=1000)
    y1: int = Field(ge=0, le=1000)
    x2: int = Field(ge=0, le=1000)
    y2: int = Field(ge=0, le=1000)

    @model_validator(mode="after")
    def require_positive_area(self) -> "BoundingBox":
        if self.x1 >= self.x2 or self.y1 >= self.y2:
            raise ValueError("Bounding box must have positive width and height.")
        return self


class Room(BaseModel):
    """Stable identity used to compare scans over time."""

    id: UUID
    senior_id: str
    name: str = Field(min_length=1, max_length=100)
    created_at: datetime
    is_seed: bool = False


class Observation(BaseModel):
    """One human-reviewable model observation."""

    id: UUID
    scan_id: UUID
    type: ObservationType
    severity: int = Field(ge=1, le=5)
    position: RoomZone
    bbox: BoundingBox
    fix: str = Field(min_length=1, max_length=500)
    fingerprint: str = Field(min_length=1, max_length=128)


class Scan(BaseModel):
    """Persisted room analysis and honest provenance."""

    id: UUID
    room_id: UUID
    previous_scan_id: UUID | None = None
    image_path: str
    open_observations_index: int = Field(ge=0, le=100)
    source: ResultSource
    created_at: datetime


class ObservationDraft(BaseModel):
    """Strict model/mock Observation before persistence assigns identifiers."""

    type: ObservationType
    severity: int = Field(ge=1, le=5)
    position: RoomZone
    bbox: BoundingBox
    fix: str = Field(min_length=1, max_length=500)


class ScanModelOutput(BaseModel):
    """Only output shape accepted from a room analyzer."""

    observations: list[ObservationDraft] = Field(max_length=20)


class VerificationOutcome(BaseModel):
    """Closed-loop result caused by a same-Room re-scan."""

    action_id: UUID
    outcome: Literal["verified", "still_present", "skipped_fallback"]


class ScanDetail(Scan):
    """A persisted scan and all validated Observations."""

    observations: list[Observation]
    verification_outcomes: list[VerificationOutcome] = Field(default_factory=list)
