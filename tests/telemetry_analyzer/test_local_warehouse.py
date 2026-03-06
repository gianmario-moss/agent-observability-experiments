"""Tests for local warehouse functionality."""

import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from telemetry_analyzer.models.event import Event, FunctionCall
from telemetry_analyzer.models.session import Session, SessionCategory
from telemetry_analyzer.warehouse import LocalWarehouse, WarehouseTables


def create_test_session(session_id: str, date: datetime, category: SessionCategory = SessionCategory.SLACK) -> Session:
    """Create a test session with events."""
    events = [
        Event(
            id=f"{session_id}_event_1",
            timestamp=date,
            author="user",
            text="Hello, how can I help?",
            function_calls=[],
        ),
        Event(
            id=f"{session_id}_event_2",
            timestamp=date + timedelta(seconds=5),
            author="agent",
            text="I can help you with many things.",
            function_calls=[
                FunctionCall(
                    name="get_help",
                    arguments={"topic": "general"},
                    result={"status": "success"},
                )
            ],
        ),
    ]

    return Session(
        id=session_id,
        short_id=session_id[-8:],
        created_time=date,
        updated_time=date + timedelta(seconds=10),
        category=category,
        user_id="user_123",
        organisation_id="org_456",
        slack_user_id="slack_789",
        events=events,
    )


def test_warehouse_write_and_load():
    """Test writing sessions to warehouse and loading them back."""
    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        # Create test sessions on two different dates
        date1 = datetime(2026, 2, 27, 10, 0, 0)
        date2 = datetime(2026, 2, 28, 15, 30, 0)

        sessions = [
            create_test_session("session_001", date1),
            create_test_session("session_002", date1),
            create_test_session("session_003", date2),
        ]

        # Write sessions
        exports = warehouse.write_sessions(sessions, append=False, format="csv")

        # Verify files were created
        assert "fact_sessions" in exports
        assert len(exports["fact_sessions"]) == 2  # Two dates

        # Verify date folders exist
        assert (Path(tmpdir) / "2026-02-27").exists()
        assert (Path(tmpdir) / "2026-02-28").exists()

        # Load tables back
        tables = warehouse.load_tables("2026-02-27", "2026-02-28", format="csv")

        # Verify data
        assert len(tables.df_sessions) == 3
        assert len(tables.df_events) == 6  # 2 events per session * 3 sessions
        assert len(tables.df_tools) == 3  # 1 tool call per session

        # Verify date range
        start_date, end_date = tables.get_date_range()
        assert start_date == "2026-02-27"
        assert end_date == "2026-02-28"


def test_warehouse_append():
    """Test appending new sessions to existing warehouse data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        date = datetime(2026, 2, 27, 10, 0, 0)

        # Write initial sessions
        sessions1 = [
            create_test_session("session_001", date),
            create_test_session("session_002", date),
        ]
        warehouse.write_sessions(sessions1, append=False, format="csv")

        # Append more sessions
        sessions2 = [
            create_test_session("session_003", date),
        ]
        warehouse.write_sessions(sessions2, append=True, format="csv")

        # Load and verify
        tables = warehouse.load_tables("2026-02-27", "2026-02-27", format="csv")
        assert len(tables.df_sessions) == 3


def test_warehouse_deduplication():
    """Test that duplicate sessions are deduplicated."""
    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        date = datetime(2026, 2, 27, 10, 0, 0)

        # Write initial session
        sessions1 = [create_test_session("session_001", date)]
        warehouse.write_sessions(sessions1, append=False, format="csv")

        # Append same session again (should deduplicate)
        sessions2 = [create_test_session("session_001", date)]
        warehouse.write_sessions(sessions2, append=True, format="csv")

        # Load and verify only one session exists
        tables = warehouse.load_tables("2026-02-27", "2026-02-27", format="csv")
        assert len(tables.df_sessions) == 1


def test_warehouse_get_available_dates():
    """Test getting list of available dates."""
    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        # Create sessions on different dates
        sessions = [
            create_test_session("session_001", datetime(2026, 2, 27, 10, 0, 0)),
            create_test_session("session_002", datetime(2026, 2, 28, 10, 0, 0)),
            create_test_session("session_003", datetime(2026, 3, 1, 10, 0, 0)),
        ]

        warehouse.write_sessions(sessions, append=False, format="csv")

        # Get available dates
        dates = warehouse.get_available_dates()
        assert len(dates) == 3
        assert "2026-02-27" in dates
        assert "2026-02-28" in dates
        assert "2026-03-01" in dates


def test_warehouse_filter_by_category():
    """Test filtering warehouse tables by category."""
    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        date = datetime(2026, 2, 27, 10, 0, 0)

        sessions = [
            create_test_session("session_001", date, SessionCategory.SLACK),
            create_test_session("session_002", date, SessionCategory.PLAYGROUND),
            create_test_session("session_003", date, SessionCategory.SLACK),
        ]

        warehouse.write_sessions(sessions, append=False, format="csv")

        # Load and filter
        tables = warehouse.load_tables("2026-02-27", "2026-02-27", format="csv")
        slack_tables = tables.filter_by_category("slack")

        assert len(slack_tables.df_sessions) == 2
        assert len(tables.df_sessions) == 3  # Original unchanged


def test_warehouse_session_objects():
    """Test storing and loading original Session objects."""
    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        date = datetime(2026, 2, 27, 10, 0, 0)
        sessions = [create_test_session("session_001", date)]

        warehouse.write_sessions(sessions, append=False, format="csv", store_session_objects=True)

        # Verify sessions.json.gz was created
        session_file = Path(tmpdir) / "2026-02-27" / "sessions.json.gz"
        assert session_file.exists()

        # Load Session objects back
        loaded_sessions = warehouse.load_session_objects("2026-02-27", "2026-02-27")
        assert len(loaded_sessions) == 1
        assert loaded_sessions[0].id == "session_001"
        assert len(loaded_sessions[0].events) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
