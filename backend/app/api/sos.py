"""Honest, idempotent SOS delivery endpoint."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.models import Alert, AlertType, NewAlert
from app.services.idempotency import (
    InvalidIdempotencyKey,
    validate_idempotency_headers,
)

router = APIRouter(prefix="/api", tags=["sos"])


class SOSResponse(BaseModel):
    """Proof that the Care Circle alert was persisted."""

    alert: Alert
    delivery: Literal["persisted"]


def _validated_key(request: Request) -> str:
    try:
        return validate_idempotency_headers(
            request.headers.getlist("idempotency-key")
        )
    except InvalidIdempotencyKey as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/sos", response_model=SOSResponse)
def send_sos(request: Request) -> SOSResponse:
    """Persist exactly one SOS alert for a confirmation attempt."""

    key = _validated_key(request)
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
