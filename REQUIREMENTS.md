# Requirements for MagnetarArgus

## Functional Requirements
- **FR-01 (Must-Have):** Secure authentication with eToro via OAuth2.
- **FR-02 (Must-Have):** Real-time market data streaming via WebSockets.
- **FR-03 (Must-Have):** Execute Buy/Sell orders for Stocks and Crypto.
- **FR-04 (Should-Have):** Manage Stop-Loss and Take-Profit rates dynamically.
- **FR-05 (Should-Have):** Dashboard for viewing open positions and equity.
- **FR-06 (Could-Have):** Automatic CopyTrading triggering based on specific signals.

## Non-Functional Requirements
- **NFR-01 (Must-Have):** 100% test coverage for all backend logic.
- **NFR-02 (Must-Have):** Low-latency execution (<200ms for order placement).
- **NFR-03 (Must-Have):** Scalable modular architecture for future trading strategies.
- **NFR-04 (Must-Have):** Data integrity using MySQL with ACID properties.
- **NFR-05 (Should-Have):** Responsive frontend built with Angular v18.
