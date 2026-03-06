"""Test script for warehouse export functionality."""

import json
import logging
from pathlib import Path
from datetime import datetime

from src.telemetry_analyzer.models.session import Session, SessionCategory
from src.telemetry_analyzer.models.event import Event, FunctionCall
from src.telemetry_analyzer.reporting.warehouse_exporter import WarehouseExporter

logger = logging.getLogger(__name__)


def load_test_sessions() -> list[Session]:
    """Load test sessions from saved JSON file."""
    test_file = Path("slack_sessions.json")

    if not test_file.exists():
        logger.error(f"Error: {test_file} not found")
        logger.error("Please run the download script first to get test data")
        return []

    with open(test_file, "r") as f:
        sessions_data = json.load(f)

    sessions = []
    for session_dict in sessions_data:
        # Parse events
        events = []
        for event_dict in session_dict.get("events", []):
            # Parse function calls
            function_calls = []
            for fc_dict in event_dict.get("function_calls", []):
                function_calls.append(FunctionCall(**fc_dict))

            # Parse timestamp - handle both formats
            timestamp_str = event_dict.get("timestamp", "")
            if timestamp_str.endswith("Z"):
                timestamp_str = timestamp_str[:-1] + "+00:00"
            timestamp = datetime.fromisoformat(timestamp_str)

            events.append(Event(
                id=event_dict.get("event_id", event_dict.get("id")),
                timestamp=timestamp,
                author=event_dict["author"],
                text=event_dict["text"],
                function_calls=function_calls,
                invocation_id=event_dict.get("invocation_id"),
            ))

        # Parse session
        created_time_str = session_dict.get("created_time", "")
        if created_time_str.endswith("Z"):
            created_time_str = created_time_str[:-1] + "+00:00"
        created_time = datetime.fromisoformat(created_time_str)

        updated_time = None
        if session_dict.get("updated_time"):
            updated_time_str = session_dict["updated_time"]
            if updated_time_str.endswith("Z"):
                updated_time_str = updated_time_str[:-1] + "+00:00"
            updated_time = datetime.fromisoformat(updated_time_str)

        # Extract user_id from metadata or use session_id
        user_id = session_dict.get("user_id", session_dict.get("session_short_id", "unknown"))
        org_id = session_dict.get("organisation_id")
        slack_user_id = session_dict.get("slack_user_id")

        sessions.append(Session(
            id=session_dict.get("session_id", session_dict.get("id")),
            short_id=session_dict.get("session_short_id", session_dict.get("short_id")),
            created_time=created_time,
            updated_time=updated_time,
            category=SessionCategory(session_dict["category"]),
            user_id=user_id,
            organisation_id=org_id,
            slack_user_id=slack_user_id,
            events=events,
        ))

    return sessions


def test_warehouse_export():
    """Test warehouse export with real data."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    logger.info("Loading test sessions...")
    sessions = load_test_sessions()

    if not sessions:
        logger.info("No sessions loaded. Exiting.")
        return

    logger.info(f"Loaded {len(sessions)} sessions")
    logger.info(f"Total events: {sum(s.event_count for s in sessions)}")
    logger.info(f"Total tool calls: {sum(s.function_call_count for s in sessions)}")

    # Test CSV export
    logger.info("\nTesting CSV export...")
    output_dir = Path("./test_warehouse_output")
    exporter = WarehouseExporter(output_dir)

    exported_files = exporter.export(sessions, format="csv")

    logger.info(f"\nExported {len(exported_files)} fact tables:")
    for table_name, file_path in exported_files.items():
        logger.info(f"  - {table_name}: {file_path}")

        # Count rows
        with open(file_path, "r") as f:
            row_count = sum(1 for line in f) - 1  # Subtract header
        logger.info(f"    Rows: {row_count}")

    # Validate row counts
    logger.info("\nValidating row counts...")

    # Sessions should match input
    with open(exported_files["fact_sessions"], "r") as f:
        session_rows = sum(1 for line in f) - 1
    assert session_rows == len(sessions), f"Expected {len(sessions)} session rows, got {session_rows}"
    logger.info(f"  ✓ fact_sessions: {session_rows} rows (matches {len(sessions)} sessions)")

    # Events should match total event count
    expected_events = sum(s.event_count for s in sessions)
    with open(exported_files["fact_events"], "r") as f:
        event_rows = sum(1 for line in f) - 1
    assert event_rows == expected_events, f"Expected {expected_events} event rows, got {event_rows}"
    logger.info(f"  ✓ fact_events: {event_rows} rows (matches {expected_events} events)")

    # Tool calls should match total function call count
    expected_tools = sum(s.function_call_count for s in sessions)
    with open(exported_files["fact_tool_calls"], "r") as f:
        tool_rows = sum(1 for line in f) - 1
    assert tool_rows == expected_tools, f"Expected {expected_tools} tool call rows, got {tool_rows}"
    logger.info(f"  ✓ fact_tool_calls: {tool_rows} rows (matches {expected_tools} tool calls)")

    # Hourly metrics should have at least 1 row
    with open(exported_files["fact_hourly_metrics"], "r") as f:
        hourly_rows = sum(1 for line in f) - 1
    assert hourly_rows > 0, "Expected at least 1 hourly metric row"
    logger.info(f"  ✓ fact_hourly_metrics: {hourly_rows} rows")

    logger.info("\n✅ All validation checks passed!")
    logger.info(f"\nOutput directory: {output_dir}")
    logger.info("\nNext steps:")
    logger.info("  # Load into DuckDB")
    logger.info(f"  duckdb -c \"SELECT * FROM '{exported_files['fact_sessions']}' LIMIT 5\"")
    logger.info("\n  # Load into pandas")
    logger.info(f"  import pandas as pd")
    logger.info(f"  df = pd.read_csv('{exported_files['fact_sessions']}')")
    logger.info(f"  print(df.head())")


if __name__ == "__main__":
    test_warehouse_export()
