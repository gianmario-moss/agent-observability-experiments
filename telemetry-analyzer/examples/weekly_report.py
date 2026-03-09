#!/usr/bin/env python3
"""
Weekly job: TRANSFORM - Calculate metrics and generate report for the past week
Schedule: Run weekly on Monday at 9 AM
Cron: 0 9 * * 1 /path/to/venv/bin/python /path/to/weekly_report.py
"""

import logging
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


def get_last_week_range():
    """Calculate last week's Monday-Sunday date range."""
    today = datetime.now()
    # Get the current weekday (0 = Monday, 6 = Sunday)
    days_since_monday = today.weekday()
    # Go back to last Monday (7 days before this week's Monday)
    last_monday = today - timedelta(days=days_since_monday + 7)
    # Last Sunday is 6 days after last Monday
    last_sunday = last_monday + timedelta(days=6)

    return last_monday.date(), last_sunday.date()


def run_command(cmd: list[str], description: str) -> bool:
    """Run a shell command and return success status."""
    logger.info(f"\n{description}...")
    logger.info(f"Command: {' '.join(cmd)}")
    logger.info("")

    result = subprocess.run(cmd, capture_output=False)

    if result.returncode == 0:
        logger.info(f"\n✓ {description} completed successfully")
        return True
    else:
        logger.error(f"\n✗ {description} failed with exit code {result.returncode}")
        return False


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    # Configuration from environment
    warehouse_dir = os.getenv("WAREHOUSE_DIR", "/data/warehouse")
    reports_dir = os.getenv("REPORTS_DIR", "/data/reports")
    warehouse_format = os.getenv("WAREHOUSE_FORMAT", "csv")

    # Calculate date range
    start_date, end_date = get_last_week_range()

    # Create week identifier (ISO week format: YYYY-Www)
    week_id = start_date.strftime("%Y-W%V")

    logger.info("=" * 60)
    logger.info(f"WEEKLY REPORT: Generating report for week {week_id}")
    logger.info("=" * 60)
    logger.info(f"Date range: {start_date} to {end_date}")
    logger.info(f"Warehouse: {warehouse_dir}")
    logger.info("")

    # Create output directory
    week_reports_dir = Path(reports_dir) / week_id
    week_reports_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Output: {week_reports_dir}")
    logger.info("")

    # Step 1: Calculate metrics from warehouse
    metrics_file = week_reports_dir / "metrics.json"

    success = run_command(
        [
            "uv", "run", "telemetry-analyzer", "calculate-metrics",
            "--warehouse-dir", warehouse_dir,
            "--start-date", str(start_date),
            "--end-date", str(end_date),
            "--format", warehouse_format,
            "--output", str(metrics_file),
            "--verbose",
        ],
        "Step 1: Calculating metrics"
    )

    if not success:
        sys.exit(1)

    logger.info("")
    logger.info(f"✓ Metrics calculated: {metrics_file}")
    logger.info("")

    # Step 2: Generate report
    success = run_command(
        [
            "uv", "run", "telemetry-analyzer", "generate-report",
            "--metrics", str(metrics_file),
            "--warehouse-dir", warehouse_dir,
            "--start-date", str(start_date),
            "--end-date", str(end_date),
            "--output-dir", str(week_reports_dir),
            "--format", "both",
            "--verbose",
        ],
        "Step 2: Generating report"
    )

    if not success:
        sys.exit(1)

    # Summary
    logger.info("")
    logger.info("=" * 60)
    logger.info("✓ Weekly report completed successfully")
    logger.info("=" * 60)
    logger.info(f"Week: {week_id} ({start_date} to {end_date})")
    logger.info(f"Reports: {week_reports_dir}")
    logger.info("  - metrics.json")
    logger.info("  - analysis_report.ipynb")
    logger.info("")

    # Optional: Upload report to cloud storage
    # bucket = os.getenv("REPORTS_BUCKET", "gs://your-bucket/reports")
    # subprocess.run([
    #     "gsutil", "-m", "cp", "-r",
    #     str(week_reports_dir),
    #     f"{bucket}/{week_id}/"
    # ])

    # Optional: Convert notebook to HTML and send notification
    notebook_file = week_reports_dir / "analysis_report.ipynb"
    if notebook_file.exists():
        logger.info("Converting notebook to HTML...")
        html_file = week_reports_dir / "analysis_report.html"
        result = subprocess.run(
            [
                "jupyter", "nbconvert",
                "--to", "html",
                "--output", str(html_file),
                str(notebook_file)
            ],
            capture_output=True
        )

        if result.returncode == 0:
            logger.info(f"✓ HTML report: {html_file}")

            # Optional: Send report link via Slack
            # report_url = f"https://your-domain.com/reports/{week_id}/analysis_report.html"
            # send_slack_notification(week_id, str(start_date), str(end_date), report_url)

    logger.info("\nNext steps:")
    logger.info(f"  jupyter notebook {notebook_file}")


def send_slack_notification(week_id: str, start_date: str, end_date: str, report_url: str):
    """Send Slack notification with report link."""
    import requests

    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return

    payload = {
        "text": f"📊 Weekly Telemetry Report Ready",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Week {week_id} Report*\n"
                            f"{start_date} to {end_date}\n"
                            f"<{report_url}|View Report>"
                }
            }
        ]
    }

    requests.post(webhook_url, json=payload)


if __name__ == "__main__":
    main()
