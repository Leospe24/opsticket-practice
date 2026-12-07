#!/usr/bin/env bash
set -euo pipefail

DB_USER="${DB_USER:-postgres}"
DB_NAME="${DB_NAME:-opsticket}"
BACKUP_FILE="${1:-}"

# Verify the user passed a backup file path and that the file actually exists
if [[ -z "$BACKUP_FILE" || ! -f "$BACKUP_FILE" ]]; then
    echo "Usage: $0 <path-to-backup.sql.gz>"
    echo "Error: Please provide an existing .sql.gz backup file."
    exit 1
fi

# Require explicit human confirmation before overwriting the live database
echo "Warning: This will overwrite database '${DB_NAME}' with '${BACKUP_FILE}'."
read -rp "Type 'yes' to continue: " CONFIRM

if [[ "$CONFIRM" != "yes" ]]; then
    echo "Restore cancelled"
    exit 0
fi

echo "Restoring database '${DB_NAME}' from '${BACKUP_FILE}'..."

# Decompress to stout and pipe directly into PostgreSQL inside the container
gunzip -c "$BACKUP_FILE" \
    | docker compose exec -T database \
        psql -v ON_ERROR_STOP=1 -U "$DB_USER" -d "$DB_NAME"

echo "Database restore complete."