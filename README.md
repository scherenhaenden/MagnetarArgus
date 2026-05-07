# Canonical Project Model of MagnetarArgus

MagnetarArgus is a Python/FastAPI application for tracking an eToro-style portfolio locally.

Today it focuses on Phase 1 of the larger vision:
- track assets you already own,
- track assets you want to own later,
- capture account snapshots,
- capture price history over time,
- view curves and performance lines in a built-in browser viewer,
- prepare the codebase for future live eToro integration.

This README is intentionally detailed. It is meant to be both:
- a user manual for running the app right away,
- and a technical reference for understanding the current implementation.

## 0. Purpose

MagnetarArgus exists to give you a controlled, local-first portfolio tracking system with explicit governance, planning, and execution artifacts.

It solves a practical problem:
- keeping track of owned assets,
- keeping track of assets not yet owned,
- capturing how those assets evolve over time,
- and building toward a future broker-connected system without starting with unsafe automation first.

This repository follows the Magnetar-style standard for:
- documentation,
- planning,
- change tracking,
- governance,
- and project state visibility.

That governance pattern does not rename the project. The project name remains `MagnetarArgus`.

## 0.1 How To Use This Repository

If you are using this repository as an operator, collaborator, or AI agent, the expected flow is:

1. Read this README first.
2. Review the governance and state files:
   - `PLAN.md`
   - `STATUS.md`
   - `BITACORA.md`
   - `RULES.md`
3. Inspect the machine-readable project file in:
   - `projects/etoro.project.yml`
   - and, where relevant, `projects/magnetar_argus.project.yml`
4. Use `start.command` or `run_app.sh` to launch the system locally.
5. Respect WIP, branching, and blocker handling rules before expanding scope.
6. Update planning and log artifacts whenever the project state changes.

## 0.2 Project Contents

The core documentation set in this repository is:

| File | Purpose |
| :--- | :--- |
| `README.md` | Definitive operator and collaborator manual. |
| `PLAN.md` | Project tasks, milestones, and current task states. |
| `BITACORA.md` | Chronological logbook of decisions and changes. |
| `REQUIREMENTS.md` | Functional and non-functional requirements. |
| `ARCHITECTURE.md` | High-level system structure and component model. |
| `RULES.md` | Naming, workflow, and compliance rules. |
| `STATUS.md` | Current health and progress snapshot. |
| `TESTING.md` | Testing strategy and verification policy. |
| `BLOCKERS.md` | Known blockers and escalation path. |
| `BRANCHING_MODEL.md` | Branching and merge governance. |
| `WIP_GUIDELINES.md` | Work-in-progress limits and handling. |
| `CONTRIBUTING.md` | Contributor guidance. |
| `projects/*.project.yml` | Machine-readable project metadata and reporting structure. |

## 0.3 Progress Model Overview

Project progress is tracked through milestones and task states. The canonical state flow is:

```text
planned -> ready -> in_progress -> in_review -> done
```

Additional exception state:

```text
blocked
```

Every meaningful state change should be reflected in:
- `PLAN.md`
- `STATUS.md` when impact is material
- `BITACORA.md` as the chronological record

## 0.4 YAML Project Schema

The `projects/*.project.yml` files act as the machine-readable representation of the project.

They capture:
- metadata,
- stakeholders,
- milestones,
- tasks,
- risks,
- reporting settings.

These files are intended to be parsed by both humans and AI collaborators before making planning or implementation decisions.

## 0.5 Guidance For AI Collaborators

Any AI collaborator operating in this repository should:

1. Parse the project YAML file before acting.
2. Use `PLAN.md` and `STATUS.md` to determine current focus.
3. Respect `RULES.md`, `WIP_GUIDELINES.md`, and `BRANCHING_MODEL.md`.
4. Update `BITACORA.md` after meaningful work or state transitions.
5. Avoid renaming the project or substituting template names from generic governance prompts.

## 0.6 Applying This Governance Pattern

The Magnetar governance pattern used here should be understood as a template for administration and discipline, not as a project rename.

Applied to this repository, that means:

1. Keep the repository structure explicit.
2. Replace placeholder governance language with `MagnetarArgus`-specific details.
3. Maintain project YAML files with real milestone and task data.
4. Log initial and ongoing state through `PLAN.md`, `STATUS.md`, and `BITACORA.md`.
5. Use the governance files to support the actual working Python app, not replace it.

## 0.7 Canon Compliance Checklist

Use this checklist when validating project administration:

