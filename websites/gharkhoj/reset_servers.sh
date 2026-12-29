#!/usr/bin/env bash
# Stop GharKhoj and restore the database to its seeded state. Run start_servers.sh afterwards.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
for name in frontend backend; do
  f="$ROOT_DIR/.pids/$name.pid"
  if [[ -f "$f" ]]; then
    pid="$(cat "$f")"; kill "$pid" 2>/dev/null || true; sleep 0.5; kill -9 "$pid" 2>/dev/null || true; rm -f "$f"
  fi
done
( cd "$ROOT_DIR/backend" && "$PYTHON" -m app.seed )
echo "Reset complete. Run ./start_servers.sh to start services."
