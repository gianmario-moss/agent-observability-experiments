#!/usr/bin/env python3
"""
Daily ELT job: Extract-Load for yesterday's telemetry data
Schedule: Run daily at 2 AM (after all sessions from previous day are complete)
Cron: 0 2 * * * /path/to/venv/bin/python /path/to/daily_download.py
"""

import logging
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


def run_command(cmd: list[str], description: str) -> bool:
    """Run a shell command and return success status."""
    logger.info(f"\n{description}...")
    logger.info(f"Command: {' '.join(cmd)}")
    logger.info("")

    result = subprocess.run(cmd, capture_output=False)

    if result.returncode == 0:
        logger.info(f"✓ {description} completed successfully")
        return True
    else:
        logger.error(f"✗ {description} failed with exit code {result.returncode}")
        return False


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    # Configuration from environment
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "europe-west3")
    agent_id = os.getenv("AGENT_ID")
    raw_data_dir = os.getenv("RAW_DATA_DIR", "/data/raw_data")
    warehouse_dir = os.getenv("WAREHOUSE_DIR", "/data/warehouse")
    warehouse_format = os.getenv("WAREHOUSE_FORMAT", "csv")

    # Validate required environment variables
    if not project_id:
        logger.error("Error: GOOGLE_CLOUD_PROJECT environment variable is required")
        sys.exit(1)
    if not agent_id:
        logger.error("Error: AGENT_ID environment variable is required")
        sys.exit(1)

    # Calculate yesterday's date (cross-platform)
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    logger.info("=" * 60)
    logger.info(f"DAILY ELT: Extract-Load for {yesterday}")
    logger.info("=" * 60)
    logger.info(f"Project: {project_id}")
    logger.info(f"Location: {location}")
    logger.info(f"Agent: {agent_id}")
    logger.info(f"Raw data: {raw_data_dir}")
    logger.info(f"Warehouse: {warehouse_dir}")
    logger.info("")

    # Step 1: EXTRACT - Download raw data from Vertex AI
    success = run_command(
        [
            "uv", "run", "telemetry-analyzer", "download",
            "--project-id", project_id,
            "--location", location,
            "--agent-id", agent_id,
            "--start-date", yesterday,
            "--end-date", yesterday,
            "--output-dir", raw_data_dir,
            "--verbose",
        ],
        "Step 1: EXTRACT - Downloading raw data from Vertex AI"
    )

    if not success:
        # Optional: Send alert
        # send_alert(f"✗ Extract FAILED for {yesterday}")
        sys.exit(1)

    logger.info("")

    # Step 2: LOAD - Transform raw JSON to warehouse tables
    success = run_command(
        [
            "uv", "run", "telemetry-analyzer", "transform",
            "--input-dir", raw_data_dir,
            "--warehouse-dir", warehouse_dir,
            "--format", warehouse_format,
            "--overwrite",
            "--verbose",
        ],
        "Step 2: LOAD - Transforming to warehouse tables"
    )

    if not success:
        # Optional: Send alert
        # send_alert(f"✗ Load FAILED for {yesterday}")
        sys.exit(1)

    # Summary
    logger.info("")
    logger.info("=" * 60)
    logger.info("✓ Daily ELT completed successfully")
    logger.info("=" * 60)
    logger.info(f"Date: {yesterday}")
    logger.info(f"Raw data: {raw_data_dir}/{yesterday}.json")
    logger.info(f"Warehouse: {warehouse_dir}/{yesterday}/")
    logger.info("")

    # Optional: Clean up raw data after successful load (save disk space)
    # raw_file = Path(raw_data_dir) / f"{yesterday}.json"
    # if raw_file.exists():
    #     raw_file.unlink()
    #     logger.info(f"Cleaned up raw data: {raw_file}")

    # Optional: Send success notification
    # send_alert(f"✓ Telemetry ELT completed for {yesterday}")


def send_alert(message: str):
    """Send notification to Slack or other alerting system."""
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return

    import requests
    payload = {"text": message}
    requests.post(webhook_url, json=payload)


if __name__ == "__main__":
    main()
