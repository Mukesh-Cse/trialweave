#!/usr/bin/env bash
set -euo pipefail
umask 077
directory="${BACKUP_DIRECTORY:?Set a private backup directory outside the checkout}"
mkdir -p "$directory"
partial=$(mktemp "$directory/backup.XXXXXXXX")
docker compose exec -T db pg_dump -U postgres -Fc postgres > "$partial"
docker compose exec -T db pg_restore --list < "$partial" > /dev/null
mv "$partial" "$partial.dump"
