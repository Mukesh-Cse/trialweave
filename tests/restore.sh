#!/usr/bin/env bash
set -euo pipefail
export BACKUP_DIRECTORY=$(mktemp -d)
bash ops/backup.sh
docker compose exec -T db createdb -U postgres restored
docker compose exec -T db pg_restore --exit-on-error -U postgres -d restored < "$BACKUP_DIRECTORY"/*.dump
for table in reviews events embeddings evidence; do
  query="SELECT count(*) FROM $table"
  original=$(docker compose exec -T db psql -U postgres -Atc "$query")
  restored=$(docker compose exec -T db psql -U postgres -d restored -Atc "$query")
  [[ "$original" == "$restored" && "$original" -gt 0 ]]
  echo "Restore passed for $table ($restored rows)"
done
