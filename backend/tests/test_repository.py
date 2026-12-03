"""SQLite repository and deterministic demo-data tests."""

from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from pathlib import Path

from hypothesis import given, strategies as st

from app.models import AlertType, NewAlert, NewMood
from app.repo.seed import DEMO_SENIOR_ID
from app.repo.sqlite import SQLiteRepository


def repository_at(tmp_path) -> SQLiteRepository:
    repository = SQLiteRepository(f"sqlite:///{tmp_path / 'guardian.db'}")
    repository.initialize()
    return repository


def test_seed_populates_one_senior_seven_moods_and_varied_alerts(tmp_path) -> None:
    repository = repository_at(tmp_path)

    repository.seed_demo()

    assert repository.get_senior() is not None
    assert len(repository.list_moods()) == 7
    alerts = repository.list_alerts()
    assert len(alerts) == 5
    assert len({alert.type for alert in alerts}) >= 4
    assert alerts == sorted(alerts, key=lambda alert: alert.created_at, reverse=True)


@given(repetitions=st.integers(min_value=1, max_value=10))
def test_seed_is_idempotent_and_deterministic(repetitions: int) -> None:
    with TemporaryDirectory() as directory:
        repository = repository_at(Path(directory))

        for _ in range(repetitions):
            repository.seed_demo()

        assert len(repository.list_alerts()) == 5
        assert [mood.value for mood in repository.list_moods()] == [4, 4, 3, 5, 4, 3, 4]


def test_reset_removes_user_rows_and_restores_exact_seed(tmp_path) -> None:
    repository = repository_at(tmp_path)
    repository.seed_demo()
    now = datetime.now(timezone.utc)
    repository.add_alert(
        NewAlert(
            senior_id=DEMO_SENIOR_ID,
            type=AlertType.SOS,
            message="User-created alert",
            created_at=now,
        )
    )
    repository.add_mood(
        NewMood(senior_id=DEMO_SENIOR_ID, value=1, created_at=now)
    )

    repository.reset_demo()

    assert len(repository.list_alerts()) == 5
    assert len(repository.list_moods()) == 7
    assert all(alert.message != "User-created alert" for alert in repository.list_alerts())
    assert [alert.id for alert in repository.list_alerts()] == [5, 4, 3, 2, 1]
