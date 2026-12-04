"""SQLite implementation of the Guardian Circle repository."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from app.models import (
    Action,
    ActionHistory,
    ActionHistoryEvent,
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
from app.repo.base import ActionPersistenceConflict, ActionPersistenceNotFound
from app.repo.seed import (
    DEMO_CREATED_AT,
    DEMO_SENIOR_ID,
    DEMO_SENIOR_NAME,
    demo_actions,
    demo_alerts,
    demo_moods,
    demo_room,
    demo_scans,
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
    def _connection(
        self, *, immediate: bool = False
    ) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            if immediate:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the database directory and apply additive migrations."""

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
                CREATE TABLE IF NOT EXISTS rooms (
                    id TEXT PRIMARY KEY,
                    senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_seed INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS scans (
                    id TEXT PRIMARY KEY,
                    room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                    previous_scan_id TEXT REFERENCES scans(id),
                    image_path TEXT NOT NULL,
                    open_observations_index INTEGER NOT NULL
                        CHECK(open_observations_index BETWEEN 0 AND 100),
                    source_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS observations (
                    id TEXT PRIMARY KEY,
                    scan_id TEXT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
                    type TEXT NOT NULL,
                    severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 5),
                    position TEXT NOT NULL,
                    x1 INTEGER NOT NULL CHECK(x1 BETWEEN 0 AND 1000),
                    y1 INTEGER NOT NULL CHECK(y1 BETWEEN 0 AND 1000),
                    x2 INTEGER NOT NULL CHECK(x2 BETWEEN 0 AND 1000),
                    y2 INTEGER NOT NULL CHECK(y2 BETWEEN 0 AND 1000),
                    fix TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    CHECK(x1 < x2),
                    CHECK(y1 < y2)
                );
                CREATE TABLE IF NOT EXISTS scam_checks (
                    id TEXT PRIMARY KEY,
                    input_hash TEXT NOT NULL,
                    excerpt TEXT NOT NULL,
                    risk TEXT NOT NULL CHECK(risk IN ('low', 'medium', 'high')),
                    rule_hits_json TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    warning_signs_json TEXT NOT NULL,
                    recommended_action TEXT NOT NULL,
                    source_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS actions (
                    id TEXT PRIMARY KEY,
                    senior_id TEXT NOT NULL REFERENCES seniors(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL CHECK(kind IN ('hazard', 'scam')),
                    source_type TEXT NOT NULL
                        CHECK(source_type IN ('observation', 'scam_check', 'demo')),
                    source_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(
                        status IN (
                            'detected', 'confirmed', 'assigned', 'resolved',
                            'verified', 'dismissed'
                        )
                    ),
                    assignee TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS action_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action_id TEXT NOT NULL
                        REFERENCES actions(id) ON DELETE CASCADE,
                    event TEXT NOT NULL CHECK(
                        event IN (
                            'created', 'status_changed', 'verification_failed'
                        )
                    ),
                    from_status TEXT CHECK(
                        from_status IS NULL OR from_status IN (
                            'detected', 'confirmed', 'assigned', 'resolved',
                            'verified', 'dismissed'
                        )
                    ),
                    to_status TEXT NOT NULL CHECK(
                        to_status IN (
                            'detected', 'confirmed', 'assigned', 'resolved',
                            'verified', 'dismissed'
                        )
                    ),
                    actor_type TEXT NOT NULL CHECK(
                        actor_type IN ('senior', 'caregiver', 'system_rescan')
                    ),
                    note TEXT,
                    evidence_scan_id TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS idempotency_records (
                    endpoint TEXT NOT NULL,
                    key TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (endpoint, key)
                );
                CREATE INDEX IF NOT EXISTS idx_actions_status_created
                    ON actions(status, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_actions_kind_created
                    ON actions(kind, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_action_history_action_order
                    ON action_history(action_id, created_at, id);
                """
            )
            scan_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(scans)").fetchall()
            }
            if "room_id" not in scan_columns:
                connection.execute("DROP TABLE IF EXISTS observations")
                legacy_exists = connection.execute(
                    """
                    SELECT 1 FROM sqlite_master
                    WHERE type = 'table' AND name = 'scans_task2_legacy'
                    """
                ).fetchone()
                if legacy_exists is None:
                    connection.execute(
                        "ALTER TABLE scans RENAME TO scans_task2_legacy"
                    )
                else:
                    connection.execute("DROP TABLE scans")
                connection.executescript(
                    """
                    CREATE TABLE scans (
                        id TEXT PRIMARY KEY,
                        room_id TEXT NOT NULL
                            REFERENCES rooms(id) ON DELETE CASCADE,
                        previous_scan_id TEXT REFERENCES scans(id),
                        image_path TEXT NOT NULL,
                        open_observations_index INTEGER NOT NULL
                            CHECK(open_observations_index BETWEEN 0 AND 100),
                        source_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE observations (
                        id TEXT PRIMARY KEY,
                        scan_id TEXT NOT NULL
                            REFERENCES scans(id) ON DELETE CASCADE,
                        type TEXT NOT NULL,
                        severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 5),
                        position TEXT NOT NULL,
                        x1 INTEGER NOT NULL CHECK(x1 BETWEEN 0 AND 1000),
                        y1 INTEGER NOT NULL CHECK(y1 BETWEEN 0 AND 1000),
                        x2 INTEGER NOT NULL CHECK(x2 BETWEEN 0 AND 1000),
                        y2 INTEGER NOT NULL CHECK(y2 BETWEEN 0 AND 1000),
                        fix TEXT NOT NULL,
                        fingerprint TEXT NOT NULL,
                        CHECK(x1 < x2), CHECK(y1 < y2)
                    );
                    """
                )

            alert_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(alerts)"
                ).fetchall()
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

    def add_room(self, room: Room) -> Room:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO rooms (id, senior_id, name, created_at, is_seed)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    str(room.id),
                    room.senior_id,
                    room.name,
                    room.created_at.isoformat(),
                    int(room.is_seed),
                ),
            )
        return room

    def get_room(self, room_id: UUID) -> Room | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, senior_id, name, created_at, is_seed
                FROM rooms WHERE id = ?
                """,
                (str(room_id),),
            ).fetchone()
        return self._room_from_row(row) if row else None

    def list_rooms(self) -> list[Room]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, senior_id, name, created_at, is_seed
                FROM rooms ORDER BY created_at ASC, id ASC
                """
            ).fetchall()
        return [self._room_from_row(row) for row in rows]

    def add_scan(self, scan: Scan, observations: list[Observation]) -> ScanDetail:
        with self._connection(immediate=True) as connection:
            connection.execute(
                """
                INSERT INTO scans
                    (id, room_id, previous_scan_id, image_path,
                     open_observations_index, source_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(scan.id),
                    str(scan.room_id),
                    str(scan.previous_scan_id) if scan.previous_scan_id else None,
                    scan.image_path,
                    scan.open_observations_index,
                    scan.source.model_dump_json(),
                    scan.created_at.isoformat(),
                ),
            )
            for observation in observations:
                connection.execute(
                    """
                    INSERT INTO observations
                        (id, scan_id, type, severity, position, x1, y1, x2, y2,
                         fix, fingerprint)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(observation.id),
                        str(observation.scan_id),
                        observation.type.value,
                        observation.severity,
                        observation.position.value,
                        observation.bbox.x1,
                        observation.bbox.y1,
                        observation.bbox.x2,
                        observation.bbox.y2,
                        observation.fix,
                        observation.fingerprint,
                    ),
                )
        return ScanDetail(**scan.model_dump(), observations=observations)

    def get_scan(self, scan_id: UUID) -> ScanDetail | None:
        with self._connection() as connection:
            row = self._select_scan(connection, scan_id)
            if row is None:
                return None
            observation_rows = connection.execute(
                """
                SELECT id, scan_id, type, severity, position, x1, y1, x2, y2,
                       fix, fingerprint
                FROM observations WHERE scan_id = ? ORDER BY rowid ASC
                """,
                (str(scan_id),),
            ).fetchall()
        scan = self._scan_from_row(row)
        return ScanDetail(
            **scan.model_dump(),
            observations=[self._observation_from_row(item) for item in observation_rows],
        )

    def list_room_scans(self, room_id: UUID) -> list[Scan]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, room_id, previous_scan_id, image_path,
                       open_observations_index, source_json, created_at
                FROM scans WHERE room_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (str(room_id),),
            ).fetchall()
        return [self._scan_from_row(row) for row in rows]

    def get_observation(self, observation_id: UUID) -> Observation | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, scan_id, type, severity, position, x1, y1, x2, y2,
                       fix, fingerprint
                FROM observations WHERE id = ?
                """,
                (str(observation_id),),
            ).fetchone()
        return self._observation_from_row(row) if row else None

    def add_scam_check(self, check: NewScamCheck) -> ScamCheck:
        persisted = ScamCheck(id=uuid4(), **check.model_dump())
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO scam_checks
                    (id, input_hash, excerpt, risk, rule_hits_json, summary,
                     warning_signs_json, recommended_action, source_json,
                     created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(persisted.id),
                    persisted.input_hash,
                    persisted.excerpt,
                    persisted.risk.value,
                    json.dumps(persisted.rule_hits),
                    persisted.summary,
                    json.dumps(persisted.warning_signs, ensure_ascii=False),
                    persisted.recommended_action,
                    persisted.source.model_dump_json(),
                    persisted.created_at.isoformat(),
                ),
            )
        return persisted

    def get_scam_check(self, check_id: UUID) -> ScamCheck | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, input_hash, excerpt, risk, rule_hits_json, summary,
                       warning_signs_json, recommended_action, source_json,
                       created_at
                FROM scam_checks WHERE id = ?
                """,
                (str(check_id),),
            ).fetchone()
        return self._scam_check_from_row(row) if row else None

    def get_action(self, action_id: UUID) -> Action | None:
        with self._connection() as connection:
            row = self._select_action(connection, action_id)
        return self._action_from_row(row) if row else None

    def list_actions(
        self,
        status: ActionStatus | None = None,
        kind: ActionKind | None = None,
        limit: int = 100,
    ) -> list[Action]:
        clauses: list[str] = []
        parameters: list[object] = []
        if status is not None:
            clauses.append("status = ?")
            parameters.append(status.value)
        if kind is not None:
            clauses.append("kind = ?")
            parameters.append(kind.value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        parameters.append(limit)
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, senior_id, kind, source_type, source_id, title,
                       status, assignee, created_at, updated_at
                FROM actions
                """
                + where
                + " ORDER BY created_at DESC, id DESC LIMIT ?",
                parameters,
            ).fetchall()
        return [self._action_from_row(row) for row in rows]

    def list_action_history(self, action_id: UUID) -> list[ActionHistory]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, action_id, event, from_status, to_status,
                       actor_type, note, evidence_scan_id, created_at
                FROM action_history
                WHERE action_id = ?
                ORDER BY created_at ASC, id ASC
                """,
                (str(action_id),),
            ).fetchall()
        return [self._history_from_row(row) for row in rows]

    def get_idempotency_record(
        self, endpoint: str, key: str
    ) -> IdempotencyRecord | None:
        with self._connection() as connection:
            row = self._select_idempotency(connection, endpoint, key)
        return self._idempotency_from_row(row) if row else None

    def create_action(
        self,
        action: NewAction,
        actor_type: ActorType,
        endpoint: str,
        idempotency_key: str,
    ) -> Action:
        """Atomically create one Action, history row and retry record."""

        with self._connection(immediate=True) as connection:
            existing = self._select_idempotency(
                connection, endpoint, idempotency_key
            )
            if existing:
                return self._action_from_idempotency(existing)

            persisted = Action(id=uuid4(), **action.model_dump())
            self._insert_action(connection, persisted)
            connection.execute(
                """
                INSERT INTO action_history
                    (action_id, event, from_status, to_status, actor_type,
                     note, evidence_scan_id, created_at)
                VALUES (?, ?, NULL, ?, ?, NULL, NULL, ?)
                """,
                (
                    str(persisted.id),
                    ActionHistoryEvent.CREATED.value,
                    persisted.status.value,
                    actor_type.value,
                    persisted.created_at.isoformat(),
                ),
            )
            self._insert_idempotency(
                connection,
                endpoint,
                idempotency_key,
                persisted,
                persisted.created_at,
            )
        return persisted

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
    ) -> Action:
        """Atomically change state, append history and retain the response."""

        with self._connection(immediate=True) as connection:
            existing = self._select_idempotency(
                connection, endpoint, idempotency_key
            )
            if existing:
                return self._action_from_idempotency(existing)

            row = self._select_action(connection, action_id)
            if row is None:
                raise ActionPersistenceNotFound(str(action_id))
            current = self._action_from_row(row)
            if current.status is not expected_status:
                raise ActionPersistenceConflict(
                    f"Expected {expected_status.value}, found {current.status.value}."
                )

            cursor = connection.execute(
                """
                UPDATE actions
                SET status = ?, assignee = ?, updated_at = ?
                WHERE id = ? AND status = ?
                """,
                (
                    to_status.value,
                    assignee,
                    updated_at.isoformat(),
                    str(action_id),
                    expected_status.value,
                ),
            )
            if cursor.rowcount != 1:
                raise ActionPersistenceConflict("Action state changed concurrently.")

            connection.execute(
                """
                INSERT INTO action_history
                    (action_id, event, from_status, to_status, actor_type,
                     note, evidence_scan_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(action_id),
                    ActionHistoryEvent.STATUS_CHANGED.value,
                    expected_status.value,
                    to_status.value,
                    actor_type.value,
                    note,
                    evidence_scan_id,
                    updated_at.isoformat(),
                ),
            )
            persisted = current.model_copy(
                update={
                    "status": to_status,
                    "assignee": assignee,
                    "updated_at": updated_at,
                }
            )
            self._insert_idempotency(
                connection,
                endpoint,
                idempotency_key,
                persisted,
                updated_at,
            )
        return persisted

    def record_verification_failed(
        self,
        action_id: UUID,
        evidence_scan_id: UUID,
        updated_at: datetime,
        endpoint: str,
        idempotency_key: str,
    ) -> Action:
        """Append one idempotent failed verification without changing status."""

        with self._connection(immediate=True) as connection:
            existing = self._select_idempotency(
                connection, endpoint, idempotency_key
            )
            if existing:
                return self._action_from_idempotency(existing)
            row = self._select_action(connection, action_id)
            if row is None:
                raise ActionPersistenceNotFound(str(action_id))
            current = self._action_from_row(row)
            if current.status is not ActionStatus.RESOLVED:
                raise ActionPersistenceConflict("Action is not awaiting verification.")
            connection.execute(
                "UPDATE actions SET updated_at = ? WHERE id = ? AND status = 'resolved'",
                (updated_at.isoformat(), str(action_id)),
            )
            connection.execute(
                """
                INSERT INTO action_history
                    (action_id, event, from_status, to_status, actor_type,
                     note, evidence_scan_id, created_at)
                VALUES (?, ?, 'resolved', 'resolved', ?, ?, ?, ?)
                """,
                (
                    str(action_id),
                    ActionHistoryEvent.VERIFICATION_FAILED.value,
                    ActorType.SYSTEM_RESCAN.value,
                    "The observation is still present in the re-scan.",
                    str(evidence_scan_id),
                    updated_at.isoformat(),
                ),
            )
            persisted = current.model_copy(update={"updated_at": updated_at})
            self._insert_idempotency(
                connection, endpoint, idempotency_key, persisted, updated_at
            )
        return persisted

    def seed_demo(self) -> None:
        """Idempotently seed each deterministic demo-data component."""

        with self._connection(immediate=True) as connection:
            self._seed_demo(connection)

    def reset_demo(self) -> None:
        """Replace all app data with the deterministic seed atomically."""

        with self._connection(immediate=True) as connection:
            connection.execute("DELETE FROM idempotency_records")
            connection.execute("DELETE FROM action_history")
            connection.execute("DELETE FROM actions")
            connection.execute("DELETE FROM scam_checks")
            connection.execute("DELETE FROM observations")
            connection.execute("DELETE FROM scans")
            connection.execute("DELETE FROM rooms")
            connection.execute("DELETE FROM alerts")
            connection.execute("DELETE FROM moods")
            connection.execute("DELETE FROM seniors")
            connection.execute(
                """
                DELETE FROM sqlite_sequence
                WHERE name IN ('alerts', 'moods', 'scans', 'action_history')
                """
            )
            self._seed_demo(connection)

    def _seed_demo(self, connection: sqlite3.Connection) -> None:
        senior = connection.execute(
            "SELECT id FROM seniors WHERE id = ?", (DEMO_SENIOR_ID,)
        ).fetchone()
        if senior is None:
            has_any_senior = connection.execute(
                "SELECT 1 FROM seniors LIMIT 1"
            ).fetchone()
            if has_any_senior is not None:
                return
            connection.execute(
                """
                INSERT INTO seniors (id, name, created_at, demo)
                VALUES (?, ?, ?, 1)
                """,
                (
                    DEMO_SENIOR_ID,
                    DEMO_SENIOR_NAME,
                    DEMO_CREATED_AT.isoformat(),
                ),
            )

        has_seed_mood = connection.execute(
            "SELECT 1 FROM moods WHERE is_seed = 1 LIMIT 1"
        ).fetchone()
        if has_seed_mood is None:
            for mood in demo_moods():
                connection.execute(
                    """
                    INSERT INTO moods
                        (senior_id, value, created_at, is_seed)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        mood.senior_id,
                        mood.value,
                        mood.created_at.isoformat(),
                        int(mood.is_seed),
                    ),
                )

        has_seed_alert = connection.execute(
            "SELECT 1 FROM alerts WHERE is_seed = 1 LIMIT 1"
        ).fetchone()
        if has_seed_alert is None:
            for alert in demo_alerts():
                connection.execute(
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

        room = demo_room()
        connection.execute(
            """
            INSERT OR IGNORE INTO rooms
                (id, senior_id, name, created_at, is_seed)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(room.id),
                room.senior_id,
                room.name,
                room.created_at.isoformat(),
                int(room.is_seed),
            ),
        )
        for seeded_scan in demo_scans():
            scan = seeded_scan.scan
            connection.execute(
                """
                INSERT OR IGNORE INTO scans
                    (id, room_id, previous_scan_id, image_path,
                     open_observations_index, source_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(scan.id),
                    str(scan.room_id),
                    str(scan.previous_scan_id) if scan.previous_scan_id else None,
                    scan.image_path,
                    scan.open_observations_index,
                    scan.source.model_dump_json(),
                    scan.created_at.isoformat(),
                ),
            )
            for observation in seeded_scan.observations:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO observations
                        (id, scan_id, type, severity, position, x1, y1, x2,
                         y2, fix, fingerprint)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(observation.id),
                        str(observation.scan_id),
                        observation.type.value,
                        observation.severity,
                        observation.position.value,
                        observation.bbox.x1,
                        observation.bbox.y1,
                        observation.bbox.x2,
                        observation.bbox.y2,
                        observation.fix,
                        observation.fingerprint,
                    ),
                )

        for seeded in demo_actions():
            cursor = self._insert_action(
                connection, seeded.action, ignore_existing=True
            )
            history_exists = connection.execute(
                """
                SELECT 1 FROM action_history
                WHERE action_id = ? LIMIT 1
                """,
                (str(seeded.action.id),),
            ).fetchone()
            if cursor.rowcount == 1 or history_exists is None:
                for entry in seeded.history:
                    connection.execute(
                        """
                        INSERT INTO action_history
                            (action_id, event, from_status, to_status,
                             actor_type, note, evidence_scan_id, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(entry.action_id),
                            entry.event.value,
                            (
                                entry.from_status.value
                                if entry.from_status is not None
                                else None
                            ),
                            entry.to_status.value,
                            entry.actor_type.value,
                            entry.note,
                            entry.evidence_scan_id,
                            entry.created_at.isoformat(),
                        ),
                    )

    @staticmethod
    def _select_action(
        connection: sqlite3.Connection, action_id: UUID
    ) -> sqlite3.Row | None:
        return connection.execute(
            """
            SELECT id, senior_id, kind, source_type, source_id, title,
                   status, assignee, created_at, updated_at
            FROM actions WHERE id = ?
            """,
            (str(action_id),),
        ).fetchone()

    @staticmethod
    def _select_idempotency(
        connection: sqlite3.Connection, endpoint: str, key: str
    ) -> sqlite3.Row | None:
        return connection.execute(
            """
            SELECT endpoint, key, resource_type, resource_id,
                   response_json, created_at
            FROM idempotency_records
            WHERE endpoint = ? AND key = ?
            """,
            (endpoint, key),
        ).fetchone()

    @staticmethod
    def _insert_action(
        connection: sqlite3.Connection,
        action: Action,
        *,
        ignore_existing: bool = False,
    ) -> sqlite3.Cursor:
        clause = "INSERT OR IGNORE" if ignore_existing else "INSERT"
        return connection.execute(
            f"""
            {clause} INTO actions
                (id, senior_id, kind, source_type, source_id, title, status,
                 assignee, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(action.id),
                action.senior_id,
                action.kind.value,
                action.source_type.value,
                action.source_id,
                action.title,
                action.status.value,
                action.assignee,
                action.created_at.isoformat(),
                action.updated_at.isoformat(),
            ),
        )

    @staticmethod
    def _insert_idempotency(
        connection: sqlite3.Connection,
        endpoint: str,
        key: str,
        action: Action,
        created_at: datetime,
    ) -> None:
        connection.execute(
            """
            INSERT INTO idempotency_records
                (endpoint, key, resource_type, resource_id,
                 response_json, created_at)
            VALUES (?, ?, 'action', ?, ?, ?)
            """,
            (
                endpoint,
                key,
                str(action.id),
                action.model_dump_json(),
                created_at.isoformat(),
            ),
        )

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

    @staticmethod
    def _select_scan(
        connection: sqlite3.Connection, scan_id: UUID
    ) -> sqlite3.Row | None:
        return connection.execute(
            """
            SELECT id, room_id, previous_scan_id, image_path,
                   open_observations_index, source_json, created_at
            FROM scans WHERE id = ?
            """,
            (str(scan_id),),
        ).fetchone()

    @staticmethod
    def _room_from_row(row: sqlite3.Row) -> Room:
        return Room(
            id=row["id"],
            senior_id=row["senior_id"],
            name=row["name"],
            created_at=datetime.fromisoformat(row["created_at"]),
            is_seed=bool(row["is_seed"]),
        )

    @staticmethod
    def _scan_from_row(row: sqlite3.Row) -> Scan:
        return Scan(
            id=row["id"],
            room_id=row["room_id"],
            previous_scan_id=row["previous_scan_id"],
            image_path=row["image_path"],
            open_observations_index=row["open_observations_index"],
            source=json.loads(row["source_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _observation_from_row(row: sqlite3.Row) -> Observation:
        return Observation(
            id=row["id"],
            scan_id=row["scan_id"],
            type=row["type"],
            severity=row["severity"],
            position=row["position"],
            bbox={
                "x1": row["x1"],
                "y1": row["y1"],
                "x2": row["x2"],
                "y2": row["y2"],
            },
            fix=row["fix"],
            fingerprint=row["fingerprint"],
        )

    @staticmethod
    def _scam_check_from_row(row: sqlite3.Row) -> ScamCheck:
        return ScamCheck(
            id=row["id"],
            input_hash=row["input_hash"],
            excerpt=row["excerpt"],
            risk=row["risk"],
            rule_hits=json.loads(row["rule_hits_json"]),
            summary=row["summary"],
            warning_signs=json.loads(row["warning_signs_json"]),
            recommended_action=row["recommended_action"],
            source=json.loads(row["source_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _action_from_row(row: sqlite3.Row) -> Action:
        return Action(
            id=row["id"],
            senior_id=row["senior_id"],
            kind=row["kind"],
            source_type=row["source_type"],
            source_id=row["source_id"],
            title=row["title"],
            status=row["status"],
            assignee=row["assignee"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    @staticmethod
    def _history_from_row(row: sqlite3.Row) -> ActionHistory:
        return ActionHistory(
            id=row["id"],
            action_id=row["action_id"],
            event=row["event"],
            from_status=row["from_status"],
            to_status=row["to_status"],
            actor_type=row["actor_type"],
            note=row["note"],
            evidence_scan_id=row["evidence_scan_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _idempotency_from_row(row: sqlite3.Row) -> IdempotencyRecord:
        return IdempotencyRecord(
            endpoint=row["endpoint"],
            key=row["key"],
            resource_type=row["resource_type"],
            resource_id=row["resource_id"],
            response_json=row["response_json"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _action_from_idempotency(row: sqlite3.Row) -> Action:
        if row["resource_type"] != "action":
            raise RuntimeError("Idempotency record does not reference an Action.")
        return Action.model_validate_json(row["response_json"])
