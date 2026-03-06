#!/usr/bin/env python3
"""
Quick test script for telemetry_analyzer package.

This script tests that all components can be imported and basic functionality works.
"""

import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


def test_imports():
    """Test that all package imports work."""
    logger.info("Testing imports...")

    try:
        from telemetry_analyzer import (
            AnalysisConfig,
            Event,
            FunctionCall,
            Session,
            SessionCategory,
        )
        logger.info("  ✓ Core models import successfully")

        from telemetry_analyzer.client import VertexAIClient
        logger.info("  ✓ Client imports successfully")

        from telemetry_analyzer.filters import (
            CategoryFilter,
            DateRangeFilter,
            UserFilter,
        )
        logger.info("  ✓ Filters import successfully")

        from telemetry_analyzer.metrics import (
            ContentMetrics,
            PerformanceMetrics,
            QualityMetrics,
            UsageMetrics,
        )
        logger.info("  ✓ Metrics import successfully")

        from telemetry_analyzer.visualization import ChartGenerator
        logger.info("  ✓ Visualization imports successfully")

        from telemetry_analyzer.reporting import JSONExporter, NotebookGenerator
        logger.info("  ✓ Reporting imports successfully")

        return True

    except ImportError as e:
        logger.info(f"  ✗ Import failed: {e}")
        return False


def test_models():
    """Test that data models work correctly."""
    logger.info("\nTesting data models...")

    from telemetry_analyzer.models.event import Event, FunctionCall
    from telemetry_analyzer.models.session import Session, SessionCategory

    # Create a function call
    fc = FunctionCall(
        name="get_transactions",
        arguments={"account_id": "123"},
        result={"status": "success"},
    )
    logger.info(f"  ✓ Created FunctionCall: {fc.name}")

    # Create an event
    event = Event(
        id="event_001",
        timestamp=datetime.utcnow(),
        author="user",
        text="Show me my transactions",
        function_calls=[fc],
    )
    logger.info(f"  ✓ Created Event: {event.id}")
    logger.info(f"    - Is user message: {event.is_user_message}")
    logger.info(f"    - Has function calls: {event.has_function_calls}")

    # Create a session
    session = Session(
        id="session_001",
        short_id="001",
        created_time=datetime.utcnow(),
        category=SessionCategory.SLACK,
        user_id="user_123",
        events=[event],
    )
    logger.info(f"  ✓ Created Session: {session.short_id}")
    logger.info(f"    - Category: {session.category.value}")
    logger.info(f"    - Event count: {session.event_count}")
    logger.info(f"    - Function calls: {session.function_call_count}")

    return True


def test_filters():
    """Test that filters work correctly."""
    logger.info("\nTesting filters...")

    from telemetry_analyzer.filters import CategoryFilter, DateRangeFilter
    from telemetry_analyzer.models.session import Session, SessionCategory

    # Create test sessions
    now = datetime.utcnow()
    sessions = [
        Session(
            id="s1",
            short_id="1",
            created_time=now - timedelta(days=5),
            category=SessionCategory.SLACK,
            user_id="u1",
        ),
        Session(
            id="s2",
            short_id="2",
            created_time=now - timedelta(days=3),
            category=SessionCategory.PLAYGROUND,
            user_id="u2",
        ),
        Session(
            id="s3",
            short_id="3",
            created_time=now - timedelta(days=1),
            category=SessionCategory.SLACK,
            user_id="u3",
        ),
    ]

    # Test category filter
    cat_filter = CategoryFilter([SessionCategory.SLACK])
    slack_sessions = cat_filter.apply(sessions)
    logger.info(f"  ✓ Category filter: {len(slack_sessions)}/3 sessions are Slack")
    assert len(slack_sessions) == 2

    # Test date range filter
    date_filter = DateRangeFilter(
        start=now - timedelta(days=4),
        end=now,
    )
    recent_sessions = date_filter.apply(sessions)
    logger.info(f"  ✓ Date range filter: {len(recent_sessions)}/3 sessions in range")
    assert len(recent_sessions) == 2

    return True


