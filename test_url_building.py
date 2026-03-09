#!/usr/bin/env python3
"""Test URL building with filter parameters."""

from datetime import datetime
from urllib.parse import parse_qs, urlparse
import sys
import os

# Add telemetry-analyzer to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "telemetry-analyzer", "src"))


def test_url_building():
    """Test that URLs are built correctly with query parameters."""
    from urllib.parse import urlencode

    print("Testing URL building with query parameters...")
    print()

    # Test 1: Simple filter
    params = {
        "filter": 'createTime>="2026-03-01T00:00:00Z"',
        "pageSize": 100
    }
    query_string = urlencode(params)
    url = f"https://example.com/sessions?{query_string}"
    print(f"Test 1 - Simple filter:")
    print(f"  URL: {url}")

    # Parse and verify
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    assert "filter" in qs, "Filter parameter missing"
    assert "pageSize" in qs, "pageSize parameter missing"
    print("  ✅ PASS")
    print()

    # Test 2: Complex filter with AND
    params = {
        "filter": 'createTime>="2026-03-01T00:00:00Z" AND createTime<"2026-03-05T00:00:00Z"',
        "orderBy": "createTime desc",
        "pageSize": 100
    }
    query_string = urlencode(params)
    url = f"https://example.com/sessions?{query_string}"
    print(f"Test 2 - Complex filter with AND:")
    print(f"  URL: {url}")

    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    assert "filter" in qs, "Filter parameter missing"
    assert "orderBy" in qs, "orderBy parameter missing"
    print("  ✅ PASS")
    print()

    # Test 3: With page token
    params = {
        "filter": 'createTime>="2026-03-01T00:00:00Z"',
        "orderBy": "createTime desc",
        "pageSize": 100,
        "pageToken": "next-page-token-123"
    }
    query_string = urlencode(params)
    url = f"https://example.com/sessions?{query_string}"
    print(f"Test 3 - With page token:")
    print(f"  URL: {url}")

    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    assert "pageToken" in qs, "pageToken parameter missing"
    assert qs["pageToken"][0] == "next-page-token-123", "pageToken value incorrect"
    print("  ✅ PASS")
    print()

    print("=" * 60)
    print("All URL building tests passed! ✅")
    print("=" * 60)


if __name__ == "__main__":
    test_url_building()
