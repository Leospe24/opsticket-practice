#!/usr/bin/env bash
set -euo pipefail

# Configuration (uses environment defaults matching docker-compose.yml)
BACKUP_DIR="./backups"
DB_USER="${DB_USER:-postgres}"
DB_NAME="${DB_NAME:-opsticket}"
RETENTION_DAYS=7
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

# Create backup directory if it doesn't exist yet
mkdir -p "$BACKUP_DIR"

echo "Starting backup of database '${DB_NAME}'..."

# Dump database from running database container and compress with gzip
docker compose exec -T database \
	pg_dump --clean --if-exists -U "$DB_USER" "$DB_NAME" \
	| gzip > "$BACKUP_FILE"

# Print the created file and its readable size
BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
echo "Backup created successfully: ${BACKUP_FILE} (${BACKUP_SIZE})"

# Delete local backups older than Retention days(7) so disk space never fills up
echo "Cleaning up backups older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -type f -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete

echo "Backup job complete"