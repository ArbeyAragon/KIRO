"""Demo Senior, dashboard and reset endpoint tests."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models import AlertType, NewAlert


def make_client(tmp_path) -> TestClient:
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path / 'api.db'}",
    )
    return TestClient(create_app(settings))


def test_demo_endpoints_are_populated_and_newest_first(tmp_path) -> None:
    client = make_client(tmp_path)

    senior = client.get("/api/senior")
    alerts = client.get("/api/alerts")
    moods = client.get("/api/moods")

    assert senior.status_code == 200
    assert senior.json()["demo"] is True
    assert senior.json()["name"] == "Margaret"
    assert len(alerts.json()) == 5
    assert len(moods.json()) == 7
    assert [item["created_at"] for item in alerts.json()] == sorted(
        [item["created_at"] for item in alerts.json()], reverse=True
    )


def test_reset_endpoint_discards_user_created_data(tmp_path) -> None:
    client = make_client(tmp_path)
    repository = client.app.state.repository
    senior = repository.get_senior()
    assert senior is not None
    repository.add_alert(
        NewAlert(
            senior_id=senior.id,
            type=AlertType.SOS,
            message="Temporary alert",
            created_at=datetime.now(timezone.utc),
        )
    )

    response = client.post("/api/demo/reset")

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert len(client.get("/api/alerts").json()) == 5
    assert all(
        alert["message"] != "Temporary alert"
        for alert in client.get("/api/alerts").json()
    )
