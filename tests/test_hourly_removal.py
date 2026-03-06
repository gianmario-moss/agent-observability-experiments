"""Quick test to verify hourly metrics removal."""

from datetime import datetime
from pathlib import Path
import tempfile
import shutil

from src.telemetry_analyzer.models.session import Session, SessionCategory
from src.telemetry_analyzer.models.event import Event
from src.telemetry_analyzer.reporting.warehouse_exporter import WarehouseExporter
from src.telemetry_analyzer.warehouse.loader import WarehouseLoader

# Create a test session
test_session = Session(
    id="test-session-1",
    short_id="ts1",
    created_time=datetime(2026, 3, 1, 10, 30),
    updated_time=datetime(2026, 3, 1, 10, 35),
    category=SessionCategory.SLACK,
    user_id="user_123",
    organisation_id="org_456",
    slack_user_id="U123ABC",
    events=[
        Event(
            id="event-1",
            timestamp=datetime(2026, 3, 1, 10, 30),
            author="user",
            text="Hello, agent!",
            function_calls=[],
        ),
        Event(
            id="event-2",
            timestamp=datetime(2026, 3, 1, 10, 32),
            author="agent",
            text="Hello! How can I help you?",
            function_calls=[],
        ),
    ],
)

# Test export
print("Testing warehouse export...")
with tempfile.TemporaryDirectory() as tmpdir:
    tmppath = Path(tmpdir)
    exporter = WarehouseExporter(tmppath)

    # Export with partitioned format (production format)
    exports = exporter.export_partitioned([test_session], format="csv")

    print(f"\nExported tables:")
    for table_name, files in exports.items():
        print(f"  - {table_name}: {len(files)} file(s)")

    # Verify only 3 tables exist
    expected_tables = {"fact_sessions", "fact_events", "fact_tool_calls"}
    actual_tables = set(exports.keys())

    if actual_tables == expected_tables:
        print(f"\n✅ SUCCESS: Only 3 tables exported (no hourly metrics)")
    else:
        print(f"\n❌ FAILED: Expected {expected_tables}, got {actual_tables}")
        exit(1)

    # Verify no hourly metrics files exist
    hourly_files = list(tmppath.glob("**/fact_hourly_metrics.*"))
    if hourly_files:
        print(f"\n❌ FAILED: Found hourly metrics files: {hourly_files}")
        exit(1)
    else:
        print(f"✅ SUCCESS: No hourly metrics files found")

    # Test loader
    print("\nTesting warehouse loader...")
    loader = WarehouseLoader(tmppath)
    tables = loader.load_date_range("2026-03-01", "2026-03-01", format="csv")

    # Verify WarehouseTables has only 3 dataframes
    import inspect
    fields = [f.name for f in inspect.signature(tables.__class__).parameters.values()]
    expected_fields = ["df_sessions", "df_events", "df_tools"]

    if set(fields) == set(expected_fields):
        print(f"✅ SUCCESS: WarehouseTables has only 3 dataframes (no df_hourly)")
    else:
        print(f"❌ FAILED: Expected {expected_fields}, got {fields}")
        exit(1)

    # Verify data was loaded
    if len(tables.df_sessions) == 1:
        print(f"✅ SUCCESS: Loaded 1 session")
    else:
        print(f"❌ FAILED: Expected 1 session, got {len(tables.df_sessions)}")
        exit(1)

print("\n🎉 All tests passed! Hourly metrics successfully removed.")
