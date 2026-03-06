# Telemetry Analyzer - Automation Guide

This guide shows how to set up automated data collection and reporting for your Vertex AI agent telemetry.

## Architecture Overview

The telemetry analyzer is designed for a **two-tier automation pattern**:

1. **Daily Download Job**: Fetches and stores data in date-partitioned warehouse
2. **Periodic Reporting Jobs**: Aggregate and report over any date range

```
┌─────────────────────────────────────────────────────────────────┐
│                    AUTOMATION ARCHITECTURE                       │
└─────────────────────────────────────────────────────────────────┘

┌──────────────┐
│  Vertex AI   │
│     API      │
└───────┬──────┘
        │
        │ Daily Download (2 AM)
        │ telemetry-analyzer download
        │ --start-date YESTERDAY
        ↓
┌────────────────────────────────────────────────────────────────┐
│                   Date-Partitioned Warehouse                    │
├────────────────────────────────────────────────────────────────┤
│  2026-03-01/  2026-03-02/  2026-03-03/  ...  2026-03-07/       │
│  ├─sessions   ├─sessions   ├─sessions        ├─sessions        │
│  ├─events     ├─events     ├─events          ├─events          │
│  └─tool_calls └─tool_calls └─tool_calls      └─tool_calls      │
└────────────────────────────────────────────────────────────────┘
        │                                   │
        │ Weekly Report (Mon 9 AM)          │ Monthly Report (1st, 10 AM)
        │ Date Range: Last 7 days           │ Date Range: Last month
        ↓                                   ↓
┌─────────────────┐               ┌─────────────────┐
│ calculate-metrics│               │ calculate-metrics│
│   (aggregate)    │               │   (aggregate)    │
└────────┬─────────┘               └────────┬─────────┘
         ↓                                  ↓
┌─────────────────┐               ┌─────────────────┐
│  metrics.json   │               │  metrics.json   │
│  (week-9)       │               │  (2026-03)      │
└────────┬─────────┘               └────────┬─────────┘
         ↓                                  ↓
┌─────────────────┐               ┌─────────────────┐
│ generate-report │               │ generate-report │
└────────┬─────────┘               └────────┬─────────┘
         ↓                                  ↓
┌─────────────────┐               ┌─────────────────┐
│  Weekly Report  │               │ Monthly Report  │
│  - Notebook     │               │  - Notebook     │
│  - HTML         │               │  - HTML         │
└─────────────────┘               └─────────────────┘
```

## Setup

### 1. Install Dependencies

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Verify installation
uv --version
```

### 2. Configure Environment

Create a `.env` file or set environment variables:

```bash
# Required
export GOOGLE_CLOUD_PROJECT=vanta-staging
export GOOGLE_CLOUD_LOCATION=europe-west3
export AGENT_ID=1234567890123456789

# Optional
export WAREHOUSE_DIR=/data/warehouse
export REPORTS_DIR=/data/reports
export WAREHOUSE_FORMAT=csv  # or jsonl, parquet
```

### 3. Authenticate with Google Cloud

```bash
# Interactive login (for local development)
gcloud auth application-default login

# Or use service account (for production servers)
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

## Daily Download Job

### Purpose
Download yesterday's telemetry data and store in date-partitioned warehouse.

### Schedule
Run daily at 2 AM (after all sessions from previous day are complete).

### Script

```bash
#!/bin/bash
# /path/to/cron/daily_download.sh

set -e

# Calculate yesterday's date
YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)

# Download and store in warehouse
uv run telemetry-analyzer download \
    --project-id "${GOOGLE_CLOUD_PROJECT}" \
    --location "${GOOGLE_CLOUD_LOCATION}" \
    --agent-id "${AGENT_ID}" \
    --start-date "${YESTERDAY}" \
    --end-date "${YESTERDAY}" \
    --warehouse-dir "${WAREHOUSE_DIR}" \
    --format "${WAREHOUSE_FORMAT}" \
    --overwrite \
    --verbose
```

### Cron Configuration

```bash
# Edit crontab
crontab -e

# Add daily job at 2 AM
0 2 * * * /path/to/cron/daily_download.sh >> /var/log/telemetry/download.log 2>&1
```

### Result

Each day creates a new partition in the warehouse:

