"""Deterministic data shown when judges first open the demo."""

from datetime import datetime, timedelta, timezone

from app.models import AlertStatus, AlertType, NewAlert, NewMood

DEMO_SENIOR_ID = "demo-senior"
DEMO_SENIOR_NAME = "Margaret"
DEMO_CREATED_AT = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)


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
