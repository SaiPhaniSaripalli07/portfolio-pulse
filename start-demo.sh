#!/usr/bin/env bash
# Start the whole demo (API + UI) in one terminal. Press Ctrl+C to stop both.
set -euo pipefail
cd "$(dirname "$0")"

export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"

[ -f .env ] || { echo "Missing .env - copy .env.example to .env and add your keys."; exit 1; }

# Free the ports if an old run is still holding them.
for port in 8000 5173; do
  pids=$(lsof -ti tcp:$port -sTCP:LISTEN || true)
  [ -n "$pids" ] && kill $pids 2>/dev/null || true
done

# Build the index on first run.
if [ ! -f data/contracts.db ]; then
  echo "First run: generating sample contracts and building the index..."
  (cd backend && uv run python scripts/generate_contracts.py && uv run python -m app.ingest)
fi

echo "Starting API on http://127.0.0.1:8000 ..."
(cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8000) &
API_PID=$!

echo "Starting UI on http://127.0.0.1:5173 ..."
(cd frontend && npm run dev -- --host 127.0.0.1 --port 5173 --strictPort) &
WEB_PID=$!

trap 'echo; echo "Stopping..."; kill $API_PID $WEB_PID 2>/dev/null; exit 0' INT TERM

# Wait until the API answers, then open the browser.
for _ in $(seq 1 60); do
  curl -s http://127.0.0.1:8000/api/health >/dev/null && break
  sleep 1
done
sleep 2
echo
echo "=============================================="
echo "  Demo ready:  http://127.0.0.1:5173"
echo "  Press Ctrl+C here to stop."
echo "=============================================="
open http://127.0.0.1:5173 || true
wait
