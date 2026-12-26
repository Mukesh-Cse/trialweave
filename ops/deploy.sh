#!/usr/bin/env bash
set -euo pipefail
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-trialweave}"
old=$(docker compose images -q api | head -1)
if [[ -n "$old" ]]; then
  docker tag "$old" trialweave-previous:rollback
  bash ops/backup.sh
fi
docker compose build api
if ! docker compose up -d || ! curl --retry 30 --retry-all-errors --retry-delay 2 -fsS http://127.0.0.1:8000/health; then
  docker compose logs --tail 20 api
  if [[ -n "$old" ]]; then
    docker tag trialweave-previous:rollback "$COMPOSE_PROJECT_NAME-api:latest"
    docker compose up --no-deps --force-recreate -d api
  fi
  exit 1
fi
