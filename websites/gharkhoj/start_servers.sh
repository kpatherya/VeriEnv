#!/usr/bin/env bash
# Start GharKhoj: backend (FastAPI, seeded SQLite) and, once it exists, the Hindi frontend.
# Ports come from ports.json. Set PYTHON to choose the interpreter (default python3).
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
port() { "$PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1]))["ports"][sys.argv[2]])' "$ROOT_DIR/ports.json" "$1"; }
BACKEND_PORT="${BACKEND_PORT:-$(port BACKEND_PORT)}"
FRONTEND_PORT="${FRONTEND_PORT:-$(port FRONTEND_PORT)}"
PID_DIR="$ROOT_DIR/.pids"; LOG_DIR="$ROOT_DIR/logs"
mkdir -p "$PID_DIR" "$LOG_DIR"

if ! "$PYTHON" -c "import fastapi, sqlalchemy, uvicorn" 2>/dev/null; then
  echo "Missing backend packages. Install them with:"
  echo "  $PYTHON -m pip install -r $ROOT_DIR/backend/requirements.txt"
  exit 1
fi

if [[ ! -f "$ROOT_DIR/backend/gharkhoj.db" ]]; then
  ( cd "$ROOT_DIR/backend" && "$PYTHON" -m app.seed )
fi

echo "Starting backend on http://127.0.0.1:${BACKEND_PORT}"
( cd "$ROOT_DIR/backend" && nohup "$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port "$BACKEND_PORT" \
    > "$LOG_DIR/backend.log" 2>&1 & echo $! > "$PID_DIR/backend.pid" )

if [[ -f "$ROOT_DIR/frontend/package.json" ]]; then
  echo "NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:${BACKEND_PORT}" > "$ROOT_DIR/frontend/.env.local"
  [[ -d "$ROOT_DIR/frontend/node_modules" ]] || ( cd "$ROOT_DIR/frontend" && npm install )
  echo "Starting frontend on http://127.0.0.1:${FRONTEND_PORT}"
  ( cd "$ROOT_DIR/frontend" && nohup npm run dev -- --port "$FRONTEND_PORT" \
      > "$LOG_DIR/frontend.log" 2>&1 & echo $! > "$PID_DIR/frontend.pid" )
else
  echo "Frontend not built yet (no frontend/package.json); backend only."
fi

for i in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:${BACKEND_PORT}/api/health" >/dev/null; then echo "Backend healthy."; exit 0; fi
  sleep 1
done
echo "Backend did not become healthy; see $LOG_DIR/backend.log"; exit 1
