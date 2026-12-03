"""Explicit Action creation, audit history and transition endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models import (
    Action,
    ActionDetail,
    ActionKind,
    ActionSourceType,
    ActionStatus,
    ActorType,
)
from app.services import (
    ActionConflictError,
    ActionNotFoundError,
    ActionService,
    InvalidIdempotencyKey,
    validate_idempotency_headers,
)

router = APIRouter(prefix="/api/actions", tags=["actions"])

NonEmptyText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]


class CreateActionRequest(BaseModel):
    """Explicit user request to track one validated concern."""

    model_config = ConfigDict(extra="forbid")

    source_type: ActionSourceType
    source_id: NonEmptyText
    title: NonEmptyText
    actor_type: ActorType


class TransitionActionRequest(BaseModel):
    """One requested state-machine edge and its human evidence."""

    model_config = ConfigDict(extra="forbid")

    to_status: ActionStatus
    actor_type: ActorType
    assignee: str | None = Field(default=None, max_length=100)
    note: str | None = Field(default=None, max_length=1000)


def _service(request: Request) -> ActionService:
    return ActionService(request.app.state.repository)


def _validated_header(request: Request) -> str:
    try:
        return validate_idempotency_headers(
            request.headers.getlist("idempotency-key")
        )
    except InvalidIdempotencyKey as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _raise_service_error(error: Exception) -> None:
    if isinstance(error, ActionNotFoundError):
        raise HTTPException(status_code=404, detail=str(error)) from error
    if isinstance(error, ActionConflictError):
        raise HTTPException(status_code=409, detail=str(error)) from error
    raise error


@router.post("", response_model=Action)
def create_action(
    body: CreateActionRequest,
    request: Request,
) -> Action:
    """Create one detected Action after an explicit user operation."""

    key = _validated_header(request)
    try:
        return _service(request).create_action(
            source_type=body.source_type,
            source_id=body.source_id,
            title=body.title,
            actor_type=body.actor_type,
            idempotency_key=key,
        )
    except (ActionNotFoundError, ActionConflictError) as error:
        _raise_service_error(error)
        raise AssertionError("unreachable")


@router.get("", response_model=list[Action])
def list_actions(
    request: Request,
    status: ActionStatus | None = None,
    kind: ActionKind | None = None,
) -> list[Action]:
    """List Actions newest first with optional exact filters."""

    return _service(request).list_actions(status=status, kind=kind)


@router.get("/{action_id}", response_model=ActionDetail)
def get_action(action_id: UUID, request: Request) -> ActionDetail:
    """Return an Action and its complete oldest-first audit history."""

    try:
        return _service(request).get_action_detail(action_id)
    except ActionNotFoundError as error:
        _raise_service_error(error)
        raise AssertionError("unreachable")


@router.post("/{action_id}/transition", response_model=Action)
def transition_action(
    action_id: UUID,
    body: TransitionActionRequest,
    request: Request,
) -> Action:
    """Apply exactly one allowed, human-audited Action transition."""

    key = _validated_header(request)
    try:
        return _service(request).transition_action(
            action_id=action_id,
            to_status=body.to_status,
            actor_type=body.actor_type,
            assignee=body.assignee,
            note=body.note,
            idempotency_key=key,
        )
    except (ActionNotFoundError, ActionConflictError) as error:
        _raise_service_error(error)
        raise AssertionError("unreachable")
