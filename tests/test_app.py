import os
from unittest.mock import patch

from fastapi.testclient import TestClient
from jose import jwt
from sqlmodel import Session

from src.core.config import Settings
from src.core.security import (
    create_access_token,
    ensure_python_packages,
    get_password_hash,
    verify_password,
)
from src.main import app, build_portfolio_summary
from src.models.user import User


def create_user_and_token(
    client: TestClient,
    username: str = "ed",
    password: str = "secret123",
):
    response = client.post(
        "/users/bootstrap",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": password,
        },
    )
    assert response.status_code == 201
    token_response = client.post("/token", data={"username": username, "password": password})
    assert token_response.status_code == 200
    token = token_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_password_hashing_round_trip():
    hashed = get_password_hash("topsecret")
    assert hashed != "topsecret"
    assert verify_password("topsecret", hashed) is True


def test_bootstrap_user_success(client: TestClient):
    response = client.post(
        "/users/bootstrap",
        json={"username": "alice", "email": "alice@example.com", "password": "abc12345"},
    )
    assert response.status_code == 201
    assert response.json()["username"] == "alice"
    assert "hashed_password" not in response.json()


def test_bootstrap_user_conflict(client: TestClient):
    client.post(
        "/users/bootstrap",
        json={"username": "alice", "email": "alice@example.com", "password": "abc12345"},
    )
    response = client.post(
        "/users/bootstrap",
        json={"username": "alice", "email": "other@example.com", "password": "abc12345"},
    )
    assert response.status_code == 409


def test_login_success(client: TestClient):
    client.post(
        "/users/bootstrap",
        json={"username": "trader", "email": "trader@example.com", "password": "tradepass"},
    )
    response = client.post("/token", data={"username": "trader", "password": "tradepass"})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_failure(client: TestClient):
    response = client.post("/token", data={"username": "wrong", "password": "wrong"})
    assert response.status_code == 400


