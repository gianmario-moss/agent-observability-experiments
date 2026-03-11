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

Use the Python script `examples/daily_download.py`:

```python
#!/usr/bin/env python3
# examples/daily_download.py

# Cross-platform - works on Windows, macOS, Linux
python examples/daily_download.py
```

**Required environment variables:**
- `GOOGLE_CLOUD_PROJECT` - Your GCP project ID
- `AGENT_ID` - Your ADK agent ID
- `GOOGLE_CLOUD_LOCATION` (optional, default: `europe-west3`)

**What it does:**
1. Calculates yesterday's date (cross-platform)
2. Downloads raw telemetry from Vertex AI
3. Transforms to warehouse tables

See [`examples/README.md`](../examples/README.md) for complete documentation.

### Cron Configuration (Linux/macOS)

```bash
# Edit crontab
crontab -e

# Add daily job at 2 AM
0 2 * * * cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/daily_download.py >> /var/log/telemetry/download.log 2>&1
```

### Task Scheduler Configuration (Windows)

```powershell
$action = New-ScheduledTaskAction -Execute "C:\Python\python.exe" `
    -Argument "C:\telemetry-analyzer\examples\daily_download.py" `
    -WorkingDirectory "C:\telemetry-analyzer"

$trigger = New-ScheduledTaskTrigger -Daily -At 2:00AM

Register-ScheduledTask -TaskName "Telemetry Daily Download" `
    -Action $action -Trigger $trigger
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

Use the Python script `examples/weekly_report.py`:

```python
#!/usr/bin/env python3
# examples/weekly_report.py

# Cross-platform - works on Windows, macOS, Linux
python examples/weekly_report.py
```

**What it does:**
1. Calculates last week's Monday-Sunday range (cross-platform, ISO week format)
2. Aggregates metrics from warehouse
3. Generates analysis notebook with visualizations
4. Optionally converts notebook to HTML

**Output:**
- `reports/YYYY-Www/metrics.json`
- `reports/YYYY-Www/analysis_report.ipynb`
- `reports/YYYY-Www/analysis_report.html` (if jupyter installed)

See [`examples/README.md`](../examples/README.md) for complete documentation.

### Cron Configuration (Linux/macOS)

```bash
# Run weekly on Monday at 9 AM
0 9 * * 1 cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/weekly_report.py >> /var/log/telemetry/weekly.log 2>&1
```

### Task Scheduler Configuration (Windows)

```powershell
$action = New-ScheduledTaskAction -Execute "C:\Python\python.exe" `
    -Argument "C:\telemetry-analyzer\examples\weekly_report.py" `
    -WorkingDirectory "C:\telemetry-analyzer"

$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 9:00AM

Register-ScheduledTask -TaskName "Telemetry Weekly Report" `
    -Action $action -Trigger $trigger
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

Use the Python script `examples/monthly_report.py`:

```python
#!/usr/bin/env python3
# examples/monthly_report.py

# Cross-platform - works on Windows, macOS, Linux
python examples/monthly_report.py
```

**What it does:**
1. Calculates previous month's date range
2. Aggregates metrics from warehouse
3. Generates analysis notebook with visualizations
4. Optionally converts notebook to HTML

**Output:**
- `reports/YYYY-MM/metrics.json`
- `reports/YYYY-MM/analysis_report.ipynb`
- `reports/YYYY-MM/analysis_report.html` (if jupyter installed)

See [`examples/README.md`](../examples/README.md) for complete documentation.

### Cron Configuration (Linux/macOS)

```bash
# Run on 1st of each month at 10 AM
0 10 1 * * cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/monthly_report.py >> /var/log/telemetry/monthly.log 2>&1
```

### Task Scheduler Configuration (Windows)

```powershell
$action = New-ScheduledTaskAction -Execute "C:\Python\python.exe" `
    -Argument "C:\telemetry-analyzer\examples\monthly_report.py" `
    -WorkingDirectory "C:\telemetry-analyzer"

$trigger = New-ScheduledTaskTrigger -Daily -DaysOfMonth 1 -At 10:00AM

Register-ScheduledTask -TaskName "Telemetry Monthly Report" `
    -Action $action -Trigger $trigger
```

## CI/CD Integration

### GitHub Actions Example

```yaml
# .github/workflows/telemetry-automation.yml
name: Telemetry Automation

