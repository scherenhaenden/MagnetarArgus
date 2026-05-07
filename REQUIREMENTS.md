# Requirements for MagnetarArgus

## Functional Requirements
- **FR-01 (Must-Have):** Local bootstrap and secure login for the primary operator.
- **FR-02 (Must-Have):** Track owned assets with invested amount, units, leverage, and current price.
- **FR-03 (Must-Have):** Track assets not yet owned through a watchlist with target prices and thesis.
- **FR-04 (Must-Have):** Store account equity and margin snapshots compatible with eToro balance concepts.
- **FR-05 (Should-Have):** Dashboard for viewing open positions, equity, and unrealized PnL.
- **FR-06 (Should-Have):** Prepare the data model for future eToro OAuth2, streaming, and order execution.

## Non-Functional Requirements
- **NFR-01 (Must-Have):** 100% test coverage for all backend logic.
- **NFR-02 (Must-Have):** Low-latency execution (<200ms for order placement).
- **NFR-03 (Must-Have):** Scalable modular architecture for future trading strategies.
- **NFR-04 (Must-Have):** Data integrity using MySQL with ACID properties in production.
- **NFR-05 (Should-Have):** Responsive frontend built with Angular v18.
