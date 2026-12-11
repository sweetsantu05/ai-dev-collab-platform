#!/usr/bin/env bash
# Reversible failure check for this repository's default local development stack.
set -euo pipefail
cd "$(dirname "$0")/.."
restore_redis() {
  docker compose --project-name devcollab start redis >> /tmp/devcollab-redis-outage-service.log 2>&1
}
trap restore_redis EXIT
docker compose --project-name devcollab stop redis >> /tmp/devcollab-redis-outage-service.log 2>&1
docker compose --project-name devcollab exec -T backend python - < scripts/verify_cache_outage.py
