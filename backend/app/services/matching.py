"""Documented heuristic for matching Observations across same-Room scans."""

from app.models import BoundingBox, Observation


def bounding_box_iou(first: BoundingBox, second: BoundingBox) -> float:
    """Return normalized intersection over union for two valid boxes."""

    left = max(first.x1, second.x1)
    top = max(first.y1, second.y1)
    right = min(first.x2, second.x2)
    bottom = min(first.y2, second.y2)
    if right <= left or bottom <= top:
        return 0.0
    intersection = (right - left) * (bottom - top)
    first_area = (first.x2 - first.x1) * (first.y2 - first.y1)
    second_area = (second.x2 - second.x1) * (second.y2 - second.y1)
    return intersection / (first_area + second_area - intersection)


def observation_still_present(
    previous: Observation,
    current: list[Observation],
) -> bool:
    """Match same type by IoU >= .20 or the same coarse room zone."""

    return any(
        candidate.type is previous.type
        and (
            bounding_box_iou(previous.bbox, candidate.bbox) >= 0.20
            or candidate.position is previous.position
        )
        for candidate in current
    )
