#!/bin/bash

# Network Flow Ingestion Runner Script
# Runs the ingestion process and logs output

set -e

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Create logs directory if it doesn't exist
mkdir -p logs

# Set log file with timestamp
LOG_FILE="logs/ingest_$(date +%Y%m%d_%H%M%S).log"

echo "Starting network flow ingestion..."
echo "Log file: $LOG_FILE"

# Run ingestion with logging
python3 ingest/mock_ingest.py 2>&1 | tee "$LOG_FILE"

echo "Ingestion completed. Check $LOG_FILE for details."