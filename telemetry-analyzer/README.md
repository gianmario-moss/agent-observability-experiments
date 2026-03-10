# Telemetry Analyzer

Comprehensive telemetry analysis toolkit for Google Vertex AI agents with **local data warehouse capabilities**.

## Features

- 📊 **Fetch & Store**: Download sessions from Vertex AI and store in local warehouse
- 💾 **Date-Partitioned Storage**: Organize data by date with multiple formats (CSV, JSONL, Parquet)
- 🚀 **Offline Analysis**: Analyze from warehouse without re-fetching data (faster, offline-capable)
- 📈 **Rich Metrics**: DataFrame-based session, event, and tool call analytics
- 🔄 **Incremental Updates**: Append new data with automatic deduplication
- 📊 **Visualization**: Built-in charts and reports for agent performance

## Installation

### Using uv (Recommended)

```bash
# Clone or copy the telemetry-analyzer directory
cd telemetry-analyzer

# Run directly with uv (auto-installs dependencies)
uv run telemetry-analyzer --help
```

### Using pip

```bash
# Install in development mode
pip install -e .

# Or install with optional dependencies
pip install -e ".[dev,parquet]"
```

## Prerequisites

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) package manager (recommended) or pip
- Google Cloud account with Vertex AI access
- `gcloud` CLI authenticated

## Authentication Setup

```bash
# Authenticate with Google Cloud
gcloud auth application-default login

# Set your project
gcloud config set project YOUR_PROJECT_ID

# Verify authentication
gcloud auth application-default print-access-token
```

## Quick Start

The telemetry analyzer follows an **ELT (Extract-Load-Transform)** pipeline:
- **Extract (download)**: Fetch raw data from Vertex AI → JSON files
- **Load (transform)**: Load JSON → Warehouse fact tables
- **Transform (calculate-metrics)**: Warehouse → Aggregated metrics
- **Report (generate-report)**: Metrics → Analysis reports

### Step 0: Configure Environment Variables

Create a `.env` file in the `telemetry-analyzer` directory with your Google Cloud credentials:

```bash
# .env
# Google Cloud Credentials (read from .env - don't type in CLI)
GOOGLE_CLOUD_PROJECT=vanta-staging
GOOGLE_CLOUD_LOCATION=europe-west3
AGENT_ID=1234567890123456789
```

**How to find your values:**
- **GOOGLE_CLOUD_PROJECT**: Run `gcloud config get-value project`
- **AGENT_ID**: Find in Google Cloud Console → Vertex AI → Agents
- **GOOGLE_CLOUD_LOCATION**: Check your agent's region (e.g., `us-central1`, `europe-west3`)

Once configured, the CLI uses **automatic partitioning** - all data is organized under `./data/{project_id}/{agent_id}/` with no path arguments needed!

### Directory Structure

Data is **automatically partitioned** using Hive-style `key=value` format:

```
telemetry-analyzer/
└── data/
    └── project_id={project_id}/    # From GOOGLE_CLOUD_PROJECT env var
        └── agent_id={agent_id}/    # From AGENT_ID env var
            ├── raw_data/           # Downloaded JSON files
            │   ├── 2026-03-01.json
            │   └── 2026-03-02.json
            ├── warehouse/          # Date-partitioned fact tables
            │   ├── 2026-03-01/
            │   │   ├── fact_sessions.csv
            │   │   ├── fact_events.csv
            │   │   └── fact_tool_calls.csv
            │   └── 2026-03-02/
            ├── metrics/            # Timestamped metrics with metadata
            │   ├── 2026-03-10T08-30-15Z.json
            │   └── 2026-03-10T14-45-22Z.json
            └── reports/            # Timestamped reports matching metrics
                ├── 2026-03-10T08-30-15Z.ipynb
                └── 2026-03-10T14-45-22Z.ipynb
```