on:
  schedule:
    # Daily at 2 AM UTC
    - cron: '0 2 * * *'
    # Weekly on Monday at 9 AM UTC
    - cron: '0 9 * * 1'
    # Monthly on 1st at 10 AM UTC
    - cron: '0 10 1 * *'
  workflow_dispatch:  # Manual trigger

jobs:
  daily-download:
    if: github.event.schedule == '0 2 * * *' || github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install uv && uv sync

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v1
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Run daily download
        env:
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GCP_PROJECT }}
          GOOGLE_CLOUD_LOCATION: europe-west3
          AGENT_ID: ${{ secrets.AGENT_ID }}
        run: python examples/daily_download.py

      - name: Upload warehouse to GCS
        run: gsutil -m rsync -r ./warehouse gs://your-bucket/warehouse/

  weekly-report:
    if: github.event.schedule == '0 9 * * 1' || github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install uv && uv sync

      - name: Run weekly report
        run: python examples/weekly_report.py

      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: weekly-report
          path: reports/

  monthly-report:
    if: github.event.schedule == '0 10 1 * *' || github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install uv && uv sync

      - name: Run monthly report
        run: python examples/monthly_report.py

      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: monthly-report
          path: reports/
```

### Kubernetes CronJob Example

```yaml
# k8s/telemetry-daily-download.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: telemetry-daily-download
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: download
            image: your-registry/telemetry-analyzer:latest
            command: ["python", "examples/daily_download.py"]
            env:
            - name: GOOGLE_CLOUD_PROJECT
              value: "your-project-id"
            - name: AGENT_ID
              value: "your-agent-id"
            - name: WAREHOUSE_DIR
              value: "/data/warehouse"
            volumeMounts:
            - name: warehouse
              mountPath: /data/warehouse
          volumes:
          - name: warehouse
            persistentVolumeClaim:
              claimName: telemetry-warehouse-pvc
          restartPolicy: OnFailure
```

## Cross-Platform Scheduling

All example scripts are written in Python for cross-platform compatibility.

### Linux/macOS (cron)

```bash
# Edit crontab
crontab -e

# Add jobs
0 2 * * * cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/daily_download.py >> /var/log/telemetry/download.log 2>&1
0 9 * * 1 cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/weekly_report.py >> /var/log/telemetry/weekly.log 2>&1
0 10 1 * * cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/monthly_report.py >> /var/log/telemetry/monthly.log 2>&1
```

**Tips:**
- Use absolute paths for Python interpreter and scripts
- Include `cd` to set working directory
- Redirect output to log files
- Set environment variables in crontab or use `.env` file

### Windows (Task Scheduler)

**Via GUI:**
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (daily/weekly/monthly)
4. Action: Start a program
   - Program: `C:\Python\python.exe`
   - Arguments: `C:\path\to\examples\daily_download.py`
   - Start in: `C:\path\to\telemetry-analyzer`

**Via PowerShell:**
```powershell
# Daily download
$action = New-ScheduledTaskAction -Execute "C:\Python\python.exe" `
    -Argument "C:\telemetry-analyzer\examples\daily_download.py" `
    -WorkingDirectory "C:\telemetry-analyzer"
$trigger = New-ScheduledTaskTrigger -Daily -At 2:00AM
Register-ScheduledTask -TaskName "Telemetry Daily Download" -Action $action -Trigger $trigger

# Weekly report
$action = New-ScheduledTaskAction -Execute "C:\Python\python.exe" `
    -Argument "C:\telemetry-analyzer\examples\weekly_report.py" `
    -WorkingDirectory "C:\telemetry-analyzer"
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 9:00AM
Register-ScheduledTask -TaskName "Telemetry Weekly Report" -Action $action -Trigger $trigger
```

### Docker/Kubernetes

See [CI/CD Integration](#cicd-integration) section above for Kubernetes CronJob examples.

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

All example Python scripts include optional Slack notification support. To enable:

1. Create a Slack incoming webhook
2. Set environment variable: `export SLACK_WEBHOOK_URL="https://hooks.slack.com/..."`
3. Uncomment notification code in the scripts

**Example notification code (already in scripts):**
```python
def send_alert(message: str):
    """Send notification to Slack."""
    import requests
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if webhook_url:
        requests.post(webhook_url, json={"text": message})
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
