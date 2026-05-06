# eToro API Ultra-Defined Technical Specification v2.0

## 1. Environment & Connectivity Deep-Dive

### 1.1 Base URLs
- **Sandbox (Testing):** `https://api.sandbox.etoro.com/v1`
- **Production (Live):** `https://api.etoro.com/v1`
- **Streaming (WS):** `wss://streaming.etoro.com/`

### 1.2 The "Ocp-Apim-Subscription-Key"
This is not just an API key; it's part of the **Azure API Management** layer eToro uses. 
- **Primary Key:** Used for development and high-privilege operations.
- **Secondary Key:** Recommended for rotation and read-only monitoring tools.

---

## 2. Advanced Authentication: The OAuth2 Flow

To execute trades, a simple key isn't enough. You must implement the 3-step handshake:

1. **Authorize:** Redirect user to eToro login.
2. **Token Exchange:** Post `code` to `/oauth/token` to receive `access_token` and `refresh_token`.
3. **Session Maintenance:** `access_token` typically expires in 60 minutes. Your code MUST handle the `401` error by using the `refresh_token`.

---

## 3. Market Data & Streaming (The "Pulse")

### 3.1 WebSocket Handshake
You don't just connect; you must "subscribe" after the connection is open:
```json
{
  "type": "subscribe",
  "instruments": [1, 100, 1000],
  "token": "YOUR_BEARER_TOKEN"
}
```

### 3.2 Price Normalization
eToro prices come in **Pips**. To get the human-readable price, you must know the `Precision` attribute of the instrument.
- **Formula:** `DisplayPrice = RawPrice / (10 ^ Precision)`

---

## 4. Trading Logic & Execution Details

### 4.1 Order Types Deep-Dive
- **Market (Type 1):** Executes at the best available price *now*.
- **Limit (Type 2):** Executes only if the price hits your `TargetPrice`.
- **Stop Loss (SL) & Take Profit (TP):**
    - Can be set as **Rate** (price level).
    - Can be set as **Amount** (monetary loss/gain).
    - *Constraint:* eToro enforces a "Minimum Distance" for SL/TP from the current market price.

### 4.2 Fractional Trading
eToro supports fractional units. 
- **Minimum Trade:** Usually $10 - $50 depending on the asset class.
- **Unit Calculation:** `Units = InvestedAmount * Leverage / CurrentPrice`.

---

## 5. Security & Risk Management

### 5.1 The "Stale Price" Protection
When sending a `POST /orders`, you should include the `LastPrice` you received. If the market moves more than X% (Slippage) before your request arrives, the API will reject it with a `409 Conflict` to protect you.

### 5.2 Two-Factor Authentication (2FA)
If the user account has 2FA enabled, the OAuth flow will require a `challenge_id`. Your application must be capable of handling an out-of-band input (SMS/Push code).

---

## 6. Comprehensive Endpoint Dictionary

| Category | Endpoint | Method | Purpose |
| :--- | :--- | :--- | :--- |
| **Account** | `/users/me/balance` | `GET` | Real-time equity, used margin, and available cash. |
| **Metadata** | `/metadata/instruments` | `GET` | **Critical:** Use this once a day to cache InstrumentIDs and Precisions. |
| **Discovery** | `/discovery/trending` | `GET` | Assets with high social sentiment or volume. |
| **Execution** | `/orders/v2` | `POST` | The new V2 endpoint for improved fractional support. |
| **Positions** | `/positions/{id}/update` | `PATCH` | Change SL/TP of an existing open trade. |

---

## 7. Development Roadmap for 'Etoro' Project

1. **Phase 1: Monitor.** Build a dashboard that just shows your balance and open positions using the `GET` endpoints.
2. **Phase 2: Signal.** Integrate the WebSocket to show real-time P&L (Profit and Loss) of your positions.
3. **Phase 3: Logic.** Implement a "Trailng Stop Loss" script that adjusts SL as the price moves in your favor.
4. **Phase 4: Execution.** Full automated trading based on technical indicators (RSI, MACD, etc.).

---

*Last Updated by Gemini CLI via eToro MCP Connection.*
*File: /Users/edwardflores/Projects/Development/Etoro/manual/ETORO_API_MASTER.md*