**Example:**
```
data/
└── project_id=869927649557/
    └── agent_id=2777559885808664576/
        ├── raw_data/
        ├── warehouse/
        ├── metrics/
        │   ├── 2026-03-10T08-30-15Z.json
        │   └── 2026-03-10T14-45-22Z.json
        └── reports/
            ├── 2026-03-10T08-30-15Z.ipynb
            └── 2026-03-10T14-45-22Z.ipynb
```

**Benefits:**
- ✅ Self-documenting directory structure (clear what each ID represents)
- ✅ Complete data isolation between projects/agents
- ✅ Easy multi-agent management
- ✅ No path arguments needed in commands
- ✅ Compatible with data lake tools (Hive, Spark, etc.)

### Step 1: Extract - Download Raw Data from Vertex AI

Download sessions from Vertex AI (automatic partitioning):

```bash
# The CLI reads GOOGLE_CLOUD_PROJECT, AGENT_ID, and GOOGLE_CLOUD_LOCATION from .env
# Data saved to: ./data/{project_id}/{agent_id}/raw_data/
uv run telemetry-analyzer download \
  --start-date 2026-03-01 \
  --end-date 2026-03-04
```

This creates:
```
data/project_id={project_id}/agent_id={agent_id}/raw_data/
├── 2026-03-01.json
├── 2026-03-02.json
├── 2026-03-03.json
└── 2026-03-04.json
```

### Step 2: Load - Transform Raw JSON to Warehouse Tables

Transform the raw JSON files into a date-partitioned warehouse:

```bash
# Transform to warehouse with automatic partitioning
# Reads from: ./data/{project_id}/{agent_id}/raw_data/
# Writes to: ./data/{project_id}/{agent_id}/warehouse/
uv run telemetry-analyzer transform \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --format csv
```

This creates date-partitioned warehouse:
```
data/project_id={project_id}/agent_id={agent_id}/warehouse/
├── 2026-03-01/
│   ├── fact_sessions.csv
│   ├── fact_events.csv
│   ├── fact_tool_calls.csv
│   └── sessions.json.gz
├── 2026-03-02/
├── 2026-03-03/
└── 2026-03-04/
```

**Available formats:** csv (default), jsonl, parquet

