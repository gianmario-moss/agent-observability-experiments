# Telemetry Analyzer Examples

This directory contains example automation scripts for telemetry data collection and reporting.

## 📚 Documentation

All documentation has been consolidated into the main README.

**See:** [Automation & Scheduling section in main README](../README.md#automation--scheduling)

The main README includes:
- 🔧 **Configuration** - Environment variables and `.env` file setup
- 📜 **Automation Scripts** - `daily_download.py`, `weekly_report.py`, `monthly_report.py`
- 🔀 **CLI vs Python API** - When to use each approach
- ⏰ **Cross-Platform Scheduling** - cron, Task Scheduler, Kubernetes, GitHub Actions
- 🔔 **Notifications** - Slack webhook integration
- 🛠️ **Troubleshooting** - Common issues and solutions

## Quick Start

### 1. Configure environment

Create `.env` file with your Google Cloud credentials:
```bash
# .env
GOOGLE_CLOUD_PROJECT=vanta-staging
GOOGLE_CLOUD_LOCATION=europe-west3
AGENT_ID=1234567890123456789
```

**Note:** Local paths like warehouse and reports directories are specified in CLI commands, not in `.env`

### 2. Run automation scripts

```bash
# Daily download (run at 2 AM daily)
python examples/daily_download.py

# Weekly report (run on Monday at 9 AM)
python examples/weekly_report.py

# Monthly report (run on 1st at 10 AM)
python examples/monthly_report.py

# Custom analysis
python examples/example_warehouse_analysis.py
```

### 3. Schedule jobs

See the [Cross-Platform Scheduling](../README.md#cross-platform-scheduling) section in the main README for:
- Linux/macOS cron configuration
- Windows Task Scheduler setup
- Kubernetes CronJob manifests
- GitHub Actions workflows

## Scripts in This Directory

| Script | Purpose | Schedule |
|--------|---------|----------|
| `daily_download.py` | Download yesterday's data | Daily at 2 AM |
| `weekly_report.py` | Generate weekly report | Monday at 9 AM |
| `monthly_report.py` | Generate monthly report | 1st of month at 10 AM |
| `example_warehouse_analysis.py` | Python API examples | On-demand |

For complete documentation of each script, see the [main README](../README.md#automation-scripts).
