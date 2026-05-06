import pytest
import os
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool
import main
from main import app, get_session, User

# --- Test Database Setup ---
@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session

@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session
    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

# --- Tests ---
def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "online", "database": "connected"}

def test_read_users_empty(client: TestClient):
    response = client.get("/users")
    assert response.status_code == 200
    assert response.json() == []

def test_read_users(session: Session, client: TestClient):
    user = User(username="testuser", email="test@example.com")
    session.add(user)
    session.commit()
    
    response = client.get("/users")
    data = response.json()
    assert response.status_code == 200
    assert len(data) == 1
    assert data[0]["username"] == "testuser"

def test_startup_event_success():
    with patch("main.create_db_and_tables") as mocked_create:
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
        mocked_create.assert_called_once()

def test_startup_event_failure():
    with patch("main.create_db_and_tables", side_effect=Exception("Test failure")):
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200

def test_get_session_direct():
    with patch("main.engine", create_engine("sqlite://")):
        session_gen = main.get_session()
        s = next(session_gen)
        assert s is not None

def test_get_engine():
    with patch.dict(os.environ, {"DATABASE_URL": "sqlite://"}):
        e = main.get_engine()
        assert "sqlite" in str(e.url)

def test_create_db_and_tables_direct():
    # Covering line 40: SQLModel.metadata.create_all(engine)
    with patch("main.SQLModel.metadata.create_all") as mock_create_all:
        main.create_db_and_tables()
        mock_create_all.assert_called_once()
