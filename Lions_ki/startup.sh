#!/usr/bin/env bash
# Production startup command for Azure App Service.
# Configure this in App Service: "Configuration -> General settings -> Startup Command".
set -euo pipefail

# Wait up to 30 seconds for database to be accessible before running migrations
MAX_RETRIES=30
RETRY_COUNT=0

echo "Waiting for database connectivity..."
while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
  if python -c "from app.config import get_settings; from app.database import engine; engine.connect().close(); print('Database connected')" 2>/dev/null; then
    echo "Database is ready"
    break
  fi
  RETRY_COUNT=$((RETRY_COUNT + 1))
  if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
    echo "Database not ready, retrying in 1 second... ($RETRY_COUNT/$MAX_RETRIES)"
    sleep 1
  fi
done

if [ $RETRY_COUNT -eq $MAX_RETRIES ]; then
  echo "WARNING: Database connectivity check timed out after ${MAX_RETRIES}s. Proceeding anyway."
  echo "Check that DATABASE_URL is set correctly and the database server is accessible."
fi

# Apply database migrations (safe to run on every boot).
# Set a timeout in case migrations hang.
echo "Running database migrations..."
timeout 120 alembic upgrade head || {
  EXIT_CODE=$?
  if [ $EXIT_CODE -eq 124 ]; then
    echo "WARNING: Database migrations timed out after 120s. The database may be unreachable."
    echo "Check logs and DATABASE_URL configuration."
  else
    echo "WARNING: Alembic returned exit code $EXIT_CODE"
  fi
}

# Launch via gunicorn with uvicorn workers.
echo "Starting application..."
exec gunicorn app.main:app \
    -k uvicorn.workers.UvicornWorker \
    -b 0.0.0.0:${PORT:-8003} \
    --workers ${WEB_CONCURRENCY:-2} \
    --timeout 60 \
    --access-logfile - \
    --error-logfile -
