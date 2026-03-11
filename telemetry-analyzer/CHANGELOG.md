# Changelog

All notable changes to the Telemetry Analyzer project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-03-04

### Added
- Initial release of standalone telemetry-analyzer package
- **Date-Partitioned Warehouse**: Direct storage into date partitions from download
- **Simplified Pipeline**: Three core commands optimized for automation
  - `download`: Download from Vertex AI → Date-partitioned warehouse (direct)
  - `calculate-metrics`: Aggregate metrics over any date range
  - `generate-report`: Generate report from metrics (1:1 mapping)
- **Automation Scripts**: Ready-to-use Python automation examples (cross-platform)
  - `examples/daily_download.py`: Daily data collection
  - `examples/weekly_report.py`: Weekly aggregation and reporting
  - `examples/monthly_report.py`: Monthly comprehensive reports
  - `examples/README.md`: Complete automation guide with scheduling examples
- **Overwrite Support**: `--overwrite` flag for safe re-runs of same date
- **Flexible Aggregation**: Calculate metrics over any date range in warehouse
- Support for multiple formats: CSV, JSONL, Parquet
- Session, event, and tool call fact tables
- Hourly metrics aggregation
- Filtering by category, date range, and duration
- DataFrame-based analytics
- Visualization and reporting capabilities
- Incremental data append with automatic deduplication
- Python API for custom analysis
- Comprehensive test suite
- Documentation: Comprehensive README with Quick Start guide, AUTOMATION guide

### Changed
- **CLI Command Name**: `telemetry-analyze` → `telemetry-analyzer` (matches package name)
- **Download Command**: Now stores directly into date-partitioned warehouse (no intermediate JSON)
- **Architecture**: Simplified from 5 commands to 3 core commands
- **Data Flow**: Streamlined for automation (daily download → periodic reporting)
- **Documentation**: Rewritten to focus on automation patterns

### Removed
- **transform Command**: Functionality merged into `download` command
- **analyze Command**: Removed all-in-one command; use modular pipeline for production
- **Intermediate Files**: No more sessions.json; direct warehouse storage
- **Default Date Ranges**: All commands require explicit date range parameters

### Dependencies
- google-cloud-aiplatform >= 1.110.0
- pandas >= 2.0.0
- pydantic >= 2.0.0
- click >= 8.1.0
- matplotlib >= 3.7.0
- seaborn >= 0.12.0
- And more (see pyproject.toml)

## [0.2.0] - 2026-03-11

### Added
- **Template-Based Report Generation**: Jupyter notebook template for analysis reports
  - `src/telemetry_analyzer/templates/analysis_report.ipynb` - Reusable template with placeholder cells
  - Template includes sections for metrics visualization, data exploration, and custom analysis
  - Users can customize template and add their own analysis cells
- **Timestamped Report Naming**: Reports now match metrics file timestamps
  - Format: `{timestamp}.ipynb` (e.g., `2026-03-10T08-31-28Z.ipynb`)
  - Consistent naming between metrics and reports

### Changed
- **generate-report Command**: Switched from programmatic notebook generation to template copying
  - Now copies `templates/analysis_report.ipynb` instead of using NotebookGenerator
  - Simpler, faster report generation with consistent structure
  - Users can modify template for custom analysis workflows
- **Simplified Dependencies**: Removed Makefile in favor of direct `uv` commands
  - No broken tool dependencies (black, flake8, mypy)
  - Less maintenance overhead
  - Clearer command documentation

### Removed
- **Makefile**: Removed in favor of direct `uv` commands
  - Users run commands directly: `uv run pytest`, `uv build`, etc.
  - Eliminates broken lint/format targets that referenced missing tools

### Developer Notes
- NotebookGenerator class retained for potential future programmatic use cases
- Template approach allows users to customize analysis without code changes

## [Unreleased]

### Planned
- BigQuery export integration
- Streaming data ingestion
- Real-time dashboard
- Advanced anomaly detection
- Cost analysis and optimization recommendations
