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
- **Backend (FastAPI):** Orchestrates API calls, manages authentication tokens, and exposes endpoints for the frontend.
- **Data Layer (SQLModel + MySQL):** Stores historical trades, user settings, and cache for instrument metadata.
- **Integration Layer:** Handles the complex eToro handshake and WebSocket heartbeat.
- **Performance Layer (Rust):** Compiled modules for fast data processing and strategy evaluation.