**Date filtering:** The transform command requires `--start-date` and `--end-date` to explicitly control which files are processed. This enables:
- **Incremental processing**: Only transform new data (e.g., yesterday's files)
- **Selective updates**: Re-process specific date ranges without touching others
- **Explicit control**: Prevents accidental full warehouse rebuilds

**Date filtering examples:**
```bash
# Process only today's data (incremental)
uv run telemetry-analyzer transform \
  --start-date 2026-03-08 \
  --end-date 2026-03-08 \
  --format csv

# Process a specific week
uv run telemetry-analyzer transform \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --format csv

# See which files are filtered (verbose mode)
uv run telemetry-analyzer transform \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --format csv \
  --verbose
```

### Step 3: Transform - Calculate Metrics from Warehouse

Calculate metrics by aggregating warehouse data (no API calls required):

```bash
# Calculate metrics from warehouse (automatic partitioning)
# Reads from: ./data/project_id={project_id}/agent_id={agent_id}/warehouse/
# Writes to: ./data/project_id={project_id}/agent_id={agent_id}/metrics/{timestamp}.json
uv run telemetry-analyzer calculate-metrics \
  --start-date 2026-03-01 \
  --end-date 2026-03-04
```

**Metrics Files:**
- Each calculation creates a timestamped file: `2026-03-10T08-30-15Z.json`
- Files include complete metadata (date range, warehouse path, session counts, etc.)
- Multiple calculations can coexist for different date ranges or parameters
- Full history of metrics calculations is preserved

**Metrics file structure:**
```json
{
  "metadata": {
    "project_id": "869927649557",
    "agent_id": "2777559885808664576",
    "start_date": "2026-03-01",
    "end_date": "2026-03-04",
    "calculated_at": "2026-03-10T08:30:15Z",
    "session_count": 150,
    ...
  },
  "metrics": {
    "usage": {...},
    "performance": {...},
    "quality": {...}
  }
}
```

**Note:** Once data is in the warehouse, you can calculate metrics for any date range without re-fetching from the API.

### Step 4: Generate Report from Metrics

Generate analysis report from the metrics file:

```bash
# Generate report (automatic partitioning)
# Reads from: ./data/project_id={project_id}/agent_id={agent_id}/metrics.json
# Writes to: ./data/project_id={project_id}/agent_id={agent_id}/reports/
uv run telemetry-analyzer generate-report \
  --metrics ./data/project_id={project_id}/agent_id={agent_id}/metrics.json \
  --start-date 2026-03-01 \
  --end-date 2026-03-04
```

**Output:**
- `data/project_id={project_id}/agent_id={agent_id}/reports/{timestamp}.ipynb` - Jupyter notebook matching metrics file timestamp

**Note:**
- Report filename matches the metrics file (e.g., `2026-03-10T08-30-15Z.ipynb`)
- This makes it easy to trace reports back to their source metrics
- Replace `{project_id}` and `{agent_id}` with your actual values

## Advanced Usage

### Custom Paths (Override Automatic Partitioning)

You can override automatic partitioning by specifying custom paths:

```bash
# Download to custom location
uv run telemetry-analyzer download \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output-dir ./custom_raw

# Transform with custom paths
uv run telemetry-analyzer transform \
  --input-dir ./custom_raw \
  --warehouse-dir ./custom_warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04

# Calculate metrics with custom paths
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./custom_warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output ./custom_metrics.json

# Generate report with custom paths
uv run telemetry-analyzer generate-report \
  --metrics ./custom_metrics.json \
  --warehouse-dir ./custom_warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output-dir ./custom_reports
```

### Multi-Agent Workflows

Analyze multiple agents by changing environment variables:

```bash
# Agent 1
export AGENT_ID=1111111111111111111
uv run telemetry-analyzer download --start-date 2026-03-01 --end-date 2026-03-04
uv run telemetry-analyzer transform --start-date 2026-03-01 --end-date 2026-03-04
# Data stored in: ./data/project_id={project_id}/agent_id=1111111111111111111/

# Agent 2
export AGENT_ID=2222222222222222222
uv run telemetry-analyzer download --start-date 2026-03-01 --end-date 2026-03-04
uv run telemetry-analyzer transform --start-date 2026-03-01 --end-date 2026-03-04
# Data stored in: ./data/project_id={project_id}/agent_id=2222222222222222222/
```

Each agent's data is completely isolated in its own directory with self-documenting paths.

## Migration from Legacy Structure

**BREAKING CHANGE:** Version 2.0 introduces automatic project/agent partitioning.

### Old Structure (v1.x)
```
telemetry-analyzer/
├── raw_data/
├── warehouse/
├── reports/
└── metrics.json
```

### New Structure (v2.0+)
```
telemetry-analyzer/
└── data/
    └── project_id={project_id}/
        └── agent_id={agent_id}/
            ├── raw_data/
            ├── warehouse/
            ├── metrics/
            │   ├── 2026-03-10T08-30-15Z.json
            │   └── 2026-03-10T14-45-22Z.json
            └── reports/
```

### Migration Steps

**No migration needed - just re-download:**

```bash
# 1. Ensure .env has GOOGLE_CLOUD_PROJECT and AGENT_ID
cat .env
# GOOGLE_CLOUD_PROJECT=vanta-staging
# AGENT_ID=1234567890123456789

# 2. Delete old data (optional - keep backups if needed)
rm -rf ./raw_data ./warehouse ./reports ./metrics.json

# 3. Re-download with automatic partitioning
uv run telemetry-analyzer download \
  --start-date 2026-03-01 \
  --end-date 2026-03-04

# 4. Transform with automatic partitioning
uv run telemetry-analyzer transform \
  --start-date 2026-03-01 \
  --end-date 2026-03-04

# 5. Calculate metrics
uv run telemetry-analyzer calculate-metrics \
  --start-date 2026-03-01 \
  --end-date 2026-03-04

# Data now organized in: ./data/project_id={project_id}/agent_id={agent_id}/
```

**Benefits of re-downloading:**
- ✅ Clean slate with new structure
- ✅ Validated data from source
- ✅ Multi-agent support ready

## Troubleshooting

### Authentication Issues

```bash
# Verify authentication
gcloud auth application-default print-access-token

# Re-authenticate if needed
gcloud auth application-default login
```

### No Data Returned

- Check that the agent ID is correct
- Verify the date range contains data
- Confirm project ID and location match your agent deployment
- Check that your agent has been active during the date range

### Permission Denied

Ensure your account has these Vertex AI permissions:
- `aiplatform.reasoningEngines.query`
- `aiplatform.sessions.list`
- `aiplatform.sessions.get`

### Empty Warehouse

If the transform step creates empty files, verify:
- Raw JSON files contain valid session data
- Category filters (if used) match your session categories
- Sessions pass minimum duration filters (default: no filter)

## Automation & Scheduling

All automation examples use Python for cross-platform compatibility (Windows, macOS, Linux).

### Configuration

All scripts and CLI commands read configuration from environment variables. You can set these in multiple ways:

#### Option 1: Using .env file (Recommended)

Create a `.env` file in the `telemetry-analyzer` directory:

```bash
# .env
# Google Cloud Credentials
GOOGLE_CLOUD_PROJECT=vanta-staging
GOOGLE_CLOUD_LOCATION=europe-west3
AGENT_ID=1234567890123456789

# Optional: Notifications
# SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

**Note:** Local paths (`WAREHOUSE_DIR`, `REPORTS_DIR`, etc.) are specified in CLI commands, not in `.env`

**How to find your values:**

1. **GOOGLE_CLOUD_PROJECT**: Your GCP project ID
   ```bash
   gcloud config get-value project
   # Example: vanta-staging
   ```

2. **GOOGLE_CLOUD_LOCATION**: The region where your agent is deployed
   ```bash
   # Common values: us-central1, europe-west3, asia-southeast1
   # Check Vertex AI console for your agent's location
   ```

3. **AGENT_ID**: Your ADK agent's ID
   ```bash
   # Find in Google Cloud Console → Vertex AI → Agents
   # Or from your agent deployment logs
   # Example: 1234567890123456789
   ```

#### Option 2: Export environment variables

```bash
export GOOGLE_CLOUD_PROJECT="vanta-staging"
export GOOGLE_CLOUD_LOCATION="europe-west3"
export AGENT_ID="1234567890123456789"
export WAREHOUSE_DIR="./warehouse"
```

#### Option 3: CLI arguments (override environment variables)

```bash
# Credentials from .env, local paths in CLI:
uv run telemetry-analyzer download \
  --start-date 2026-03-08 \
  --end-date 2026-03-08 \
  --output-dir ./raw_data

# Override .env credentials if needed:
uv run telemetry-analyzer download \
  --project-id different-project \
  --agent-id different-agent \
  --start-date 2026-03-08 \
  --end-date 2026-03-08 \
  --output-dir ./raw_data
```

### Automation Scripts

#### `daily_download.py` - Daily Download Job

Download yesterday's data every day and store in warehouse.

**What it does:**
1. Calculates yesterday's date (cross-platform)
2. Downloads raw telemetry from Vertex AI
3. Transforms to warehouse tables

**Schedule:** Daily at 2 AM

**Environment variables:**
- `GOOGLE_CLOUD_PROJECT` (required) - Google Cloud project ID
- `AGENT_ID` (required) - ADK agent ID
- `GOOGLE_CLOUD_LOCATION` (optional) - Default: `europe-west3`
- `RAW_DATA_DIR` (optional) - Default: `/data/raw_data`
- `WAREHOUSE_DIR` (optional) - Default: `/data/warehouse`
- `WAREHOUSE_FORMAT` (optional) - Default: `csv`

**Usage:**
```bash
# With .env file:
python examples/daily_download.py

# Or with environment variables:
export GOOGLE_CLOUD_PROJECT="vanta-staging"
export AGENT_ID="1234567890123456789"
python examples/daily_download.py
```

**Result:** Each day creates a new partition:
```
warehouse/
├── 2026-03-01/
├── 2026-03-02/
└── 2026-03-03/
```

#### `weekly_report.py` - Weekly Reporting Job

Generate weekly report for the past week (Monday-Sunday).

**What it does:**
1. Calculates last week's Monday-Sunday range (ISO week format)
2. Aggregates metrics from warehouse
3. Generates analysis notebook with visualizations

**Schedule:** Weekly on Monday at 9 AM

**Environment variables:**
- `WAREHOUSE_DIR` (optional) - Default: `/data/warehouse`
- `REPORTS_DIR` (optional) - Default: `/data/reports`
- `WAREHOUSE_FORMAT` (optional) - Default: `csv`

**Usage:**
```bash
python examples/weekly_report.py
```

**Output:**
- `reports/YYYY-Www/metrics.json`
- `reports/YYYY-Www/analysis_report.ipynb`
- `reports/YYYY-Www/analysis_report.html` (if jupyter installed)

#### `monthly_report.py` - Monthly Reporting Job

Generate comprehensive monthly report.

**What it does:**
1. Calculates previous month's date range
2. Aggregates metrics from warehouse
3. Generates analysis notebook with visualizations

**Schedule:** Monthly on 1st at 10 AM

**Usage:**
```bash
python examples/monthly_report.py
```

**Output:**
- `reports/YYYY-MM/metrics.json`
- `reports/YYYY-MM/analysis_report.ipynb`
- `reports/YYYY-MM/analysis_report.html` (if jupyter installed)

### CLI vs Python API

#### Use CLI (via `uv run telemetry-analyzer`)

**Good for:**
- ✅ Automation scripts (cron jobs, scheduled tasks)
- ✅ Ad-hoc analysis from command line
- ✅ Scheduled reports (daily/weekly/monthly)
- ✅ Simple, repeatable workflows

**Example:**
```bash
uv run telemetry-analyzer download \
    --start-date 2024-01-01 \
    --end-date 2024-01-31
```

#### Use Python API (import `telemetry_analyzer`)

**Good for:**
- ✅ Custom analytics and queries
- ✅ Integration with existing Python code
- ✅ Advanced data manipulation (pandas, numpy)
- ✅ Custom visualizations (matplotlib, plotly)
- ✅ Interactive Jupyter notebooks

**Example:**
```python
from telemetry_analyzer import WarehouseReader

reader = WarehouseReader(warehouse_dir="./warehouse")
sessions = reader.read_sessions(start_date="2024-01-01", end_date="2024-01-31")

# Custom analysis
avg_duration = sessions['duration_ms'].mean()
print(f"Average session duration: {avg_duration:.0f}ms")
```

See `examples/example_warehouse_analysis.py` for more examples.

### Cross-Platform Scheduling

#### Linux/macOS (cron)

**Edit crontab:**
```bash
crontab -e
```

**Add jobs:**
```bash
# Daily download at 2 AM
0 2 * * * cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/daily_download.py >> /var/log/telemetry-daily.log 2>&1

# Weekly report on Monday at 9 AM
0 9 * * 1 cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/weekly_report.py >> /var/log/telemetry-weekly.log 2>&1

# Monthly report on 1st at 10 AM
0 10 1 * * cd /path/to/telemetry-analyzer && /path/to/venv/bin/python examples/monthly_report.py >> /var/log/telemetry-monthly.log 2>&1
```

**Tips:**
- Use absolute paths for Python interpreter and scripts
- Include `cd` to set working directory
- Redirect output to log files
- Set environment variables in crontab or use `.env` file

#### Windows (Task Scheduler)

**Via GUI:**
1. Open Task Scheduler
2. Click "Create Basic Task"
3. Name: "Telemetry Daily Download"
4. Trigger: Daily at 2:00 AM
5. Action: Start a program
   - **Program/script:** `C:\path\to\python.exe`
   - **Arguments:** `C:\path\to\examples\daily_download.py`
   - **Start in:** `C:\path\to\telemetry-analyzer`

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

#### Docker/Kubernetes

**Kubernetes CronJob:**
```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: telemetry-daily-download
spec:
  schedule: "0 2 * * *"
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
            volumeMounts:
            - name: warehouse
              mountPath: /data/warehouse
          volumes:
          - name: warehouse
            persistentVolumeClaim:
              claimName: telemetry-warehouse-pvc
          restartPolicy: OnFailure
```

**Docker Compose:**
```yaml
version: '3.8'
services:
  telemetry-cron:
    image: your-registry/telemetry-analyzer:latest
    volumes:
      - ./warehouse:/data/warehouse
      - ./reports:/data/reports
    environment:
      GOOGLE_CLOUD_PROJECT: your-project-id
      AGENT_ID: your-agent-id
    command: >
      sh -c "
      echo '0 2 * * * python examples/daily_download.py' > /etc/crontabs/root &&
      echo '0 9 * * 1 python examples/weekly_report.py' >> /etc/crontabs/root &&
      echo '0 10 1 * * python examples/monthly_report.py' >> /etc/crontabs/root &&
      crond -f
      "
```

#### GitHub Actions

```yaml
name: Telemetry Reports

on:
  schedule:
    - cron: '0 2 * * *'    # Daily at 2 AM UTC
    - cron: '0 9 * * 1'    # Weekly on Monday at 9 AM UTC
    - cron: '0 10 1 * *'   # Monthly on 1st at 10 AM UTC

jobs:
  daily-download:
    if: github.event.schedule == '0 2 * * *'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install uv && uv sync
      - name: Run daily download
        env:
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GOOGLE_CLOUD_PROJECT }}
          AGENT_ID: ${{ secrets.AGENT_ID }}
        run: python examples/daily_download.py

  weekly-report:
    if: github.event.schedule == '0 9 * * 1'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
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
```

### Optional: Slack Notifications

All scripts support optional Slack notifications via webhooks.

**Setup:**
1. Create Slack incoming webhook
2. Set environment variable: `export SLACK_WEBHOOK_URL="https://hooks.slack.com/..."`
3. Uncomment notification code in scripts

**Example notification code (already in scripts):**
```python
def send_alert(message: str):
    """Send notification to Slack."""
    import requests
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if webhook_url:
        requests.post(webhook_url, json={"text": message})
