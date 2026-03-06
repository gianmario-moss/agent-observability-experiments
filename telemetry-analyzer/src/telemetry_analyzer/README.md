# Telemetry Analyzer

A Python package for analyzing telemetry data from Google Vertex AI Reasoning Engines (agents).

## Features

- Fetch sessions and events from Vertex AI REST API
- Filter sessions by category, date range, and user
- Calculate comprehensive metrics:
  - **Usage metrics**: session counts, user activity, tool usage
  - **Quality metrics**: completion rates, error rates, conversation health
  - **Performance metrics**: response times, token usage, cost estimates
  - **Content metrics**: message patterns, keyword extraction, topics
- Generate visualizations (matplotlib/seaborn charts)
- Export results to:
  - Jupyter notebooks with embedded analysis
  - JSON files with structured metrics

## Installation

```bash
# Install with analysis dependencies
uv pip install -e .[analysis]

# Or with pip
pip install -e .[analysis]
```

## Quick Start

### Command Line

```bash
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-01 \
  --end-date 2026-02-28 \
  --category slack \
  --output-dir ./analysis_output
```

This will:
1. Fetch all sessions from Vertex AI
2. Filter to Slack sessions in the date range
3. Calculate all metrics
4. Generate visualizations
5. Create a Jupyter notebook report
6. Export metrics to JSON

### Python API

```python
from datetime import datetime
from telemetry_analyzer import AnalysisConfig
from telemetry_analyzer.client import VertexAIClient
from telemetry_analyzer.metrics import UsageMetrics, QualityMetrics

# Configure analysis
config = AnalysisConfig(
    project_id="vanta-staging",
    location="europe-west3",
    agent_id="4894251710672797696",
    start_date=datetime(2026, 2, 1),
    end_date=datetime(2026, 2, 28),
    categories=["slack"],
)

# Fetch sessions
client = VertexAIClient(
    config.project_id,
    config.location,
    config.agent_id,
)
sessions = client.fetch_sessions()

# Calculate metrics
usage = UsageMetrics()
usage_metrics = usage.calculate(sessions)

quality = QualityMetrics()
quality_metrics = quality.calculate(sessions)

print(f"Total sessions: {usage_metrics['sessions']['total']}")
print(f"Completion rate: {quality_metrics['success_rate']['completion_rate']:.1%}")
```

## CLI Commands

### `telemetry-analyze analyze`

Run full analysis pipeline.

**Required Options:**
- `--project-id`: GCP project ID
- `--location`: GCP location (e.g., `europe-west3`)
- `--agent-id`: Reasoning Engine ID
- `--start-date`: Start date (YYYY-MM-DD)
- `--end-date`: End date (YYYY-MM-DD)

**Optional Flags:**
- `--category`: Session categories to include (default: `slack`)
- `--output-dir`: Output directory (default: `./analysis_output`)
- `--notebook-name`: Notebook filename (default: `telemetry_report.ipynb`)
- `--no-performance`: Skip performance metrics
- `--no-quality`: Skip quality metrics
- `--no-usage`: Skip usage metrics
- `--no-content`: Skip content analysis
- `--verbose`: Enable verbose logging

**Example:**

```bash
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-01 \
  --end-date 2026-02-28 \
  --category slack \
  --no-content \
  --verbose
```

## Package Structure

```
telemetry_analyzer/
├── __init__.py          # Package exports
├── cli.py               # CLI interface
├── config.py            # Configuration models
├── client/              # API clients
│   └── vertex_ai.py     # Vertex AI REST client
├── models/              # Data models
│   ├── session.py       # Session model
│   └── event.py         # Event model
├── filters/             # Session filters
│   ├── category.py      # Category filter
│   ├── date_range.py    # Date range filter
│   └── user.py          # User filter
├── metrics/             # Metric calculators
│   ├── usage.py         # Usage metrics
│   ├── quality.py       # Quality metrics
│   ├── performance.py   # Performance metrics
│   └── content.py       # Content metrics
├── visualization/       # Chart generation
│   └── charts.py        # Chart generators
├── reporting/           # Report generation
│   ├── notebook.py      # Jupyter notebook generator
│   └── json_exporter.py # JSON exporter
└── utils/               # Utilities
    ├── time.py          # Time utilities
    └── text.py          # Text utilities
```

## Metrics Reference

### Usage Metrics

- **Sessions**: Total count, by category, by date, with/without events
- **Users**: Unique users, sessions per user, most active users
- **Tools**: Total calls, unique tools, usage rate, top tools

### Quality Metrics

- **Success Rate**: Completion rate, empty sessions
- **Errors**: Error detection, error rate, sample error messages
- **Conversation Health**: Mean turns, single-turn rate, abandoned rate
- **Message Patterns**: User/agent ratio, automation rate

### Performance Metrics

- **Latency**: Mean, median, P95, P99 response times
- **Tokens**: Estimated input/output tokens (based on character count)
- **Cost**: Estimated costs based on Gemini 2.5 Flash pricing
- **Throughput**: Sessions per day, events per session

### Content Metrics

- **Messages**: Count, average length, length distribution
- **Patterns**: Greeting rate, question rate
- **Keywords**: Unique keywords, top keywords
- **Topics**: Simplified topic extraction

## Output Files

### Jupyter Notebook

Generated notebook includes:

1. **Executive Summary**: Key metrics at a glance
2. **Performance Metrics**: Response times, tokens, costs
3. **Quality Metrics**: Success rates, conversation health
4. **Usage Metrics**: Session statistics, user activity, tool usage
5. **Content Analysis**: Message patterns, keywords, topics
6. **Data Exploration**: Interactive cells for custom analysis
7. **Appendix**: Full metrics JSON

**Open with:**
```bash
jupyter notebook ./analysis_output/telemetry_report.ipynb
```

### Metrics JSON

Structured metrics export in JSON format:

```json
{
  "metadata": {
    "generated_at": "2026-03-03T10:00:00Z",
    "version": "1.0",
    "generator": "telemetry-analyzer"
  },
  "metrics": {
    "usage": { ... },
    "quality": { ... },
    "performance": { ... },
    "content": { ... }
  }
}
```

## Development

### Run Tests

```bash
python test_telemetry_analyzer.py
```

### Type Checking

```bash
mypy src/telemetry_analyzer
```

### Code Formatting

```bash
black src/telemetry_analyzer
ruff check src/telemetry_analyzer
```

## Authentication

The package uses Google Cloud default credentials. Make sure you're authenticated:

```bash
gcloud auth application-default login
```

Or set the `GOOGLE_APPLICATION_CREDENTIALS` environment variable:

```bash
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

## Migration from Old Scripts

**Old workflow:**
```bash
# Step 1: Download
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --filter slack \
  --output slack_sessions.json

# Step 2: Analyze
python scripts/analyze_sessions.py slack_sessions.json

# Step 3: EDA
python scripts/eda_slack_sessions.py
```

**New workflow:**
```bash
# All-in-one command
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-01 \
  --end-date 2026-02-28 \
  --category slack
```

## Limitations

- Token counts are estimated based on character length (1 token ≈ 4 characters)
- Cost estimates use Gemini 2.5 Flash pricing
- Topic modeling is simplified (keyword-based, not LDA)
- Error detection uses basic keyword matching

For production use, consider integrating with actual token usage from the API and more sophisticated NLP models.

## License

MIT
