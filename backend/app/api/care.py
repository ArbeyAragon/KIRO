"""Senior, caregiver dashboard and demo-data endpoints."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.models import Alert, Mood, Senior

router = APIRouter(prefix="/api", tags=["care"])


class ResetDemoResponse(BaseModel):
    """Confirmation returned after restoring sample data."""

    ok: bool


def _repository(request: Request):
    return request.app.state.repository


@router.get("/senior", response_model=Senior)
def get_senior(request: Request) -> Senior:
    senior = _repository(request).get_senior()
    if senior is None:
        raise HTTPException(status_code=404, detail="Demo Senior not found.")
    return senior


@router.get("/alerts", response_model=list[Alert])
def list_alerts(request: Request) -> list[Alert]:
    return _repository(request).list_alerts()


@router.get("/moods", response_model=list[Mood])
def list_moods(request: Request) -> list[Mood]:
    return _repository(request).list_moods()


@router.post("/demo/reset", response_model=ResetDemoResponse)
def reset_demo(request: Request) -> ResetDemoResponse:
    _repository(request).reset_demo()
    return ResetDemoResponse(ok=True)