```

### Automation Troubleshooting

#### Script fails with "command not found: uv"
- Install uv: `pip install uv`
- Or use full path in cron: `/path/to/venv/bin/uv`

#### "GOOGLE_CLOUD_PROJECT environment variable is required"
- Create `.env` file with required variables
- Or set in crontab: `export GOOGLE_CLOUD_PROJECT="your-project"`
- Or use script wrapper

#### Cron job doesn't run
- Check cron logs: `grep CRON /var/log/syslog`
- Use absolute paths for everything
- Test script manually first
- Ensure proper file permissions

#### Wrong week/month calculated
- Python datetime handles all platforms consistently
- ISO week format: Monday = start of week
- Previous month calculation handles edge cases (Jan → Dec)

## Usage Examples

### One-Time Analysis

Fetch and analyze data for a specific date range:

```bash
# Step 1: Download specific week (reads GOOGLE_CLOUD_PROJECT, AGENT_ID from .env)
uv run telemetry-analyzer download \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output-dir ./raw_data

# Step 2: Transform to warehouse
uv run telemetry-analyzer transform \
  --input-dir ./raw_data \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07

# Step 3: Calculate metrics
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output metrics-week1.json

# Step 4: Generate report
uv run telemetry-analyzer generate-report \
  --metrics metrics-week1.json \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output-dir ./reports/week1
