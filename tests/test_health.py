from fastapi.testclient import TestClient

def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "online",
        "project": "MagnetarArgus",
        "database_backend": "sqlite",
        "tracking_mode": "portfolio-monitor",
    }

def test_startup_logic():
    # This specifically tests that the on_startup event doesn't crash
    from src.main import app
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