def test_metrics():
    """Test that metrics calculators work."""
    logger.info("\nTesting metrics calculators...")

    from telemetry_analyzer.metrics import (
        ContentMetrics,
        PerformanceMetrics,
        QualityMetrics,
        UsageMetrics,
    )
    from telemetry_analyzer.models.event import Event
    from telemetry_analyzer.models.session import Session, SessionCategory

    # Create test session with events
    session = Session(
        id="test_session",
        short_id="test",
        created_time=datetime.utcnow(),
        category=SessionCategory.SLACK,
        user_id="test_user",
        events=[
            Event(
                id="e1",
                timestamp=datetime.utcnow(),
                author="user",
                text="Hello, show me my transactions",
            ),
            Event(
                id="e2",
                timestamp=datetime.utcnow(),
                author="agent",
                text="Here are your transactions...",
            ),
        ],
    )

    sessions = [session]

    # Test usage metrics
    usage_calc = UsageMetrics()
    usage_metrics = usage_calc.calculate(sessions)
    logger.info(f"  ✓ Usage metrics: {usage_metrics['sessions']['total']} sessions")

    # Test quality metrics
    quality_calc = QualityMetrics()
    quality_metrics = quality_calc.calculate(sessions)
    logger.info(f"  ✓ Quality metrics: {quality_metrics['success_rate']['completion_rate'] * 100:.0f}% completion rate")

    # Test performance metrics
    perf_calc = PerformanceMetrics()
    perf_metrics = perf_calc.calculate(sessions)
    logger.info(f"  ✓ Performance metrics: {perf_metrics['tokens']['estimated_total_tokens']} estimated tokens")

    # Test content metrics
    content_calc = ContentMetrics()
    content_metrics = content_calc.calculate(sessions)
    logger.info(f"  ✓ Content metrics: {content_metrics['messages']['total_user_messages']} user messages")

    return True


def test_visualization():
    """Test that chart generation works."""
    logger.info("\nTesting visualization...")

    from telemetry_analyzer.models.session import Session, SessionCategory
    from telemetry_analyzer.visualization import ChartGenerator

    # Create test sessions
    sessions = [
        Session(
            id=f"s{i}",
            short_id=str(i),
            created_time=datetime.utcnow(),
            category=SessionCategory.SLACK,
            user_id=f"u{i}",
        )
        for i in range(5)
    ]

    chart_gen = ChartGenerator()

    try:
        fig = chart_gen.plot_category_distribution(sessions)
        logger.info("  ✓ Category distribution chart generated")

        fig = chart_gen.plot_sessions_over_time(sessions)
        logger.info("  ✓ Sessions over time chart generated")

        return True
    except Exception as e:
        logger.info(f"  ✗ Chart generation failed: {e}")
        return False


def test_reporting():
    """Test that reporting works."""
    logger.info("\nTesting reporting...")

    from telemetry_analyzer.reporting import JSONExporter
    from telemetry_analyzer.models.session import Session, SessionCategory

    session = Session(
        id="test",
        short_id="test",
        created_time=datetime.utcnow(),
        category=SessionCategory.SLACK,
        user_id="test_user",
    )

    metrics = {
        "usage": {
            "sessions": {"total": 1},
        }
    }

    # Test JSON export
    exporter = JSONExporter()
    output_path = Path("/tmp/test_metrics.json")

    try:
        exporter.export(metrics, output_path)
        logger.info(f"  ✓ JSON export successful: {output_path}")

        # Verify file exists
        assert output_path.exists()
        output_path.unlink()  # Clean up

        return True
    except Exception as e:
        logger.info(f"  ✗ JSON export failed: {e}")
        return False


def main():
    """Run all tests."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    logger.info("=" * 60)
    logger.info("TELEMETRY ANALYZER PACKAGE TEST")
    logger.info("=" * 60)

    tests = [
        ("Imports", test_imports),
        ("Models", test_models),
        ("Filters", test_filters),
        ("Metrics", test_metrics),
        ("Visualization", test_visualization),
        ("Reporting", test_reporting),
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            logger.info(f"\n✗ {test_name} test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    logger.info("\n" + "=" * 60)
    logger.info(f"TEST RESULTS: {passed} passed, {failed} failed")
    logger.info("=" * 60)

    if failed > 0:
        logger.info("\n❌ Some tests failed")
        return 1
    else:
        logger.info("\n✅ All tests passed!")
        return 0


if __name__ == "__main__":
    sys.exit(main())