```

**Note:** Credentials (`GOOGLE_CLOUD_PROJECT`, `AGENT_ID`) come from `.env` - see [Step 0](#step-0-configure-environment-variables)

### Python API

Use the warehouse in your own code:

```python
from telemetry_analyzer.warehouse import LocalWarehouse
from datetime import datetime, timedelta

# Initialize warehouse
warehouse = LocalWarehouse(base_dir="./warehouse")

# Load data for date range
end_date = datetime.now()
start_date = end_date - timedelta(days=7)

sessions_df = warehouse.load_fact_sessions(start_date, end_date)
events_df = warehouse.load_fact_events(start_date, end_date)
tool_calls_df = warehouse.load_fact_tool_calls(start_date, end_date)

# Analyze
print(f"Total sessions: {len(sessions_df)}")
print(f"Total events: {len(events_df)}")
print(f"Total tool calls: {len(tool_calls_df)}")

# Calculate custom metrics
avg_duration = sessions_df['duration_seconds'].mean()
print(f"Average session duration: {avg_duration:.2f}s")
```

## Warehouse Formats

The warehouse supports multiple output formats:

- **CSV** (default): Human-readable, Excel-compatible
- **JSONL**: One JSON object per line, streaming-friendly
- **Parquet**: Columnar format, optimized for analytics (requires `pip install -e ".[parquet]"`)

Configure in your analysis code:

```python
from telemetry_analyzer.warehouse import WarehouseConfig

