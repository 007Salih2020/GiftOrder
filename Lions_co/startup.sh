#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-local}"
PORT_VALUE="${2:-${PORT:-8002}}"

cleanup_caches() {
  find . -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".ruff_cache" -o -name ".mypy_cache" -o -name ".streamlit" -o -name "htmlcov" -o -name "build" -o -name "dist" \) -prune -exec rm -rf {} +
  find . -type f \( -name "*.pyc" -o -name "*.pyo" -o -name ".coverage" \) -delete
  if command -v pip >/dev/null 2>&1; then
    pip cache purge >/dev/null 2>&1 || true
  fi
  if [ -x ".venv/bin/pip" ]; then
    .venv/bin/pip cache purge >/dev/null 2>&1 || true
  fi
  if command -v streamlit >/dev/null 2>&1; then
    streamlit cache clear >/dev/null 2>&1 || true
  fi
  if [ -x ".venv/bin/streamlit" ]; then
    .venv/bin/streamlit cache clear >/dev/null 2>&1 || true
  fi
}

close_port() {
  local port_to_close="$1"
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids="$(lsof -ti "tcp:${port_to_close}" || true)"
    if [ -n "${pids}" ]; then
      echo "Closing processes on port ${port_to_close}: ${pids}"
      kill -9 ${pids} >/dev/null 2>&1 || true
    fi
  fi
}

ensure_env_file() {
  if [ ! -f ".env" ] && [ -f ".env.example" ]; then
    cp .env.example .env
  fi
}

recreate_virtualenv() {
  if [ -d ".venv" ]; then
    local backup_dir
    backup_dir=".venv.broken.$(date +%Y%m%d%H%M%S)"
    echo "Existing virtualenv is unhealthy. Moving it to ${backup_dir}."
    mv .venv "${backup_dir}"
  fi
  python3 -m venv .venv
}

runtime_environment_ready() {
  .venv/bin/python -c "import alembic, fastapi, jinja2, pydantic_settings, sqlalchemy, uvicorn" >/dev/null 2>&1
}

pip_install_ready() {
  .venv/bin/python -m pip --version >/dev/null 2>&1 && \
    .venv/bin/python -c "from pip._internal.commands.install import InstallCommand" >/dev/null 2>&1
}

ensure_install_capable_virtualenv() {
  if [ ! -x ".venv/bin/python" ]; then
    recreate_virtualenv
  fi

  if pip_install_ready; then
    return
  fi

  if ! .venv/bin/python -m ensurepip --upgrade >/dev/null 2>&1 || ! pip_install_ready; then
    recreate_virtualenv
    .venv/bin/python -m ensurepip --upgrade >/dev/null 2>&1
  fi
}

prepare_local_environment() {
  if [ -x ".venv/bin/python" ] && runtime_environment_ready; then
    return
  fi

  ensure_install_capable_virtualenv
  .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
}

run_local() {
  export PORT="${PORT_VALUE}"
  cleanup_caches
  close_port "${PORT}"
  ensure_env_file
  prepare_local_environment
  .venv/bin/alembic upgrade head
  exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
}

run_docker() {
  export PORT="${PORT_VALUE}"
  mkdir -p data
  alembic upgrade head
  exec gunicorn --worker-class uvicorn.workers.UvicornWorker --workers 2 --bind "0.0.0.0:${PORT}" app.main:app
}

case "${MODE}" in
  docker)
    run_docker
    ;;
  local)
    run_local
    ;;
  *)
    if [[ "${MODE}" =~ ^[0-9]+$ ]]; then
      PORT_VALUE="${MODE}"
      run_local
    else
      echo "Usage: ./startup.sh [local|docker] [port]"
      exit 1
    fi
    ;;
esac
