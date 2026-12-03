"""SQLite implementation of the Guardian Circle repository."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from app.models import Alert, Mood, NewAlert, NewMood, Senior
from app.repo.seed import (
    DEMO_CREATED_AT,
    DEMO_SENIOR_ID,
    DEMO_SENIOR_NAME,
    demo_alerts,
    demo_moods,
)


class SQLiteRepository:
    """Store MVP data in a local SQLite database."""

    def __init__(self, database_url: str) -> None:
        prefix = "sqlite:///"
        if not database_url.startswith(prefix):
            raise ValueError("Only sqlite:/// database URLs are supported locally.")
        raw_path = database_url.removeprefix(prefix)
        self._path = Path(raw_path)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the database directory and schema when missing."""

        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS seniors (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    demo INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                    type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_seed INTEGER NOT NULL DEFAULT 0,
                    idempotency_key TEXT
                );
                CREATE TABLE IF NOT EXISTS moods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                    value INTEGER NOT NULL CHECK(value BETWEEN 1 AND 5),
                    created_at TEXT NOT NULL,
                    is_seed INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS scans (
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
            alert_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(alerts)").fetchall()
            }
            if "idempotency_key" not in alert_columns:
                connection.execute(
                    "ALTER TABLE alerts ADD COLUMN idempotency_key TEXT"
                )
            connection.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS
                    idx_alerts_idempotency_key
                ON alerts(idempotency_key)
                WHERE idempotency_key IS NOT NULL
                """
            )

    def get_senior(self) -> Senior | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT id, name, created_at, demo FROM seniors LIMIT 1"
            ).fetchone()
        return self._senior_from_row(row) if row else None

    def get_alert_by_idempotency_key(self, key: str) -> Alert | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, senior_id, type, message, status, created_at,
                       is_seed, idempotency_key
                FROM alerts WHERE idempotency_key = ?
                """,
                (key,),
            ).fetchone()
        return self._alert_from_row(row) if row else None

    def add_alert(self, alert: NewAlert) -> Alert:
        if alert.idempotency_key:
            existing = self.get_alert_by_idempotency_key(alert.idempotency_key)
            if existing is not None:
                return existing
        try:
            with self._connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO alerts
                        (senior_id, type, message, status, created_at, is_seed,
                         idempotency_key)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        alert.senior_id,
                        alert.type.value,
                        alert.message,
                        alert.status.value,
                        alert.created_at.isoformat(),
                        int(alert.is_seed),
                        alert.idempotency_key,
                    ),
                )
                alert_id = int(cursor.lastrowid or 0)
        except sqlite3.IntegrityError:
            if alert.idempotency_key:
                existing = self.get_alert_by_idempotency_key(alert.idempotency_key)
                if existing is not None:
                    return existing
            raise
        return Alert(id=alert_id, **alert.model_dump())

    def list_alerts(self, limit: int = 50) -> list[Alert]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, senior_id, type, message, status, created_at,
                       is_seed, idempotency_key
                FROM alerts ORDER BY created_at DESC, id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._alert_from_row(row) for row in rows]

    def add_mood(self, mood: NewMood) -> Mood:
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO moods (senior_id, value, created_at, is_seed)
                VALUES (?, ?, ?, ?)
                """,
                (
                    mood.senior_id,
                    mood.value,
                    mood.created_at.isoformat(),
                    int(mood.is_seed),
                ),
            )
            mood_id = int(cursor.lastrowid or 0)
        return Mood(id=mood_id, **mood.model_dump())

    def list_moods(self, limit: int = 14) -> list[Mood]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, senior_id, value, created_at, is_seed
                FROM moods ORDER BY created_at DESC, id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._mood_from_row(row) for row in rows]

    def seed_demo(self) -> None:
        """Seed exactly one demo Senior when the store is empty."""

        if self.get_senior() is not None:
            return
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO seniors (id, name, created_at, demo) VALUES (?, ?, ?, 1)",
                (DEMO_SENIOR_ID, DEMO_SENIOR_NAME, DEMO_CREATED_AT.isoformat()),
            )
        for mood in demo_moods():
            self.add_mood(mood)
        for alert in demo_alerts():
            self.add_alert(alert)

    def reset_demo(self) -> None:
        """Replace all app data with the deterministic seed in one reset."""

        with self._connection() as connection:
            connection.execute("DELETE FROM scans")
            connection.execute("DELETE FROM alerts")
            connection.execute("DELETE FROM moods")
            connection.execute("DELETE FROM seniors")
            connection.execute(
                "DELETE FROM sqlite_sequence WHERE name IN ('alerts', 'moods', 'scans')"
            )
        self.seed_demo()

    @staticmethod
    def _senior_from_row(row: sqlite3.Row) -> Senior:
        return Senior(
            id=row["id"],
            name=row["name"],
            created_at=datetime.fromisoformat(row["created_at"]),
            demo=bool(row["demo"]),
        )

    @staticmethod
    def _alert_from_row(row: sqlite3.Row) -> Alert:
        return Alert(
            id=row["id"],
            senior_id=row["senior_id"],
            type=row["type"],
            message=row["message"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]),
            is_seed=bool(row["is_seed"]),
            idempotency_key=row["idempotency_key"],
        )

    @staticmethod
    def _mood_from_row(row: sqlite3.Row) -> Mood:
        return Mood(
            id=row["id"],
            senior_id=row["senior_id"],
            value=row["value"],
            created_at=datetime.fromisoformat(row["created_at"]),
            is_seed=bool(row["is_seed"]),
        )