- Required governance files exist.
- Project YAML files exist and remain coherent with the human-readable docs.
- `BITACORA.md` is maintained chronologically.
- Active branches follow the intended branch naming model.
- Testing expectations remain aligned with `TESTING.md`.
- Blockers are tracked using `BLOCKERS.md`.
- The project name remains `MagnetarArgus`, even when a generic governance template is used as reference.

## 1. Current State

What is already implemented:
- FastAPI backend with token authentication.
- Local user bootstrap flow.
- Angular login route for the richer UI layer.
- Instrument catalog.
- Owned position tracking.
- Watchlist tracking for assets not owned yet.
- Account equity/margin snapshots.
- Instrument price snapshots over time.
- Portfolio curve generation.
- Per-asset history endpoints.
- Built-in HTML viewer for charts and portfolio inspection.
- SQLAdmin panel.
- One-step launch scripts.
- 100% automated test coverage on the current Python code.

What is not implemented yet:
- Real eToro OAuth2 login flow.
- Real automatic synchronization from eToro.
- WebSocket/live market streaming.
- Full Angular product surface.
- Production deployment pipeline and hardening.
- Advanced analytics such as benchmark comparison, alerts, tax lots, or dividend reports.

Practical interpretation:
- as a local Python asset tracker, this is already usable,
- as a fully integrated eToro product, it is still incomplete.

## 2. Fastest Way To Run It

If you want the app to start immediately and open in the browser, use:

```bash
./start.command
```

This is the most user-friendly entrypoint on macOS.

What `start.command` does:
- runs the real launcher script,
- starts the API,
- installs missing Python dependencies if needed,
- creates a demo user if it does not exist,
- seeds sample portfolio data if the app is empty,
- opens the built-in viewer in your browser,
- keeps the terminal open if startup fails.

If you prefer the lower-level launcher directly:

```bash
./run_app.sh
```

## 3. What Happens When You Launch

When `./start.command` or `./run_app.sh` runs, the flow is:

1. The script moves to the project root.
2. It chooses the Python interpreter.
   - It prefers `.venv/bin/python` if present.
   - Otherwise it falls back to `python3`.
3. It verifies that core dependencies are importable.
4. If they are missing, it runs `pip install -r requirements.txt`.
5. It starts Uvicorn with:
   - module: `src.main:app`
   - host: `127.0.0.1`
   - port: `8000`
6. It waits for `/health` to return successfully.
7. It bootstraps a demo user if needed.
8. It logs in to obtain a bearer token.
9. If the portfolio is empty, it seeds demo data:
   - instruments,
   - positions,
   - watchlist item,
   - account snapshot,
   - price history points.
10. It builds a viewer URL with the token embedded.
11. On macOS, it opens that URL in the browser automatically.

## 4. Default Demo User

The launcher creates or reuses this demo account by default:

- Username: `demo`
- Password: `demo12345`
- Email: `demo@example.com`

The viewer URL opened by the launcher already includes a valid token, so you usually do not need to log in manually when using the launcher.

You can override the demo user values with environment variables:

```bash
DEMO_USERNAME=myuser DEMO_PASSWORD=supersecret ./run_app.sh
```

## 5. eToro Reference Manuals

Connector work in this repository should use the local eToro reference material first.

Primary references:
- `/Users/edwardflores/Projects/Development/Etoro/manual/ETORO_API_MASTER.md`
- `/Users/edwardflores/Projects/Development/Etoro/manual/01_Authentication_and_Security.md`
- `/Users/edwardflores/agents/manuals/etoro-mcp.md`

These references matter for:
- OAuth2 and token exchange behavior,
- sandbox vs production base URLs,
- subscription key handling,
- streaming/WebSocket planning,
- endpoint selection for account, metadata, discovery, and execution work.

## 6. Where The App Opens

By default the app runs at:

```text
http://127.0.0.1:8000
```

Useful URLs:
- Viewer: `http://127.0.0.1:8000/viewer`
- Health: `http://127.0.0.1:8000/health`
- API docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- SQLAdmin: `http://127.0.0.1:8000/admin`

When launched via `run_app.sh`, the viewer URL is generated automatically and includes the token:

```text
http://127.0.0.1:8000/viewer?token=...
```

## 7. Viewer Overview

The built-in viewer is available at `/viewer`.

Its purpose is to give you a Python-first UI without waiting for Angular.

