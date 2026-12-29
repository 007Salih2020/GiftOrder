#!/usr/bin/env bash
# =============================================================================
# Gift Order App - one-click local launcher
#
# What this does:
#   1. Cleans Python / pip / pytest / ruff / mypy cache
#   2. Creates a virtualenv (./venv) if missing and installs requirements
#   3. Creates a .env from .env.example if missing
#   4. Frees the chosen port (kills any process bound to it)
#   5. Runs Alembic migrations
#   6. Starts FastAPI (uvicorn) on $APP_PORT  (default: 8000)
#
# Usage:
#   ./start.sh                # uses default port 8000
#   APP_PORT=9000 ./start.sh  # custom port
#   ./start.sh --stop         # stop the running app and free its port
# =============================================================================
set -euo pipefail

# --------- Config ---------
APP_PORT="${APP_PORT:-8003}"
VENV_DIR="${VENV_DIR:-venv}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${PROJECT_DIR}/logs"
PID_DIR="${PROJECT_DIR}/.run"

STOP_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --stop) STOP_ONLY=1 ;;
    -h|--help)
      sed -n '2,16p' "$0"; exit 0 ;;
  esac
done

mkdir -p "$LOG_DIR" "$PID_DIR"
cd "$PROJECT_DIR"

# --------- Helpers ---------
color() { printf "\033[1;36m%s\033[0m\n" "$*"; }
ok()    { printf "\033[1;32m%s\033[0m\n" "$*"; }
warn()  { printf "\033[1;33m%s\033[0m\n" "$*"; }
err()   { printf "\033[1;31m%s\033[0m\n" "$*" >&2; }

free_port() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids="$(lsof -ti tcp:"$port" 2>/dev/null || true)"
    if [ -n "${pids}" ]; then
      warn "Port ${port} is in use by PID(s): ${pids} - stopping them."
      # shellcheck disable=SC2086
      kill ${pids} 2>/dev/null || true
      sleep 1
      # shellcheck disable=SC2086
      kill -9 ${pids} 2>/dev/null || true
    fi
  elif command -v fuser >/dev/null 2>&1; then
    fuser -k "${port}/tcp" 2>/dev/null || true
  else
    warn "Neither lsof nor fuser is available; cannot auto-free port ${port}."
  fi
}

stop_pidfile() {
  local pidfile="$1"
  if [ -f "$pidfile" ]; then
    local pid
    pid="$(cat "$pidfile" 2>/dev/null || true)"
    if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      sleep 1
      kill -9 "$pid" 2>/dev/null || true
    fi
    rm -f "$pidfile"
  fi
}

clean_cache() {
  color "==> Cleaning Python / tool caches"
  find . -type d -name "__pycache__"     -prune -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name ".pytest_cache"   -prune -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name ".ruff_cache"     -prune -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name ".mypy_cache"     -prune -exec rm -rf {} + 2>/dev/null || true
  find . -type f -name "*.pyc"           -delete 2>/dev/null || true
  find . -type f -name "*.pyo"           -delete 2>/dev/null || true
  if [ -d "$VENV_DIR" ]; then
    "$VENV_DIR/bin/pip" cache purge >/dev/null 2>&1 || true
  fi
  ok "Caches cleaned."
}

# --------- Stop mode ---------
if [ "$STOP_ONLY" -eq 1 ]; then
  color "==> Stopping Gift Order App"
  stop_pidfile "$PID_DIR/app.pid"
  free_port "$APP_PORT"
  ok "Stopped."
  exit 0
fi

# --------- 1. Clean caches ---------
clean_cache

# --------- 2. Virtualenv + deps ---------
if [ ! -d "$VENV_DIR" ]; then
  color "==> Creating virtualenv at $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

color "==> Installing/updating Python dependencies"
pip install --upgrade pip >/dev/null
pip install -r requirements.txt

# --------- 3. .env ---------
if [ ! -f ".env" ]; then
  warn ".env not found - copying .env.example to .env (review/edit it!)"
  cp .env.example .env
fi

# --------- 4. Free target port ---------
color "==> Freeing target port"
free_port "$APP_PORT"
stop_pidfile "$PID_DIR/app.pid"

# --------- 5. DB migrations ---------
color "==> Running database migrations (alembic upgrade head)"
alembic upgrade head

# --------- 6. Start FastAPI ---------
color "==> Starting FastAPI on http://localhost:${APP_PORT}"
nohup uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${APP_PORT}" \
  --reload \
  > "${LOG_DIR}/app.log" 2>&1 &
echo $! > "${PID_DIR}/app.pid"
sleep 1
ok "FastAPI started (PID $(cat "${PID_DIR}/app.pid")) - logs: ${LOG_DIR}/app.log"

echo
ok "All set. Open:"
echo "   - Public form:     http://localhost:${APP_PORT}/"
echo "   - Admin login:     http://localhost:${APP_PORT}/admin/login"
echo "   - Admin reports:   http://localhost:${APP_PORT}/admin/reports"
echo
echo "Stop everything with:  ./start.sh --stop"
