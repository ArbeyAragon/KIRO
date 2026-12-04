"""SafeHome Scan orchestration with strict output validation and provenance."""

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Protocol
from uuid import UUID, uuid4

from app.config import Settings
from app.mock.scan_samples import sample_observations, uploaded_observations
from app.models import (
    Language,
    Observation,
    ResultSource,
    Scan,
    ScanDetail,
    ScanModelOutput,
    SourceKind,
)
from app.repo import Repository
from app.services.actions import ActionService
from app.services.observations import observation_fingerprint, open_observations_index
from app.services.scam import FALLBACK_MESSAGE


class RoomNotFoundError(LookupError):
    """The requested stable Room does not exist."""


class ScanAnalyzer(Protocol):
    """Read-only image analyzer boundary implemented with Bedrock in Task 13."""

    def analyze(self, image_bytes: bytes, language: Language) -> Mapping[str, object]: ...


class SafeHomeService:
    """Persist one validated scan without creating Actions."""

    def __init__(
        self,
        repository: Repository,
        settings: Settings,
        analyzer: ScanAnalyzer | None = None,
    ) -> None:
        self._repository = repository
        self._settings = settings
        self._analyzer = analyzer

    def analyze(
        self,
        *,
        room_id: UUID,
        image_bytes: bytes,
        image_path: str,
        language: Language,
        sample_id: str | None = None,
        previous_scan_id: UUID | None = None,
    ) -> ScanDetail:
        if self._repository.get_room(room_id) is None:
            raise RoomNotFoundError("Room not found.")
        if previous_scan_id is not None:
            previous = self._repository.get_scan(previous_scan_id)
            if previous is None or previous.room_id != room_id:
                raise RoomNotFoundError("Previous scan does not belong to this Room.")

        scan_id = uuid4()
        if sample_id is not None:
            observations = sample_observations(sample_id, scan_id, language)
            source = ResultSource(kind=SourceKind.MOCK, label="Demo result")
        elif self._settings.mock_mode:
            observations = uploaded_observations(image_bytes, scan_id, language)
            source = ResultSource(kind=SourceKind.MOCK, label="Demo result")
        else:
            observations, source = self._live_or_fallback(
                image_bytes, scan_id, language
            )

        scan = Scan(
            id=scan_id,
            room_id=room_id,
            previous_scan_id=previous_scan_id,
            image_path=image_path,
            open_observations_index=open_observations_index(observations),
            source=source,
            created_at=datetime.now(timezone.utc),
        )
        persisted = self._repository.add_scan(scan, observations)
        outcomes = ActionService(self._repository).process_room_rescan(persisted)
        return persisted.model_copy(update={"verification_outcomes": outcomes})

    def _live_or_fallback(
        self,
        image_bytes: bytes,
        scan_id: UUID,
        language: Language,
    ) -> tuple[list[Observation], ResultSource]:
        try:
            if self._analyzer is None:
                raise RuntimeError("No live room analyzer is configured.")
            output = ScanModelOutput.model_validate(
                self._analyzer.analyze(image_bytes, language)
            )
            observations = [
                Observation(
                    id=uuid4(),
                    scan_id=scan_id,
                    type=draft.type,
                    severity=draft.severity,
                    position=draft.position,
                    bbox=draft.bbox,
                    fix=draft.fix,
                    fingerprint=observation_fingerprint(
                        draft.type, draft.position, draft.bbox
                    ),
                )
                for draft in output.observations
            ]
            return observations, ResultSource(
                kind=SourceKind.REAL,
                label="Live AI",
                model_id=self._settings.bedrock_model_id,
            )
        except Exception:
            return uploaded_observations(
                image_bytes, scan_id, language
            ), ResultSource(
                kind=SourceKind.FALLBACK,
                label="Demo result",
                message=FALLBACK_MESSAGE,
            )
