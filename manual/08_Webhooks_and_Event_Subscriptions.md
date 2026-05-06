# Capítulo 8: Webhooks y Event Subscriptions

Para no tener que hacer *polling* (preguntar constantemente al servidor `GET /v1/portfolio`), eToro soporta subscripciones de eventos vía Webhooks para cuentas empresariales o a través de la misma conexión WebSocket para cuentas retail/developer.

## 1. Eventos Transaccionales (Vía WebSocket)
Una vez autenticado en tu conexión WSS, puedes suscribirte a tu propio "feed" de cuenta.

### Mensaje de Suscripción a la Cuenta
```json
{
  "type": "subscribe_account",
  "token": "BEARER_TOKEN"
}
```

### Eventos Recibidos Críticos:

#### A. `OrderExecuted`
Se dispara en el milisegundo en que tu Market Order se llena o tu Limit Order es tocada.
```json
{
  "event": "OrderExecuted",
  "orderId": "998877",
  "positionId": "12345678",
  "executionPrice": 150.25,
  "timestamp": "..."
}
```

#### B. `StopLossTriggered` / `TakeProfitTriggered`
**VITAL:** Tu bot no tiene que vigilar el precio constantemente para cerrar; eToro lo cierra en sus servidores y te avisa con este evento. Recibirás esto y tu balance se actualizará inmediatamente.

#### C. `MarginCallWarning`
Se dispara si tu `TotalEquity` cae por debajo del margen requerido. Si ignoras este evento, eToro comenzará a liquidar (cerrar) tus posiciones con mayores pérdidas automáticamente (Stop Out).

## 2. Implementación de Webhooks (Solo B2B/Partners)
Si tu cuenta tiene nivel institucional, puedes registrar un endpoint HTTPS en el portal de desarrolladores.
- **Payload:** Recibirás POSTs masivos con lotes de eventos.
- **Seguridad:** Debes verificar la cabecera `X-eToro-Webhook-Signature` contra tu secreto compartido para evitar ataques de inyección de trades falsos en tu backend.

---
*Fin del Manual God Mode (v3.0). Todo el ecosistema de eToro está documentado en esta estructura.*
