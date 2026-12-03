"""Core Guardian Circle domain schemas."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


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
