"""Service health endpoint."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.agents.adapter import AISource

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Public health information for the frontend mode indicator."""

    status: Literal["ok"]
    mode: Literal["mock", "real"]
    last_source: AISource


@router.head("/health", include_in_schema=False)
@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    """Return service and AI mode health."""

    adapter = request.app.state.ai_adapter
    return HealthResponse(
        status="ok",
        mode=adapter.mode,
        last_source=adapter.last_source,
    )
