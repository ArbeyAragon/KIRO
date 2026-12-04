"""Closed-loop same-Room re-scan verification tests."""

import hashlib
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models import ActionStatus
from app.services.actions import ActionService

_SAMPLE_DIR = Path(__file__).resolve().parents[1] / "app" / "mock" / "samples"


class InvalidAnalyzer:
    def analyze(self, image_bytes, language):
        return {"observations": [{"type": "clutter", "severity": 9}]}


def make_client(tmp_path, *, mock_mode=True, analyzer=None) -> TestClient:
    settings = Settings(
        _env_file=None,
        mock_mode=mock_mode,
        database_url=f"sqlite:///{tmp_path / 'rescan.db'}",
        image_dir=tmp_path / "uploads",
    )
    app = create_app(settings)
    if analyzer is not None:
        app.state.scan_analyzer = analyzer
    return TestClient(app)


def scan_sample(client: TestClient, room_id: str, sample: str, previous: str | None = None):
    data = {"sample_id": sample, "lang": "en"}
    if previous: data["previous_scan_id"] = previous
    response = client.post(f"/api/rooms/{room_id}/scans", data=data)
    assert response.status_code == 200, response.text
    return response.json()


def create_resolved_action(client: TestClient, observation_id: str, prefix: str) -> dict:
    created = client.post(
        "/api/actions",
        headers={"Idempotency-Key": f"{prefix}-create"},
        json={
            "source_type": "observation",
            "source_id": observation_id,
            "title": "Resolve room observation",
            "actor_type": "caregiver",
        },
    ).json()
    steps = [
        ("confirmed", {}),
        ("assigned", {"assignee": "Alex"}),
        ("resolved", {"note": "The item was moved."}),
    ]
    for status, extra in steps:
        response = client.post(
            f"/api/actions/{created['id']}/transition",
            headers={"Idempotency-Key": f"{prefix}-{status}"},
            json={
                "to_status": status,
                "actor_type": "caregiver",
                "assignee": extra.get("assignee"),
                "note": extra.get("note"),
            },
        )
        assert response.status_code == 200, response.text
    return client.get(f"/api/actions/{created['id']}").json()


def test_absent_observation_verifies_resolved_action_with_scan_evidence(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = client.get("/api/rooms").json()[0]["id"]
    before = scan_sample(client, room_id, "room_cluttered")
    loose_rug = next(item for item in before["observations"] if item["type"] == "loose_rug")
    action = create_resolved_action(client, loose_rug["id"], "absent")

    after = scan_sample(client, room_id, "room_safe", before["id"])

    assert after["verification_outcomes"] == [{"action_id": action["id"], "outcome": "verified"}]
    detail = client.get(f"/api/actions/{action['id']}").json()
    assert detail["status"] == "verified"
    assert detail["history"][-1]["actor_type"] == "system_rescan"
    assert detail["history"][-1]["evidence_scan_id"] == after["id"]


def test_cluttered_to_safe_verifies_rug_clutter_cable_and_furniture(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = client.get("/api/rooms").json()[0]["id"]
    before = scan_sample(client, room_id, "room_cluttered")
    kinds = ["loose_rug", "clutter", "cable", "unstable_furniture"]
    actions = {}
    for kind in kinds:
        obs = next(item for item in before["observations"] if item["type"] == kind)
        actions[kind] = create_resolved_action(client, obs["id"], f"all-{kind}")
    lighting = next(item for item in before["observations"] if item["type"] == "poor_lighting")
    lighting_action = create_resolved_action(client, lighting["id"], "all-lighting")
    after = scan_sample(client, room_id, "room_safe", before["id"])
    outcomes = {item["action_id"]: item["outcome"] for item in after["verification_outcomes"]}
    for kind in kinds:
        assert outcomes[actions[kind]["id"]] == "verified"
    assert outcomes[lighting_action["id"]] == "still_present"
    assert [(o["type"], o["severity"]) for o in after["observations"]] == [("poor_lighting", 1)]
def test_present_observation_stays_resolved_and_records_one_failed_attempt(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = client.get("/api/rooms").json()[0]["id"]
    before = scan_sample(client, room_id, "room_cluttered")
    loose_rug = next(item for item in before["observations"] if item["type"] == "loose_rug")
    action = create_resolved_action(client, loose_rug["id"], "present")

    after = scan_sample(client, room_id, "room_cluttered", before["id"])
    first_detail = client.get(f"/api/actions/{action['id']}").json()
    ActionService(client.app.state.repository).process_room_rescan(
        client.app.state.repository.get_scan(UUID(after["id"]))
    )
    second_detail = client.get(f"/api/actions/{action['id']}").json()

    assert after["verification_outcomes"] == [{"action_id": action["id"], "outcome": "still_present"}]
    assert first_detail["status"] == "resolved"
    assert first_detail["history"][-1]["event"] == "verification_failed"
    assert second_detail["history"] == first_detail["history"]


def test_fallback_scan_cannot_verify_action(tmp_path) -> None:
    client = make_client(tmp_path, mock_mode=False, analyzer=InvalidAnalyzer())
    room_id = client.get("/api/rooms").json()[0]["id"]
    before = scan_sample(client, room_id, "room_cluttered")
    loose_rug = next(item for item in before["observations"] if item["type"] == "loose_rug")
    action = create_resolved_action(client, loose_rug["id"], "fallback")

    base = (_SAMPLE_DIR / "room_safe.jpg").read_bytes()
    nonce = 0
    while int(hashlib.sha256(base + str(nonce).encode()).hexdigest(), 16) % 3 != 0:
        nonce += 1
    safe_variant = base + str(nonce).encode()
    response = client.post(
        f"/api/rooms/{room_id}/scans",
        data={"previous_scan_id": before["id"]},
        files={"file": ("room.jpg", safe_variant, "image/jpeg")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source"]["kind"] == "fallback"
    assert body["verification_outcomes"] == [{"action_id": action["id"], "outcome": "skipped_fallback"}]
    assert client.get(f"/api/actions/{action['id']}").json()["status"] == "resolved"
