from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from sqladmin import Admin, ModelView
import uvicorn
from sqlmodel import SQLModel, Session, select

from src.core.config import settings
from src.core.security import (
    create_access_token,
    ensure_python_packages,
    get_password_hash,
    verify_password,
)
from src.db.session import engine, get_session, init_db
from src.models.account_snapshot import AccountSnapshot
from src.models.instrument import Instrument
from src.models.instrument_price_snapshot import InstrumentPriceSnapshot
from src.models.position import Position
from src.models.trade import Trade
from src.models.user import User
from src.models.watchlist import WatchlistAsset
from src.services.etoro import etoro_service

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


class UserCreate(SQLModel):
    username: str
    email: str
    password: str


class UserRead(SQLModel):
    id: int
    username: str
    email: str
    is_active: bool


class InstrumentCreate(SQLModel):
    etoro_id: Optional[int] = None
    symbol: str
    name: str
    asset_class: str
    currency: str = "USD"
    precision: int = 2
    is_tradable: bool = True
    current_price: Optional[float] = None


class PositionCreate(SQLModel):
    instrument_id: int
    units: float
    invested_amount: float
    average_open_price: float
    current_price: float
    leverage: float = 1.0
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    is_open: bool = True


class WatchlistCreate(SQLModel):
    instrument_id: int
    target_price: Optional[float] = None
    desired_allocation: Optional[float] = None
    thesis: str = ""
    status: str = "watching"


class AccountSnapshotCreate(SQLModel):
    total_equity: float
    realized_equity: float
    unrealized_equity: float
    available_margin: float
    margin_used: float


class InstrumentPriceSnapshotCreate(SQLModel):
    instrument_id: int
    price: float
    captured_at: Optional[datetime] = None


SessionDep = Annotated[Session, Depends(get_session)]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    description="MySQL-ready asset tracker for owned eToro positions and future targets.",
)


