# Capítulo 5: CopyTrading y Funciones Sociales

eToro es la red de inversión social más grande. La API expone mecánicas de copiado y de sentimiento.

## 1. Arquitectura de CopyTrading
Cuando "Copias" a un usuario, eToro crea un entorno "espejo".

### 1.1 Iniciar una Copia (POST `/v1/copy`)
```json
{
  "TargetUserId": 54321, // ID del Popular Investor
  "Amount": 2000.00, // Capital a asignar a esta copia
  "CopyOpenTrades": true, // ¿Copiar su portafolio existente o solo futuros trades?
  "CopyStopLoss": 1200.00 // Si el valor de la copia baja a $1200, detener copiado
}
```

### 1.2 Detener / Pausar
- `POST /v1/copy/{id}/pause`: Detiene la apertura de NUEVAS posiciones, pero mantiene las abiertas actuales.
- `DELETE /v1/copy/{id}`: Detiene la copia. Opcionalmente puede tener el parámetro `KeepPositions=true` para desvincular las posiciones del trader copiado y pasarlas a tu gestión manual.

## 2. Añadir / Quitar Fondos
- Puedes añadir capital a una copia existente: `POST /v1/copy/{id}/addfunds`.
- El motor de eToro re-balanceará automáticamente las posiciones proporcionales.

## 3. Social Feed y Sentiment
Endpoints para IA y Análisis de Datos:

- **Sentiment (GET `/v1/social/sentiment/{InstrumentID}`):**
  Devuelve métricas en tiempo real. Ej: `{"bullish": 78, "bearish": 22}` basado en los portafolios de los usuarios de eToro.
- **Muro (GET `/v1/users/{id}/feed`):**
  Obtiene los posts, comentarios y likes de un trader. Útil para NLP.
