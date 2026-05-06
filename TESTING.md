# Testing Strategy for Etoro Trading Bot

## Strategy Overview
We prioritize automated testing to ensure the reliability of the trading bot.

## Types of Tests
- **Unit Tests:** Verify individual functions and models using `pytest`.
- **Integration Tests:** Test the connection between FastAPI and MySQL.
- **E2E Tests:** Simulate full trading flows (Sandbox only).

## Code Coverage
- **Target:** 100%
- **Enforcement:** PRs will be automatically rejected if coverage falls below 100%.

## Bug Reporting Process
1. Create a GitHub Issue with the `bug` label.
2. Provide a reproduction script or steps.
3. Link the PR that fixes the bug to the issue.
