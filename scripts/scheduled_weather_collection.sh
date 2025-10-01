#!/bin/bash
# Scheduled Weather Data Collection Script
# This script is designed to be run by cron or similar scheduler
# It runs a single weather collection cycle and logs the results

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Change to project directory
cd "$PROJECT_DIR"

# Set up logging
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/weather_collection_$(date +%Y%m%d).log"

# Function to log with timestamp
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
}

log_message "Starting scheduled weather data collection"

# Check if .env file exists
if [ ! -f "$PROJECT_DIR/.env" ]; then
    log_message "ERROR: .env file not found in $PROJECT_DIR"
    exit 1
fi

# Check if API key is set
if ! grep -q "OPENWEATHER_API_KEY=" "$PROJECT_DIR/.env"; then
    log_message "ERROR: OPENWEATHER_API_KEY not found in .env file"
    exit 1
fi

# Run the weather data collector
python3 "$PROJECT_DIR/scripts/weather_data_collector.py" >> "$LOG_FILE" 2>&1

# Check exit status
if [ $? -eq 0 ]; then
    log_message "Weather data collection completed successfully"
else
    log_message "Weather data collection failed"
    exit 1
fi

# Optional: Clean up old log files (keep last 30 days)
find "$LOG_DIR" -name "weather_collection_*.log" -mtime +30 -delete 2>/dev/null

log_message "Scheduled weather data collection finished"