# Capítulo 4: Gestión de Portafolio y Cuenta

## 1. El Objeto "Account Balance"
Endpoint: `GET /v1/users/me/balance`

La cuenta de eToro tiene múltiples "bolsillos" lógicos:
- `TotalEquity`: El valor total si cerraras todo ahora mismo.
- `RealizedEquity`: Tu dinero líquido que puede ser retirado.
- `UnrealizedEquity`: Ganancias/pérdidas flotantes de posiciones abiertas.
- `AvailableMargin`: Dinero libre para abrir nuevas operaciones.
- `MarginUsed`: Dinero bloqueado como garantía de tus CFDs y posiciones.

## 2. Portafolio Abierto
Endpoint: `GET /v1/portfolio`

Devuelve una lista de las posiciones actuales.
**IMPORTANTE:** Las posiciones de **CopyTrading** aparecen aquí encapsuladas bajo un `ParentId` (el ID del usuario copiado).

## 3. Historial (Estado de Cuenta)
Endpoint: `GET /v1/history`

Debe ser consultado con paginación (`limit`, `offset`) y filtros de tiempo (`from`, `to`).
Cada registro en el historial contiene:
- `ActionType`: TradeClosed, Deposit, Withdrawal, Fee, Dividend.
- `Amount`: Valor monetario del impacto.
- `Date`: Timestamp de la ejecución.

## 4. Tarifas (Fees) Rollover/Overnight
Las posiciones en CFD pagan o cobran interés por mantenerse abiertas de un día para otro o los fines de semana. 
- Estos cobros aparecen en el `/v1/history` con `ActionType: RolloverFee`.
- La fórmula de cobro por día está en el endpoint `/metadata/instruments` bajo `DailyRollLong` y `DailyRollShort`.
