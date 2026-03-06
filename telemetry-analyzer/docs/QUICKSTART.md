# Telemetry Analyzer - Quick Start Guide

Get started with Telemetry Analyzer in 5 minutes.

## Prerequisites

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) package manager (recommended) or pip
- Google Cloud account with Vertex AI access
- `gcloud` CLI authenticated

## 1. Install uv (if needed)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## 2. Configure Google Cloud

```bash
# Authenticate
gcloud auth application-default login

# Set project
gcloud config set project YOUR_PROJECT_ID
```

## 3. Set Up Environment

```bash
cd telemetry-analyzer

# Copy environment template
cp .env.example .env

# Edit with your settings
# GOOGLE_CLOUD_PROJECT=your-project-id
# GOOGLE_CLOUD_LOCATION=us-central1
```

## 4. Verify Installation

```bash
# Check CLI is working (uv auto-installs dependencies)
uv run telemetry-analyzer --help
```

## 5. Fetch Your First Data

### Option A: Full Pipeline (Recommended for beginners)

```bash
uv run telemetry-analyzer analyze \
  --project-id YOUR_PROJECT_ID \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --warehouse-dir ./warehouse \
  --output-dir ./reports
```

### Option B: Step-by-Step Pipeline (More control)

```bash
# Step 1: Download
uv run telemetry-analyzer download \
  --project-id YOUR_PROJECT_ID \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output sessions.json

# Step 2: Transform to warehouse
uv run telemetry-analyzer transform \
  --input sessions.json \
  --warehouse-dir ./warehouse

# Step 3: Calculate metrics
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output metrics.json

# Step 4: Generate report
uv run telemetry-analyzer generate-report \
  --metrics metrics.json \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output-dir ./reports
```

## 6. Analyze from Warehouse

Once data is in the warehouse, you can analyze without re-fetching:

```bash
uv run telemetry-analyzer analyze \
  --use-warehouse \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output-dir ./reports
```

## 7. Explore the Warehouse

```bash
# Check warehouse structure
tree warehouse/

# Expected output:
# warehouse/
# ├── 2026-03-01/
# │   ├── fact_sessions.csv
# │   ├── fact_events.csv
# │   └── fact_tool_calls.csv
# ├── 2026-03-02/
# └── 2026-03-03/
```

## 8. View Reports

```bash
# Open HTML report
open reports/analysis_report.html

# Or view in terminal
cat reports/analysis_report.md
```

## Common Use Cases

### Daily Monitoring

Fetch yesterday's data and append to warehouse:

```bash
#!/bin/bash
YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)

uv run telemetry-analyze analyze \
  --project-id YOUR_PROJECT_ID \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date $YESTERDAY \
  --end-date $YESTERDAY \
  --warehouse-dir ./warehouse \
  --output-dir ./daily-reports
```

### Historical Analysis

Analyze the last 30 days from warehouse (no API calls):

```bash
uv run telemetry-analyze analyze \
  --use-warehouse \
  --warehouse-dir ./warehouse \
  --start-date $(date -d "30 days ago" +%Y-%m-%d) \
  --end-date $(date +%Y-%m-%d) \
  --output-dir ./monthly-report
```

### Filter by Category

Analyze only Slack sessions:

```bash
uv run telemetry-analyze analyze \
  --use-warehouse \
  --warehouse-dir ./warehouse \
  --category slack \
  --output-dir ./slack-report
```

## Python API Usage

```python
from telemetry_analyzer.warehouse import LocalWarehouse
from datetime import datetime, timedelta

# Initialize warehouse
warehouse = LocalWarehouse(base_dir="./warehouse")

# Load last 7 days
end_date = datetime.now()
start_date = end_date - timedelta(days=7)

sessions_df = warehouse.load_fact_sessions(start_date, end_date)
events_df = warehouse.load_fact_events(start_date, end_date)
tool_calls_df = warehouse.load_fact_tool_calls(start_date, end_date)

# Analyze
print(f"Total sessions: {len(sessions_df)}")
print(f"Total tool calls: {len(tool_calls_df)}")
print(f"Avg duration: {sessions_df['duration_seconds'].mean():.2f}s")
```

## Next Steps

- Read the [full README](../README.md) for detailed documentation
- Explore [examples/](../examples/) for more use cases
- Check [tests/](../tests/) for testing patterns
- Run `make help` to see available development commands

## Troubleshooting

### Authentication Issues

```bash
# Verify auth
gcloud auth application-default print-access-token

# Re-authenticate if needed
gcloud auth application-default login
```

### No Data Returned

- Check agent ID is correct
- Verify date range has data
- Confirm project ID and location match your agent deployment

### Permission Denied

Ensure your account has these permissions:
- `aiplatform.reasoningEngines.query`
- `aiplatform.sessions.list`
- `aiplatform.sessions.get`

## Getting Help

- Check [CHANGELOG.md](../CHANGELOG.md) for version history
- Review [tests/](../tests/) for usage examples
- Open an issue in your team's repository
