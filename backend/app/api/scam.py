"""Scam Shield analysis endpoint; analysis never mutates Actions."""

from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import Language, ScamCheckResponse
from app.services.scam import ScamService

router = APIRouter(prefix="/api/scam", tags=["scam"])

ScamText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=5000),
]


class ScamCheckRequest(BaseModel):
    """Untrusted text and requested response language."""

    model_config = ConfigDict(extra="forbid")

    text: ScamText
    lang: Language = Language.EN


@router.post("/check", response_model=ScamCheckResponse)
def check_scam(body: ScamCheckRequest, request: Request) -> ScamCheckResponse:
    """Analyze text as data without creating Alerts or Actions."""

    service = ScamService(
        request.app.state.repository,
        request.app.state.settings,
        getattr(request.app.state, "scam_explainer", None),
    )
    result = service.check(body.text, body.lang)
    request.app.state.ai_adapter.record_source(result.source.kind.value)
    return result
