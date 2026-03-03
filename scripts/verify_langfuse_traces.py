#!/usr/bin/env python3
"""
Verify Langfuse traces and generate direct UI links.

This script checks that traces were successfully ingested into Langfuse
and provides direct links to view them in the UI.
"""

import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

def main():
    # Get credentials
    public_key = os.getenv('LANGFUSE_PUBLIC_KEY', '').strip('"')
    secret_key = os.getenv('LANGFUSE_SECRET_KEY', '').strip('"')
    base_url = os.getenv('LANGFUSE_BASE_URL', 'http://localhost:3000').strip('"')

    if not public_key or not secret_key:
        print("❌ Error: LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY must be set")
        sys.exit(1)

    print("="*60)
    print("Langfuse Trace Verification")
    print("="*60)
    print(f"Base URL: {base_url}")
    print()

    # Fetch traces
    try:
        response = requests.get(
            f'{base_url}/api/public/traces',
            auth=(public_key, secret_key),
            params={'page': 1, 'limit': 100},
            timeout=10
        )

        if response.status_code != 200:
            print(f"❌ Error fetching traces: {response.status_code}")
            print(response.text)
            sys.exit(1)

        data = response.json()
        all_traces = data.get('data', [])

        print(f"✓ Successfully fetched traces")
        print(f"  Total traces: {len(all_traces)}")
        print()

        # Filter for vertex traces
        vertex_traces = [t for t in all_traces if t['id'].startswith('vertex-')]

        print(f"Vertex AI Slack Traces: {len(vertex_traces)}")
        print("="*60)
        print()

        if not vertex_traces:
            print("⚠️  No vertex traces found!")
            print("Run the ingestion script:")
            print("  python scripts/ingest_to_langfuse.py slack_sessions.json --verbose")
            sys.exit(0)

        # Get project ID from first trace
        project_id = vertex_traces[0].get('projectId', 'unknown')

        # Summary statistics
        total_observations = sum(len(t.get('observations', [])) for t in vertex_traces)
        users = set(t['userId'] for t in vertex_traces if t.get('userId'))

        print("Summary:")
        print(f"  Total traces: {len(vertex_traces)}")
        print(f"  Total observations: {total_observations}")
        print(f"  Unique users: {len(users)}")
        print(f"  Project ID: {project_id}")
        print()

        # List traces with links
        print("Traces (with direct links):")
        print("="*60)

        for i, trace in enumerate(sorted(vertex_traces, key=lambda t: len(t.get('observations', [])), reverse=True), 1):
            trace_id = trace['id']
            user_id = trace.get('userId', 'unknown')
            session_id = trace.get('sessionId', 'unknown')
            obs_count = len(trace.get('observations', []))
            timestamp = trace.get('timestamp', '')[:10]  # Just date

            # Generate UI link
            ui_link = f"{base_url}/project/{project_id}/traces/{trace_id}"

            print(f"{i:2}. {trace_id}")
            print(f"    User: {user_id}")
            print(f"    Session: {session_id}")
            print(f"    Observations: {obs_count}")
            print(f"    Date: {timestamp}")
            print(f"    Link: {ui_link}")
            print()

        # Top 5 by size
        print()
        print("Top 5 Largest Conversations:")
        print("="*60)

        top_5 = sorted(vertex_traces, key=lambda t: len(t.get('observations', [])), reverse=True)[:5]

        for i, trace in enumerate(top_5, 1):
            trace_id = trace['id']
            obs_count = len(trace.get('observations', []))
            ui_link = f"{base_url}/project/{project_id}/traces/{trace_id}"

            print(f"{i}. {obs_count} events - {ui_link}")

        print()
        print("="*60)
        print("Next Steps:")
        print("="*60)
        print(f"1. Open Langfuse UI: {base_url}")
        print("2. Navigate to Traces tab")
        print("3. Filter by tags: slack, historical, vertex-ai")
        print("4. Or click any direct link above")
        print()
        print("If traces don't appear in UI:")
        print("- Try clearing browser cache (Cmd+Shift+R)")
        print("- Check date range filter (traces from Jan-Feb 2026)")
        print("- Remove any active filters")
        print("- Use direct links above")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
