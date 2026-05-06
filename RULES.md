# Canonical Ruleset of MagnetarArgus

## Introduction
These rules codify the standards for the MagnetarArgus project. All collaborators and agents must comply with this ruleset. Any deviation must be formally documented as an exception in `BITACORA.md`.

## Naming Conventions
- **Repositories:** `etoro-<domain>-<descriptor>` (e.g., `etoro-api-connector`).
- **Branches:** `<type>/<short-description>`. Types: `feature`, `fix`, `chore`, `experiment`, `hotfix`.
- **Tasks and Blockers:** `kebab-case` (e.g., `task-api-auth`, `blocker-mysql-connection`).
- **YAML Keys:** `lower_snake_case`.
- **Files:** Must follow the root structure defined in `README.md`.

## Required Files
The following files are mandatory for compliance:
`README.md`, `PLAN.md`, `BITACORA.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `RULES.md`, `STATUS.md`, `TESTING.md`, `BLOCKERS.md`, `BRANCHING_MODEL.md`, `WIP_GUIDELINES.md`, `CONTRIBUTING.md`, and `projects/etoro.project.yml`.

## Branching Conventions
- `master`: Immutable release line. All merges require 100% test coverage and documentation updates.
- `feature/*`: Main development branch for new capabilities.
- `fix/*`: Specific bug fixes.
- PRs must reference the specific Task IDs from `PLAN.md`.

## Allowed Task States
1. `planned`: Initial concept.
2. `ready`: Requirements defined, ready for execution.
3. `in_progress`: Active development.
4. `in_review`: Development complete, awaiting validation/merge.
5. `blocked`: Waiting on external resolution.
6. `done`: Merged and verified.

## Work-In-Progress (WIP) Constraints
- **WIP Limit:** Maximum of **2** tasks in `in_progress` per agent.
- Exceeding this limit requires a justified entry in `BITACORA.md`.

## Blocker Lifecycle
1. **Discovery:** Log in `BLOCKERS.md` (ID, severity, owner).
2. **Assessment:** Update `STATUS.md` with risk impact.
3. **Escalation:** If unresolved in 24h, escalate to the project lead.
4. **Resolution:** Document fix in `BITACORA.md` and move to `resolved`.

## Documentation Discipline
- `BITACORA.md`: Log every state change and significant decision.
- `STATUS.md`: Update daily or after every PR merge.
- `PLAN.md`: Source of truth for milestones.

## AI Agent Responsibilities
- Always parse `projects/etoro.project.yml` first.
- Ensure 100% test coverage before proposing a merge.
- Log all assumptions in `BITACORA.md`.
