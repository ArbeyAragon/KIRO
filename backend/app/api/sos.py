"""Honest, idempotent SOS delivery endpoint."""

import re
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

from app.models import Alert, AlertType, NewAlert

router = APIRouter(prefix="/api", tags=["sos"])

_IDEMPOTENCY_KEY = re.compile(r"^[A-Za-z0-9._:-]+$")


class SOSResponse(BaseModel):
    """Proof that the Care Circle alert was persisted."""

    alert: Alert
    delivery: Literal["persisted"]


def _validated_key(value: str | None) -> str:
    if (
        value is None
        or not 8 <= len(value) <= 128
        or _IDEMPOTENCY_KEY.fullmatch(value) is None
    ):
        raise HTTPException(
            status_code=400,
            detail="A valid Idempotency-Key header is required.",
        )
    return value


@router.post("/sos", response_model=SOSResponse)
def send_sos(
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> SOSResponse:
    """Persist exactly one SOS alert for a confirmation attempt."""

    key = _validated_key(idempotency_key)
    repository = request.app.state.repository
    existing = repository.get_alert_by_idempotency_key(key)
    if existing is not None:
        return SOSResponse(alert=existing, delivery="persisted")

    senior = repository.get_senior()
    if senior is None:
        raise HTTPException(status_code=404, detail="Demo Senior not found.")

    alert = repository.add_alert(
        NewAlert(
            senior_id=senior.id,
            type=AlertType.SOS,
            message=f"{senior.name} sent an SOS alert.",
            created_at=datetime.now(timezone.utc),
            idempotency_key=key,
        )
    )
    return SOSResponse(alert=alert, delivery="persisted")
