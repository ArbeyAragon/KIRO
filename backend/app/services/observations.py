"""Deterministic room Observation validation and index calculation."""

import hashlib
from collections.abc import Iterable
from uuid import UUID

from app.models import BoundingBox, Observation, ObservationType, RoomZone

SEVERITY_WEIGHT = {1: 2, 2: 5, 3: 10, 4: 16, 5: 25}


def open_observations_index(
    observations: Iterable[Observation],
    closed_ids: set[UUID] | None = None,
) -> int:
    """Return 0-100 unresolved Observation burden; lower is better."""

    closed = closed_ids or set()
    total = sum(
        SEVERITY_WEIGHT[observation.severity]
        for observation in observations
        if observation.id not in closed
    )
    return min(100, total)


def observation_fingerprint(
    observation_type: ObservationType,
    position: RoomZone,
    bbox: BoundingBox,
) -> str:
    """Build a stable non-secret match hint from normalized fields."""

    material = (
        f"{observation_type.value}|{position.value}|"
        f"{bbox.x1}|{bbox.y1}|{bbox.x2}|{bbox.y2}"
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
