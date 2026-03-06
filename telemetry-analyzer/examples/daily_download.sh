#!/bin/bash
# Daily ELT job: Extract-Load for yesterday's telemetry data
# Schedule: Run daily at 2 AM (after all sessions from previous day are complete)
# Cron: 0 2 * * * /path/to/daily_download.sh

set -e

# Configuration
PROJECT_ID="${GOOGLE_CLOUD_PROJECT}"
LOCATION="${GOOGLE_CLOUD_LOCATION:-europe-west3}"
AGENT_ID="${AGENT_ID}"
RAW_DATA_DIR="${RAW_DATA_DIR:-/data/raw_data}"
WAREHOUSE_DIR="${WAREHOUSE_DIR:-/data/warehouse}"
FORMAT="${WAREHOUSE_FORMAT:-csv}"

# Calculate yesterday's date
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    YESTERDAY=$(date -v-1d +%Y-%m-%d)
else
    # Linux
    YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)
fi

echo "=========================================================="
echo "DAILY ELT: Extract-Load for $YESTERDAY"
echo "=========================================================="
echo "Project: $PROJECT_ID"
echo "Location: $LOCATION"
echo "Agent: $AGENT_ID"
echo "Raw data: $RAW_DATA_DIR"
echo "Warehouse: $WAREHOUSE_DIR"
echo ""

# Step 1: EXTRACT - Download raw data from Vertex AI
echo "Step 1: EXTRACT - Downloading raw data from Vertex AI..."
uv run telemetry-analyzer download \
    --project-id "$PROJECT_ID" \
    --location "$LOCATION" \
    --agent-id "$AGENT_ID" \
    --start-date "$YESTERDAY" \
    --end-date "$YESTERDAY" \
    --output-dir "$RAW_DATA_DIR" \
    --verbose

if [ $? -ne 0 ]; then
    echo "✗ Extract step failed"
    # Optional: Send alert
    # curl -X POST "$SLACK_WEBHOOK_URL" -d "{\"text\": \"✗ Extract FAILED for $YESTERDAY\"}"
    exit 1
fi

echo ""

# Step 2: LOAD - Transform raw JSON to warehouse tables
echo "Step 2: LOAD - Transforming to warehouse tables..."
uv run telemetry-analyzer transform \
    --input-dir "$RAW_DATA_DIR" \
    --warehouse-dir "$WAREHOUSE_DIR" \
    --format "$FORMAT" \
    --overwrite \
    --verbose

if [ $? -ne 0 ]; then
    echo "✗ Load step failed"
    # Optional: Send alert
    # curl -X POST "$SLACK_WEBHOOK_URL" -d "{\"text\": \"✗ Load FAILED for $YESTERDAY\"}"
    exit 1
fi

echo ""
echo "=========================================================="
echo "✓ Daily ELT completed successfully"
echo "=========================================================="
echo "Date: $YESTERDAY"
echo "Raw data: $RAW_DATA_DIR/$YESTERDAY.json"
echo "Warehouse: $WAREHOUSE_DIR/$YESTERDAY/"
echo ""

# Optional: Clean up raw data after successful load (save disk space)
# rm -f "$RAW_DATA_DIR/$YESTERDAY.json"

# Optional: Send success notification
# curl -X POST "$SLACK_WEBHOOK_URL" \
#     -H 'Content-Type: application/json' \
#     -d "{\"text\": \"✓ Telemetry ELT completed for $YESTERDAY\"}"
