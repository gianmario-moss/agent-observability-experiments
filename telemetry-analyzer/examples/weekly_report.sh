#!/bin/bash
# Weekly job: TRANSFORM - Calculate metrics and generate report for the past week
# Schedule: Run weekly on Monday at 9 AM
# Cron: 0 9 * * 1 /path/to/weekly_report.sh

set -e

# Configuration
WAREHOUSE_DIR="${WAREHOUSE_DIR:-/data/warehouse}"
REPORTS_DIR="${REPORTS_DIR:-/data/reports}"
FORMAT="${WAREHOUSE_FORMAT:-csv}"

# Calculate last week's date range (Monday to Sunday)
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    LAST_MONDAY=$(date -v-Mon -v-1w +%Y-%m-%d)
    LAST_SUNDAY=$(date -v-Mon -v-1w -v+6d +%Y-%m-%d)
else
    # Linux
    LAST_MONDAY=$(date -d "last monday -7 days" +%Y-%m-%d)
    LAST_SUNDAY=$(date -d "last monday -1 day" +%Y-%m-%d)
fi

# Create week identifier for output
WEEK_ID=$(date -d "$LAST_MONDAY" +%Y-W%V)
WEEK_REPORTS_DIR="$REPORTS_DIR/$WEEK_ID"
mkdir -p "$WEEK_REPORTS_DIR"

echo "=================================================="
echo "WEEKLY REPORT: Generating report for week $WEEK_ID"
echo "=================================================="
echo "Date range: $LAST_MONDAY to $LAST_SUNDAY"
echo "Warehouse: $WAREHOUSE_DIR"
echo "Output: $WEEK_REPORTS_DIR"
echo ""

# Step 1: Calculate metrics from warehouse
echo "Step 1: Calculating metrics..."
uv run telemetry-analyzer calculate-metrics \
    --warehouse-dir "$WAREHOUSE_DIR" \
    --start-date "$LAST_MONDAY" \
    --end-date "$LAST_SUNDAY" \
    --format "$FORMAT" \
    --output "$WEEK_REPORTS_DIR/metrics.json" \
    --verbose

if [ $? -ne 0 ]; then
    echo "✗ Metrics calculation failed"
    exit 1
fi

echo ""
echo "✓ Metrics calculated: $WEEK_REPORTS_DIR/metrics.json"
echo ""

# Step 2: Generate report
echo "Step 2: Generating report..."
uv run telemetry-analyzer generate-report \
    --metrics "$WEEK_REPORTS_DIR/metrics.json" \
    --warehouse-dir "$WAREHOUSE_DIR" \
    --start-date "$LAST_MONDAY" \
    --end-date "$LAST_SUNDAY" \
    --output-dir "$WEEK_REPORTS_DIR" \
    --format both \
    --verbose

if [ $? -ne 0 ]; then
    echo "✗ Report generation failed"
    exit 1
fi

echo ""
echo "=================================================="
echo "✓ Weekly report completed successfully"
echo "=================================================="
echo "Week: $WEEK_ID ($LAST_MONDAY to $LAST_SUNDAY)"
echo "Reports: $WEEK_REPORTS_DIR"
echo "  - metrics.json"
echo "  - analysis_report.ipynb"
echo ""

# Optional: Upload report to cloud storage
# gsutil -m cp -r "$WEEK_REPORTS_DIR" "gs://your-bucket/reports/$WEEK_ID/"

# Optional: Send report link via Slack
# REPORT_URL="https://your-domain.com/reports/$WEEK_ID/analysis_report.html"
# curl -X POST "$SLACK_WEBHOOK_URL" \
#     -H 'Content-Type: application/json' \
#     -d "{
#         \"text\": \"📊 Weekly Telemetry Report Ready\",
#         \"blocks\": [
#             {
#                 \"type\": \"section\",
#                 \"text\": {
#                     \"type\": \"mrkdwn\",
#                     \"text\": \"*Week $WEEK_ID Report*\n$LAST_MONDAY to $LAST_SUNDAY\n<$REPORT_URL|View Report>\"
#                 }
#             }
#         ]
#     }"

# Optional: Convert notebook to HTML and host it
# jupyter nbconvert --to html "$WEEK_REPORTS_DIR/analysis_report.ipynb"
# Upload HTML to your web server or S3/GCS bucket

echo "Next steps:"
echo "  jupyter notebook $WEEK_REPORTS_DIR/analysis_report.ipynb"
