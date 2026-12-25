#!/usr/bin/env sh
set -eu

BACKUP_DIR="${BACKUP_DIR:-/var/backups/ranas-kitchen}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/ranas_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

docker compose -f docker-compose.prod.yml exec -T postgres \
  pg_dump -U "${POSTGRES_USER:-ranas}" "${POSTGRES_DB:-ranas}" | gzip > "${OUT_FILE}"

if [ ! -s "${OUT_FILE}" ]; then
  echo "Backup failed: ${OUT_FILE} is empty" >&2
  exit 1
fi

find "${BACKUP_DIR}" -name "ranas_*.sql.gz" -type f -mtime +"${RETENTION_DAYS}" -delete

if [ -n "${BACKUP_REMOTE:-}" ]; then
  rclone copy "${OUT_FILE}" "${BACKUP_REMOTE}"
fi

echo "Backup succeeded: ${OUT_FILE}"
