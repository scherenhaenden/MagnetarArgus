from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "online", "database": "connected"}

def test_startup():
    # Simple check to cover the startup event line
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