config = WarehouseConfig(
    base_dir="./warehouse",
    format="parquet",  # or "csv", "jsonl"
    compression="gzip"
)
```

## CLI Reference

### Main Commands

```bash
# Show all available commands
uv run telemetry-analyzer --help

# Download sessions from Vertex AI
uv run telemetry-analyzer download --help

# Transform sessions to warehouse
uv run telemetry-analyzer transform --help

# Calculate metrics from warehouse
uv run telemetry-analyzer calculate-metrics --help

# Generate analysis report
uv run telemetry-analyzer generate-report --help
```

### Command: download

EXTRACT: Download raw session data from Vertex AI.

```bash
uv run telemetry-analyzer download \
  --project-id PROJECT_ID \
  --location LOCATION \
  --agent-id AGENT_ID \
  --start-date YYYY-MM-DD \
  --end-date YYYY-MM-DD \
  --output-dir ./raw_data
```

**Options:**
- `--project-id`: (Required) Google Cloud project ID
- `--location`: GCP location (default: europe-west3)
- `--agent-id`: (Required) Vertex AI agent ID
- `--start-date`: (Required) Start date (YYYY-MM-DD)
- `--end-date`: (Required) End date (YYYY-MM-DD)
- `--output-dir`: Output directory for raw JSON files (default: ./raw_data)
- `--verbose, -v`: Enable verbose logging

### Command: transform

LOAD: Transform raw JSON to warehouse fact tables.

```bash
uv run telemetry-analyzer transform \
  --input-dir ./raw_data \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --format csv