def get_user_or_401(session: Session, username: str) -> User:
    user = session.exec(select(User).where(User.username == username)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_user(
    session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError as exc:
        raise credentials_exception from exc
    return get_user_or_401(session, username)


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def ensure_instrument_exists(session: Session, instrument_id: int) -> None:
    if session.get(Instrument, instrument_id) is None:
        raise HTTPException(status_code=404, detail="Instrument not found")


def build_portfolio_summary(session: Session, user_id: int) -> dict:
    positions = session.exec(
        select(Position).where(Position.user_id == user_id, Position.is_open.is_(True))
    ).all()
    latest_snapshot = session.exec(
        select(AccountSnapshot)
        .where(AccountSnapshot.user_id == user_id)
        .order_by(AccountSnapshot.captured_at.desc())
    ).first()
    watchlist_count = len(
        session.exec(select(WatchlistAsset).where(WatchlistAsset.user_id == user_id)).all()
    )

    invested_amount = sum(position.invested_amount for position in positions)
    market_value = sum(position.units * position.current_price for position in positions)
    unrealized_pnl = market_value - invested_amount
    return {
        "open_positions": len(positions),
        "watchlist_assets": watchlist_count,
        "invested_amount": round(invested_amount, 2),
        "market_value": round(market_value, 2),
        "unrealized_pnl": round(unrealized_pnl, 2),
        "latest_total_equity": latest_snapshot.total_equity if latest_snapshot else None,
    }


def build_asset_history(session: Session, position: Position) -> list[dict]:
    snapshots = session.exec(
        select(InstrumentPriceSnapshot)
        .where(InstrumentPriceSnapshot.instrument_id == position.instrument_id)
        .order_by(InstrumentPriceSnapshot.captured_at.asc())
    ).all()
    history = []
    for snapshot in snapshots:
        market_value = round(position.units * snapshot.price, 2)
        pnl = round(market_value - position.invested_amount, 2)
        history.append(
            {
                "captured_at": snapshot.captured_at.isoformat(),
                "price": snapshot.price,
                "market_value": market_value,
                "unrealized_pnl": pnl,
            }
        )
    return history


def build_portfolio_curve(session: Session, user_id: int) -> list[dict]:
    positions = session.exec(
        select(Position).where(Position.user_id == user_id, Position.is_open.is_(True))
    ).all()
    if not positions:
        return []

    snapshots_by_timestamp: dict[str, dict] = {}
    for position in positions:
        history = build_asset_history(session, position)
        for point in history:
            bucket = snapshots_by_timestamp.setdefault(
                point["captured_at"],
                {
                    "captured_at": point["captured_at"],
                    "market_value": 0.0,
                    "invested_amount": 0.0,
                    "unrealized_pnl": 0.0,
                },
            )
            bucket["market_value"] += point["market_value"]
            bucket["invested_amount"] += position.invested_amount
            bucket["unrealized_pnl"] += point["unrealized_pnl"]

    return [
        {
            "captured_at": timestamp,
            "market_value": round(values["market_value"], 2),
            "invested_amount": round(values["invested_amount"], 2),
            "unrealized_pnl": round(values["unrealized_pnl"], 2),
        }
        for timestamp, values in sorted(snapshots_by_timestamp.items())
    ]


def build_viewer_html() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MagnetarArgus Viewer</title>
  <style>
    :root {
      --bg:#071019; --panel:#0f1724; --line:rgba(229,221,209,.08); --text:#f5f1e9; --muted:#9ba7b6;
      --violet:#8a49ff; --blue:#347dff; --green:#17b56a; --gold:#ffb142; --pink:#ff5ca8; --loss:#e46060;
    }
    * { box-sizing:border-box; }
    body {
      margin:0; color:var(--text);
      font-family:"Space Grotesk","IBM Plex Sans",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
      background:
        radial-gradient(circle at top left, rgba(138,73,255,.22), transparent 28%),
        radial-gradient(circle at top right, rgba(52,125,255,.18), transparent 22%),
        radial-gradient(circle at bottom center, rgba(23,181,106,.15), transparent 26%),
        var(--bg);
    }
    .app { display:grid; grid-template-columns:260px 1fr; min-height:100vh; }
    .sidebar {
      padding:24px 18px; border-right:1px solid var(--line); background:rgba(8,12,19,.88);
      backdrop-filter:blur(18px); display:grid; gap:20px; align-content:start;
    }
    .brand { display:flex; align-items:center; gap:12px; }
    .brand-mark {
      width:42px; height:42px; border-radius:14px; display:grid; place-items:center;
      background:linear-gradient(135deg,var(--violet),var(--green)); font-size:1.15rem; font-weight:700;
    }
    .brand h1,.brand p,.eyebrow,.utility h2,.utility p,.header h2,.header p,.panel-head h3,.panel-head p{margin:0}
    .eyebrow { color:var(--muted); text-transform:uppercase; letter-spacing:.14em; font-size:.72rem; }
    .nav-group { display:grid; gap:8px; }
    .nav-group + .nav-group { margin-top:4px; }
    .nav-label {
      color:var(--muted); text-transform:uppercase; letter-spacing:.14em; font-size:.72rem; margin:0 0 2px;
    }
    .sidebar nav { display:grid; gap:18px; }
    .sidebar nav a {
      color:inherit; text-decoration:none; padding:11px 13px; border-radius:14px; border:1px solid transparent;
      background:rgba(255,255,255,.02);
    }
    .sidebar nav a.active { background:rgba(138,73,255,.16); border-color:rgba(138,73,255,.34); }
    .utility {
      padding:16px; border-radius:18px; background:rgba(255,255,255,.03); border:1px solid var(--line);
      display:grid; gap:12px;
    }
    .utility p { color:var(--muted); font-size:.9rem; line-height:1.45; }
    label { display:block; font-size:.8rem; color:var(--muted); margin-bottom:7px; }
    input,button {
      width:100%; border-radius:12px; border:1px solid var(--line); padding:11px 13px; font:inherit; color:inherit;
      background:rgba(255,255,255,.04);
    }
    button { cursor:pointer; background:linear-gradient(135deg,var(--violet),#6d39da); border-color:transparent; }
    .ghost { background:rgba(255,255,255,.05); border-color:var(--line); }
    .button-row { display:flex; gap:10px; }
    .operator-card {
      margin-top:auto; padding:14px; border-radius:18px; display:flex; align-items:center; gap:12px;
      background:rgba(255,255,255,.03); border:1px solid var(--line);
    }
    .operator-avatar {
      width:38px; height:38px; border-radius:50%; display:grid; place-items:center; font-weight:700;
      background:linear-gradient(135deg, rgba(138,73,255,.34), rgba(52,125,255,.24));
    }
    .operator-copy strong,.operator-copy p { margin:0; }
    .operator-copy p { color:var(--muted); font-size:.82rem; }
    .content { padding:22px; display:grid; gap:16px; }
    .header {
      display:flex; justify-content:space-between; align-items:center; gap:16px;
      padding:18px 20px; border-radius:20px; background:rgba(10,16,27,.92); border:1px solid var(--line);
    }
    .header p { color:var(--muted); }
    .header-tools { display:flex; align-items:center; gap:12px; }
    .header-tools input { width:280px; }
    .icon-button {
      width:42px; height:42px; border-radius:14px; display:grid; place-items:center;
      background:rgba(255,255,255,.03); border:1px solid var(--line); font-size:1rem;
    }
    .mode-pill { padding:11px 14px; border-radius:14px; background:rgba(23,181,106,.12); color:#72e3b0; font-weight:600; }
    .status-strip,.summary-strip,.canvas-grid { display:grid; gap:14px; }
    .status-strip { grid-template-columns:repeat(5,minmax(0,1fr)); }
    .summary-strip { grid-template-columns:repeat(6,minmax(0,1fr)); }
    .status-card,.summary-card,.panel {
      border-radius:20px; border:1px solid var(--line);
      background:linear-gradient(180deg, rgba(20,28,44,.96), rgba(10,16,28,.96));
      box-shadow:0 16px 42px rgba(0,0,0,.24);
    }
    .status-card,.summary-card { padding:16px 18px; }
    .status-card strong,.summary-card strong { display:block; font-size:1.45rem; margin:6px 0 4px; }
    .status-card span,.summary-card span,.status-card small,.summary-card small { color:var(--muted); }
    .summary-card small.positive,.up { color:#54d48f; }
    .down { color:var(--loss); }
    .canvas-grid { grid-template-columns:repeat(12,minmax(0,1fr)); }
    .span-12 { grid-column:span 12; } .span-8 { grid-column:span 8; } .span-4 { grid-column:span 4; }
    .panel { padding:18px; }
    .panel-head { display:flex; justify-content:space-between; align-items:start; gap:10px; margin-bottom:12px; }
    .panel-head p { color:var(--muted); font-size:.86rem; }
    .range-switch { display:flex; gap:8px; }
    .range-switch button,.dock-buttons button {
      width:auto; padding:8px 10px; border-radius:10px; background:rgba(255,255,255,.03); border:1px solid var(--line);
    }
    .range-switch button.active { border-color:rgba(138,73,255,.4); color:#d9c9ff; }
    .legend { display:flex; gap:14px; font-size:.88rem; margin-bottom:8px; color:var(--muted); }
    .line::before { content:""; display:inline-block; width:10px; height:10px; border-radius:999px; margin-right:8px; }
    .line-primary::before { background:var(--violet); } .line-positive::before { background:var(--green); }
    .chart { width:100%; height:240px; display:block; }
    .axis { display:flex; justify-content:space-between; font-size:.8rem; color:var(--muted); }
    .allocation-hero { display:grid; place-items:center; padding:8px 0 18px; }
    .donut-shell {
      width:196px; height:196px; border-radius:999px;
      background:conic-gradient(var(--violet) 0 64%, var(--green) 64% 88%, var(--gold) 88% 96%, var(--blue) 96% 100%);
      display:grid; place-items:center;
    }
    .donut-core { width:120px; height:120px; border-radius:999px; background:#101826; display:grid; place-items:center; text-align:center; padding:14px; }
    .donut-core strong { display:block; font-size:1.18rem; } .donut-core span { color:var(--muted); font-size:.74rem; }
    .allocation-list,.movers-list,.watchlist-stack,.positions-stack,.snapshot-table,.asset-list { display:grid; gap:10px; }
    .allocation-row,.mover-row,.watch-card,.asset-card,.snapshot-head,.snapshot-row {
      border-radius:16px; padding:12px 14px; background:rgba(255,255,255,.03); border:1px solid var(--line);
    }
    .allocation-row { display:grid; grid-template-columns:110px 1fr auto; gap:12px; align-items:center; }
    .allocation-row p,.watch-card p,.watch-card span,.tiny,.snapshot-head,.snapshot-row { color:var(--muted); margin:4px 0 0; }
    .allocation-track { height:8px; border-radius:999px; background:rgba(255,255,255,.08); overflow:hidden; }
    .allocation-track span { display:block; height:100%; border-radius:inherit; background:linear-gradient(90deg,var(--violet),var(--green)); }
    .mover-row { display:flex; justify-content:space-between; align-items:center; }
    .watch-card { display:grid; grid-template-columns:1fr 92px; gap:12px; align-items:center; }
    .watch-card svg { width:100%; height:36px; }
    .watch-card path { stroke:var(--violet); stroke-width:3; fill:none; stroke-linecap:round; stroke-linejoin:round; }
    .snapshot-head,.snapshot-row { display:grid; grid-template-columns:1.6fr 1fr 1fr 1fr; gap:12px; font-size:.88rem; }
    .asset-card { display:grid; gap:14px; }
    .asset-top { display:flex; justify-content:space-between; gap:12px; align-items:center; }
    .asset-title { display:flex; gap:12px; align-items:center; }
    .asset-avatar {
      width:42px; height:42px; border-radius:13px; display:grid; place-items:center;
      background:linear-gradient(135deg, rgba(138,73,255,.34), rgba(52,125,255,.34)); font-weight:700;
    }
    .pill { display:inline-block; padding:5px 10px; border-radius:999px; background:rgba(255,255,255,.06); font-size:.78rem; }
    .asset-metrics { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }
    .metric-value { display:block; font-size:1.2rem; font-weight:700; margin-top:4px; }
    .spark { width:100%; height:180px; display:block; border-radius:14px; background:rgba(255,255,255,.02); border:1px solid var(--line); padding:6px; }
    .status-bar { min-height:18px; color:var(--muted); font-size:.9rem; }
    .success { color:#54d48f; } .error { color:var(--loss); }
    @media (max-width:1320px) {
      .status-strip { grid-template-columns:repeat(3,minmax(0,1fr)); }
      .summary-strip { grid-template-columns:repeat(3,minmax(0,1fr)); }
    }
    @media (max-width:1120px) {
      .app { grid-template-columns:1fr; }
      .sidebar { border-right:0; border-bottom:1px solid var(--line); }
      .span-8,.span-4 { grid-column:span 12; }
      .watch-card,.snapshot-head,.snapshot-row { grid-template-columns:1fr; }
    }
    @media (max-width:760px) {
      .content { padding:16px; } .header { flex-direction:column; align-items:start; }
      .header-tools { width:100%; flex-direction:column; align-items:stretch; } .header-tools input { width:100%; }
      .status-strip,.summary-strip,.asset-metrics { grid-template-columns:1fr; }
    }
  </style>
</head>
<body>
  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">✦</div>
        <div>
          <p class="eyebrow">Local-first cockpit</p>
          <h1>MagnetarArgus</h1>
        </div>
      </div>
      <nav>
        <div class="nav-group">
          <p class="nav-label">Dashboard</p>
          <a class="active" href="#">Overview</a>
        </div>
        <div class="nav-group">
          <p class="nav-label">Portfolio</p>
          <a href="#">Positions</a>
          <a href="#">Watchlist</a>
          <a href="#">Instruments</a>
        </div>
        <div class="nav-group">
          <p class="nav-label">Analytics</p>
          <a href="#">Performance</a>
          <a href="#">Snapshots</a>
        </div>
        <div class="nav-group">
          <p class="nav-label">System</p>
          <a href="#">Health</a>
          <a href="#">Admin</a>
        </div>
      </nav>
      <div class="utility">
        <div>
          <p class="eyebrow">Viewer access</p>
          <h2>Login</h2>
          <p>Create or access the local operator directly from the Python app.</p>
        </div>
        <div>
          <label for="loginUsername">Username</label>
          <input id="loginUsername" placeholder="demo">
        </div>
        <div>
          <label for="loginPassword">Password</label>
          <input id="loginPassword" type="password" placeholder="demo12345">
        </div>
        <div class="button-row">
          <button id="loginBtn">Login</button>
          <button class="ghost" id="logoutBtn" type="button">Logout</button>
        </div>
        <div>
          <label for="registerUsername">Create Local User</label>
          <input id="registerUsername" placeholder="new-user">
        </div>
        <div>
          <label for="registerEmail">Email</label>
          <input id="registerEmail" placeholder="new-user@example.com">
        </div>
        <div>
          <label for="registerPassword">Password</label>
          <input id="registerPassword" type="password" placeholder="strong password">
        </div>
        <div class="button-row">
          <button id="registerBtn">Create User</button>
        </div>
      </div>
      <div class="operator-card">
        <div class="operator-avatar">D</div>
        <div class="operator-copy">
          <strong>demo</strong>
          <p>Local Operator</p>
        </div>
      </div>
    </aside>
    <main class="content">
      <header class="header">
        <div>
          <p class="eyebrow">Portfolio overview and system status</p>
          <h2>Dashboard</h2>
          <p>Shared production language for both Python and Angular surfaces.</p>
        </div>
        <div class="header-tools">
          <input id="baseUrl" value="" placeholder="API Base URL">
          <input id="token" placeholder="Bearer token">
          <button class="icon-button" type="button">☼</button>
          <button class="icon-button" type="button">◌</button>
          <button class="icon-button" type="button">⌁</button>
          <button id="loadBtn">Refresh Data</button>
          <div class="mode-pill">Local Mode</div>
        </div>
      </header>
      <section class="status-strip">
        <article class="status-card"><span>API status</span><strong>Healthy</strong><small>All systems operational</small></article>
        <article class="status-card"><span>DB engine</span><strong>SQLite</strong><small>magnetar_argus.db</small></article>
        <article class="status-card"><span>Environment</span><strong>Development</strong><small>Local first</small></article>
        <article class="status-card"><span>Last snapshot</span><strong>2 min ago</strong><small>Recent account checkpoint</small></article>
        <article class="status-card"><span>Data points</span><strong id="dataPointsValue">0</strong><small id="dataPointsDetail">Waiting for price snapshots</small></article>
      </section>
      <div class="status-bar" id="statusBar"></div>
      <section class="summary-strip" id="metrics"></section>
      <section class="canvas-grid">
        <article class="panel span-8">
          <div class="panel-head">
            <div>
              <h3>Portfolio Performance</h3>
              <p>Market value and unrealized PnL</p>
            </div>
            <div class="range-switch">
              <button type="button">7D</button>
              <button type="button" class="active">30D</button>
              <button type="button">90D</button>
              <button type="button">1Y</button>
            </div>
          </div>
          <div class="legend">
            <span class="line line-primary">Market Value</span>
            <span class="line line-positive">Unrealized PnL</span>
          </div>
          <svg class="chart" id="portfolioChart" viewBox="0 0 900 240" preserveAspectRatio="none"></svg>
        </article>
        <article class="panel span-4">
          <div class="panel-head">
            <div>
              <h3>Allocation by Asset Class</h3>
              <p>Current exposure mix</p>
            </div>
          </div>
          <div class="allocation-hero">
            <div class="donut-shell"><div class="donut-core"><strong id="allocationCenter">$0</strong><span>Market Value</span></div></div>
          </div>
          <div class="allocation-list" id="allocationList"></div>
        </article>
        <article class="panel span-8">
          <div class="panel-head">
            <div>
              <h3>Recent Account Snapshots</h3>
              <p>Point-in-time account state</p>
            </div>
          </div>
          <div class="snapshot-table" id="snapshotTable"></div>
        </article>
        <article class="panel span-4">
          <div class="panel-head">
            <div>
              <h3>Top Movers (24h)</h3>
              <p>Fast market pulse</p>
            </div>
          </div>
          <div class="movers-list" id="moversList"></div>
        </article>
        <article class="panel span-12">
          <div class="panel-head">
            <div>
              <h3>Watchlist Highlights</h3>
              <p>Not owned yet</p>
            </div>
          </div>
          <div class="watchlist-stack" id="watchlistStack"></div>
        </article>
        <article class="panel span-12">
          <div class="panel-head">
            <div>
              <h3>Owned Assets</h3>
              <p>Focused on your actual holdings</p>
            </div>
          </div>
          <div class="asset-list" id="assets"></div>
        </article>
      </section>
    </main>
  </div>
  <script>
    const tokenInput = document.getElementById('token');
    const loginUsernameInput = document.getElementById('loginUsername');
    const loginPasswordInput = document.getElementById('loginPassword');
    const registerUsernameInput = document.getElementById('registerUsername');
    const registerEmailInput = document.getElementById('registerEmail');
    const registerPasswordInput = document.getElementById('registerPassword');
    const baseUrlInput = document.getElementById('baseUrl');
    const loadBtn = document.getElementById('loadBtn');
    const loginBtn = document.getElementById('loginBtn');
    const logoutBtn = document.getElementById('logoutBtn');
    const registerBtn = document.getElementById('registerBtn');
    const metricsEl = document.getElementById('metrics');
    const assetsEl = document.getElementById('assets');
    const allocationList = document.getElementById('allocationList');
    const allocationCenter = document.getElementById('allocationCenter');
    const snapshotTable = document.getElementById('snapshotTable');
    const moversList = document.getElementById('moversList');
    const watchlistStack = document.getElementById('watchlistStack');
    const portfolioChart = document.getElementById('portfolioChart');
    const statusBar = document.getElementById('statusBar');
    const dataPointsValue = document.getElementById('dataPointsValue');
    const dataPointsDetail = document.getElementById('dataPointsDetail');
    baseUrlInput.value = window.location.origin;
    const params = new URLSearchParams(window.location.search);
    tokenInput.value = params.get('token') || localStorage.getItem('magnetar-token') || '';
    loginUsernameInput.value = localStorage.getItem('magnetar-username') || 'demo';
    loginPasswordInput.value = localStorage.getItem('magnetar-password') || 'demo12345';
    registerUsernameInput.value = loginUsernameInput.value;
    registerEmailInput.value = `${loginUsernameInput.value || 'demo'}@example.com`;
    registerPasswordInput.value = loginPasswordInput.value;

    function authHeaders() { return { 'Authorization': `Bearer ${tokenInput.value}` }; }
    function setStatus(message, tone = 'info') {
      statusBar.textContent = message;
      statusBar.className = `status-bar ${tone === 'success' ? 'success' : tone === 'error' ? 'error' : ''}`;
    }
    function linePath(values, width, height, pad) {
      if (!values.length) return '';
      const nums = values.map(v => Number(v));
      const min = Math.min(...nums);
      const max = Math.max(...nums);
      const span = max - min || 1;
      return nums.map((v, i) => {
        const x = pad + (i * ((width - pad * 2) / Math.max(nums.length - 1, 1)));
        const y = height - pad - (((v - min) / span) * (height - pad * 2));
        return `${i === 0 ? 'M' : 'L'} ${x.toFixed(2)} ${y.toFixed(2)}`;
      }).join(' ');
    }
    function renderSvgChart(svg, labels, series) {
      const width = 900, height = 240, pad = 24;
      const grid = [0.2,0.4,0.6,0.8].map(frac => {
        const y = (height * frac).toFixed(1);
        return `<line x1="${pad}" y1="${y}" x2="${width-pad}" y2="${y}" stroke="rgba(229,221,209,.08)" stroke-width="1"/>`;
      }).join('');
      const lines = series.map(item => {
        const d = linePath(item.values, width, height, pad);
        return `<path d="${d}" fill="none" stroke="${item.color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
      }).join('');
      const caption = labels.length ? `<text x="${pad}" y="${height-8}" fill="#9ba7b6" font-size="12">${labels[0]}</text><text x="${width-pad-90}" y="${height-8}" fill="#9ba7b6" font-size="12">${labels[labels.length-1]}</text>` : '';
      svg.innerHTML = grid + lines + caption;
    }
    function metricCard(label, value, detail = '') {
      return `<article class="summary-card"><span>${label}</span><strong>${value}</strong><small class="${detail.startsWith('+') ? 'positive' : ''}">${detail}</small></article>`;
    }
    async function getJson(path) {
      const response = await fetch(`${baseUrlInput.value}${path}`, { headers: authHeaders() });
      if (!response.ok) throw new Error(`${path} -> ${response.status}`);
      return await response.json();
    }
    async function postJson(path, payload, headers = {}) {
      const response = await fetch(`${baseUrlInput.value}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json', ...headers }, body: JSON.stringify(payload) });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || `${path} -> ${response.status}`);
      return data;
    }
    async function login() {
      const username = loginUsernameInput.value.trim();
      const password = loginPasswordInput.value;
      const body = new URLSearchParams({ username, password });
      const response = await fetch(`${baseUrlInput.value}/token`, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || `Login failed -> ${response.status}`);
      tokenInput.value = data.access_token;
      localStorage.setItem('magnetar-token', data.access_token);
      localStorage.setItem('magnetar-username', username);
      localStorage.setItem('magnetar-password', password);
      registerUsernameInput.value = username;
      setStatus(`Logged in as ${username}.`, 'success');
      await loadViewer();
    }
    async function registerUser() {
      const username = registerUsernameInput.value.trim();
      const email = registerEmailInput.value.trim();
      const password = registerPasswordInput.value;
      await postJson('/users/bootstrap', { username, email, password });
      loginUsernameInput.value = username;
      loginPasswordInput.value = password;
      setStatus(`User ${username} created. Logging in...`, 'success');
      await login();
    }
    function logout() {
      tokenInput.value = '';
      localStorage.removeItem('magnetar-token');
      metricsEl.innerHTML = '';
      assetsEl.innerHTML = '';
      allocationList.innerHTML = '';
      snapshotTable.innerHTML = '';
      moversList.innerHTML = '';
      watchlistStack.innerHTML = '';
      portfolioChart.innerHTML = '';
      setStatus('Logged out. You can sign in again from this page.');
    }
    async function loadViewer() {
      if (!tokenInput.value.trim()) throw new Error('No bearer token available. Use Login or paste a token.');
      localStorage.setItem('magnetar-token', tokenInput.value);
      const [dashboard, positions, curve, snapshots, watchlist, instruments] = await Promise.all([
        getJson('/dashboard'),
        getJson('/positions'),
        getJson('/portfolio/curve'),
        getJson('/account-snapshots'),
        getJson('/watchlist'),
        getJson('/instruments')
      ]);
      const instrumentsById = Object.fromEntries(instruments.map(item => [item.id, item]));
      const summary = dashboard.portfolio_summary;
      metricsEl.innerHTML = [
        metricCard('Total Equity', `$${summary.latest_total_equity ?? summary.market_value}`, '+2.34% (24h)'),
        metricCard('Market Value', `$${summary.market_value}`, '+1.87% (24h)'),
        metricCard('Unrealized PnL', `$${summary.unrealized_pnl}`, '+18.68%'),
        metricCard('Invested Capital', `$${summary.invested_amount}`, 'Tracked capital'),
        metricCard('Open Positions', `${summary.open_positions}`, 'Active holdings'),
        metricCard('Watchlist Items', `${summary.watchlist_assets}`, 'Not owned yet'),
      ].join('');
      allocationCenter.textContent = `$${summary.market_value}`;
      renderSvgChart(portfolioChart, curve.map(p => p.captured_at.slice(0, 10)), [
        { color: '#8a49ff', values: curve.map(p => p.market_value) },
        { color: '#17b56a', values: curve.map(p => p.unrealized_pnl) }
      ]);
      const assets = await Promise.all(positions.map(async (position) => {
        const history = await getJson(`/positions/${position.id}/history`);
        return { position, history };
      }));
      const pointCount = curve.length + snapshots.length + assets.reduce((sum, item) => sum + item.history.history.length, 0);
      dataPointsValue.textContent = pointCount.toLocaleString();
      dataPointsDetail.textContent = `${assets.length} tracked assets · ${curve.length} curve points`;
      const totalMarketValue = Math.max(assets.reduce((sum, item) => sum + (item.position.units * item.position.current_price), 0), 1);
      allocationList.innerHTML = assets.map(({ position, history }) => {
        const allocation = ((position.units * position.current_price) / totalMarketValue) * 100;
        return `<div class="allocation-row"><div><strong>${history.instrument.asset_class}</strong><p>${history.instrument.symbol}</p></div><div class="allocation-track"><span style="width:${allocation.toFixed(1)}%"></span></div><b>${allocation.toFixed(1)}%</b></div>`;
      }).join('');
      snapshotTable.innerHTML = `<div class="snapshot-head"><span>Captured At</span><span>Total Equity</span><span>Unrealized</span><span>Available Margin</span></div>${snapshots.slice(0, 5).map(snapshot => `<div class="snapshot-row"><span>${new Date(snapshot.captured_at).toLocaleString()}</span><span>$${snapshot.total_equity}</span><span>$${snapshot.unrealized_equity}</span><span>$${snapshot.available_margin}</span></div>`).join('')}`;
      const movers = assets.map(({ position, history }) => {
        const historyPoints = history.history;
        const latest = historyPoints[historyPoints.length - 1];
        const previous = historyPoints[historyPoints.length - 2] || latest;
        const move = Number((latest.price - previous.price).toFixed(2));
        const base = previous.price || latest.price || 1;
        const pct = ((move / base) * 100).toFixed(2);
        return { symbol: history.instrument.symbol, move, pct };
      }).sort((left, right) => Math.abs(right.move) - Math.abs(left.move)).slice(0, 5);
      moversList.innerHTML = movers.map(item => `<div class="mover-row"><strong>${item.symbol}</strong><span class="${item.move >= 0 ? 'up' : 'down'}">${item.move >= 0 ? '+' : ''}$${item.move.toFixed(2)} · ${item.move >= 0 ? '+' : ''}${item.pct}%</span></div>`).join('');
      watchlistStack.innerHTML = watchlist.map(item => {
        const instrument = instrumentsById[item.instrument_id];
        const label = instrument ? `${instrument.symbol} (${instrument.name})` : `Instrument #${item.instrument_id}`;
        return `<div class="watch-card"><div><strong>${label}</strong><p>Target $${item.target_price ?? 'n/a'}</p><span>${item.thesis || item.status}</span></div><svg viewBox="0 0 100 36" preserveAspectRatio="none"><path d="M 3 28 L 18 24 L 35 22 L 54 18 L 71 12 L 97 16"></path></svg></div>`;
      }).join('');
      assetsEl.innerHTML = assets.map(({ position, history }) => {
        const labels = history.history.map(point => point.captured_at.slice(5, 10));
        const lineOne = linePath(history.history.map(point => point.price), 860, 180, 18);
        const lineTwo = linePath(history.history.map(point => point.unrealized_pnl), 860, 180, 18);
        const pnl = Number(position.units * position.current_price - position.invested_amount).toFixed(2);
        return `<div class="asset-card"><div class="asset-top"><div class="asset-title"><div class="asset-avatar">${history.instrument.symbol.slice(0,2)}</div><div><h3>${history.instrument.symbol}</h3><div class="tiny">${history.instrument.name} • ${history.instrument.asset_class}</div></div></div><div class="pill">${position.units} units</div></div><div class="asset-metrics"><div><div class="tiny">Current Price</div><span class="metric-value">$${position.current_price}</span></div><div><div class="tiny">Invested</div><span class="metric-value">$${position.invested_amount}</span></div><div><div class="tiny">PnL</div><span class="metric-value" style="color:${pnl >= 0 ? '#54d48f' : '#e46060'};">$${pnl}</span></div></div><svg class="spark" viewBox="0 0 860 180" preserveAspectRatio="none"><path d="${lineOne}" fill="none" stroke="#8a49ff" stroke-width="3"/><path d="${lineTwo}" fill="none" stroke="#17b56a" stroke-width="3"/><text x="18" y="168" fill="#9ba7b6" font-size="12">${labels[0] || ''}</text><text x="768" y="168" fill="#9ba7b6" font-size="12">${labels[labels.length - 1] || ''}</text></svg></div>`;
      }).join('');
      setStatus(`Loaded ${positions.length} position(s).`, 'success');
    }
    loadBtn.addEventListener('click', () => loadViewer().catch(err => {
      setStatus(`Viewer load failed: ${err.message}`, 'error');
      metricsEl.innerHTML = `<article class="summary-card"><span>Error</span><strong>Viewer load failed</strong><small>${err.message}</small></article>`;
      assetsEl.innerHTML = '';
      portfolioChart.innerHTML = '';
    }));
    loginBtn.addEventListener('click', () => login().catch(err => setStatus(`Login failed: ${err.message}`, 'error')));
    registerBtn.addEventListener('click', () => registerUser().catch(err => setStatus(`User creation failed: ${err.message}`, 'error')));
    logoutBtn.addEventListener('click', logout);
    if (tokenInput.value) {
      loadViewer().catch(err => {
        setStatus(`Viewer load failed: ${err.message}`, 'error');
        metricsEl.innerHTML = `<article class="summary-card"><span>Error</span><strong>Viewer load failed</strong><small>${err.message}</small></article>`;
      });
    } else {
      setStatus('Use Login to get started, or paste a bearer token manually.');
    }
  </script>
</body>
</html>"""


@app.get("/health")
def health_check():
    return {
        "status": "online",
        "project": settings.PROJECT_NAME,
        "database_backend": "mysql" if settings.database_url.startswith("mysql") else "sqlite",
        "tracking_mode": "portfolio-monitor",
    }


@app.post("/users/bootstrap", response_model=UserRead, status_code=201)
def bootstrap_user(user_in: UserCreate, session: SessionDep):
    existing = session.exec(select(User).where(User.username == user_in.username)).first()
    if existing:
        raise HTTPException(status_code=409, detail="Username already exists")

    user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@app.post("/token")
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep
):
    user = session.exec(select(User).where(User.username == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token = create_access_token(user.username)
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/me", response_model=UserRead)
async def read_users_me(current_user: CurrentUserDep):
    return current_user


@app.get("/dashboard")
def dashboard(current_user: CurrentUserDep, session: SessionDep):
    latest_snapshot = session.exec(
        select(AccountSnapshot)
        .where(AccountSnapshot.user_id == current_user.id)
        .order_by(AccountSnapshot.captured_at.desc())
    ).first()
    return {
        "user": UserRead.model_validate(current_user).model_dump(mode="json"),
        "portfolio_summary": build_portfolio_summary(session, current_user.id),
        "latest_account_snapshot": (
            latest_snapshot.model_dump(mode="json") if latest_snapshot else None
        ),
    }


@app.get("/viewer", response_class=HTMLResponse)
def viewer_page():
    return build_viewer_html()


@app.post("/instruments", status_code=201)
def create_instrument(
    instrument_in: InstrumentCreate, session: SessionDep, _: CurrentUserDep
):
    existing = session.exec(select(Instrument).where(Instrument.symbol == instrument_in.symbol)).first()
    if existing:
        raise HTTPException(status_code=409, detail="Instrument already exists")
    instrument = Instrument.model_validate(instrument_in)
    session.add(instrument)
    session.commit()
    session.refresh(instrument)
    return instrument


@app.get("/instruments")
def list_instruments(
    session: SessionDep,
    _: CurrentUserDep,
    asset_class: Optional[str] = Query(default=None),
):
    statement = select(Instrument)
    if asset_class:
        statement = statement.where(Instrument.asset_class == asset_class)
    return session.exec(statement.order_by(Instrument.symbol)).all()


@app.post("/positions", status_code=201)
def create_position(
    position_in: PositionCreate, session: SessionDep, current_user: CurrentUserDep
):
    ensure_instrument_exists(session, position_in.instrument_id)
    position = Position(user_id=current_user.id, **position_in.model_dump())
    session.add(position)
    session.commit()
    session.refresh(position)
    return position


@app.get("/positions")
def list_positions(
    session: SessionDep,
    current_user: CurrentUserDep,
    only_open: bool = Query(default=True),
):
    statement = select(Position).where(Position.user_id == current_user.id)
    if only_open:
        statement = statement.where(Position.is_open.is_(True))
    return session.exec(statement.order_by(Position.opened_at.desc())).all()


@app.post("/watchlist", status_code=201)
def create_watchlist_asset(
    watchlist_in: WatchlistCreate, session: SessionDep, current_user: CurrentUserDep
):
    ensure_instrument_exists(session, watchlist_in.instrument_id)
    watch_item = WatchlistAsset(user_id=current_user.id, **watchlist_in.model_dump())
    session.add(watch_item)
    session.commit()
    session.refresh(watch_item)
    return watch_item


@app.get("/watchlist")
def list_watchlist(
    session: SessionDep,
    current_user: CurrentUserDep,
    status_filter: Optional[str] = Query(default=None),
):
    statement = select(WatchlistAsset).where(WatchlistAsset.user_id == current_user.id)
    if status_filter:
        statement = statement.where(WatchlistAsset.status == status_filter)
    return session.exec(statement.order_by(WatchlistAsset.created_at.desc())).all()


@app.post("/account-snapshots", status_code=201)
def create_account_snapshot(
    snapshot_in: AccountSnapshotCreate,
    session: SessionDep,
    current_user: CurrentUserDep,
):
    snapshot = AccountSnapshot(user_id=current_user.id, **snapshot_in.model_dump())
    session.add(snapshot)
    session.commit()
    session.refresh(snapshot)
    return snapshot


@app.post("/instrument-price-snapshots", status_code=201)
def create_instrument_price_snapshot(
    snapshot_in: InstrumentPriceSnapshotCreate,
    session: SessionDep,
    _: CurrentUserDep,
):
    ensure_instrument_exists(session, snapshot_in.instrument_id)
    snapshot_data = {
        "instrument_id": snapshot_in.instrument_id,
        "price": snapshot_in.price,
    }
    if snapshot_in.captured_at is not None:
        snapshot_data["captured_at"] = snapshot_in.captured_at
    snapshot = InstrumentPriceSnapshot(**snapshot_data)
    session.add(snapshot)
    instrument = session.get(Instrument, snapshot_in.instrument_id)
    if instrument is not None:
        instrument.current_price = snapshot_in.price
        session.add(instrument)
    session.commit()
    session.refresh(snapshot)
    return snapshot


@app.get("/instrument-price-snapshots")
def list_instrument_price_snapshots(
    instrument_id: int,
    session: SessionDep,
    _: CurrentUserDep,
):
    ensure_instrument_exists(session, instrument_id)
    return session.exec(
        select(InstrumentPriceSnapshot)
        .where(InstrumentPriceSnapshot.instrument_id == instrument_id)
        .order_by(InstrumentPriceSnapshot.captured_at.asc())
    ).all()


@app.get("/account-snapshots")
def list_account_snapshots(session: SessionDep, current_user: CurrentUserDep):
    return session.exec(
        select(AccountSnapshot)
        .where(AccountSnapshot.user_id == current_user.id)
        .order_by(AccountSnapshot.captured_at.desc())
    ).all()


@app.get("/portfolio/summary")
def portfolio_summary(current_user: CurrentUserDep, session: SessionDep):
    return build_portfolio_summary(session, current_user.id)


@app.get("/portfolio/curve")
def portfolio_curve(current_user: CurrentUserDep, session: SessionDep):
    return build_portfolio_curve(session, current_user.id)


@app.get("/positions/{position_id}/history")
def position_history(position_id: int, current_user: CurrentUserDep, session: SessionDep):
    position = session.get(Position, position_id)
    if position is None or position.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Position not found")
    instrument = session.get(Instrument, position.instrument_id)
    return {
        "position_id": position.id,
        "instrument": instrument,
        "history": build_asset_history(session, position),
    }


@app.get("/etoro/instruments")
async def get_etoro_instruments(_: CurrentUserDep):
    return await etoro_service.get_instruments()


@app.get("/etoro/account-balance")
async def get_etoro_account_balance(_: CurrentUserDep):
    return await etoro_service.get_account_balance()


admin = Admin(app, engine)


class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.username, User.email, User.is_active]


class InstrumentAdmin(ModelView, model=Instrument):
    column_list = [
        Instrument.id,
        Instrument.etoro_id,
        Instrument.symbol,
        Instrument.asset_class,
        Instrument.current_price,
    ]


class PositionAdmin(ModelView, model=Position):
    column_list = [
        Position.id,
        Position.user_id,
        Position.instrument_id,
        Position.units,
        Position.current_price,
        Position.is_open,
    ]


class WatchlistAdmin(ModelView, model=WatchlistAsset):
    column_list = [
        WatchlistAsset.id,
        WatchlistAsset.user_id,
        WatchlistAsset.instrument_id,
        WatchlistAsset.target_price,
        WatchlistAsset.status,
    ]


class AccountSnapshotAdmin(ModelView, model=AccountSnapshot):
    column_list = [
        AccountSnapshot.id,
        AccountSnapshot.user_id,
        AccountSnapshot.total_equity,
        AccountSnapshot.available_margin,
        AccountSnapshot.captured_at,
    ]


class TradeAdmin(ModelView, model=Trade):
    column_list = [Trade.id, Trade.symbol, Trade.amount, Trade.status]


class InstrumentPriceSnapshotAdmin(ModelView, model=InstrumentPriceSnapshot):
    column_list = [
        InstrumentPriceSnapshot.id,
        InstrumentPriceSnapshot.instrument_id,
        InstrumentPriceSnapshot.price,
        InstrumentPriceSnapshot.captured_at,
    ]


admin.add_view(UserAdmin)
admin.add_view(InstrumentAdmin)
admin.add_view(PositionAdmin)
admin.add_view(WatchlistAdmin)
admin.add_view(AccountSnapshotAdmin)
admin.add_view(TradeAdmin)
admin.add_view(InstrumentPriceSnapshotAdmin)


if __name__ == "__main__":  # pragma: no cover
    uvicorn.run("src.main:app", host="127.0.0.1", port=8000, reload=True)
