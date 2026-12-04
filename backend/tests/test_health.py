"""Health endpoint and error envelope tests."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def client_for(**overrides: object) -> TestClient:
    settings = Settings(_env_file=None, **overrides)
    return TestClient(create_app(settings))


def test_health_reports_safe_mock_defaults() -> None:
    response = client_for().get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "mode": "mock",
        "last_source": "mock",
    }


def test_health_reports_real_mode_when_explicitly_enabled() -> None:
    response = client_for(mock_mode=False).get("/health")

    assert response.status_code == 200
    assert response.json()["mode"] == "real"
    assert response.json()["last_source"] == "real"


def test_unknown_route_uses_standard_error_shape() -> None:
    response = client_for().get("/missing")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Not Found"}
    }


def test_health_head_probe_returns_200_without_body() -> None:
    response = client_for().head("/health")

    assert response.status_code == 200
    assert response.content == b""
