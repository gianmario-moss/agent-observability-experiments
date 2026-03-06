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
uv run telemetry-analyze --help
```

### Using pip

```bash
# Install in development mode
pip install -e .

# Or install with optional dependencies
pip install -e ".[dev,parquet]"
```

## Quick Start

### 1. Configure Environment

Create a `.env` file or set environment variables:

```bash
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
AGENT_ID=your-agent-id
```

### 2. Download Data into Date-Partitioned Warehouse

Download sessions and store directly in date-partitioned warehouse:

```bash
uv run telemetry-analyzer download \
  --project-id your-project-id \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --warehouse-dir ./warehouse \
  --format csv
```

This creates date-partitioned storage:

```
warehouse/
├── 2026-03-01/
│   ├── fact_sessions.csv        # One row per session
│   ├── fact_events.csv          # One row per event
│   ├── fact_tool_calls.csv      # One row per tool call
│   ├── fact_hourly_metrics.csv  # Aggregated by hour
│   └── sessions.json.gz         # Original Session objects
├── 2026-03-02/
├── 2026-03-03/
└── ...
```

### 3. Calculate Metrics Over Date Range

Calculate metrics by aggregating over any date range in the warehouse:

```bash
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output metrics.json
```

### 4. Generate Report from Metrics

Generate report directly from metrics file (1:1 mapping):

```bash
uv run telemetry-analyzer generate-report \
  --metrics metrics.json \
  --warehouse-dir ./warehouse \
  --start-date 2026-03-01 \
  --end-date 2026-03-07 \
  --output-dir ./reports
```

## Automation Patterns

### Daily Download Job

Download yesterday's data every day and store in warehouse:

```bash
# examples/daily_download.sh
# Cron: 0 2 * * * /path/to/daily_download.sh

YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)

uv run telemetry-analyzer download \
  --project-id your-project-id \
  --location us-central1 \
  --agent-id YOUR_AGENT_ID \
  --start-date $YESTERDAY \
  --end-date $YESTERDAY \
  --warehouse-dir /data/warehouse \
  --format csv \
  --overwrite  # Overwrite if re-running for same date
```

**Result:** Each day, a new directory is created in the warehouse:
- `warehouse/2026-03-01/` (Monday)
- `warehouse/2026-03-02/` (Tuesday)
- `warehouse/2026-03-03/` (Wednesday)
- ...

### Weekly Reporting Job

Calculate metrics and generate report for the past week:

```bash
# examples/weekly_report.sh
# Cron: 0 9 * * 1 /path/to/weekly_report.sh  # Monday 9 AM

LAST_MONDAY=$(date -d "last monday -7 days" +%Y-%m-%d)
LAST_SUNDAY=$(date -d "last monday -1 day" +%Y-%m-%d)

# Calculate metrics over the week
uv run telemetry-analyzer calculate-metrics \
  --warehouse-dir /data/warehouse \
  --start-date $LAST_MONDAY \
  --end-date $LAST_SUNDAY \
  --output /data/reports/week-$(date +%V)/metrics.json

# Generate report from metrics
uv run telemetry-analyzer generate-report \
  --metrics /data/reports/week-$(date +%V)/metrics.json \
  --warehouse-dir /data/warehouse \
  --start-date $LAST_MONDAY \
  --end-date $LAST_SUNDAY \
  --output-dir /data/reports/week-$(date +%V)
```

**Result:** Weekly reports aggregate all daily data:
- Week 1: Aggregates `warehouse/2026-02-24/` through `warehouse/2026-03-01/`
- Week 2: Aggregates `warehouse/2026-03-02/` through `warehouse/2026-03-08/`
- ...

### Monthly Reporting Job

Generate comprehensive monthly report:

```bash
# examples/monthly_report.py
# Cron: 0 10 1 * * /path/to/monthly_report.py  # 1st of month, 10 AM

# Calculates last month's date range and generates report
python examples/monthly_report.py
```

**Result:** Monthly reports aggregate entire month of daily data:
- Month 2026-02: Aggregates all days from `2026-02-01/` to `2026-02-29/`
- Month 2026-03: Aggregates all days from `2026-03-01/` to `2026-03-31/`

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

# Run full pipeline (all-in-one)
uv run telemetry-analyzer analyze --help
```

### Command: download

Download sessions from Vertex AI and save to JSON.

```bash
uv run telemetry-analyzer download \
  --project-id PROJECT_ID \
  --location LOCATION \
  --agent-id AGENT_ID \
  --start-date YYYY-MM-DD \
  --end-date YYYY-MM-DD \
  --output sessions.json
```

**Options:**
- `--project-id`: (Required) Google Cloud project ID
- `--location`: (Required) GCP location (e.g., us-central1)
- `--agent-id`: (Required) Vertex AI agent ID
- `--start-date`: (Required) Start date (YYYY-MM-DD)
- `--end-date`: (Required) End date (YYYY-MM-DD)
- `--output`: Output JSON file (default: sessions.json)
- `--verbose, -v`: Enable verbose logging

### Command: transform

Transform sessions to date-partitioned warehouse format.

```bash
uv run telemetry-analyzer transform \
  --input sessions.json \
  --warehouse-dir ./warehouse \
  --format csv \
  --append
```

**Options:**
- `--input`: (Required) Input sessions JSON file
- `--warehouse-dir`: (Required) Warehouse directory
- `--format`: Warehouse format: csv, jsonl, parquet (default: csv)
- `--category`: Filter by category (can specify multiple)
- `--append`: Append to existing warehouse (deduplicates)
- `--verbose, -v`: Enable verbose logging

### Command: calculate-metrics

Calculate metrics from warehouse data (no API calls).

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

### Command: analyze

Run complete pipeline (all-in-one).

```bash
# Fetch from API and analyze
uv run telemetry-analyzer analyze \
  --project-id PROJECT_ID \
  --location LOCATION \
  --agent-id AGENT_ID \
  --start-date YYYY-MM-DD \
  --end-date YYYY-MM-DD \
  --warehouse-dir ./warehouse \
  --output-dir ./reports

# Analyze from warehouse (no API calls)
uv run telemetry-analyzer analyze \
  --use-warehouse \
  --warehouse-dir ./warehouse \
  --start-date YYYY-MM-DD \
  --end-date YYYY-MM-DD \
  --output-dir ./reports
```

**Options:**
- `--project-id`: Google Cloud project ID (required if not --use-warehouse)
- `--location`: GCP location (required if not --use-warehouse)
- `--agent-id`: Vertex AI agent ID (required if not --use-warehouse)
- `--start-date`: (Required) Start date (YYYY-MM-DD)
- `--end-date`: (Required) End date (YYYY-MM-DD)
- `--warehouse-dir`: Warehouse directory
- `--use-warehouse`: Analyze from warehouse only (skip API)
- `--warehouse-format`: Warehouse format (default: csv)
- `--output-dir`: Output directory (default: ./analysis_output)
- `--category`: Session categories (default: slack)
- `--no-usage/--no-performance/--no-quality/--no-content`: Skip metrics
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
