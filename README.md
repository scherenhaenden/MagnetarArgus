# Canonical Project Model of MagnetarArgus

## Purpose
The MagnetarArgus project is designed to provide a robust, automated interface for interacting with the eToro trading ecosystem. It solves the problem of manual trading latency and emotional decision-making by implementing a high-performance, async-first architecture. This project follows a standardized model for documentation, planning, and governance to ensure transparency, 100% test coverage, and architectural integrity.

## How to Use This Repository
1.  **Clone the project:** Start by cloning this repository.
2.  **Configure Environment:** Copy the `requirements.txt` and set up your local MySQL database.
3.  **Follow the Documentation:** Consult the files listed below for specific workflows.
4.  **Respect WIP Rules:** Follow the Work-In-Progress and branching rules defined in `RULES.md`.
5.  **Log Activity:** Every significant change must be recorded in `BITACORA.md`.

## Project Contents
| File | Purpose |
| :--- | :--- |
| `PLAN.md` | Project tasks & milestones. |
| `BITACORA.md` | Chronological logbook of all decisions and state changes. |
| `REQUIREMENTS.md` | Functional & non-functional specifications. |
| `ARCHITECTURE.md` | System/module structure and "MySQL Iron Architect" stack. |
| `RULES.md` | Naming, workflow standards, and state transitions. |
| `STATUS.md` | Health summary & progress stats. |
| `TESTING.md` | Test coverage (100% commit rule) & reporting. |
| `BLOCKERS.md` | Documented blockers & escalation paths. |
| `BRANCHING_MODEL.md`| GitFlow-based governance reference. |
| `WIP_GUIDELINES.md` | Work-In-Progress limits and constraints. |

## Progress Model Overview
We track progress through clear milestones and tasks. Every task moves through the following states:
`planned` → `ready` → `in_progress` → `in_review` → `done`.
All transitions are recorded in `BITACORA.md`.

## YAML Project Schema
The `projects/etoro.project.yml` file contains the machine-readable schema for this project, including metadata, stakeholders, and risks.

## Guidance for AI Collaborators
AI agents working on this project must:
- Parse the project YAML file before any operation.
- Consult `PLAN.md` and `STATUS.md` to identify current priorities.
- Adhere strictly to `RULES.md` and `TESTING.md`.
- Update `BITACORA.md` immediately after completing any task.

## Validating Compliance
- [ ] All required files exist in the root.
- [ ] The YAML project file matches the schema.
- [ ] `BITACORA.md` follows reverse chronological order.
- [ ] Test coverage is maintained at 100%.
