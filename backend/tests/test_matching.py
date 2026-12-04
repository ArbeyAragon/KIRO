"""Re-scan Observation matching properties."""

from uuid import uuid4

from hypothesis import given, strategies as st

from app.models import BoundingBox, Observation, ObservationType, RoomZone
from app.services.matching import bounding_box_iou, observation_still_present


def observation(box: BoundingBox, *, zone=RoomZone.FLOOR_CENTER, kind=ObservationType.LOOSE_RUG):
    return Observation(
        id=uuid4(),
        scan_id=uuid4(),
        type=kind,
        severity=3,
        position=zone,
        bbox=box,
        fix="Fix it.",
        fingerprint="fingerprint",
    )


@given(
    x1=st.integers(0, 900),
    y1=st.integers(0, 900),
    width=st.integers(1, 100),
    height=st.integers(1, 100),
)
def test_iou_is_symmetric_bounded_and_identical_boxes_match(x1, y1, width, height) -> None:
    box = BoundingBox(x1=x1, y1=y1, x2=x1 + width, y2=y1 + height)
    other = BoundingBox(x1=0, y1=0, x2=1, y2=1)

    assert bounding_box_iou(box, box) == 1.0
    assert bounding_box_iou(box, other) == bounding_box_iou(other, box)
    assert 0 <= bounding_box_iou(box, other) <= 1


def test_matching_requires_same_type_and_iou_or_zone() -> None:
    old = observation(BoundingBox(x1=100, y1=100, x2=500, y2=500))
    overlap = observation(BoundingBox(x1=200, y1=200, x2=600, y2=600), zone=RoomZone.FLOOR_RIGHT)
    same_zone_far = observation(BoundingBox(x1=700, y1=700, x2=900, y2=900))
    different_type = observation(old.bbox, kind=ObservationType.CABLE)

    assert observation_still_present(old, [overlap])
    assert observation_still_present(old, [same_zone_far])
    assert not observation_still_present(old, [different_type])
