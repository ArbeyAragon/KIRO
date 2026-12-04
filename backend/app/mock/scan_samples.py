"""Pinned SafeHome sample Observations in English and Spanish."""

from dataclasses import dataclass
from uuid import UUID, uuid5

from app.models import (
    BoundingBox,
    Language,
    Observation,
    ObservationType,
    RoomZone,
)
from app.services.observations import observation_fingerprint

_SAMPLE_NAMESPACE = UUID("3c4483a5-1882-4e6e-9481-a7adb8ab979d")


@dataclass(frozen=True)
class SampleObservation:
    type: ObservationType
    severity: int
    position: RoomZone
    bbox: tuple[int, int, int, int]
    fix_en: str
    fix_es: str


SAMPLES: dict[str, tuple[SampleObservation, ...]] = {
    "room_cluttered": (
        SampleObservation(ObservationType.LOOSE_RUG, 4, RoomZone.FLOOR_CENTER, (170, 620, 610, 900), "Secure or remove the loose rug.", "Fija o retira la alfombra suelta."),
        SampleObservation(ObservationType.CLUTTER, 3, RoomZone.FLOOR_LEFT, (20, 560, 250, 920), "Clear a wide walking path.", "Despeja un camino amplio para caminar."),
        SampleObservation(ObservationType.CABLE, 3, RoomZone.FLOOR_BACK, (520, 680, 940, 790), "Move or cover the cable.", "Mueve o cubre el cable."),
        SampleObservation(ObservationType.POOR_LIGHTING, 2, RoomZone.WALL_RIGHT, (720, 40, 980, 390), "Add a brighter, easy-to-reach light.", "Agrega una luz más brillante y accesible."),
        SampleObservation(ObservationType.UNSTABLE_FURNITURE, 3, RoomZone.WALL_LEFT, (40, 180, 330, 680), "Check and stabilize the furniture.", "Revisa y estabiliza el mueble."),
    ),
    "room_safe": (
        SampleObservation(ObservationType.POOR_LIGHTING, 1, RoomZone.WALL_BACK, (700, 50, 980, 370), "Consider adding a little more light.", "Considera agregar un poco más de luz."),
    ),
}


def sample_observations(
    sample_id: str,
    scan_id: UUID,
    language: Language = Language.EN,
) -> list[Observation]:
    """Return deterministic valid Observations for a named sample."""

    seeds = SAMPLES.get(sample_id)
    if seeds is None:
        raise KeyError(sample_id)
    observations: list[Observation] = []
    for index, seed in enumerate(seeds, start=1):
        bbox = BoundingBox(
            x1=seed.bbox[0], y1=seed.bbox[1], x2=seed.bbox[2], y2=seed.bbox[3]
        )
        observations.append(
            Observation(
                id=uuid5(_SAMPLE_NAMESPACE, f"{scan_id}:{sample_id}:{index}"),
                scan_id=scan_id,
                type=seed.type,
                severity=seed.severity,
                position=seed.position,
                bbox=bbox,
                fix=seed.fix_es if language is Language.ES else seed.fix_en,
                fingerprint=observation_fingerprint(seed.type, seed.position, bbox),
            )
        )
    return observations


_UPLOAD_MEDIUM = (
    SampleObservation(
        ObservationType.CABLE,
        2,
        RoomZone.FLOOR_RIGHT,
        (540, 650, 930, 770),
        "Move the cable away from the walking path.",
        "Aleja el cable del camino para caminar.",
    ),
    SampleObservation(
        ObservationType.CLUTTER,
        3,
        RoomZone.FLOOR_LEFT,
        (40, 570, 280, 930),
        "Clear the items from the walking path.",
        "Retira los objetos del camino para caminar.",
    ),
)


def uploaded_observations(
    image_bytes: bytes,
    scan_id: UUID,
    language: Language = Language.EN,
) -> list[Observation]:
    """Choose one of three deterministic canned sets by image hash."""

    import hashlib

    variant = int(hashlib.sha256(image_bytes).hexdigest(), 16) % 3
    if variant == 0:
        return sample_observations("room_safe", scan_id, language)
    if variant == 1:
        return sample_observations("room_cluttered", scan_id, language)

    observations: list[Observation] = []
    for index, seed in enumerate(_UPLOAD_MEDIUM, start=1):
        bbox = BoundingBox(
            x1=seed.bbox[0], y1=seed.bbox[1], x2=seed.bbox[2], y2=seed.bbox[3]
        )
        observations.append(
            Observation(
                id=uuid5(_SAMPLE_NAMESPACE, f"{scan_id}:upload-medium:{index}"),
                scan_id=scan_id,
                type=seed.type,
                severity=seed.severity,
                position=seed.position,
                bbox=bbox,
                fix=seed.fix_es if language is Language.ES else seed.fix_en,
                fingerprint=observation_fingerprint(seed.type, seed.position, bbox),
            )
        )
    return observations
