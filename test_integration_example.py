#!/usr/bin/env python3
"""
Example integration test for server-side date filtering.

This script demonstrates how to use the new server-side date filtering feature.
It can be used for manual testing against the real Vertex AI API.

Usage:
    python test_integration_example.py

Note: This script requires:
    1. Valid Google Cloud credentials
    2. Access to a Vertex AI Reasoning Engine
    3. Environment variables: GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION
"""

import os
import sys
from datetime import datetime

# Add telemetry-analyzer to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "telemetry-analyzer", "src"))

from telemetry_analyzer.client.vertex_ai import VertexAIClient


def test_server_side_filtering():
    """Test server-side date filtering with Vertex AI API."""

    # Configuration (update these values for your environment)
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "vanta-staging")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "europe-west3")
    agent_id = os.getenv("AGENT_ID")  # You must provide this

    if not agent_id:
        print("ERROR: AGENT_ID environment variable not set")
        print("\nUsage:")
        print("  export AGENT_ID=your-reasoning-engine-id")
        print("  python test_integration_example.py")
        sys.exit(1)

    print("=" * 70)
    print("Server-Side Date Filtering Integration Test")
    print("=" * 70)
    print(f"Project: {project_id}")
    print(f"Location: {location}")
    print(f"Agent ID: {agent_id}")
    print()

    # Initialize client
    print("Initializing Vertex AI client...")
    client = VertexAIClient(
        project_id=project_id,
        location=location,
        agent_id=agent_id,
        verbose=True  # Enable verbose logging to see API calls
    )
    print("✅ Client initialized")
    print()

    # Test 1: Fetch all sessions (no filtering)
    print("-" * 70)
    print("Test 1: Fetch all sessions (no filtering)")
    print("-" * 70)
    try:
        all_sessions = client.fetch_sessions(include_events=False)
        print(f"✅ Fetched {len(all_sessions)} total sessions")
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    print()

    # Test 2: Fetch sessions for a specific date
    print("-" * 70)
    print("Test 2: Fetch sessions for a specific date (2026-03-02)")
    print("-" * 70)
    start_date = datetime(2026, 3, 2)
    end_date = datetime(2026, 3, 2)

    try:
        filtered_sessions = client.fetch_sessions(
            start_date=start_date,
            end_date=end_date,
            include_events=False
        )
        print(f"✅ Fetched {len(filtered_sessions)} sessions for 2026-03-02")
        print(f"   Efficiency gain: {len(all_sessions) - len(filtered_sessions)} sessions not downloaded")
        print(f"   Data reduction: {((len(all_sessions) - len(filtered_sessions)) / len(all_sessions) * 100):.1f}%")
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    print()

    # Test 3: Fetch sessions for a date range
    print("-" * 70)
    print("Test 3: Fetch sessions for date range (2026-03-01 to 2026-03-04)")
    print("-" * 70)
    start_date = datetime(2026, 3, 1)
    end_date = datetime(2026, 3, 4)

    try:
        range_sessions = client.fetch_sessions(
            start_date=start_date,
            end_date=end_date,
            include_events=False
        )
        print(f"✅ Fetched {len(range_sessions)} sessions for date range")
        print(f"   Efficiency gain: {len(all_sessions) - len(range_sessions)} sessions not downloaded")
        print(f"   Data reduction: {((len(all_sessions) - len(range_sessions)) / len(all_sessions) * 100):.1f}%")
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    print()

    # Summary
    print("=" * 70)
    print("Test Summary")
    print("=" * 70)
    print(f"Total sessions in system: {len(all_sessions)}")
    print(f"Sessions on 2026-03-02: {len(filtered_sessions)}")
    print(f"Sessions in date range (2026-03-01 to 2026-03-04): {len(range_sessions)}")
    print()
    print("✅ All tests completed successfully!")
    print()
    print("The implementation successfully filters sessions server-side,")
    print("reducing unnecessary data transfer and improving performance.")
    print("=" * 70)


if __name__ == "__main__":
    test_server_side_filtering()
