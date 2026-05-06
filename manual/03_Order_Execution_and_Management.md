# Capítulo 3: Ejecución y Gestión de Órdenes

Este es el core transaccional de eToro. Un error aquí cuesta dinero real.

## 1. Tipos de Órdenes (`OrderType`)
- `1` = **Market Order** (Ejecutar al precio actual).
- `2` = **Limit Order** (Ejecutar a un precio específico o mejor).

## 2. Realizar una Operación: POST `/v1/orders`

### 2.1 Payload Exhaustivo
```json
{
  "InstrumentID": 1001, // ID de Apple
  "IsBuy": true, // true = Long, false = Short
  "OrderType": 1, // Market
  "Amount": 500.00, // En dólares (Moneda base de la cuenta)
  "Leverage": 2, // 1 = Sin apalancamiento (Activo real), 2+ = CFD
  "StopLossRate": 140.00, // Nivel de precio para cerrar
  "TakeProfitRate": 180.00, // Nivel de precio para ganar
  "TrailingStop": true, // Booleano: ¿El SL sigue al precio?
  "ClientOrderId": "algo-trade-8834" // Tu ID interno para idempotencia
}
```

## 3. Fraccionamiento y Montos Mínimos
- El `Amount` especificado se usa para calcular las **Units** basado en el precio de ejecución.
- Si el Activo Real cuesta $1000 y compras $100, poseerás `0.1 Units`.
- Si usas Apalancamiento (`Leverage > 1`), la operación se ejecuta como CFD automáticamente.

## 4. Conceptos Críticos de Ejecución

### 4.1 Idempotencia
Al enviar un `ClientOrderId` único (UUID), si la conexión a internet cae justo después de hacer el POST, puedes volver a intentar la petición con el mismo ID. El servidor rechazará el segundo como "Duplicado" si el primero ya entró, evitando comprar dos veces.

### 4.2 Restricciones de Stop Loss y Take Profit
- **SL Máximo:** No puedes arriesgar más del 100% de tu capital (para activos sin apalancamiento). Para CFD, eToro fuerza un SL predeterminado al 50% de pérdida por defecto por regulaciones ESMA/FCA, a menos que lo modifiques en el payload o a posteriori.
- **Distancia Mínima:** El SL y TP no pueden estar a menos de "X pips" del precio actual. Ese "X" está en el endpoint `/metadata/instruments`.

## 5. Cierre y Modificación
- **Modificar (PATCH `/v1/positions/{id}`):** Solo puedes cambiar SL y TP de una posición abierta. No puedes añadir más capital.
- **Cerrar (DELETE `/v1/positions/{id}`):** Ejecuta una orden a mercado en dirección contraria para cerrar la posición actual. Puede devolver un cierre parcial si la liquidez es baja.
