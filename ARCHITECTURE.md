# Architecture of MagnetarArgus

## System Overview
The system follows a decoupled architecture using the **"MySQL Iron Architect"** stack.

## Diagram (Text-based)
```
[ Angular v18 Frontend ] <---> [ FastAPI REST API ] <---> [ MySQL 8.0 ]
                                      |
                                      +---> [ eToro API (OAuth2/WSS) ]
                                      |
                                      +---> [ Rust Engine (High-Perf Logic) ]
```

## Component Descriptions
- **Frontend (Angular):** Responsible for visualization of portfolio, market sentiment, and manual order override.
- **Backend (FastAPI):** Exposes authenticated endpoints for user bootstrap, dashboard summaries, instruments, positions, watchlist items, and account snapshots.
- **Data Layer (SQLModel + MySQL):** Stores tracked instruments, owned positions, watchlist candidates, and account balance snapshots.
- **Integration Layer:** Handles the complex eToro handshake and WebSocket heartbeat.
- **Performance Layer (Rust):** Compiled modules for fast data processing and strategy evaluation.

## Phase 1 Data Model
- **User:** Local operator identity for the dashboard.
- **Instrument:** Internal catalog entry for stocks, crypto, ETFs, and other tradable assets.
- **Position:** Asset already owned, including invested amount, units, leverage, and current price.
- **WatchlistAsset:** Asset not yet owned, with target price and thesis.
- **AccountSnapshot:** Time-based equity and margin capture aligned with the eToro balance model.
