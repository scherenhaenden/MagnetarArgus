#!/bin/zsh
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
DEMO_USERNAME="${DEMO_USERNAME:-demo}"
DEMO_PASSWORD="${DEMO_PASSWORD:-demo12345}"
DEMO_EMAIL="${DEMO_EMAIL:-demo@example.com}"

if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
else
  PYTHON_BIN="${PYTHON_BIN:-python3}"
fi

if ! "$PYTHON_BIN" -c "import fastapi, sqlmodel, uvicorn" >/dev/null 2>&1; then
  echo "Installing Python dependencies..."
  "$PYTHON_BIN" -m pip install -r "$ROOT_DIR/requirements.txt"
fi

SERVER_PID=""

cleanup() {
  if [[ -n "$SERVER_PID" ]] && kill -0 "$SERVER_PID" >/dev/null 2>&1; then
    kill "$SERVER_PID" >/dev/null 2>&1 || true
  fi
}

trap cleanup INT TERM

echo "Starting MagnetarArgus on http://$HOST:$PORT ..."
"$PYTHON_BIN" -m uvicorn src.main:app --host "$HOST" --port "$PORT" >/tmp/magnetar_argus.log 2>&1 &
SERVER_PID=$!

for _ in {1..40}; do
  if curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done

if ! curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1; then
  echo "App did not start correctly. Recent log:"
  tail -n 40 /tmp/magnetar_argus.log || true
  exit 1
fi

bootstrap_status="$(curl -s -o /tmp/magnetar_bootstrap.json -w "%{http_code}" \
  -X POST "http://$HOST:$PORT/users/bootstrap" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$DEMO_USERNAME\",\"email\":\"$DEMO_EMAIL\",\"password\":\"$DEMO_PASSWORD\"}")"

if [[ "$bootstrap_status" != "201" && "$bootstrap_status" != "409" ]]; then
  echo "Bootstrap failed with status $bootstrap_status"
  cat /tmp/magnetar_bootstrap.json
  exit 1
fi

token_response="$(curl -sS -X POST "http://$HOST:$PORT/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=$DEMO_USERNAME&password=$DEMO_PASSWORD")"

TOKEN="$(
  printf '%s' "$token_response" | "$PYTHON_BIN" -c 'import json,sys; print(json.load(sys.stdin)["access_token"])'
)"

AUTH_HEADER="Authorization: Bearer $TOKEN"

position_count="$(
  curl -sS "http://$HOST:$PORT/positions" -H "$AUTH_HEADER" | "$PYTHON_BIN" -c 'import json,sys; print(len(json.load(sys.stdin)))'
)"

if [[ "$position_count" == "0" ]]; then
  echo "Seeding demo portfolio data..."

  nvidia_response="$(curl -sS -X POST "http://$HOST:$PORT/instruments" \
    -H "$AUTH_HEADER" -H "Content-Type: application/json" \
    -d '{"symbol":"NVDA","name":"NVIDIA","asset_class":"stock","current_price":910.0}')"
  nvidia_id="$(printf '%s' "$nvidia_response" | "$PYTHON_BIN" -c 'import json,sys; print(json.load(sys.stdin)["id"])')"

  bitcoin_response="$(curl -sS -X POST "http://$HOST:$PORT/instruments" \
    -H "$AUTH_HEADER" -H "Content-Type: application/json" \
    -d '{"symbol":"BTC","name":"Bitcoin","asset_class":"crypto","current_price":64200.0}')"
  bitcoin_id="$(printf '%s' "$bitcoin_response" | "$PYTHON_BIN" -c 'import json,sys; print(json.load(sys.stdin)["id"])')"

  curl -sS -X POST "http://$HOST:$PORT/positions" \
    -H "$AUTH_HEADER" -H "Content-Type: application/json" \
    -d "{\"instrument_id\":$nvidia_id,\"units\":4.0,\"invested_amount\":3200.0,\"average_open_price\":800.0,\"current_price\":910.0}" >/dev/null

  curl -sS -X POST "http://$HOST:$PORT/positions" \
    -H "$AUTH_HEADER" -H "Content-Type: application/json" \
    -d "{\"instrument_id\":$bitcoin_id,\"units\":0.15,\"invested_amount\":8700.0,\"average_open_price\":58000.0,\"current_price\":64200.0}" >/dev/null

  curl -sS -X POST "http://$HOST:$PORT/watchlist" \
    -H "$AUTH_HEADER" -H "Content-Type: application/json" \
    -d "{\"instrument_id\":$nvidia_id,\"target_price\":850.0,\"desired_allocation\":10.0,\"thesis\":\"Add on pullback\",\"status\":\"watching\"}" >/dev/null

  curl -sS -X POST "http://$HOST:$PORT/account-snapshots" \
    -H "$AUTH_HEADER" -H "Content-Type: application/json" \
    -d '{"total_equity":25000.0,"realized_equity":14500.0,"unrealized_equity":2100.0,"available_margin":9800.0,"margin_used":700.0}' >/dev/null

  for row in \
    "$nvidia_id|840.0|2026-05-01T12:00:00Z" \
    "$nvidia_id|870.0|2026-05-02T12:00:00Z" \
    "$nvidia_id|895.0|2026-05-03T12:00:00Z" \
    "$nvidia_id|910.0|2026-05-04T12:00:00Z" \
    "$bitcoin_id|59000.0|2026-05-01T12:00:00Z" \
    "$bitcoin_id|60500.0|2026-05-02T12:00:00Z" \
    "$bitcoin_id|63100.0|2026-05-03T12:00:00Z" \
    "$bitcoin_id|64200.0|2026-05-04T12:00:00Z"
  do
    instrument_id="${row%%|*}"
    rest="${row#*|}"
    price="${rest%%|*}"
    captured_at="${rest#*|}"
    curl -sS -X POST "http://$HOST:$PORT/instrument-price-snapshots" \
      -H "$AUTH_HEADER" -H "Content-Type: application/json" \
      -d "{\"instrument_id\":$instrument_id,\"price\":$price,\"captured_at\":\"$captured_at\"}" >/dev/null
  done
fi

VIEWER_URL="http://$HOST:$PORT/viewer?token=$TOKEN"

echo
echo "Viewer URL:"
echo "$VIEWER_URL"
echo
echo "Demo credentials:"
echo "  username: $DEMO_USERNAME"
echo "  password: $DEMO_PASSWORD"
echo
echo "Server log: /tmp/magnetar_argus.log"

if command -v open >/dev/null 2>&1; then
  open "$VIEWER_URL" >/dev/null 2>&1 || true
fi

wait "$SERVER_PID"