The viewer currently shows:
- top-level portfolio metrics,
- portfolio market value curve over time,
- portfolio unrealized PnL curve over time,
- owned asset cards,
- per-asset performance lines,
- current price, invested capital, and per-position PnL.

How the viewer works:
- it is served as a plain HTML page by FastAPI,
- it uses JavaScript in the browser,
- it calls the backend APIs directly,
- it reads a bearer token either:
  - from the `token` query parameter in the URL, or
  - from local browser storage, or
  - from the token input field.

The viewer is intentionally simple:
- no build step,
- no frontend framework,
- no external charting library,
- no dependency on Angular.

The charts are rendered as SVG lines generated in the browser from API responses.

## 8. Project Structure

Current relevant structure:

```text
MagnetarArgus/
├── start.command
├── run_app.sh
├── main.py
├── requirements.txt
├── magnetar_argus.db
├── src/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── db/
│   │   └── session.py
│   ├── models/
│   │   ├── user.py
│   │   ├── instrument.py
│   │   ├── position.py
│   │   ├── watchlist.py
│   │   ├── account_snapshot.py
│   │   ├── instrument_price_snapshot.py
│   │   └── trade.py
│   └── services/
│       └── etoro.py
├── tests/
│   ├── conftest.py
│   ├── test_app.py
│   ├── test_health.py
│   ├── test_session.py
│   └── test_etoro_service.py
└── projects/
    ├── etoro.project.yml
    └── magnetar_argus.project.yml
```

Key files:
- `start.command`
  - user-facing launcher for macOS.
- `run_app.sh`
  - full launch and seeding script.
- `main.py`
  - compatibility entrypoint that exposes `app` from `src.main`.
- `src/main.py`
  - the actual FastAPI app.
- `src/core/config.py`
  - runtime settings and database URL resolution.
- `src/core/security.py`
  - token creation, password hashing, and dependency auto-install helper.
- `src/db/session.py`
  - SQLModel engine and session management.
- `src/models/*`
  - application data model.
- `tests/*`
  - automated test suite.

## 9. Tech Stack

Current stack in code:
- Python 3.11
- FastAPI
- SQLModel
- SQLAlchemy engine through SQLModel
- Uvicorn
- SQLAdmin
- PyMySQL
- python-jose
- passlib
- httpx
- pytest + pytest-cov

Planned stack from the broader architecture:
- MySQL in production
- Angular frontend later
- Alembic migrations
- eventual eToro OAuth2 and live connector logic
- possible Rust acceleration layer later

## 10. Database Behavior

The app supports two main database modes.

### Local default mode

If no MySQL configuration is provided, the app uses:

```text
sqlite:///./magnetar_argus.db
```

This is the default local behavior and the reason the app works immediately out of the box.

### MySQL mode

If you configure MySQL, the app can target that instead.