```
/data/warehouse/
├── 2026-03-01/
│   ├── fact_sessions.csv (142 KB)
│   ├── fact_events.csv (856 KB)
│   ├── fact_tool_calls.csv (234 KB)
│   └── sessions.json.gz (98 KB)
├── 2026-03-02/
│   └── ...
└── 2026-03-03/
    └── ...
```

## Weekly Reporting Job

### Purpose
Aggregate metrics for the past week and generate comprehensive report.

### Schedule
Run weekly on Monday at 9 AM.

### Script

```bash
#!/bin/bash
# /path/to/cron/weekly_report.sh

set -e

# Calculate last week's Monday-Sunday
LAST_MONDAY=$(date -d "last monday -7 days" +%Y-%m-%d)
LAST_SUNDAY=$(date -d "last monday -1 day" +%Y-%m-%d)
WEEK_ID=$(date -d "$LAST_MONDAY" +%Y-W%V)

# Create output directory
WEEK_DIR="${REPORTS_DIR}/${WEEK_ID}"
mkdir -p "${WEEK_DIR}"

# Calculate metrics over the week
uv run telemetry-analyzer calculate-metrics \
    --warehouse-dir "${WAREHOUSE_DIR}" \
    --start-date "${LAST_MONDAY}" \
    --end-date "${LAST_SUNDAY}" \
    --format "${WAREHOUSE_FORMAT}" \
    --output "${WEEK_DIR}/metrics.json" \
    --verbose

# Generate report from metrics
uv run telemetry-analyzer generate-report \
    --metrics "${WEEK_DIR}/metrics.json" \
    --warehouse-dir "${WAREHOUSE_DIR}" \
    --start-date "${LAST_MONDAY}" \
    --end-date "${LAST_SUNDAY}" \
    --output-dir "${WEEK_DIR}" \
    --format both \
    --verbose

# Optional: Convert notebook to HTML and upload
jupyter nbconvert --to html "${WEEK_DIR}/analysis_report.ipynb"
# gsutil cp "${WEEK_DIR}/analysis_report.html" "gs://your-bucket/reports/${WEEK_ID}/"
```

### Cron Configuration

```bash
# Run weekly on Monday at 9 AM
0 9 * * 1 /path/to/cron/weekly_report.sh >> /var/log/telemetry/weekly.log 2>&1
```

### Result

Weekly reports aggregate 7 days of data:

```
/data/reports/
├── 2026-W09/
│   ├── metrics.json
│   ├── analysis_report.ipynb
│   └── analysis_report.html
├── 2026-W10/
│   └── ...
```

## Monthly Reporting Job

### Purpose
Generate comprehensive monthly report with full analysis.

### Schedule
Run on the 1st of each month at 10 AM.

### Script

```python
#!/usr/bin/env python3
# /path/to/cron/monthly_report.py

import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Calculate last month's date range
today = datetime.now()
first_of_this_month = today.replace(day=1)
last_of_last_month = first_of_this_month - timedelta(days=1)
first_of_last_month = last_of_last_month.replace(day=1)

start_date = first_of_last_month.strftime("%Y-%m-%d")
end_date = last_of_last_month.strftime("%Y-%m-%d")
month_id = first_of_last_month.strftime("%Y-%m")

# Configuration
warehouse_dir = os.getenv("WAREHOUSE_DIR", "/data/warehouse")
reports_dir = os.getenv("REPORTS_DIR", "/data/reports")
month_dir = f"{reports_dir}/{month_id}"
os.makedirs(month_dir, exist_ok=True)

# Calculate metrics
subprocess.run([
    "uv", "run", "telemetry-analyzer", "calculate-metrics",
    "--warehouse-dir", warehouse_dir,
    "--start-date", start_date,
    "--end-date", end_date,
    "--output", f"{month_dir}/metrics.json",
    "--verbose"
], check=True)

# Generate report
subprocess.run([
    "uv", "run", "telemetry-analyzer", "generate-report",
    "--metrics", f"{month_dir}/metrics.json",
    "--warehouse-dir", warehouse_dir,
    "--start-date", start_date,
    "--end-date", end_date,
    "--output-dir", month_dir,
    "--format", "both",
    "--verbose"
], check=True)

print(f"✓ Monthly report generated: {month_dir}")
```

### Cron Configuration

