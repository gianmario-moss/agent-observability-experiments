#!/usr/bin/env python3
"""Test script for server-side date filtering implementation."""

from datetime import datetime
import sys
import os

# Add telemetry-analyzer to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "telemetry-analyzer", "src"))

from telemetry_analyzer.client.vertex_ai import VertexAIClient


def test_build_date_filter():
    """Test the _build_date_filter method."""
    # Create a client instance (we don't need real credentials for this test)
    # We'll mock the credentials to avoid authentication
    import unittest.mock as mock

    with mock.patch('telemetry_analyzer.client.vertex_ai.default') as mock_default:
        mock_creds = mock.Mock()
        mock_creds.valid = True
        mock_default.return_value = (mock_creds, None)

        client = VertexAIClient(
            project_id="test-project",
            location="us-central1",
            agent_id="test-agent"
        )

    print("Testing _build_date_filter() method...")
    print()

    # Test 1: No dates
    result = client._build_date_filter()
    print(f"Test 1 - No dates: '{result}'")
    assert result == "", f"Expected empty string, got: {result}"
    print("✅ PASS")
    print()

    # Test 2: Start date only
    start = datetime(2026, 3, 1)
    result = client._build_date_filter(start_date=start)
    print(f"Test 2 - Start date only: '{result}'")
    assert 'createTime>="2026-03-01T00:00:00Z"' in result, f"Unexpected result: {result}"
    print("✅ PASS")
    print()

    # Test 3: End date only
    end = datetime(2026, 3, 4)
    result = client._build_date_filter(end_date=end)
    print(f"Test 3 - End date only: '{result}'")
    # Should add 1 day to make it inclusive, so 2026-03-05
    assert 'createTime<"2026-03-05T00:00:00Z"' in result, f"Unexpected result: {result}"
    print("✅ PASS")
    print()

    # Test 4: Both dates
    result = client._build_date_filter(start_date=start, end_date=end)
    print(f"Test 4 - Both dates: '{result}'")
    assert 'createTime>="2026-03-01T00:00:00Z"' in result, f"Missing start date: {result}"
    assert 'createTime<"2026-03-05T00:00:00Z"' in result, f"Missing end date: {result}"
    assert ' AND ' in result, f"Missing AND operator: {result}"
    print("✅ PASS")
    print()

    # Test 5: Date with time
    start_with_time = datetime(2026, 3, 1, 15, 30, 45)
    result = client._build_date_filter(start_date=start_with_time)
    print(f"Test 5 - Start date with time: '{result}'")
    assert '2026-03-01T15:30:45Z' in result, f"Unexpected result: {result}"
    print("✅ PASS")
    print()

    print("=" * 60)
    print("All tests passed! ✅")
    print("=" * 60)


if __name__ == "__main__":
    test_build_date_filter()
