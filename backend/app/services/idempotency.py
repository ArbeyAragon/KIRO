"""Shared validation for mutation retry keys."""

import re

_IDEMPOTENCY_KEY = re.compile(r"^[A-Za-z0-9._:-]+$")


class InvalidIdempotencyKey(ValueError):
    """The public idempotency header is missing or malformed."""


def validate_idempotency_key(value: str | None) -> str:
    """Return a valid key or reject it before any mutation occurs."""

    if (
        value is None
        or not 8 <= len(value) <= 128
        or _IDEMPOTENCY_KEY.fullmatch(value) is None
    ):
        raise InvalidIdempotencyKey(
            "A valid Idempotency-Key header is required."
        )
    return value

def validate_idempotency_headers(values: list[str]) -> str:
    """Require exactly one public retry header and validate its value."""

    if len(values) != 1:
        raise InvalidIdempotencyKey(
            "Exactly one Idempotency-Key header is required."
        )
    return validate_idempotency_key(values[0])
