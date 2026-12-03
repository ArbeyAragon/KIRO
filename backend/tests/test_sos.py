"""Honest and idempotent SOS endpoint tests."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def make_client(tmp_path) -> TestClient:
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path / 'sos.db'}",
    )
    return TestClient(create_app(settings))


def test_sos_returns_persistence_confirmation_and_alert_id(tmp_path) -> None:
    client = make_client(tmp_path)

    response = client.post(
        "/api/sos", headers={"Idempotency-Key": "sos-confirmation-001"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["delivery"] == "persisted"
    assert isinstance(body["alert"]["id"], int)
    assert body["alert"]["type"] == "sos"
    assert body["alert"]["idempotency_key"] == "sos-confirmation-001"


def test_retrying_same_key_returns_same_alert_without_duplicate(tmp_path) -> None:
    client = make_client(tmp_path)
    headers = {"Idempotency-Key": "same-sos-request"}

    first = client.post("/api/sos", headers=headers)
    second = client.post("/api/sos", headers=headers)

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    alerts = client.get("/api/alerts").json()
    matching = [item for item in alerts if item["idempotency_key"] == "same-sos-request"]
    assert len(matching) == 1
    assert alerts[0]["id"] == first.json()["alert"]["id"]


def test_sos_rejects_missing_or_malformed_idempotency_key(tmp_path) -> None:
    client = make_client(tmp_path)

    missing = client.post("/api/sos")
    malformed = client.post(
        "/api/sos", headers={"Idempotency-Key": "bad key with spaces"}
    )

    assert missing.status_code == 400
    assert malformed.status_code == 400
    assert missing.json()["error"]["code"] == "bad_request"
    assert len(client.get("/api/alerts").json()) == 5


def test_sos_rejects_duplicate_idempotency_headers(tmp_path) -> None:
    client = make_client(tmp_path)

    response = client.post(
        "/api/sos",
        headers=[
            ("Idempotency-Key", "duplicate-sos-one"),
            ("Idempotency-Key", "duplicate-sos-two"),
        ],
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"
    assert len(client.get("/api/alerts").json()) == 5