```

**Options:**
- `--input-dir`: (Required) Input directory with raw JSON files
- `--warehouse-dir`: Warehouse directory (default: ./warehouse)
- `--start-date`: (Required) Start date (YYYY-MM-DD) - process files from this date onwards
- `--end-date`: (Required) End date (YYYY-MM-DD) - process files up to this date
- `--format`: Warehouse format: csv, jsonl, parquet (default: csv)
- `--category`: Filter by session categories (can specify multiple)
- `--overwrite`: Overwrite existing date partitions (default: append with deduplication)
- `--verbose, -v`: Enable verbose logging

**Date filtering:**
The transform command filters JSON files by parsing dates from filenames (e.g., `2026-03-01.json`). Only files within the specified date range are processed. This enables:
- **Incremental processing**: `--start-date 2026-03-08 --end-date 2026-03-08` (process only today)
- **Selective reprocessing**: `--start-date 2026-03-01 --end-date 2026-03-07` (re-process specific week)
- **Explicit control**: Required dates prevent accidental processing of wrong data

### Command: calculate-metrics

TRANSFORM: Calculate metrics from warehouse data (no API calls).

```bash
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./warehouse \
  --start-date YYYY-MM-DD \
  --end-date YYYY-MM-DD \
  --output metrics.json
```

**Options:**
- `--warehouse-dir`: (Required) Warehouse directory
- `--start-date`: (Required) Start date (YYYY-MM-DD)
- `--end-date`: (Required) End date (YYYY-MM-DD)
- `--output`: Output metrics file (default: metrics.json)
- `--format`: Warehouse format to read (default: csv)
- `--no-usage`: Skip usage metrics
- `--no-performance`: Skip performance metrics
- `--no-quality`: Skip quality metrics
- `--verbose, -v`: Enable verbose logging

### Command: generate-report

Generate analysis report from metrics.

```bash
uv run telemetry-analyzer generate-report \
  --metrics metrics.json \
  --warehouse-dir ./warehouse \
  --start-date YYYY-MM-DD \
  --end-date YYYY-MM-DD \
  --output-dir ./reports \
  --format both