```bash
# Make script executable
chmod +x /path/to/cron/monthly_report.py

# Run on 1st of each month at 10 AM
0 10 1 * * /path/to/cron/monthly_report.py >> /var/log/telemetry/monthly.log 2>&1
```

## CI/CD Integration

### GitHub Actions Example

```yaml
# .github/workflows/daily-telemetry.yml
name: Daily Telemetry Download

on:
  schedule:
    - cron: '0 2 * * *'  # 2 AM UTC daily
  workflow_dispatch:     # Manual trigger

jobs:
  download:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v1
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Download telemetry data
        env:
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GCP_PROJECT }}
          GOOGLE_CLOUD_LOCATION: europe-west3
          AGENT_ID: ${{ secrets.AGENT_ID }}
        run: |
          YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)
          uv run telemetry-analyzer download \
            --project-id "$GOOGLE_CLOUD_PROJECT" \
            --location "$GOOGLE_CLOUD_LOCATION" \
            --agent-id "$AGENT_ID" \
            --start-date "$YESTERDAY" \
            --end-date "$YESTERDAY" \
            --warehouse-dir ./warehouse \
            --overwrite

      - name: Upload warehouse to GCS
        run: |
          gsutil -m rsync -r ./warehouse gs://your-bucket/warehouse/
```

## Monitoring and Alerting

### Log Monitoring

Check job status from logs:

```bash
# Daily download logs
tail -f /var/log/telemetry/download.log

# Weekly report logs
tail -f /var/log/telemetry/weekly.log

# Monthly report logs
tail -f /var/log/telemetry/monthly.log
```

### Slack Notifications

Add to your scripts:

```bash
# On success
curl -X POST "$SLACK_WEBHOOK_URL" \
    -H 'Content-Type: application/json' \
    -d "{\"text\": \"✓ Telemetry download completed for $DATE\"}"

# On failure
curl -X POST "$SLACK_WEBHOOK_URL" \
    -H 'Content-Type: application/json' \
    -d "{\"text\": \"✗ Telemetry download FAILED for $DATE\"}"
```

## Best Practices

### 1. Use --overwrite for Re-runs

If you need to re-run a daily download:

```bash
# Safe to re-run - overwrites existing data for that date
telemetry-analyzer download \
    --start-date 2026-03-01 \
    --end-date 2026-03-01 \
    --warehouse-dir ./warehouse \
    --overwrite
```

### 2. Separate Concerns

- Daily job: ONLY downloads data
- Weekly/monthly jobs: ONLY calculate and report
- Never mix download and reporting in same job

### 3. Date Range Flexibility

Calculate metrics for ANY date range:

```bash
# Last 30 days
telemetry-analyzer calculate-metrics \
    --warehouse-dir ./warehouse \
    --start-date 2026-02-03 \
    --end-date 2026-03-04

# Specific quarter
telemetry-analyzer calculate-metrics \
    --warehouse-dir ./warehouse \
    --start-date 2026-01-01 \
    --end-date 2026-03-31
```

### 4. Retention Policy

Implement automatic cleanup of old data:

```bash
#!/bin/bash
# cleanup_old_data.sh

# Delete warehouse data older than 90 days
find /data/warehouse -type d -name "20*" -mtime +90 -exec rm -rf {} \;

# Delete reports older than 180 days
find /data/reports -type d -mtime +180 -exec rm -rf {} \;
```

Schedule monthly:
```bash
0 3 1 * * /path/to/cleanup_old_data.sh
```

## Troubleshooting

### No Data Downloaded

Check:
1. Google Cloud authentication: `gcloud auth list`
2. Agent ID is correct
3. Date range has data: Check Vertex AI console

### Metrics Calculation Fails

Check:
1. Warehouse directory exists and has data for date range
2. Date range format is correct (YYYY-MM-DD)
3. Warehouse format matches (csv/jsonl/parquet)

### Report Generation Fails

Check:
1. metrics.json file exists and is valid JSON
2. Jupyter is installed: `jupyter --version`
3. All visualization dependencies installed

## Summary

The automation pattern is:

1. **Daily**: Download → Date partitions
2. **Weekly/Monthly**: Aggregate partitions → Report
3. **Separation**: Download job ≠ Reporting job
4. **Flexibility**: Calculate metrics over ANY date range
5. **Efficiency**: Download once, report many times

See `examples/` directory for complete automation scripts.
