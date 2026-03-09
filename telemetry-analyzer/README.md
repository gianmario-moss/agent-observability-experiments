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

### Step 1: Extract - Download Raw Data from Vertex AI

Download sessions from Vertex AI and save to JSON files:

```bash
uv run telemetry-analyzer download \
  --project-id YOUR_PROJECT_ID \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output-dir ./raw_data
```

This creates:
```
raw_data/
├── 2026-03-01.json
├── 2026-03-02.json
├── 2026-03-03.json
└── 2026-03-04.json
```

### Step 2: Load - Transform Raw JSON to Warehouse Tables

Transform the raw JSON files into a date-partitioned warehouse:

```bash
uv run telemetry-analyzer transform \
  --input-dir ./raw_data \
  --warehouse-dir ./warehouse \
  --format csv
```

This creates date-partitioned warehouse:
```
warehouse/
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

### Step 3: Transform - Calculate Metrics from Warehouse

Calculate metrics by aggregating warehouse data (no API calls required):

```bash
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output metrics.json
```

**Note:** Once data is in the warehouse, you can calculate metrics for any date range without re-fetching from the API.

### Step 4: Generate Report from Metrics

Generate analysis report from the metrics file:

```bash
uv run telemetry-analyzer generate-report \
  --metrics metrics.json \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-04 \
  --output-dir ./reports
```

**Output:**
- `reports/analysis_report.html` - Interactive HTML report
- `reports/analysis_report.md` - Markdown summary
- `reports/analysis_report.ipynb` - Jupyter notebook (if format includes notebook)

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

## Automation Patterns

All automation examples use Python for cross-platform compatibility (Windows, macOS, Linux).

See [`examples/README.md`](examples/README.md) for complete documentation including:
- Environment variables and configuration
- Cross-platform scheduling (cron, Task Scheduler, Kubernetes)
- Optional notifications (Slack, email)
- Troubleshooting guide

### Daily Download Job

Download yesterday's data every day and store in warehouse:

```bash
# examples/daily_download.py
# Cron: 0 2 * * * /path/to/venv/bin/python /path/to/examples/daily_download.py

python examples/daily_download.py
```

**What it does:**
1. Calculates yesterday's date (cross-platform)
2. Downloads raw telemetry from Vertex AI
3. Transforms to warehouse tables

**Required environment variables:**
- `GOOGLE_CLOUD_PROJECT` - Your GCP project ID
- `AGENT_ID` - Your ADK agent ID

**Result:** Each day, a new directory is created in the warehouse:
- `warehouse/2026-03-01/` (Monday)
- `warehouse/2026-03-02/` (Tuesday)
- `warehouse/2026-03-03/` (Wednesday)
- ...

### Weekly Reporting Job

Calculate metrics and generate report for the past week:

```bash
# examples/weekly_report.py
# Cron: 0 9 * * 1 /path/to/venv/bin/python /path/to/examples/weekly_report.py

python examples/weekly_report.py
```

**What it does:**
1. Calculates last week's Monday-Sunday range (cross-platform)
2. Aggregates metrics from warehouse
3. Generates analysis notebook with visualizations

**Result:** Weekly reports aggregate all daily data:
- Week 2026-W09: Aggregates `warehouse/2026-02-24/` through `warehouse/2026-03-01/`
- Week 2026-W10: Aggregates `warehouse/2026-03-02/` through `warehouse/2026-03-08/`
- ...

**Output:**
- `reports/YYYY-Www/metrics.json`
- `reports/YYYY-Www/analysis_report.ipynb`
- `reports/YYYY-Www/analysis_report.html` (if jupyter installed)

### Monthly Reporting Job

Generate comprehensive monthly report:

```bash
# examples/monthly_report.py
# Cron: 0 10 1 * * /path/to/venv/bin/python /path/to/examples/monthly_report.py

python examples/monthly_report.py
```

**What it does:**
1. Calculates previous month's date range
2. Aggregates metrics from warehouse
3. Generates analysis notebook with visualizations

**Result:** Monthly reports aggregate entire month of daily data:
- Month 2026-02: Aggregates all days from `2026-02-01/` to `2026-02-29/`
- Month 2026-03: Aggregates all days from `2026-03-01/` to `2026-03-31/`

**Output:**
- `reports/YYYY-MM/metrics.json`
- `reports/YYYY-MM/analysis_report.ipynb`
- `reports/YYYY-MM/analysis_report.html` (if jupyter installed)

## Usage Examples

### One-Time Analysis

Fetch and analyze data for a specific date range:

```bash
# Download specific week
uv run telemetry-analyzer download \
  --project-id your-project-id \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --warehouse-dir ./warehouse

# Calculate metrics for that week
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output metrics-week1.json

# Generate report
uv run telemetry-analyzer generate-report \
  --metrics metrics-week1.json \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output-dir ./reports/week1
```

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
  --format csv
```

**Options:**
- `--input-dir`: (Required) Input directory with raw JSON files
- `--warehouse-dir`: Warehouse directory (default: ./warehouse)
- `--format`: Warehouse format: csv, jsonl, parquet (default: csv)
- `--category`: Filter by session categories (can specify multiple)
- `--overwrite`: Overwrite existing date partitions (default: append with deduplication)
- `--verbose, -v`: Enable verbose logging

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
