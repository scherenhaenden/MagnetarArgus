# Canonical Plan of MagnetarArgus

## Introduction
This plan captures the milestones, tasks, and progress status for the MagnetarArgus project.

## Milestones Overview Table
| Milestone ID | Name | Target Date | Description | Completion Criteria |
| :--- | :--- | :--- | :--- | :--- |
| `ms-01` | Core Infrastructure | 2026-05-15 | Setup FastAPI, MySQL, and CI | API responds, DB connects, 100% test coverage |
| `ms-02` | eToro Connector | 2026-06-01 | Implement Auth and Market Data | Successful OAuth2 flow and tick reception |
| `ms-03` | Trading Logic | 2026-06-20 | Order execution and Portfolio | Ability to place orders in Sandbox |

## Task Backlog Table
| Task ID | Milestone | Title | Owner | Effort | State | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `task-101` | `ms-01` | Initial Repository Setup | Agent | 1 | `done` | Model structure created |
| `task-102` | `ms-01` | MySQL Connection Logic | Agent | 3 | `done` | `main.py` updated |
| `task-103` | `ms-01` | CI/CD 100% Coverage Pipeline| Agent | 3 | `done` | GitHub Actions live |
| `task-104` | `ms-01` | Documentation Expansion | Agent | 2 | `in_progress` | Creating canonical files |
| `task-105` | `ms-01` | Portfolio Monitor Foundation | Agent | 5 | `in_progress` | Owned assets, watchlist, account snapshots, dashboard |
| `task-106` | `ms-01` | Angular Widget POC | Agent | 5 | `in_progress` | Widget-first Angular workspace merging portfolio and discovery modes |
| `task-107` | `ms-01` | Angular Login Route | Agent | 2 | `done` | Dedicated `/login` route wired to FastAPI bootstrap and token endpoints |
| `task-108` | `ms-01` | Profile-Driven Widget Layouts | Agent | 3 | `planned` | Persist widget visibility and placement per user profile |
| `task-201` | `ms-02` | eToro OAuth2 Handshake | TBD | 5 | `planned` | Requires Developer Keys |
| `task-202` | `ms-02` | eToro API Manual Assimilation | Agent | 2 | `done` | Local eToro manuals and MCP notes referenced in repo docs and connector planning |

## Effort Summary
- **Total effort:** 31
- **Completed:** 11
- **In progress:** 12
- **Remaining:** 8

## State Definitions
- `planned`: Task in the backlog.
- `ready`: Ready for development.
- `in_progress`: Currently being worked on.
- `blocked`: Progress halted by external factors.
- `in_review`: Awaiting code review/testing.
- `done`: Merged to `master` and verified.

## Change Management
This document is updated whenever a task changes state. Every change must be reflected in `BITACORA.md`.