def test_read_me_success(client: TestClient):
    headers = create_user_and_token(client, username="me", password="testpassword")
    response = client.get("/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == "me"


def test_read_me_unauthorized(client: TestClient):
    response = client.get("/me", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401


def test_read_me_token_no_sub(client: TestClient):
    token = jwt.encode({"scope": "read"}, "development-secret-key-change-me", algorithm="HS256")
    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_read_me_token_user_missing(client: TestClient):
    token = create_access_token("ghost")
    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_instrument_crud_and_filtering(client: TestClient):
    headers = create_user_and_token(client)

    create_response = client.post(
        "/instruments",
        headers=headers,
        json={
            "etoro_id": 1001,
            "symbol": "AAPL",
            "name": "Apple",
            "asset_class": "stock",
            "current_price": 190.25,
        },
    )
    assert create_response.status_code == 201
    assert create_response.json()["symbol"] == "AAPL"

    duplicate_response = client.post(
        "/instruments",
        headers=headers,
        json={"symbol": "AAPL", "name": "Apple 2", "asset_class": "stock"},
    )
    assert duplicate_response.status_code == 409

    crypto_response = client.post(
        "/instruments",
        headers=headers,
        json={
            "etoro_id": 2001,
            "symbol": "BTC",
            "name": "Bitcoin",
            "asset_class": "crypto",
            "current_price": 64000,
        },
    )
    assert crypto_response.status_code == 201

    list_response = client.get("/instruments", headers=headers, params={"asset_class": "stock"})
    assert list_response.status_code == 200
    assert [item["symbol"] for item in list_response.json()] == ["AAPL"]


def test_position_flow_and_summary(client: TestClient):
    headers = create_user_and_token(client, username="portfolio")
    instrument_response = client.post(
        "/instruments",
        headers=headers,
        json={
            "etoro_id": 3001,
            "symbol": "MSFT",
            "name": "Microsoft",
            "asset_class": "stock",
            "current_price": 410.0,
        },
    )
    instrument_id = instrument_response.json()["id"]

    response = client.post(
        "/positions",
        headers=headers,
        json={
            "instrument_id": instrument_id,
            "units": 2.0,
            "invested_amount": 700.0,
            "average_open_price": 350.0,
            "current_price": 410.0,
            "leverage": 1.0,
        },
    )
    assert response.status_code == 201

    list_response = client.get("/positions", headers=headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    summary_response = client.get("/portfolio/summary", headers=headers)
    assert summary_response.status_code == 200
    assert summary_response.json()["market_value"] == 820.0
    assert summary_response.json()["unrealized_pnl"] == 120.0


def test_position_requires_existing_instrument(client: TestClient):
    headers = create_user_and_token(client, username="missinginstrument")
    response = client.post(
        "/positions",
        headers=headers,
        json={
            "instrument_id": 999,
            "units": 1.0,
            "invested_amount": 100.0,
            "average_open_price": 100.0,
            "current_price": 100.0,
        },
    )
    assert response.status_code == 404


def test_watchlist_flow_and_filter(client: TestClient):
    headers = create_user_and_token(client, username="watcher")
    instrument_response = client.post(
        "/instruments",
        headers=headers,
        json={
            "symbol": "NVDA",
            "name": "NVIDIA",
            "asset_class": "stock",
            "current_price": 900.0,
        },
    )
    instrument_id = instrument_response.json()["id"]

    response = client.post(
        "/watchlist",
        headers=headers,
        json={
            "instrument_id": instrument_id,
            "target_price": 850.0,
            "desired_allocation": 12.5,
            "thesis": "Wait for pullback",
            "status": "ready_to_buy",
        },
    )
    assert response.status_code == 201

    filtered = client.get("/watchlist", headers=headers, params={"status_filter": "ready_to_buy"})
    assert filtered.status_code == 200
    assert filtered.json()[0]["thesis"] == "Wait for pullback"


def test_watchlist_requires_existing_instrument(client: TestClient):
    headers = create_user_and_token(client, username="watchmissing")
    response = client.post(
        "/watchlist",
        headers=headers,
        json={"instrument_id": 404, "target_price": 100.0},
    )
    assert response.status_code == 404


def test_account_snapshots_and_dashboard(client: TestClient):
    headers = create_user_and_token(client, username="balanceuser")
    instrument_response = client.post(
        "/instruments",
        headers=headers,
        json={"symbol": "TSLA", "name": "Tesla", "asset_class": "stock", "current_price": 180.0},
    )
    instrument_id = instrument_response.json()["id"]

    client.post(
        "/positions",
        headers=headers,
        json={
            "instrument_id": instrument_id,
            "units": 3.0,
            "invested_amount": 510.0,
            "average_open_price": 170.0,
            "current_price": 180.0,
        },
    )
    client.post(
        "/watchlist",
        headers=headers,
        json={"instrument_id": instrument_id, "target_price": 165.0, "status": "watching"},
    )

    snapshot_response = client.post(
        "/account-snapshots",
        headers=headers,
        json={
            "total_equity": 5000.0,
            "realized_equity": 4200.0,
            "unrealized_equity": 800.0,
            "available_margin": 3500.0,
            "margin_used": 400.0,
        },
    )
    assert snapshot_response.status_code == 201

    list_response = client.get("/account-snapshots", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()[0]["total_equity"] == 5000.0

    dashboard_response = client.get("/dashboard", headers=headers)
    assert dashboard_response.status_code == 200
    assert dashboard_response.json()["portfolio_summary"]["watchlist_assets"] == 1
    assert dashboard_response.json()["latest_account_snapshot"]["available_margin"] == 3500.0


def test_asset_history_portfolio_curve_and_viewer(client: TestClient):
    headers = create_user_and_token(client, username="chartuser")
    instrument_response = client.post(
        "/instruments",
        headers=headers,
        json={"symbol": "META", "name": "Meta", "asset_class": "stock", "current_price": 420.0},
    )
    instrument_id = instrument_response.json()["id"]
    position_response = client.post(
        "/positions",
        headers=headers,
        json={
            "instrument_id": instrument_id,
            "units": 2.0,
            "invested_amount": 700.0,
            "average_open_price": 350.0,
            "current_price": 420.0,
        },
    )
    position_id = position_response.json()["id"]

    first = client.post(
        "/instrument-price-snapshots",
        headers=headers,
        json={"instrument_id": instrument_id, "price": 400.0, "captured_at": "2026-05-01T12:00:00Z"},
    )
    second = client.post(
        "/instrument-price-snapshots",
        headers=headers,
        json={"instrument_id": instrument_id, "price": 430.0, "captured_at": "2026-05-02T12:00:00Z"},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    snapshots = client.get(
        "/instrument-price-snapshots",
        headers=headers,
        params={"instrument_id": instrument_id},
    )
    assert snapshots.status_code == 200
    assert [point["price"] for point in snapshots.json()] == [400.0, 430.0]

    history = client.get(f"/positions/{position_id}/history", headers=headers)
    assert history.status_code == 200
    assert history.json()["instrument"]["symbol"] == "META"
    assert history.json()["history"][1]["market_value"] == 860.0

    curve = client.get("/portfolio/curve", headers=headers)
    assert curve.status_code == 200
    assert curve.json()[0]["market_value"] == 800.0
    assert curve.json()[1]["unrealized_pnl"] == 160.0

    viewer = client.get("/viewer")
    assert viewer.status_code == 200
    assert "Owned Assets" in viewer.text
    assert "portfolio/curve" in viewer.text
    assert "Create Local User" in viewer.text
    assert "loginBtn" in viewer.text


def test_portfolio_curve_empty_and_position_history_missing(client: TestClient):
    headers = create_user_and_token(client, username="emptycurve")

    curve = client.get("/portfolio/curve", headers=headers)
    assert curve.status_code == 200
    assert curve.json() == []

    history = client.get("/positions/999/history", headers=headers)
    assert history.status_code == 404


def test_price_snapshot_without_timestamp_uses_default_factory(client: TestClient):
    headers = create_user_and_token(client, username="autotime")
    instrument_response = client.post(
        "/instruments",
        headers=headers,
        json={"symbol": "AMD", "name": "AMD", "asset_class": "stock", "current_price": 150.0},
    )
    instrument_id = instrument_response.json()["id"]

    response = client.post(
        "/instrument-price-snapshots",
        headers=headers,
        json={"instrument_id": instrument_id, "price": 152.5},
    )
    assert response.status_code == 201
    assert response.json()["captured_at"] is not None


def test_build_portfolio_summary_empty(session: Session):
    user = User(
        username="summary",
        email="summary@example.com",
        hashed_password=get_password_hash("secret"),
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    summary = build_portfolio_summary(session, user.id)
    assert summary == {
        "open_positions": 0,
        "watchlist_assets": 0,
        "invested_amount": 0,
        "market_value": 0,
        "unrealized_pnl": 0,
        "latest_total_equity": None,
    }


def test_ensure_python_packages_installs_only_missing():
    installed_commands = []

    def fake_installer(command: list[str]):
        installed_commands.append(command)

    with patch("src.core.security.importlib.util.find_spec", side_effect=[object(), None]):
        missing = ensure_python_packages(
            {"json": "json", "fake_dependency": "fake-dependency"},
            installer=fake_installer,
        )

    assert missing == ["fake-dependency"]
    assert installed_commands == [["/Users/edwardflores/Projects/Development/Etoro/MagnetarArgus/.venv/bin/python", "-m", "pip", "install", "fake-dependency"]] or installed_commands == [[os.sys.executable, "-m", "pip", "install", "fake-dependency"]]


def test_ensure_python_packages_skips_install_when_all_present():
    with patch("src.core.security.importlib.util.find_spec", return_value=object()):
        missing = ensure_python_packages(["json"])
    assert missing == []


def test_settings_database_url_default():
    settings = Settings()
    assert settings.database_url == "sqlite:///./magnetar_argus.db"


def test_settings_database_url_explicit():
    settings = Settings(DATABASE_URL="sqlite:///override.db")
    assert settings.database_url == "sqlite:///override.db"


def test_settings_database_url_mysql():
    settings = Settings(
        MYSQL_HOST="db.local",
        MYSQL_USER="root",
        MYSQL_PASSWORD="secret",
        MYSQL_PORT="3307",
        MYSQL_DATABASE="etoro",
    )
    assert settings.database_url == "mysql+pymysql://root:secret@db.local:3307/etoro"


def test_etoro_routes(client: TestClient):
    headers = create_user_and_token(client, username="connector")
    with patch("src.main.etoro_service.get_instruments", return_value=[{"symbol": "AAPL"}]):
        response = client.get("/etoro/instruments", headers=headers)
    assert response.status_code == 200
    assert response.json() == [{"symbol": "AAPL"}]

    with patch("src.main.etoro_service.get_account_balance", return_value={"equity": 10000.0}):
        response = client.get("/etoro/account-balance", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"equity": 10000.0}
