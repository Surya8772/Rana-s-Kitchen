#!/usr/bin/env sh
set -eu

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <path-to-backup.sql.gz>" >&2
  exit 1
fi

BACKUP_FILE="$1"
if [ ! -f "${BACKUP_FILE}" ]; then
  echo "Backup file not found: ${BACKUP_FILE}" >&2
  exit 1
fi

gunzip -c "${BACKUP_FILE}" | docker compose -f docker-compose.prod.yml exec -T postgres \
  psql -U "${POSTGRES_USER:-ranas}" -d "${POSTGRES_DB:-ranas}"

docker compose -f docker-compose.prod.yml exec -T backend python manage.py check
echo "Restore and Django check succeeded from ${BACKUP_FILE}"
