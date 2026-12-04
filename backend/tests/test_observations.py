"""SafeHome Observation boxes, sample data and index properties."""

from uuid import uuid4

import pytest
from hypothesis import given, strategies as st
from pydantic import ValidationError

from app.mock.scan_samples import sample_observations
from app.models import BoundingBox, Observation, ObservationType, RoomZone
from app.services.observations import open_observations_index, observation_fingerprint


def make_observation(severity: int) -> Observation:
    scan_id = uuid4()
    box = BoundingBox(x1=100, y1=100, x2=300, y2=300)
    return Observation(
        id=uuid4(),
        scan_id=scan_id,
        type=ObservationType.OTHER,
        severity=severity,
        position=RoomZone.FLOOR_CENTER,
        bbox=box,
        fix="Review this observation.",
        fingerprint=observation_fingerprint(
            ObservationType.OTHER, RoomZone.FLOOR_CENTER, box
        ),
    )


def test_sample_observations_are_pinned_and_have_expected_indexes() -> None:
    cluttered = sample_observations("room_cluttered", uuid4())
    safe = sample_observations("room_safe", uuid4())

    assert len(cluttered) == 5
    assert open_observations_index(cluttered) == 51
    assert [item.bbox.model_dump() for item in cluttered] == [
        {"x1": 170, "y1": 640, "x2": 650, "y2": 965},
        {"x1": 40, "y1": 615, "x2": 295, "y2": 905},
        {"x1": 490, "y1": 670, "x2": 945, "y2": 845},
        {"x1": 750, "y1": 0, "x2": 955, "y2": 410},
        {"x1": 88, "y1": 90, "x2": 268, "y2": 645},
    ]
    assert len(safe) == 1
    assert open_observations_index(safe) == 2
    assert safe[0].bbox.model_dump() == {"x1": 830, "y1": 60, "x2": 955, "y2": 370}


@given(severities=st.lists(st.integers(min_value=1, max_value=5), max_size=20))
def test_index_is_bounded_and_resolving_never_increases(
    severities: list[int],
) -> None:
    observations = [make_observation(value) for value in severities]
    before = open_observations_index(observations)
    resolved = {item.id for item in observations[::2]}
    after = open_observations_index(observations, resolved)

    assert 0 <= before <= 100
    assert 0 <= after <= 100
    assert after <= before
    assert open_observations_index([], set()) == 0


@given(
    x1=st.integers(min_value=0, max_value=999),
    y1=st.integers(min_value=0, max_value=999),
    width=st.integers(min_value=1, max_value=1000),
    height=st.integers(min_value=1, max_value=1000),
)
def test_validated_boxes_stay_normalized_with_positive_area(
    x1: int, y1: int, width: int, height: int
) -> None:
    x2 = min(1000, x1 + width)
    y2 = min(1000, y1 + height)
    box = BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2)

    assert 0 <= box.x1 < box.x2 <= 1000
    assert 0 <= box.y1 < box.y2 <= 1000


@pytest.mark.parametrize(
    "values",
    [
        {"x1": 5, "y1": 0, "x2": 5, "y2": 10},
        {"x1": 10, "y1": 10, "x2": 5, "y2": 20},
        {"x1": 0, "y1": 7, "x2": 10, "y2": 7},
        {"x1": -1, "y1": 0, "x2": 10, "y2": 10},
        {"x1": 0, "y1": 0, "x2": 1001, "y2": 10},
    ],
)
def test_invalid_boxes_are_rejected_not_clamped(values: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        BoundingBox(**values)
