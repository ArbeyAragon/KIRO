"""Single-container frontend hosting and cold-start routing tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.main import create_app


@pytest.fixture
def frontend_dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        '<!doctype html><div id="root">deployment-shell</div>'
        '<script type="module" src="/assets/app.js"></script>',
        encoding="utf-8",
    )
    (assets / "app.js").write_text("console.log('guardian');", encoding="utf-8")
    return dist


def client_for(tmp_path: Path, frontend_dist: Path) -> TestClient:
    settings = Settings(
        _env_file=None,
        mock_mode=True,
        database_url=f"sqlite:///{tmp_path / 'cold-start.db'}",
    )
    return TestClient(create_app(settings, frontend_dist=frontend_dist))


def test_cold_start_serves_root_and_asset(frontend_dist: Path, tmp_path: Path) -> None:
    client = client_for(tmp_path, frontend_dist)

    root = client.get("/")
    asset = client.get("/assets/app.js")

    assert root.status_code == 200
    assert root.headers["content-type"].startswith("text/html")
    assert "deployment-shell" in root.text
    assert asset.status_code == 200
    assert "guardian" in asset.text


@pytest.mark.parametrize("path", ["/scam", "/scan", "/dashboard"])
def test_direct_spa_routes_survive_first_load(
    path: str, frontend_dist: Path, tmp_path: Path
) -> None:
    response = client_for(tmp_path, frontend_dist).get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "deployment-shell" in response.text


def test_backend_routes_are_not_shadowed(frontend_dist: Path, tmp_path: Path) -> None:
    client = client_for(tmp_path, frontend_dist)

    assert client.get("/health").json() == {
        "status": "ok",
        "mode": "mock",
        "last_source": "mock",
    }
    assert client.get("/api/senior").headers["content-type"].startswith("application/json")
    assert client.get("/openapi.json").status_code == 200
    assert "Swagger UI" in client.get("/docs").text
    missing_api = client.get("/api/missing")
    assert missing_api.status_code == 404
    assert missing_api.json()["error"]["code"] == "not_found"
    missing_asset = client.get("/assets/missing.js")
    assert missing_asset.status_code == 404
    assert "deployment-shell" not in missing_asset.text


def test_repeated_cold_start_keeps_first_page_available(
    frontend_dist: Path, tmp_path: Path
) -> None:
    first = client_for(tmp_path, frontend_dist)
    second = client_for(tmp_path, frontend_dist)

    assert first.get("/").status_code == 200
    assert second.get("/").status_code == 200
    assert second.get("/api/alerts").status_code == 200


def test_root_head_probe_returns_200_without_body(
    frontend_dist: Path, tmp_path: Path
) -> None:
    response = client_for(tmp_path, frontend_dist).head("/")

    assert response.status_code == 200
    assert response.content == b""
    assert response.headers["content-type"].startswith("text/html")