Recognized environment variables:
- `DATABASE_URL`
- `MYSQL_HOST`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_PORT`
- `MYSQL_DATABASE`

Priority:
1. `DATABASE_URL` if defined.
2. Built MySQL URL if `MYSQL_HOST` is defined.
3. SQLite fallback otherwise.

## 11. Data Model

The current domain model is built around portfolio monitoring.

### User

Represents the local operator of the app.

Fields:
- `id`
- `username`
- `email`
- `hashed_password`
- `is_active`
- `created_at`

### Instrument

Represents an asset that can be tracked.

Examples:
- stock,
- crypto,
- ETF,
- other tradable instruments.

Fields:
- `id`
- `etoro_id`
- `symbol`
- `name`
- `asset_class`
- `currency`
- `precision`
- `is_tradable`
- `current_price`
- `updated_at`

### Position

Represents an asset you currently own.

Fields:
- `id`
- `user_id`
- `instrument_id`
- `units`
- `invested_amount`
- `average_open_price`
- `current_price`
- `leverage`
- `stop_loss`
- `take_profit`
- `is_open`
- `opened_at`
- `last_synced_at`

### WatchlistAsset

Represents an asset you do not own yet but want to monitor.

Fields:
- `id`
- `user_id`
- `instrument_id`
- `target_price`
- `desired_allocation`
- `thesis`
- `status`
- `created_at`

### AccountSnapshot

Represents a point-in-time view of account-level health.

Fields:
- `id`
- `user_id`
- `total_equity`
- `realized_equity`
- `unrealized_equity`
- `available_margin`
- `margin_used`
- `captured_at`

### InstrumentPriceSnapshot

Represents a point-in-time price observation for one instrument.

Fields:
- `id`
- `instrument_id`
- `price`
- `captured_at`

### Trade

Currently a supporting model for admin visibility and future workflow expansion.

Fields:
- `id`
- `user_id`
- `instrument_id`
- `symbol`
- `amount`
- `open_price`
- `close_price`
- `status`
- `created_at`

## 12. Authentication

Authentication is bearer-token based.

Main auth flow:

1. Create a user:

```http
POST /users/bootstrap
```

2. Exchange username/password for a token:

```http
POST /token
```

3. Use the token in requests:

```text
Authorization: Bearer <token>
```

The viewer expects the same token.

## 13. Core API Endpoints

This is the practical API you currently interact with.

### System

- `GET /health`
  - returns runtime health info.

- `GET /viewer`
  - returns the built-in HTML viewer.

### User/Auth

- `POST /users/bootstrap`
  - create the initial user.

- `POST /token`
  - get access token.

- `GET /me`
  - inspect the current authenticated user.

### Dashboard

- `GET /dashboard`
  - returns:
    - user,
    - summary,
    - latest account snapshot.

- `GET /portfolio/summary`
  - summary of:
    - open positions,
    - watchlist count,
    - invested amount,
    - market value,
    - unrealized PnL.

- `GET /portfolio/curve`
  - aggregated time-series curve for portfolio market value and unrealized PnL.

### Instruments

- `POST /instruments`
  - create a tracked instrument.

- `GET /instruments`
  - list instruments.
  - optional query:
    - `asset_class`

### Positions

- `POST /positions`
  - create an owned position.

- `GET /positions`
  - list positions.
  - optional query:
    - `only_open`

- `GET /positions/{position_id}/history`
  - get price curve and PnL history for one owned position.

### Watchlist

- `POST /watchlist`
  - create a watchlist item.

- `GET /watchlist`
  - list watchlist items.
  - optional query:
    - `status_filter`

### Account snapshots

- `POST /account-snapshots`
  - add account equity/margin snapshot.

- `GET /account-snapshots`
  - list account snapshots.

### Instrument price snapshots

- `POST /instrument-price-snapshots`
  - add time-series price point for an instrument.

- `GET /instrument-price-snapshots`
  - list price history for an instrument.
  - required query:
    - `instrument_id`

### eToro placeholder routes

- `GET /etoro/instruments`
- `GET /etoro/account-balance`

These exist as future-facing integration placeholders. They are not yet full live eToro sync.

## 14. Example Usage Flow

This is the simplest mental model for normal usage.

### Option A: Use the launcher

Run:

```bash
./start.command
```

Then the browser opens already authenticated.

### Option B: Manual API usage

1. Create user:

```bash
curl -X POST http://127.0.0.1:8000/users/bootstrap \
  -H "Content-Type: application/json" \
  -d '{"username":"me","email":"me@example.com","password":"secret123"}'
```

2. Get token:

```bash
curl -X POST http://127.0.0.1:8000/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=me&password=secret123"
```

3. Create instrument:

```bash
curl -X POST http://127.0.0.1:8000/instruments \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"AAPL","name":"Apple","asset_class":"stock","current_price":190.0}'
```

4. Create owned position:

```bash
curl -X POST http://127.0.0.1:8000/positions \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"instrument_id":1,"units":10,"invested_amount":1700,"average_open_price":170,"current_price":190}'
```

5. Add price history:

```bash
curl -X POST http://127.0.0.1:8000/instrument-price-snapshots \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"instrument_id":1,"price":175,"captured_at":"2026-05-01T12:00:00Z"}'
```

6. Open the viewer:

```text
http://127.0.0.1:8000/viewer?token=<token>
```

## 15. Demo Data Seeded By The Launcher

If the app detects an empty portfolio, `run_app.sh` seeds demo data.

It currently inserts:
- `NVDA`
- `BTC`
- two owned positions,
- one watchlist item,
- one account snapshot,
- multiple instrument price snapshots over several dates.

This is why the viewer shows meaningful curves immediately after launch.

## 16. Running Without The Launcher

If you want to run manually:

```bash
.venv/bin/python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Or:

```bash
uvicorn main:app --reload
```

Notes:
- `main.py` exists as a compatibility entrypoint.
- `src.main` is the real application module.

## 17. Dependency Auto-Install Helper

There is an internal helper in `src/core/security.py` called `ensure_python_packages()`.

It checks whether imports exist and installs only the missing packages into the current interpreter environment.

