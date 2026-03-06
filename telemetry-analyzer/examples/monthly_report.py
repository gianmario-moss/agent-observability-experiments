#!/usr/bin/env python3
"""
Monthly report: Aggregate metrics across entire month
Schedule: Run on 1st of each month at 10 AM
Cron: 0 10 1 * * /path/to/venv/bin/python /path/to/monthly_report.py
"""

import logging
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


def get_last_month_range():
    """Calculate first and last day of previous month."""
    today = datetime.now()
    first_of_this_month = today.replace(day=1)
    last_of_last_month = first_of_this_month - timedelta(days=1)
    first_of_last_month = last_of_last_month.replace(day=1)

    return first_of_last_month.date(), last_of_last_month.date()


def run_command(cmd: list[str], description: str) -> bool:
    """Run a shell command and return success status."""
    logger.info(f"\n{'='*60}")
    logger.info(f"{description}")
    logger.info(f"{'='*60}")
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
    start_date, end_date = get_last_month_range()
    month_id = start_date.strftime("%Y-%m")

    logger.info("="*60)
    logger.info("MONTHLY REPORT: Generating report for " + month_id)
    logger.info("="*60)
    logger.info(f"Date range: {start_date} to {end_date}")
    logger.info(f"Warehouse: {warehouse_dir}")
    logger.info("")

    # Create output directory
    month_reports_dir = Path(reports_dir) / month_id
    month_reports_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Calculate metrics
    metrics_file = month_reports_dir / "metrics.json"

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
        "Step 1: Calculate monthly metrics"
    )

    if not success:
        sys.exit(1)

    # Step 2: Generate report
    success = run_command(
        [
            "uv", "run", "telemetry-analyzer", "generate-report",
            "--metrics", str(metrics_file),
            "--warehouse-dir", warehouse_dir,
            "--start-date", str(start_date),
            "--end-date", str(end_date),
            "--output-dir", str(month_reports_dir),
            "--format", "both",
            "--verbose",
        ],
        "Step 2: Generate monthly report"
    )

    if not success:
        sys.exit(1)

    # Summary
    logger.info("\n" + "="*60)
    logger.info("✓ Monthly report completed successfully")
    logger.info("="*60)
    logger.info(f"Month: {month_id} ({start_date} to {end_date})")
    logger.info(f"Reports: {month_reports_dir}")
    logger.info("  - metrics.json")
    logger.info("  - analysis_report.ipynb")
    logger.info()

    # Optional: Convert notebook to HTML
    notebook_file = month_reports_dir / "analysis_report.ipynb"
    html_file = month_reports_dir / "analysis_report.html"

    if notebook_file.exists():
        logger.info("Converting notebook to HTML...")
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

            # Optional: Upload to cloud storage
            # bucket = os.getenv("REPORTS_BUCKET", "gs://your-bucket/reports")
            # subprocess.run([
            #     "gsutil", "-m", "cp", "-r",
            #     str(month_reports_dir),
            #     f"{bucket}/{month_id}/"
            # ])

            # Optional: Send notification with link
            # report_url = f"https://your-domain.com/reports/{month_id}/analysis_report.html"
            # send_slack_notification(month_id, str(start_date), str(end_date), report_url)

    logger.info("\nNext steps:")
    logger.info(f"  jupyter notebook {notebook_file}")


def send_slack_notification(month_id: str, start_date: str, end_date: str, report_url: str):
    """Send Slack notification with report link."""
    import requests

    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return

    payload = {
        "text": f"📊 Monthly Telemetry Report Ready: {month_id}",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Monthly Report: {month_id}*\n"
                            f"{start_date} to {end_date}\n"
                            f"<{report_url}|View Report>"
                }
            }
        ]
    }

    requests.post(webhook_url, json=payload)


if __name__ == "__main__":
    main()
