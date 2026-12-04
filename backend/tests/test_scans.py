"""SafeHome Rooms, upload validation, persistence and provenance tests."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

_SAMPLE = Path(__file__).resolve().parents[1] / "app" / "mock" / "samples" / "room_cluttered.png"


class InvalidBoxAnalyzer:
    def analyze(self, image_bytes, language):
        return {
            "observations": [
                {
                    "type": "clutter",
                    "severity": 3,
                    "position": "floor_left",
                    "bbox": {"x1": 700, "y1": 100, "x2": 200, "y2": 500},
                    "fix": "Clear the path.",
                }
            ]
        }


def make_client(tmp_path: Path, *, mock_mode: bool = True, analyzer=None) -> TestClient:
    settings = Settings(
        _env_file=None,
        mock_mode=mock_mode,
        database_url=f"sqlite:///{tmp_path / 'scans.db'}",
        image_dir=tmp_path / "uploads",
    )
    app = create_app(settings)
    if analyzer is not None:
        app.state.scan_analyzer = analyzer
    return TestClient(app)


def demo_room_id(client: TestClient) -> str:
    rooms = client.get("/api/rooms")
    assert rooms.status_code == 200
    assert rooms.json()
    return rooms.json()[0]["id"]


def test_demo_seed_has_room_and_two_persisted_scans(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = demo_room_id(client)

    scans = client.get(f"/api/rooms/{room_id}/scans")

    assert scans.status_code == 200
    assert len(scans.json()) == 2
    assert [item["open_observations_index"] for item in scans.json()] == [2, 51]


def test_sample_scan_returns_valid_boxes_source_and_no_action_side_effect(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = demo_room_id(client)
    action_count = len(client.get("/api/actions").json())

    response = client.post(
        f"/api/rooms/{room_id}/scans",
        data={"sample_id": "room_cluttered", "lang": "en"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["open_observations_index"] == 51
    assert len(body["observations"]) == 5
    assert body["source"]["label"] == "Demo result"
    assert all(
        0 <= item["bbox"]["x1"] < item["bbox"]["x2"] <= 1000
        and 0 <= item["bbox"]["y1"] < item["bbox"]["y2"] <= 1000
        for item in body["observations"]
    )
    assert len(client.get("/api/actions").json()) == action_count
    assert client.get(f"/api/scans/{body['id']}").json() == body
    assert client.get(f"/api/scans/{body['id']}/image").status_code == 200


def test_valid_upload_is_stored_with_uuid_and_can_create_explicit_action(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = demo_room_id(client)
    image = _SAMPLE.read_bytes()

    response = client.post(
        f"/api/rooms/{room_id}/scans",
        data={"lang": "en"},
        files={"file": ("user-controlled-name.png", image, "image/png")},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"]["kind"] == "mock"
    assert Path(body["image_path"]).parent == (tmp_path / "uploads").resolve()
    assert "user-controlled-name" not in body["image_path"]
    observation_id = body["observations"][0]["id"]
    action = client.post(
        "/api/actions",
        headers={"Idempotency-Key": "scan-observation-action"},
        json={
            "source_type": "observation",
            "source_id": observation_id,
            "title": "Review room observation",
            "actor_type": "caregiver",
        },
    )
    assert action.status_code == 200
    assert action.json()["kind"] == "hazard"


def test_upload_validation_rejects_spoofed_type_and_oversize(tmp_path) -> None:
    client = make_client(tmp_path)
    room_id = demo_room_id(client)

    spoofed = client.post(
        f"/api/rooms/{room_id}/scans",
        files={"file": ("fake.jpg", b"not an image", "image/jpeg")},
    )
    wrong_mime = client.post(
        f"/api/rooms/{room_id}/scans",
        files={"file": ("room.png", _SAMPLE.read_bytes(), "text/plain")},
    )
    oversized = client.post(
        f"/api/rooms/{room_id}/scans",
        files={"file": ("huge.jpg", b"\xff\xd8\xff" + b"x" * (5 * 1024 * 1024), "image/jpeg")},
    )

    assert spoofed.status_code == 415
    assert wrong_mime.status_code == 415
    assert oversized.status_code == 413


def test_unknown_room_and_bad_sample_are_rejected(tmp_path) -> None:
    client = make_client(tmp_path)

    unknown_room = client.post(
        "/api/rooms/11111111-1111-4111-8111-111111111111/scans",
        data={"sample_id": "room_safe"},
    )
    bad_sample = client.post(
        f"/api/rooms/{demo_room_id(client)}/scans",
        data={"sample_id": "unknown"},
    )

    assert unknown_room.status_code == 404
    assert bad_sample.status_code == 404


def test_invalid_live_bbox_becomes_labelled_fallback_not_partial_live(tmp_path) -> None:
    client = make_client(tmp_path, mock_mode=False, analyzer=InvalidBoxAnalyzer())
    room_id = demo_room_id(client)

    response = client.post(
        f"/api/rooms/{room_id}/scans",
        files={"file": ("room.png", _SAMPLE.read_bytes(), "image/png")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == {
        "kind": "fallback",
        "label": "Demo result",
        "message": "AI analysis unavailable, showing demo data",
        "model_id": None,
    }
    assert body["observations"]
    assert all(item["bbox"]["x1"] < item["bbox"]["x2"] for item in body["observations"])


def test_demo_sample_endpoints_serve_illustrated_png_rooms(tmp_path) -> None:
    client = make_client(tmp_path)

    cluttered = client.get("/api/scan/samples/room_cluttered/image")
    safe = client.get("/api/scan/samples/room_safe/image")

    assert cluttered.status_code == safe.status_code == 200
    assert cluttered.headers["content-type"].startswith("image/png")
    assert safe.headers["content-type"].startswith("image/png")
    assert cluttered.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert safe.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert int.from_bytes(cluttered.content[16:20], "big") == 1600
    assert int.from_bytes(cluttered.content[20:24], "big") == 1000
