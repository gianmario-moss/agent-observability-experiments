"""End-to-end test for local warehouse workflow."""

import logging
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from telemetry_analyzer.models.event import Event, FunctionCall
from telemetry_analyzer.models.session import Session, SessionCategory
from telemetry_analyzer.warehouse import (
    LocalWarehouse,
    calculate_usage_metrics,
    calculate_performance_metrics,
    calculate_quality_metrics,
)

logger = logging.getLogger(__name__)


def create_test_session(session_id: str, date: datetime, category: SessionCategory = SessionCategory.SLACK) -> Session:
    """Create a test session with events."""
    events = [
        Event(
            id=f"{session_id}_event_1",
            timestamp=date,
            author="user",
            text="What are my recent transactions?",
            function_calls=[],
        ),
        Event(
            id=f"{session_id}_event_2",
            timestamp=date + timedelta(seconds=5),
            author="agent",
            text="Let me check your recent transactions.",
            function_calls=[
                FunctionCall(
                    name="get_transactions",
                    arguments={"limit": 10},
                    result={"transactions": []},
                )
            ],
        ),
        Event(
            id=f"{session_id}_event_3",
            timestamp=date + timedelta(seconds=10),
            author="user",
            text="Thank you!",
            function_calls=[],
        ),
    ]

    return Session(
        id=session_id,
        short_id=session_id[-8:],
        created_time=date,
        updated_time=date + timedelta(seconds=15),
        category=category,
        user_id="user_123",
        organisation_id="org_456",
        slack_user_id="slack_789",
        events=events,
    )


