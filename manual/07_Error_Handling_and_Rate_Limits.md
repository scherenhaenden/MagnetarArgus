# Capítulo 7: Manejo de Errores y Límites (Rate Limits)

## 1. Rate Limiting (El Tier System)
eToro usa un sistema de cubos o tokens por ventana de tiempo, controlados por Azure.

### Cabeceras de Respuesta Críticas
Cada respuesta HTTP contendrá:
- `X-RateLimit-Limit`: Cuántas llamadas tienes permitidas (ej. 100).
- `X-RateLimit-Remaining`: Cuántas te quedan (ej. 42).
- `X-RateLimit-Reset`: Timestamp UTC de cuándo se reinicia el contador.

### El Error 429 (Too Many Requests)
Si llegas a 0, recibirás un HTTP 429.
- **Implementación obligatoria:** Debes programar un mecanismo que lea `X-RateLimit-Reset` e hiberne el hilo (`Thread.sleep()`) hasta ese momento. Seguir haciendo llamadas resultará en un bloqueo (IP Ban) temporal de 24h.

## 2. Códigos de Error Propios de eToro
Además de los HTTP estándar, eToro retorna un payload JSON de error:

```json
{
  "errorCode": "INSUFFICIENT_FUNDS",
  "message": "You need 25.40 USD more to execute this transaction.",
  "correlationId": "a1b2c3d4-..."
}
```

### Lista de `errorCode` críticos:
- `MARKET_CLOSED`: Intentaste enviar un Market Order fuera de horas hábiles. Solución: Enviar un Limit Order u Orderne Pendiente.
- `INVALID_STOP_LOSS`: La distancia de tu SL está demasiado cerca del precio de mercado.
- `LEVERAGE_NOT_ALLOWED`: Excediste los límites ESMA/FCA para el activo.
- `RISK_SCORE_TOO_HIGH`: Ocurre en CopyTrading si el usuario al que intentas copiar tiene un nivel de riesgo superior al permitido por tu perfil de inversor.
