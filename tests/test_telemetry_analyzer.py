#!/usr/bin/env python3
"""
Quick test script for telemetry_analyzer package.

This script tests that all components can be imported and basic functionality works.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path


def test_imports():
    """Test that all package imports work."""
    print("Testing imports...")

    try:
        from telemetry_analyzer import (
            AnalysisConfig,
            Event,
            FunctionCall,
            Session,
            SessionCategory,
        )
        print("  ✓ Core models import successfully")

        from telemetry_analyzer.client import VertexAIClient
        print("  ✓ Client imports successfully")

        from telemetry_analyzer.filters import (
            CategoryFilter,
            DateRangeFilter,
            UserFilter,
        )
        print("  ✓ Filters import successfully")

        from telemetry_analyzer.metrics import (
            ContentMetrics,
            PerformanceMetrics,
            QualityMetrics,
            UsageMetrics,
        )
        print("  ✓ Metrics import successfully")

        from telemetry_analyzer.visualization import ChartGenerator
        print("  ✓ Visualization imports successfully")

        from telemetry_analyzer.reporting import JSONExporter, NotebookGenerator
        print("  ✓ Reporting imports successfully")

        return True

    except ImportError as e:
        print(f"  ✗ Import failed: {e}")
        return False


def test_models():
    """Test that data models work correctly."""
    print("\nTesting data models...")

    from telemetry_analyzer.models.event import Event, FunctionCall
    from telemetry_analyzer.models.session import Session, SessionCategory

    # Create a function call
    fc = FunctionCall(
        name="get_transactions",
        arguments={"account_id": "123"},
        result={"status": "success"},
    )
    print(f"  ✓ Created FunctionCall: {fc.name}")

    # Create an event
    event = Event(
        id="event_001",
        timestamp=datetime.utcnow(),
        author="user",
        text="Show me my transactions",
        function_calls=[fc],
    )
    print(f"  ✓ Created Event: {event.id}")
    print(f"    - Is user message: {event.is_user_message}")
    print(f"    - Has function calls: {event.has_function_calls}")

    # Create a session
    session = Session(
        id="session_001",
        short_id="001",
        created_time=datetime.utcnow(),
        category=SessionCategory.SLACK,
        user_id="user_123",
        events=[event],
    )
    print(f"  ✓ Created Session: {session.short_id}")
    print(f"    - Category: {session.category.value}")
    print(f"    - Event count: {session.event_count}")
    print(f"    - Function calls: {session.function_call_count}")

    return True


def test_filters():
    """Test that filters work correctly."""
    print("\nTesting filters...")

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
    print(f"  ✓ Category filter: {len(slack_sessions)}/3 sessions are Slack")
    assert len(slack_sessions) == 2

    # Test date range filter
    date_filter = DateRangeFilter(
        start=now - timedelta(days=4),
        end=now,
    )
    recent_sessions = date_filter.apply(sessions)
    print(f"  ✓ Date range filter: {len(recent_sessions)}/3 sessions in range")
    assert len(recent_sessions) == 2

    return True


def test_metrics():
    """Test that metrics calculators work."""
    print("\nTesting metrics calculators...")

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
    print(f"  ✓ Usage metrics: {usage_metrics['sessions']['total']} sessions")

    # Test quality metrics
    quality_calc = QualityMetrics()
    quality_metrics = quality_calc.calculate(sessions)
    print(f"  ✓ Quality metrics: {quality_metrics['success_rate']['completion_rate'] * 100:.0f}% completion rate")

    # Test performance metrics
    perf_calc = PerformanceMetrics()
    perf_metrics = perf_calc.calculate(sessions)
    print(f"  ✓ Performance metrics: {perf_metrics['tokens']['estimated_total_tokens']} estimated tokens")

    # Test content metrics
    content_calc = ContentMetrics()
    content_metrics = content_calc.calculate(sessions)
    print(f"  ✓ Content metrics: {content_metrics['messages']['total_user_messages']} user messages")

    return True


def test_visualization():
    """Test that chart generation works."""
    print("\nTesting visualization...")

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
        print("  ✓ Category distribution chart generated")

        fig = chart_gen.plot_sessions_over_time(sessions)
        print("  ✓ Sessions over time chart generated")

        return True
    except Exception as e:
        print(f"  ✗ Chart generation failed: {e}")
        return False


def test_reporting():
    """Test that reporting works."""
    print("\nTesting reporting...")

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
        print(f"  ✓ JSON export successful: {output_path}")

        # Verify file exists
        assert output_path.exists()
        output_path.unlink()  # Clean up

        return True
    except Exception as e:
        print(f"  ✗ JSON export failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("TELEMETRY ANALYZER PACKAGE TEST")
    print("=" * 60)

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
            print(f"\n✗ {test_name} test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "=" * 60)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed > 0:
        print("\n❌ Some tests failed")
        return 1
    else:
        print("\n✅ All tests passed!")
        return 0


if __name__ == "__main__":
    sys.exit(main())