Example:

```python
from src.core.security import ensure_python_packages

ensure_python_packages(
    {
        "pandas": "pandas",
        "jose": "python-jose[cryptography]",
    }
)
```

Important constraint:
- this is intended for local scripts and bootstrap flows,
- it is not meant to be exposed as a public remote API feature.

## 18. Testing

The repository currently includes automated tests for:
- auth flow,
- instruments,
- positions,
- watchlist,
- account snapshots,
- price snapshots,
- portfolio curve generation,
- viewer route,
- service stubs,
- DB session setup.

Run the full suite:

```bash
.venv/bin/python -m pytest --cov=src --cov-report=term-missing
```

At the time of this README update, the suite passes with:
- `31 passed`
- `100%` coverage for `src`

## 19. SQLAdmin

SQLAdmin is mounted into the app for internal inspection.

It exposes admin views for:
- users,
- instruments,
- positions,
- watchlist assets,
- account snapshots,
- trades,
- instrument price snapshots.

Use:

```text
http://127.0.0.1:8000/admin
```

This is currently an internal convenience tool, not a finished product UI.

## 20. Troubleshooting

### The window opens and closes immediately

Use Terminal and run:

```bash
./start.command
```

If it fails, the script is designed to keep the terminal open and show the error.

### The app does not start

Check:
- `/tmp/magnetar_argus.log`

The launcher prints this path when it runs.

### The viewer loads but shows an auth error

Possible causes:
- expired token,
- wrong token,
- server restarted and token no longer matches your expectations.

Fix:
- rerun `./start.command`, or
- get a new token from `/token`, then
- open `/viewer?token=<new-token>`.

### The viewer is empty

This usually means one of these:
- you have no positions,
- you have positions but no price snapshots,
- you are looking at a user with no portfolio data yet.

Fix:
- rerun the launcher on an empty DB, or
- create positions and instrument price snapshots manually.

### I want to change the port

Run:

```bash
PORT=8010 ./run_app.sh
```

### I want to change the host

Run:

```bash
HOST=0.0.0.0 ./run_app.sh
```

### I want to use MySQL

Set environment variables before launch:

```bash
MYSQL_HOST=localhost \
MYSQL_USER=root \
MYSQL_PASSWORD=your_password \
MYSQL_PORT=3306 \
MYSQL_DATABASE=etoro_assets \
./run_app.sh
```

Or provide a complete `DATABASE_URL`.

## 21. Security Notes

Current security posture is development-oriented.

Important realities:
- default secret key is development-grade,
- launcher embeds the token in the viewer URL for convenience,
- local SQLite is the default fallback,
- SQLAdmin is exposed locally,
- no production auth hardening has been done yet.

This is acceptable for local personal use.

It is not yet a production-grade security posture.

## 22. Limitations

Current limitations include:
- no real broker sync,
- no automatic import from eToro,
- no real-time streaming,
- no automatic price polling daemon,
- no persistent background scheduler,
- no alert engine,
- no user management beyond the local operator model,
- no production deployment packaging,
- no migrations applied yet via Alembic workflows,
- no finalized frontend product.

## 23. Recommended Next Steps

If you want to keep pushing this project, the highest-value next steps are:

1. Add automated price ingestion.
   - Either from eToro once available, or from another market data source first.

2. Add scheduled snapshot capture.
   - This would make the curves useful without manual posting.

3. Add richer analytics.
   - allocation by asset class,
   - daily PnL,
   - best/worst performers,
   - total return over time.

4. Add real eToro integration.
   - OAuth2,
   - balance sync,
   - position sync,
   - metadata sync.

5. Add a polished frontend.
   - The current viewer works, but it is a utility UI, not the final product.

## 24. Governance Files

This repository also includes project-governance files:
- `PLAN.md`
- `BITACORA.md`
- `STATUS.md`
- `REQUIREMENTS.md`
- `ARCHITECTURE.md`
- `RULES.md`
- `TESTING.md`
- `BLOCKERS.md`
- `projects/etoro.project.yml`

These exist to keep the project state explicit and machine-readable.

## 25. Summary

MagnetarArgus is currently best understood as:

- a working Python portfolio tracker,
- with launch scripts that make it easy to run,
- with a built-in viewer for charts and owned assets,
- with a clean backend foundation,
- and with clear room to grow into a live eToro-connected system.

If you want the shortest possible operator workflow, use:

```bash
./start.command
```

Then let the launcher open the viewer for you.
