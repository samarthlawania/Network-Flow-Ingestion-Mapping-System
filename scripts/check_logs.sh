#!/bin/bash

# Log Checker Script
# Displays recent log entries and allows tailing

set -e

LOGS_DIR="logs"

# Check if logs directory exists
if [ ! -d "$LOGS_DIR" ]; then
    echo "No logs directory found. Run ingestion first."
    exit 1
fi

# Find the most recent log file
LATEST_LOG=$(ls -t $LOGS_DIR/ingest_*.log 2>/dev/null | head -n1)

if [ -z "$LATEST_LOG" ]; then
    echo "No ingestion log files found in $LOGS_DIR"
    exit 1
fi

echo "Latest log file: $LATEST_LOG"
echo "----------------------------------------"

# Show options
echo "Choose an option:"
echo "1) Show last 20 lines"
echo "2) Show full log"
echo "3) Tail log (follow)"
echo "4) Show all log files"

read -p "Enter choice (1-4): " choice

case $choice in
    1)
        echo "Last 20 lines of $LATEST_LOG:"
        echo "----------------------------------------"
        tail -n 20 "$LATEST_LOG"
        ;;
    2)
        echo "Full content of $LATEST_LOG:"
        echo "----------------------------------------"
        cat "$LATEST_LOG"
        ;;
    3)
        echo "Tailing $LATEST_LOG (Ctrl+C to stop):"
        echo "----------------------------------------"
        tail -f "$LATEST_LOG"
        ;;
    4)
        echo "All log files in $LOGS_DIR:"
        echo "----------------------------------------"
        ls -la "$LOGS_DIR"/*.log 2>/dev/null || echo "No log files found"
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac