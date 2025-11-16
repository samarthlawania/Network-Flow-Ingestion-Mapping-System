#!/bin/bash

# Database Backup Script
# Creates a PostgreSQL dump of the network flow database

set -e

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Set default values
DB_HOST=${DB_HOST:-localhost}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${DB_NAME:-networkflow}
DB_USER=${DB_USER:-postgres}

# Create backups directory
mkdir -p backups

# Generate backup filename with timestamp
BACKUP_FILE="backups/networkflow_backup_$(date +%Y%m%d_%H%M%S).sql"

echo "Creating database backup..."
echo "Backup file: $BACKUP_FILE"

# Create backup using pg_dump
PGPASSWORD=$DB_PASSWORD pg_dump \
    -h $DB_HOST \
    -p $DB_PORT \
    -U $DB_USER \
    -d $DB_NAME \
    --verbose \
    --clean \
    --if-exists \
    --create \
    > "$BACKUP_FILE"

echo "Backup completed successfully: $BACKUP_FILE"

# Compress the backup
gzip "$BACKUP_FILE"
echo "Backup compressed: ${BACKUP_FILE}.gz"