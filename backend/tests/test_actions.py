"""Closed-loop Action API, audit history and state-machine tests."""

from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings as hypothesis_settings, strategies as st
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app
from app.models import (
    ActionKind,
    ActionSourceType,
    ActionStatus,
    NewAction,
)

ALLOWED_EDGES = {
    (ActionStatus.DETECTED, ActionStatus.CONFIRMED),
    (ActionStatus.DETECTED, ActionStatus.DISMISSED),
    (ActionStatus.CONFIRMED, ActionStatus.ASSIGNED),
    (ActionStatus.ASSIGNED, ActionStatus.RESOLVED),
    (ActionStatus.RESOLVED, ActionStatus.VERIFIED),
}


def make_client(path: Path) -> TestClient:
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{path / 'actions.db'}",
    )
    return TestClient(create_app(settings))


def create_demo_action(
    client: TestClient,
    *,
    key: str,
    source_id: str,
    kind: str = "hazard",
) -> dict[str, object]:
    response = client.post(
        "/api/actions",
        headers={"Idempotency-Key": key},
        json={
            "source_type": "demo",
            "source_id": source_id,
            "title": f"Review {source_id}",
            "actor_type": "caregiver",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def transition(
    client: TestClient,
    action_id: str,
    to_status: ActionStatus,
    key: str,
    *,
    actor_type: str = "caregiver",
    assignee: str | None = None,
    note: str | None = None,
):
    return client.post(
        f"/api/actions/{action_id}/transition",
        headers={"Idempotency-Key": key},
        json={
            "to_status": to_status.value,
            "actor_type": actor_type,
            "assignee": assignee,
            "note": note,
        },
    )


def advance_to(
    client: TestClient, action_id: str, target: ActionStatus, prefix: str
) -> None:
    if target is ActionStatus.DETECTED:
        return
    if target is ActionStatus.DISMISSED:
        response = transition(
            client,
            action_id,
            ActionStatus.DISMISSED,
            f"{prefix}-dismiss",
        )
        assert response.status_code == 200
        return

    steps = [
        ActionStatus.CONFIRMED,
        ActionStatus.ASSIGNED,
        ActionStatus.RESOLVED,
        ActionStatus.VERIFIED,
    ]
    for step in steps:
        response = transition(
            client,
            action_id,
            step,
            f"{prefix}-{step.value}",
            assignee="Casey" if step is ActionStatus.ASSIGNED else None,
            note=(
                "Called the bank using its official website phone number."
                if step is ActionStatus.VERIFIED
                else None
            ),
        )
        assert response.status_code == 200, response.text
        if step is target:
            return


def test_create_list_and_detail_return_one_detected_action_with_history(
    tmp_path,
) -> None:
    client = make_client(tmp_path)

    created = create_demo_action(
        client,
        key="create-action-001",
        source_id="demo-observation-open-candidate",
    )

    assert created["status"] == "detected"
    assert created["kind"] == "hazard"
    assert created["assignee"] is None

    listed = client.get("/api/actions").json()
    assert any(item["id"] == created["id"] for item in listed)
    assert [item["created_at"] for item in listed] == sorted(
        [item["created_at"] for item in listed], reverse=True
    )
    detected = client.get("/api/actions?status=detected&kind=hazard").json()
    assert created["id"] in {item["id"] for item in detected}

    detail = client.get(f"/api/actions/{created['id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["id"] == created["id"]
    assert body["history"] == [
        {
            "id": body["history"][0]["id"],
            "action_id": created["id"],
            "event": "created",
            "from_status": None,
            "to_status": "detected",
            "actor_type": "caregiver",
            "note": None,
            "evidence_scan_id": None,
            "created_at": created["created_at"],
        }
    ]


def test_create_retry_returns_original_response_without_duplicate_rows(
    tmp_path,
) -> None:
    client = make_client(tmp_path)
    headers = {"Idempotency-Key": "retry-create-action"}
    body = {
        "source_type": "demo",
        "source_id": "demo-observation-open-candidate",
        "title": "Original title",
        "actor_type": "caregiver",
    }

    first = client.post("/api/actions", headers=headers, json=body)
    second = client.post(
        "/api/actions",
        headers=headers,
        json={**body, "title": "A changed retry body"},
    )

    assert first.status_code == second.status_code == 200
    assert second.json() == first.json()
    matching = [
        item
        for item in client.get("/api/actions").json()
        if item["source_id"] == "demo-observation-open-candidate"
    ]
    assert len(matching) == 1
    detail = client.get(f"/api/actions/{first.json()['id']}").json()
    assert len(detail["history"]) == 1


def test_invalid_transition_returns_409_without_mutating_state_or_history(
    tmp_path,
) -> None:
    client = make_client(tmp_path)
    action = create_demo_action(
        client,
        key="invalid-create-001",
        source_id="demo-observation-open-candidate",
    )
    before = client.get(f"/api/actions/{action['id']}").json()

    response = transition(
        client,
        action["id"],
        ActionStatus.RESOLVED,
        "invalid-transition-001",
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    assert client.get(f"/api/actions/{action['id']}").json() == before


def test_history_remains_complete_ordered_and_unchanged_as_entries_append(
    tmp_path,
) -> None:
    client = make_client(tmp_path)
    action = create_demo_action(
        client,
        key="history-create-001",
        source_id="demo-scam-open-candidate",
        kind="scam",
    )
    snapshots: list[list[dict[str, object]]] = []
    steps = [
        (ActionStatus.CONFIRMED, {}),
        (ActionStatus.ASSIGNED, {"assignee": "Morgan"}),
        (ActionStatus.RESOLVED, {"note": "The message was not answered."}),
        (
            ActionStatus.VERIFIED,
            {
                "note": (
                    "Called the bank using the phone number on its official website."
                )
            },
        ),
    ]

    for index, (status, evidence) in enumerate(steps):
        before = client.get(f"/api/actions/{action['id']}").json()["history"]
        response = transition(
            client,
            action["id"],
            status,
            f"history-transition-{index}",
            **evidence,
        )
        assert response.status_code == 200, response.text
        after = client.get(f"/api/actions/{action['id']}").json()["history"]
        assert after[: len(before)] == before
        assert len(after) == len(before) + 1
        snapshots.append(after)

    history = snapshots[-1]
    assert [entry["to_status"] for entry in history] == [
        "detected",
        "confirmed",
        "assigned",
        "resolved",
        "verified",
    ]
    assert [entry["created_at"] for entry in history] == sorted(
        entry["created_at"] for entry in history
    )
    assert len({entry["id"] for entry in history}) == len(history)


def test_transition_retry_returns_original_response_and_no_history_duplicate(
    tmp_path,
) -> None:
    client = make_client(tmp_path)
    action = create_demo_action(
        client,
        key="transition-retry-create",
        source_id="demo-observation-open-candidate",
    )
    key = "same-transition-key"

    first = transition(
        client, action["id"], ActionStatus.CONFIRMED, key
    )
    second = transition(
        client, action["id"], ActionStatus.CONFIRMED, key
    )

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert len(client.get(f"/api/actions/{action['id']}").json()["history"]) == 2

    assigned = transition(
        client,
        action["id"],
        ActionStatus.ASSIGNED,
        "later-assignment-key",
        assignee="Robin",
    )
    replay_after_later_change = transition(
        client, action["id"], ActionStatus.CONFIRMED, key
    )

    assert assigned.status_code == 200
    assert replay_after_later_change.json() == first.json()
    detail = client.get(f"/api/actions/{action['id']}").json()
    assert detail["status"] == "assigned"
    assert len(detail["history"]) == 3


def test_actor_assignment_and_verification_rules_are_enforced(tmp_path) -> None:
    client = make_client(tmp_path)
    hazard = create_demo_action(
        client,
        key="hazard-rules-create",
        source_id="demo-observation-open-candidate",
    )

    non_human = transition(
        client,
        hazard["id"],
        ActionStatus.CONFIRMED,
        "system-confirm-key",
        actor_type="system_rescan",
    )
    assert non_human.status_code == 409
    assert transition(
        client,
        hazard["id"],
        ActionStatus.CONFIRMED,
        "human-confirm-key",
    ).status_code == 200
    missing_assignee = transition(
        client,
        hazard["id"],
        ActionStatus.ASSIGNED,
        "missing-assignee-key",
    )
    assert missing_assignee.status_code == 409
    assert transition(
        client,
        hazard["id"],
        ActionStatus.ASSIGNED,
        "valid-assignee-key",
        assignee="Taylor",
    ).status_code == 200
    assert transition(
        client,
        hazard["id"],
        ActionStatus.RESOLVED,
        "hazard-resolve-key",
    ).status_code == 200
    before_verify = client.get(f"/api/actions/{hazard['id']}").json()
    hazard_verify = transition(
        client,
        hazard["id"],
        ActionStatus.VERIFIED,
        "hazard-verify-key",
        actor_type="system_rescan",
        note="Later scan no longer found the item.",
    )
    assert hazard_verify.status_code == 409
    assert client.get(f"/api/actions/{hazard['id']}").json() == before_verify

    scam = create_demo_action(
        client,
        key="scam-rules-create",
        source_id="demo-scam-open-candidate",
        kind="scam",
    )
    advance_to(client, scam["id"], ActionStatus.RESOLVED, "scam-rules")
    senior_verify = transition(
        client,
        scam["id"],
        ActionStatus.VERIFIED,
        "senior-scam-verify",
        actor_type="senior",
        note="Called the bank on its official website number.",
    )
    vague_verify = transition(
        client,
        scam["id"],
        ActionStatus.VERIFIED,
        "vague-scam-verify",
        note="I checked it.",
    )
    valid_verify = transition(
        client,
        scam["id"],
        ActionStatus.VERIFIED,
        "valid-scam-verify",
        note="Called the bank using its official website phone number.",
    )
    assert senior_verify.status_code == 409
    assert vague_verify.status_code == 409
    assert valid_verify.status_code == 200
    assert valid_verify.json()["status"] == "verified"


def test_mutations_require_valid_idempotency_keys(tmp_path) -> None:
    client = make_client(tmp_path)
    missing_create = client.post(
        "/api/actions",
        json={
            "source_type": "demo",
            "source_id": "demo-observation-open-candidate",
            "title": "No key",
            "actor_type": "caregiver",
        },
    )
    malformed_create = client.post(
        "/api/actions",
        headers={"Idempotency-Key": "bad key"},
        json={
            "source_type": "demo",
            "source_id": "demo-observation-open-candidate",
            "title": "Bad key",
            "actor_type": "caregiver",
        },
    )
    action = create_demo_action(
        client,
        key="valid-key-create",
        source_id="demo-observation-open-candidate",
    )
    missing_transition = client.post(
        f"/api/actions/{action['id']}/transition",
        json={"to_status": "confirmed", "actor_type": "caregiver"},
    )

    assert missing_create.status_code == 400
    assert malformed_create.status_code == 400
    assert missing_transition.status_code == 400
    assert all(
        response.json()["error"]["code"] == "bad_request"
        for response in (missing_create, malformed_create, missing_transition)
    )


@given(
    from_status=st.sampled_from(list(ActionStatus)),
    to_status=st.sampled_from(list(ActionStatus)),
)
@hypothesis_settings(max_examples=50, deadline=None)
def test_only_allowed_status_edges_succeed(
    from_status: ActionStatus, to_status: ActionStatus
) -> None:
    with TemporaryDirectory() as directory:
        client = make_client(Path(directory))
        action = create_demo_action(
            client,
            key="property-create-key",
            source_id="demo-scam-open-candidate",
            kind="scam",
        )
        advance_to(client, action["id"], from_status, "property-prepare")
        before = client.get(f"/api/actions/{action['id']}").json()

        response = transition(
            client,
            action["id"],
            to_status,
            f"property-edge-{from_status.value}-{to_status.value}",
            assignee=(
                "Avery" if to_status is ActionStatus.ASSIGNED else None
            ),
            note=(
                "Called the bank using its official website phone number."
                if to_status is ActionStatus.VERIFIED
                else None
            ),
        )

        if (from_status, to_status) in ALLOWED_EDGES:
            assert response.status_code == 200, response.text
            after = client.get(f"/api/actions/{action['id']}").json()
            assert after["status"] == to_status.value
            assert len(after["history"]) == len(before["history"]) + 1
        else:
            assert response.status_code == 409
            assert client.get(f"/api/actions/{action['id']}").json() == before


def test_action_source_is_allowlisted_and_kind_is_server_derived(tmp_path) -> None:
    client = make_client(tmp_path)
    base = {
        "source_type": "demo",
        "source_id": "not-a-real-demo-source",
        "title": "Forged source",
        "actor_type": "caregiver",
    }

    missing = client.post(
        "/api/actions",
        headers={"Idempotency-Key": "unknown-source-key"},
        json=base,
    )
    unimplemented_real_source = client.post(
        "/api/actions",
        headers={"Idempotency-Key": "observation-source-key"},
        json={
            **base,
            "source_type": "observation",
            "source_id": "unknown-observation",
        },
    )
    caller_selected_kind = client.post(
        "/api/actions",
        headers={"Idempotency-Key": "forged-kind-key"},
        json={
            **base,
            "source_id": "demo-observation-open-candidate",
            "kind": "scam",
        },
    )

    assert missing.status_code == 404
    assert unimplemented_real_source.status_code == 404
    assert caller_selected_kind.status_code == 422


def test_action_creation_requires_explicit_human_actor(tmp_path) -> None:
    client = make_client(tmp_path)

    response = client.post(
        "/api/actions",
        headers={"Idempotency-Key": "non-human-create-key"},
        json={
            "source_type": "demo",
            "source_id": "demo-observation-open-candidate",
            "title": "System-created work",
            "actor_type": "system_rescan",
        },
    )

    assert response.status_code == 409
    assert not any(
        action["title"] == "System-created work"
        for action in client.get("/api/actions").json()
    )


def test_sender_provided_channel_cannot_verify_scam_action(tmp_path) -> None:
    client = make_client(tmp_path)
    action = create_demo_action(
        client,
        key="unsafe-channel-create",
        source_id="demo-scam-open-candidate",
        kind="scam",
    )
    advance_to(client, action["id"], ActionStatus.RESOLVED, "unsafe-channel")

    response = transition(
        client,
        action["id"],
        ActionStatus.VERIFIED,
        "unsafe-channel-verify",
        note="I called the phone number and opened the website from the message.",
    )

    assert response.status_code == 409
    assert client.get(f"/api/actions/{action['id']}").json()["status"] == "resolved"


def test_duplicate_idempotency_headers_are_rejected(tmp_path) -> None:
    client = make_client(tmp_path)

    response = client.post(
        "/api/actions",
        headers=[
            ("Idempotency-Key", "duplicate-key-one"),
            ("Idempotency-Key", "duplicate-key-two"),
        ],
        json={
            "source_type": "demo",
            "source_id": "demo-observation-open-candidate",
            "title": "Duplicate header",
            "actor_type": "caregiver",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


def test_action_timestamps_must_be_timezone_aware() -> None:
    with pytest.raises(ValidationError):
        NewAction(
            senior_id="demo-senior",
            kind=ActionKind.HAZARD,
            source_type=ActionSourceType.DEMO,
            source_id="demo-observation-open-candidate",
            title="Naive timestamp",
            created_at=datetime(2026, 12, 3, 8, 0),
            updated_at=datetime(2026, 12, 3, 8, 0),
        )
