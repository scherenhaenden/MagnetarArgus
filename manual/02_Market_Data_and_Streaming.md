# Capítulo 2: Datos de Mercado y Streaming

## 1. Meta-Data de Instrumentos
Antes de operar, DEBES conocer las reglas del activo.
- Endpoint: `GET /v1/instruments`
- **Atributos Críticos por Instrumento:**
  - `InstrumentID`: ID numérico único (ej. Apple = 1001).
  - `InstrumentType`: Stock, Crypto, ETF, Currencies.
  - `Precision`: Número de decimales para los precios.
  - `MaxLeverage`: Apalancamiento máximo permitido por regulación.
  - `IsTradable`: Booleano, si el mercado está abierto.

## 2. API REST (Precios Snapshot)
- Endpoint: `GET /v1/instruments/{id}/quotes`
- Responde con el Bid y Ask actual. Útil para comprobaciones puntuales pero no para sistemas de alta frecuencia (HFT).

## 3. WebSockets (Streaming de Precios en Tiempo Real)
eToro utiliza WebSockets (WSS) con formato JSON/Protobuf comprimido (dependiendo de la cabecera `Accept-Encoding`).

### 3.1 Handshake y Suscripción
```json
// Enviar al abrir la conexión WSS
{
  "event": "subscribe",
  "token": "BEARER_TOKEN",
  "instruments": [1001, 1002, 1005] // IDs de los instrumentos
}
```

### 3.2 Formato del Tick de Precio (Mensaje Recibido)
```json
{
  "event": "tick",
  "id": 1001,
  "timestamp": "2026-05-06T10:15:30.123Z",
  "bid": 150250, // Precio crudo
  "ask": 150300,
  "volume": 500
}
```

### 3.3 Normalización de Precios (La Fórmula)
Si `Precision` de AAPL es 3:
- Precio Bid Real = `150250 / (10^3) = 150.250`
- Spread = `Ask - Bid = 150.300 - 150.250 = 0.05`

### 3.4 Ping/Pong
Para evitar que el balanceador de carga corte la conexión, debes enviar un mensaje de control:
```json
{ "event": "ping" }
```
Cada 30 segundos. Si no recibes `"event": "pong"` en 5 segundos, debes forzar reconexión (Reconnect and Resubscribe).