```

**Options:**
- `--metrics`: (Required) Metrics JSON file
- `--warehouse-dir`: Warehouse directory (for visualizations)
- `--start-date`: Start date (YYYY-MM-DD)
- `--end-date`: End date (YYYY-MM-DD)
- `--output-dir`: Output directory (default: ./reports)
- `--format`: Report format: notebook, html, both (default: both)
- `--verbose, -v`: Enable verbose logging

## Architecture

### Components

```
telemetry_analyzer/
├── client/          # Vertex AI API client
├── models/          # Data models (Session, Event, FunctionCall)
├── filters/         # Session filtering (category, date range, duration)
├── metrics/         # Analytics calculators
├── warehouse/       # Local data warehouse
├── reporting/       # Report generation
├── visualization/   # Charts and plots
├── utils/           # Utilities
└── cli.py           # Command-line interface
```

### Data Flow

```
Vertex AI API
    ↓ (fetch)
Raw Sessions
    ↓ (filter)
Filtered Sessions
    ↓ (warehouse.export)
Date-Partitioned Files
    ├── fact_sessions.csv
    ├── fact_events.csv
    ├── fact_tool_calls.csv
    └── fact_hourly_metrics.csv
    ↓ (warehouse.load)
DataFrames
    ↓ (metrics)
Analysis Results
    ↓ (reporting)
Reports & Visualizations
```

## Use Cases

1. **Daily Monitoring**: Fetch yesterday's data, append to warehouse
2. **Historical Analysis**: Analyze months of data without re-fetching
3. **Cost Tracking**: Calculate LLM API costs from warehouse data
4. **BigQuery Export**: Upload fact tables to cloud for dashboards
5. **Offline Analysis**: Work with cached data when offline
6. **Custom Analytics**: Build your own metrics on top of fact tables

## Development

### Running Tests

```bash
# Run all tests
uv run pytest tests/

# Run with coverage
uv run pytest --cov=telemetry_analyzer tests/

# Run specific test
uv run python tests/test_telemetry_analyzer.py
```

### Example Scripts

See `examples/` directory for usage examples:

```bash
# Run warehouse analysis example
uv run python examples/example_warehouse_analysis.py
```

## Dependencies

**Core:**
- google-cloud-aiplatform: Vertex AI API client
- pydantic: Data validation
- pandas: DataFrame operations
- click: CLI framework

**Analysis:**
- matplotlib, seaborn: Visualization
- scikit-learn: ML metrics
- nltk, wordcloud: Text analysis

**Optional:**
- pyarrow, fastparquet: Parquet support

## License

MIT

## Contributing

This is a production-ready package for analyzing Vertex AI agent telemetry. Contributions welcome!

### Development Setup

```bash
# Install with dev dependencies
uv pip install -e ".[dev,parquet]"

# Run tests
uv run pytest

# Format code
uv run black src/ tests/

# Type checking
uv run mypy src/
```
