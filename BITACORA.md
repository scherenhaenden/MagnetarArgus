# Logbook of MagnetarArgus

## Introduction
This document records all significant decisions, state changes, and events in reverse chronological order.

---
**Timestamp:** 2026-05-07 22:05 UTC
**Author:** Codex
**Entry:** `task-107` changed to `done` and `task-202` changed to `done`. Added Angular `/login` route backed by FastAPI bootstrap and token endpoints, updated planning for profile-driven widgets, and linked the local eToro API manuals plus MCP note into repository documentation.

---
**Timestamp:** 2026-05-07 20:55 UTC
**Author:** Codex
**Entry:** Created branch `feature/viewer-login-flow`. Added one-step launch scripts (`start.command`, `run_app.sh`) and upgraded `/viewer` with in-page user creation, login, token persistence, logout, and auto-load behavior. Verified with the Python test suite at 100% coverage.

---
**Timestamp:** 2026-05-06 15:55 UTC
**Author:** Codex
**Entry:** Created branch `feature/asset-tracker-foundation`. Reframed Phase 1 scope around portfolio monitoring: owned assets, watchlist candidates, and account balance snapshots. Added the required `projects/etoro.project.yml` file for rules compliance and documented the missing eToro credential dependency.

---
**Timestamp:** 2026-05-06 15:48 UTC
**Author:** Codex
**Entry:** `task-105`: state changed to `in_progress`. Replaced the auth-only FastAPI skeleton with a MySQL-ready asset tracker API and SQLAdmin views for instruments, positions, watchlist assets, and account snapshots.

---
**Timestamp:** 2026-05-06 13:30 UTC
**Author:** Gemini CLI Agent
**Entry:** `task-104`: state changed to `in_progress`. Initializing canonical documentation suite (README, RULES, PLAN, etc.).

---
**Timestamp:** 2026-05-06 13:15 UTC
**Author:** Gemini CLI Agent
**Entry:** Decision: The project will follow a standardized project model for governance. All development will require 100% test coverage enforced by GitHub Actions.

---
**Timestamp:** 2026-05-06 13:00 UTC
**Author:** Gemini CLI Agent
**Entry:** `task-103`: state changed to `done`. GitHub Actions pipeline with 100% coverage threshold is live.

---
**Timestamp:** 2026-05-06 12:45 UTC
**Author:** Gemini CLI Agent
**Entry:** `task-102`: state changed to `done`. `main.py` configured with FastAPI, SQLModel, and MySQL connection.

---
**Timestamp:** 2026-05-06 12:30 UTC
**Author:** Gemini CLI Agent
**Entry:** `task-101`: state changed to `done`. Initial repository structure and manual directory created.

## Immutability
This logbook should not be altered. Corrections must be added as new entries.
