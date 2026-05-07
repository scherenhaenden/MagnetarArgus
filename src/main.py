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
    :root { --bg:#f3f0e8; --panel:#fffdf8; --ink:#18222d; --muted:#67727e; --line:#d7d1c2; --accent:#1b6b93; --gain:#177245; --loss:#9c3d2f; }
    body { margin:0; font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background:linear-gradient(180deg,#e8e0d1,#f8f4ec); color:var(--ink);}
    .wrap { max-width: 1180px; margin: 0 auto; padding: 32px 20px 64px; }
    h1 { margin: 0 0 8px; font-size: 2.4rem; }
    p { color: var(--muted); }
    .toolbar, .grid, .auth-panels { display:grid; gap:16px; }
    .toolbar { grid-template-columns: 1.8fr .8fr auto; align-items:end; margin:24px 0; }
    .auth-panels { grid-template-columns: repeat(auto-fit,minmax(280px,1fr)); margin: 24px 0 8px; }
    .grid { grid-template-columns: repeat(auto-fit,minmax(240px,1fr)); margin-bottom: 18px; }
    .panel { background: var(--panel); border:1px solid var(--line); border-radius: 18px; padding: 18px; box-shadow: 0 10px 40px rgba(44,32,12,.05); }
    label { display:block; font-size:.82rem; color:var(--muted); margin-bottom:8px; }
    input, button, select { width:100%; border-radius: 12px; border:1px solid var(--line); padding: 12px 14px; font:inherit; background:white; }
    button { background: var(--ink); color:white; cursor:pointer; }
    .button-row { display:flex; gap:10px; flex-wrap:wrap; }
    .button-row button { width:auto; min-width:140px; }
    .cards { display:grid; grid-template-columns: repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:18px; }
    .metric { font-size:1.7rem; font-weight:700; margin-top:6px; }
    .chart { width:100%; height:260px; background:linear-gradient(180deg,#fff,#f6f3eb); border-radius:14px; border:1px solid var(--line); padding:8px; box-sizing:border-box; }
    .legend { display:flex; gap:12px; flex-wrap:wrap; font-size:.9rem; color:var(--muted); margin-bottom:10px; }
    .swatch { width:12px; height:12px; border-radius:999px; display:inline-block; margin-right:6px; vertical-align:middle; }
    .asset-list { display:grid; gap:14px; }
    .asset-card h3 { margin:0 0 4px; }
    .tiny { font-size:.88rem; color:var(--muted); }
    .pill { display:inline-block; padding:4px 9px; border-radius:999px; background:#ede7d8; font-size:.78rem; }
    .status-bar { margin: 6px 0 18px; font-size:.92rem; color:var(--muted); min-height: 22px; }
    .success { color: var(--gain); }
    .error { color: var(--loss); }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>MagnetarArgus Viewer</h1>
    <p>See owned assets, price curves, and portfolio performance over time.</p>
    <div class="auth-panels">
      <div class="panel">
        <h2 style="margin-top:0;">Login</h2>
        <div>
          <label for="loginUsername">Username</label>
          <input id="loginUsername" placeholder="demo">
        </div>
        <div style="margin-top:12px;">
          <label for="loginPassword">Password</label>
          <input id="loginPassword" type="password" placeholder="demo12345">
        </div>
        <div class="button-row" style="margin-top:14px;">
          <button id="loginBtn">Login</button>
          <button id="logoutBtn" type="button">Logout</button>
        </div>
      </div>
      <div class="panel">
        <h2 style="margin-top:0;">Create Local User</h2>
        <div>
          <label for="registerUsername">Username</label>
          <input id="registerUsername" placeholder="new-user">
        </div>
        <div style="margin-top:12px;">
          <label for="registerEmail">Email</label>
          <input id="registerEmail" placeholder="new-user@example.com">
        </div>
        <div style="margin-top:12px;">
          <label for="registerPassword">Password</label>
          <input id="registerPassword" type="password" placeholder="strong password">
        </div>
        <div class="button-row" style="margin-top:14px;">
          <button id="registerBtn">Create User</button>
        </div>
      </div>
    </div>
    <div class="toolbar">
      <div>
        <label for="token">Bearer Token</label>
        <input id="token" placeholder="Paste token from /token">
      </div>
      <div>
        <label for="baseUrl">API Base URL</label>
        <input id="baseUrl" value="">
      </div>
      <div>
        <button id="loadBtn">Load Viewer</button>
      </div>
    </div>
    <div class="status-bar" id="statusBar"></div>
    <div class="cards" id="metrics"></div>
    <div class="panel">
      <div class="legend">
        <span><i class="swatch" style="background:#1b6b93"></i>Market Value</span>
        <span><i class="swatch" style="background:#177245"></i>Unrealized PnL</span>
      </div>
      <svg class="chart" id="portfolioChart" viewBox="0 0 900 260" preserveAspectRatio="none"></svg>
    </div>
    <div class="panel" style="margin-top:18px;">
      <h2 style="margin-top:0;">Owned Assets</h2>
      <div class="asset-list" id="assets"></div>
    </div>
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
    const portfolioChart = document.getElementById('portfolioChart');
    const statusBar = document.getElementById('statusBar');
    baseUrlInput.value = window.location.origin;
    const params = new URLSearchParams(window.location.search);
    tokenInput.value = params.get('token') || localStorage.getItem('magnetar-token') || '';
    loginUsernameInput.value = localStorage.getItem('magnetar-username') || 'demo';
    loginPasswordInput.value = localStorage.getItem('magnetar-password') || 'demo12345';
    registerUsernameInput.value = loginUsernameInput.value;
    registerEmailInput.value = `${loginUsernameInput.value || 'demo'}@example.com`;
    registerPasswordInput.value = loginPasswordInput.value;

    function authHeaders() {
      return { 'Authorization': `Bearer ${tokenInput.value}` };
    }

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
      const width = 900, height = 260, pad = 24;
      const grid = [0.2,0.4,0.6,0.8].map(frac => {
        const y = (height * frac).toFixed(1);
        return `<line x1="${pad}" y1="${y}" x2="${width-pad}" y2="${y}" stroke="#e4ddcf" stroke-width="1"/>`;
      }).join('');
      const lines = series.map(item => {
        const d = linePath(item.values, width, height, pad);
        return `<path d="${d}" fill="none" stroke="${item.color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
      }).join('');
      const caption = labels.length ? `<text x="${pad}" y="${height-8}" fill="#67727e" font-size="12">${labels[0]}</text>
        <text x="${width-pad-90}" y="${height-8}" fill="#67727e" font-size="12">${labels[labels.length-1]}</text>` : '';
      svg.innerHTML = grid + lines + caption;
    }

    function metricCard(label, value) {
      return `<div class="panel"><div class="tiny">${label}</div><div class="metric">${value}</div></div>`;
    }

    async function getJson(path) {
      const response = await fetch(`${baseUrlInput.value}${path}`, { headers: authHeaders() });
      if (!response.ok) throw new Error(`${path} -> ${response.status}`);
      return await response.json();
    }

    async function postJson(path, payload, headers = {}) {
      const response = await fetch(`${baseUrlInput.value}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...headers },
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || `${path} -> ${response.status}`);
      }
      return data;
    }

    async function login() {
      const username = loginUsernameInput.value.trim();
      const password = loginPasswordInput.value;
      const body = new URLSearchParams({ username, password });
      const response = await fetch(`${baseUrlInput.value}/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || `Login failed -> ${response.status}`);
      }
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
      portfolioChart.innerHTML = '';
      setStatus('Logged out. You can sign in again from this page.');
    }

    async function loadViewer() {
      if (!tokenInput.value.trim()) {
        throw new Error('No bearer token available. Use Login or paste a token.');
      }
      localStorage.setItem('magnetar-token', tokenInput.value);
      const [dashboard, positions, curve] = await Promise.all([
        getJson('/dashboard'),
        getJson('/positions'),
        getJson('/portfolio/curve')
      ]);

      const summary = dashboard.portfolio_summary;
      metricsEl.innerHTML = [
        metricCard('Open Positions', summary.open_positions),
        metricCard('Market Value', `$${summary.market_value}`),
        metricCard('Invested', `$${summary.invested_amount}`),
        metricCard('Unrealized PnL', `$${summary.unrealized_pnl}`),
      ].join('');

      renderSvgChart(portfolioChart, curve.map(p => p.captured_at.slice(0, 10)), [
        { color: '#1b6b93', values: curve.map(p => p.market_value) },
        { color: '#177245', values: curve.map(p => p.unrealized_pnl) }
      ]);

      const assets = await Promise.all(positions.map(async (position) => {
        const history = await getJson(`/positions/${position.id}/history`);
        return { position, history };
      }));

      assetsEl.innerHTML = assets.map(({ position, history }) => {
        const labels = history.history.map(point => point.captured_at.slice(5, 10));
        const lineOne = linePath(history.history.map(point => point.price), 860, 180, 18);
        const lineTwo = linePath(history.history.map(point => point.unrealized_pnl), 860, 180, 18);
        const pnl = Number(position.units * position.current_price - position.invested_amount).toFixed(2);
        return `<div class="asset-card panel">
          <div style="display:flex;justify-content:space-between;gap:12px;align-items:center;">
            <div>
              <h3>${history.instrument.symbol}</h3>
              <div class="tiny">${history.instrument.name} • ${history.instrument.asset_class}</div>
            </div>
            <div class="pill">${position.units} units</div>
          </div>
          <div class="cards" style="margin-top:14px;">
            <div><div class="tiny">Current Price</div><div class="metric" style="font-size:1.3rem;">$${position.current_price}</div></div>
            <div><div class="tiny">Invested</div><div class="metric" style="font-size:1.3rem;">$${position.invested_amount}</div></div>
            <div><div class="tiny">PnL</div><div class="metric" style="font-size:1.3rem;color:${pnl >= 0 ? '#177245' : '#9c3d2f'};">$${pnl}</div></div>
          </div>
          <svg class="chart" viewBox="0 0 860 180" preserveAspectRatio="none">
            <path d="${lineOne}" fill="none" stroke="#1b6b93" stroke-width="3"/>
            <path d="${lineTwo}" fill="none" stroke="#177245" stroke-width="3"/>
            <text x="18" y="168" fill="#67727e" font-size="12">${labels[0] || ''}</text>
            <text x="768" y="168" fill="#67727e" font-size="12">${labels[labels.length - 1] || ''}</text>
          </svg>
        </div>`;
      }).join('');
      setStatus(`Loaded ${positions.length} position(s).`, 'success');
    }

    loadBtn.addEventListener('click', () => loadViewer().catch(err => {
      setStatus(`Viewer load failed: ${err.message}`, 'error');
      metricsEl.innerHTML = `<div class="panel">Viewer load failed: ${err.message}</div>`;
      assetsEl.innerHTML = '';
      portfolioChart.innerHTML = '';
    }));

    loginBtn.addEventListener('click', () => login().catch(err => {
      setStatus(`Login failed: ${err.message}`, 'error');
    }));

    registerBtn.addEventListener('click', () => registerUser().catch(err => {
      setStatus(`User creation failed: ${err.message}`, 'error');
    }));

    logoutBtn.addEventListener('click', logout);

    if (tokenInput.value) {
      loadViewer().catch(err => {
        setStatus(`Viewer load failed: ${err.message}`, 'error');
        metricsEl.innerHTML = `<div class="panel">Viewer load failed: ${err.message}</div>`;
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