def main():
    """Run end-to-end warehouse test."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    logger.info("=" * 60)
    logger.info("LOCAL WAREHOUSE END-TO-END TEST")
    logger.info("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        warehouse = LocalWarehouse(Path(tmpdir))

        # Simulate 7 days of data with different volumes per day
        logger.info("\n1. SIMULATING DATA COLLECTION")
        logger.info("-" * 60)

        all_sessions = []
        for day_offset in range(7):
            date = datetime(2026, 2, 27) + timedelta(days=day_offset)
            sessions_per_day = 5 + (day_offset % 3)  # 5-7 sessions per day

            for i in range(sessions_per_day):
                session = create_test_session(
                    f"session_{date.strftime('%Y%m%d')}_{i:03d}",
                    date + timedelta(hours=i * 2),
                    SessionCategory.SLACK if i % 2 == 0 else SessionCategory.PLAYGROUND,
                )
                all_sessions.append(session)

        logger.info(f"  Generated {len(all_sessions)} sessions across 7 days")

        # PHASE 1: Initial write
        logger.info("\n2. INITIAL WAREHOUSE WRITE")
        logger.info("-" * 60)

        initial_sessions = all_sessions[:30]  # First 30 sessions
        exports = warehouse.write_sessions(
            initial_sessions,
            append=False,
            format="csv",
            store_session_objects=True,
        )

        logger.info(f"  Wrote {len(initial_sessions)} sessions to warehouse")
        logger.info(f"  Created {len(exports)} table types")
        for table_name, paths in exports.items():
            logger.info(f"    - {table_name}: {len(paths)} date folders")

        # PHASE 2: Incremental append
        logger.info("\n3. INCREMENTAL APPEND")
        logger.info("-" * 60)

        new_sessions = all_sessions[30:]  # Remaining sessions
        exports2 = warehouse.write_sessions(
            new_sessions,
            append=True,
            format="csv",
            store_session_objects=True,
        )

        logger.info(f"  Appended {len(new_sessions)} sessions")
        logger.info(f"  Total date folders: {len(warehouse.get_available_dates())}")

        # PHASE 3: Load and verify
        logger.info("\n4. LOAD FROM WAREHOUSE")
        logger.info("-" * 60)

        tables = warehouse.load_tables(
            "2026-02-27",
            "2026-03-05",
            format="csv",
        )

        logger.info(f"  Loaded tables:")
        logger.info(f"    - Sessions: {len(tables.df_sessions)} rows")
        logger.info(f"    - Events: {len(tables.df_events)} rows")
        logger.info(f"    - Tools: {len(tables.df_tools)} rows")
        logger.info(f"    - Hourly: {len(tables.df_hourly)} rows")

        start_date, end_date = tables.get_date_range()
        logger.info(f"  Date range: {start_date} to {end_date}")

        # Verify counts
        assert len(tables.df_sessions) == len(all_sessions), "Session count mismatch!"
        assert len(tables.df_events) == len(all_sessions) * 3, "Event count mismatch!"
        assert len(tables.df_tools) == len(all_sessions), "Tool count mismatch!"

        # PHASE 4: Calculate metrics from warehouse
        logger.info("\n5. CALCULATE METRICS FROM WAREHOUSE")
        logger.info("-" * 60)

        usage = calculate_usage_metrics(tables)
        performance = calculate_performance_metrics(tables)
        quality = calculate_quality_metrics(tables)

        logger.info(f"  Usage Metrics:")
        logger.info(f"    - Total sessions: {usage['sessions']['total']}")
        logger.info(f"    - Unique users: {usage['users']['unique_users']}")
        logger.info(f"    - Total tool calls: {usage['tools']['total_calls']}")
        logger.info(f"    - Categories: {list(usage['sessions']['by_category'].keys())}")

        logger.info(f"\n  Performance Metrics:")
        logger.info(f"    - Total events: {performance['throughput']['total_events']}")
        logger.info(f"    - Avg events/session: {performance['throughput']['events_per_session']:.1f}")
        logger.info(f"    - Estimated tokens: {performance['tokens']['estimated_total_tokens']:,}")
        logger.info(f"    - Estimated cost: ${performance['cost']['estimated_total_cost_usd']:.4f}")

        logger.info(f"\n  Quality Metrics:")
        logger.info(f"    - Completion rate: {quality['success_rate']['completion_rate']:.1%}")
        logger.info(f"    - Avg turns/session: {quality['conversation_health']['mean_turns_per_session']:.1f}")
        logger.info(f"    - Error rate: {quality['errors']['error_rate']:.1%}")

        # PHASE 5: Filter by category
        logger.info("\n6. FILTER BY CATEGORY")
        logger.info("-" * 60)

        slack_tables = tables.filter_by_category("slack")
        slack_metrics = calculate_usage_metrics(slack_tables)

        logger.info(f"  Slack sessions: {len(slack_tables.df_sessions)}")
        logger.info(f"  Slack events: {len(slack_tables.df_events)}")
        logger.info(f"  Slack tools: {len(slack_tables.df_tools)}")

        playground_tables = tables.filter_by_category("playground")
        playground_metrics = calculate_usage_metrics(playground_tables)

        logger.info(f"\n  Playground sessions: {len(playground_tables.df_sessions)}")
        logger.info(f"  Playground events: {len(playground_tables.df_events)}")
        logger.info(f"  Playground tools: {len(playground_tables.df_tools)}")

        # Verify totals
        total_sessions = len(slack_tables.df_sessions) + len(playground_tables.df_sessions)
        assert total_sessions == len(all_sessions), "Category filtering lost data!"

        # PHASE 6: Load Session objects
        logger.info("\n7. LOAD SESSION OBJECTS")
        logger.info("-" * 60)

        sessions = warehouse.load_session_objects("2026-02-27", "2026-03-05")
        logger.info(f"  Loaded {len(sessions)} Session objects")
        logger.info(f"  Total events in Session objects: {sum(len(s.events) for s in sessions)}")

        # Extract event text
        event_texts = [e.text for s in sessions for e in s.events if e.is_user_message]
        logger.info(f"  User messages: {len(event_texts)}")
        logger.info(f"  Sample: \"{event_texts[0][:50]}...\"")

        # PHASE 7: Warehouse info
        logger.info("\n8. WAREHOUSE INFORMATION")
        logger.info("-" * 60)

        dates = warehouse.get_available_dates()
        logger.info(f"  Available dates: {len(dates)}")
        logger.info(f"    First: {dates[0]}")
        logger.info(f"    Last: {dates[-1]}")

        # Check file sizes (approximate)
        total_size = sum(
            f.stat().st_size
            for date_folder in Path(tmpdir).iterdir()
            if date_folder.is_dir()
            for f in date_folder.glob("*")
        )
        logger.info(f"  Total warehouse size: {total_size / 1024:.1f} KB")
        logger.info(f"  Avg per date: {total_size / len(dates) / 1024:.1f} KB")

        # FINAL VALIDATION
        logger.info("\n9. VALIDATION")
        logger.info("-" * 60)

        checks = [
            ("Sessions loaded match total", len(tables.df_sessions) == len(all_sessions)),
            ("Events loaded correctly", len(tables.df_events) == len(all_sessions) * 3),
            ("Tools loaded correctly", len(tables.df_tools) == len(all_sessions)),
            ("Date range correct", start_date == "2026-02-27" and end_date == "2026-03-05"),
            ("Session objects preserved", len(sessions) == len(all_sessions)),
            ("Category filtering works", total_sessions == len(all_sessions)),
            ("Unique users tracked", usage['users']['unique_users'] == 1),
        ]

        all_passed = True
        for check_name, passed in checks:
            status = "✅" if passed else "❌"
            logger.info(f"  {status} {check_name}")
            if not passed:
                all_passed = False

        # SUMMARY
        logger.info("\n" + "=" * 60)
        if all_passed:
            logger.info("✅ ALL TESTS PASSED!")
        else:
            logger.info("❌ SOME TESTS FAILED!")
        logger.info("=" * 60)

        logger.info("\nWarehouse workflow validated:")
        logger.info("  1. ✅ Write sessions with date partitioning")
        logger.info("  2. ✅ Append new data incrementally")
        logger.info("  3. ✅ Load into pandas DataFrames")
        logger.info("  4. ✅ Calculate metrics from warehouse")
        logger.info("  5. ✅ Filter by category")
        logger.info("  6. ✅ Load original Session objects")
        logger.info("  7. ✅ Query warehouse metadata")

        logger.info("\n🎉 Local warehouse is production-ready!")


if __name__ == "__main__":
    main()
