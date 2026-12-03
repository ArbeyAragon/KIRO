"""SQLite repository and deterministic demo-data tests."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from hypothesis import given, strategies as st

from app.models import (
    ActionKind,
    ActionSourceType,
    ActionStatus,
    ActorType,
    AlertType,
    NewAction,
    NewAlert,
    NewMood,
)
from app.repo.seed import (
    DEMO_CREATED_AT,
    DEMO_PENDING_ACTION_ID,
    DEMO_RESOLVED_ACTION_ID,
    DEMO_SENIOR_ID,
    DEMO_VERIFIED_ACTION_ID,
)
from app.repo.sqlite import SQLiteRepository


def repository_at(tmp_path) -> SQLiteRepository:
    repository = SQLiteRepository(f"sqlite:///{tmp_path / 'guardian.db'}")
    repository.initialize()
    return repository


def test_seed_populates_senior_dashboard_and_action_board(tmp_path) -> None:
    repository = repository_at(tmp_path)

    repository.seed_demo()

    assert repository.get_senior() is not None
    assert len(repository.list_moods()) == 7
    alerts = repository.list_alerts()
    assert len(alerts) == 5
    assert len({alert.type for alert in alerts}) >= 4
    assert alerts == sorted(alerts, key=lambda alert: alert.created_at, reverse=True)
    actions = repository.list_actions()
    assert len(actions) == 3
    assert {action.status for action in actions} == {
        ActionStatus.DETECTED,
        ActionStatus.RESOLVED,
        ActionStatus.VERIFIED,
    }
    assert {action.id for action in actions} == {
        DEMO_PENDING_ACTION_ID,
        DEMO_RESOLVED_ACTION_ID,
        DEMO_VERIFIED_ACTION_ID,
    }
    for action in actions:
        history = repository.list_action_history(action.id)
        assert history
        assert history[-1].to_status is action.status
        assert [entry.created_at for entry in history] == sorted(
            entry.created_at for entry in history
        )


@given(repetitions=st.integers(min_value=1, max_value=10))
def test_seed_is_idempotent_and_deterministic(repetitions: int) -> None:
    with TemporaryDirectory() as directory:
        repository = repository_at(Path(directory))

        for _ in range(repetitions):
            repository.seed_demo()

        assert len(repository.list_alerts()) == 5
        assert [mood.value for mood in repository.list_moods()] == [
            4,
            4,
            3,
            5,
            4,
            3,
            4,
        ]
        actions = repository.list_actions()
        assert {action.id for action in actions} == {
            DEMO_PENDING_ACTION_ID,
            DEMO_RESOLVED_ACTION_ID,
            DEMO_VERIFIED_ACTION_ID,
        }
        assert sum(
            len(repository.list_action_history(action.id)) for action in actions
        ) == 10


def test_repository_atomically_creates_action_history_and_retry_record(
    tmp_path,
) -> None:
    repository = repository_at(tmp_path)
    repository.seed_demo()
    now = datetime.now(timezone.utc)
    new_action = NewAction(
        senior_id=DEMO_SENIOR_ID,
        kind=ActionKind.HAZARD,
        source_type=ActionSourceType.DEMO,
        source_id="repository-demo-source",
        title="Repository-created Action",
        created_at=now,
        updated_at=now,
    )

    first = repository.create_action(
        new_action,
        ActorType.CAREGIVER,
        "POST /api/actions",
        "repository-create-key",
    )
    retry = repository.create_action(
        new_action.model_copy(update={"title": "Changed retry title"}),
        ActorType.SENIOR,
        "POST /api/actions",
        "repository-create-key",
    )

    assert retry == first
    assert repository.get_action(first.id) == first
    matching = [
        action
        for action in repository.list_actions()
        if action.source_id == "repository-demo-source"
    ]
    assert matching == [first]
    history = repository.list_action_history(first.id)
    assert len(history) == 1
    assert history[0].event.value == "created"
    assert history[0].actor_type is ActorType.CAREGIVER
    record = repository.get_idempotency_record(
        "POST /api/actions", "repository-create-key"
    )
    assert record is not None
    assert record.resource_id == str(first.id)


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
    user_action = repository.create_action(
        NewAction(
            senior_id=DEMO_SENIOR_ID,
            kind=ActionKind.HAZARD,
            source_type=ActionSourceType.DEMO,
            source_id="temporary-action",
            title="Temporary Action",
            created_at=now,
            updated_at=now,
        ),
        ActorType.CAREGIVER,
        "POST /api/actions",
        "temporary-action-key",
    )

    repository.reset_demo()

    assert len(repository.list_alerts()) == 5
    assert len(repository.list_moods()) == 7
    assert all(
        alert.message != "User-created alert" for alert in repository.list_alerts()
    )
    assert [alert.id for alert in repository.list_alerts()] == [5, 4, 3, 2, 1]
    assert repository.get_action(user_action.id) is None
    assert {action.id for action in repository.list_actions()} == {
        DEMO_PENDING_ACTION_ID,
        DEMO_RESOLVED_ACTION_ID,
        DEMO_VERIFIED_ACTION_ID,
    }
    assert (
        repository.get_idempotency_record(
            "POST /api/actions", "temporary-action-key"
        )
        is None
    )


def test_initialize_safely_migrates_existing_task_4_database(tmp_path) -> None:
    database_path = tmp_path / "guardian.db"
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE seniors (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                demo INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                type TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                is_seed INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE moods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                value INTEGER NOT NULL CHECK(value BETWEEN 1 AND 5),
                created_at TEXT NOT NULL,
                is_seed INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                image_path TEXT NOT NULL,
                score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100),
                hazards_json TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        connection.execute(
            "INSERT INTO seniors (id, name, created_at, demo) VALUES (?, ?, ?, 1)",
            (DEMO_SENIOR_ID, "Margaret", DEMO_CREATED_AT.isoformat()),
        )
        connection.execute(
            """
            INSERT INTO alerts
                (id, senior_id, type, message, status, created_at, is_seed)
            VALUES (41, ?, 'sos', 'Existing alert', 'new', ?, 1)
            """,
            (DEMO_SENIOR_ID, DEMO_CREATED_AT.isoformat()),
        )
        connection.execute(
            """
            INSERT INTO moods
                (id, senior_id, value, created_at, is_seed)
            VALUES (31, ?, 4, ?, 1)
            """,
            (DEMO_SENIOR_ID, DEMO_CREATED_AT.isoformat()),
        )

    repository = repository_at(tmp_path)
    repository.seed_demo()

    assert [alert.id for alert in repository.list_alerts()] == [41]
    assert repository.list_alerts()[0].message == "Existing alert"
    assert [mood.id for mood in repository.list_moods()] == [31]
    assert len(repository.list_actions()) == 3
    with sqlite3.connect(database_path) as connection:
        table_names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        alert_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(alerts)")
        }
    assert {
        "actions",
        "action_history",
        "idempotency_records",
        "rooms",
        "scans",
        "observations",
        "scam_checks",
    } <= table_names
    assert "idempotency_key" in alert_columns
