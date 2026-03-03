#!/usr/bin/env python3
"""
Ingest Slack conversation data into Langfuse for observability.

This script reads downloaded Vertex AI session data and creates
Langfuse traces and generations using the native Langfuse API.
"""

import argparse
import json
import os
import sys
import requests
import base64
from datetime import datetime, timezone
from typing import List, Dict, Any
from pathlib import Path

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class LangfuseIngester:
    """Ingests Slack sessions into Langfuse using native API."""

    def __init__(self, dry_run: bool = False, verbose: bool = False):
        self.dry_run = dry_run
        self.verbose = verbose
        self.base_url = None
        self.headers = None

        if not dry_run:
            self._initialize()

    def _initialize(self):
        """Initialize Langfuse API client."""
        public_key = os.getenv('LANGFUSE_PUBLIC_KEY', '').strip('"').strip("'")
        secret_key = os.getenv('LANGFUSE_SECRET_KEY', '').strip('"').strip("'")
        self.base_url = os.getenv('LANGFUSE_BASE_URL', 'https://cloud.langfuse.com').strip('"').strip("'")

        if not public_key or not secret_key:
            print("❌ Error: LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY must be set in .env")
            sys.exit(1)

        # Create Basic auth header
        auth_string = f'{public_key}:{secret_key}'
        auth_b64 = base64.b64encode(auth_string.encode()).decode()

        self.headers = {
            'Authorization': f'Basic {auth_b64}',
            'Content-Type': 'application/json'
        }

        # Test connection
        try:
            response = requests.get(f'{self.base_url}/api/public/health', timeout=10)
            if response.status_code == 200:
                version_info = response.json()
                if self.verbose:
                    print(f"✓ Connected to Langfuse {version_info.get('version', 'unknown')}")
                    print(f"  Host: {self.base_url}")
            else:
                print(f"❌ Error: Langfuse health check failed: {response.status_code}")
                sys.exit(1)
        except Exception as e:
            print(f"❌ Error connecting to Langfuse: {e}")
            sys.exit(1)

    def ingest_sessions(self, sessions: List[Dict[str, Any]], tags: List[str] = None):
        """Ingest all sessions into Langfuse."""
        tags = tags or []
        all_tags = tags + ["slack", "historical", "vertex-ai"]

        success_count = 0
        error_count = 0

        for i, session in enumerate(sessions, 1):
            try:
                if self.verbose:
                    print(f"\n[{i}/{len(sessions)}] Processing session {session['session_short_id']}")

                self.ingest_session(session, all_tags)
                success_count += 1

            except Exception as e:
                error_count += 1
                print(f"❌ Error processing session {session.get('session_short_id', 'unknown')}: {e}")
                if self.verbose:
                    import traceback
                    traceback.print_exc()

        print(f"\n{'='*60}")
        print(f"Ingestion Summary:")
        print(f"  Total sessions: {len(sessions)}")
        print(f"  Successfully processed: {success_count}")
        print(f"  Errors: {error_count}")
        print(f"{'='*60}")

    def ingest_session(self, session: Dict[str, Any], tags: List[str]):
        """Ingest a single session as a Langfuse trace."""
        # Extract session metadata
        session_id = session['session_short_id']
        raw_session = session.get('raw_session', {})
        session_state = raw_session.get('sessionState', {})

        slack_user_id = session_state.get('slack_user_id', 'unknown')
        org_id = session_state.get('organisation_id', 'unknown')
        events = session.get('events', [])

        if self.verbose:
            print(f"  User: {slack_user_id}")
            print(f"  Organization: {org_id}")
            print(f"  Events: {len(events)}")

        if self.dry_run:
            print(f"  [DRY RUN] Would create trace 'vertex-{session_id}' with {len(events)} events")
            return

        # Build batch of API calls
        batch = []
        trace_id = f"vertex-{session_id}"
        trace_timestamp = self._format_timestamp(session['created_time'])

        # 1. Create trace
        batch.append({
            'id': f"{trace_id}-create",
            'type': 'trace-create',
            'timestamp': trace_timestamp,
            'body': {
                'id': trace_id,
                'name': f"Slack Conversation - {slack_user_id}",
                'userId': slack_user_id,
                'sessionId': session_id,
                'metadata': {
                    'source': 'vertex-ai-sessions',
                    'category': session.get('category', 'slack'),
                    'slack_user_id': slack_user_id,
                    'organisation_id': org_id,
                    'vertex_session_id': session['session_id'],
                    'event_count': len(events),
                    'created_time': session['created_time'],
                    'updated_time': session['updated_time']
                },
                'tags': tags
            }
        })

        # 2. Create generations for each event
        for i, event in enumerate(events):
            generation_id = f"{trace_id}-gen-{i}"
            author = event.get('author', '')
            text = event.get('text', '')
            event_timestamp = self._format_timestamp(event.get('timestamp'))
            function_calls = event.get('function_calls', [])

            # Estimate end time
            next_event = events[i + 1] if i + 1 < len(events) else None
            end_time = self._format_timestamp(next_event['timestamp']) if next_event else event_timestamp

            if author == 'user':
                # User message - observation/event type
                batch.append({
                    'id': generation_id,
                    'type': 'event-create',
                    'timestamp': event_timestamp,
                    'body': {
                        'id': generation_id,
                        'traceId': trace_id,
                        'name': 'User Message',
                        'startTime': event_timestamp,
                        'input': text,
                        'metadata': {
                            'author': author,
                            'event_id': event.get('event_id', ''),
                            'event_index': i,
                            'invocation_id': event.get('invocation_id', '')
                        }
                    }
                })
            else:
                # Agent response - generation type
                output_text = text if text else None
                if not output_text and function_calls:
                    output_text = f"[Tool calls: {', '.join(fc.get('name', 'unknown') for fc in function_calls)}]"

                metadata = {
                    'author': author,
                    'event_id': event.get('event_id', ''),
                    'event_index': i,
                    'invocation_id': event.get('invocation_id', ''),
                    'function_calls_count': len(function_calls)
                }

                # Add function call details
                if function_calls:
                    metadata['function_calls'] = function_calls

                batch.append({
                    'id': generation_id,
                    'type': 'generation-create',
                    'timestamp': event_timestamp,
                    'body': {
                        'id': generation_id,
                        'traceId': trace_id,
                        'name': 'Agent Response',
                        'startTime': event_timestamp,
                        'endTime': end_time,
                        'model': 'gemini-2.5-flash',
                        'output': output_text,
                        'metadata': metadata
                    }
                })

        # Send batch to Langfuse
        try:
            response = requests.post(
                f'{self.base_url}/api/public/ingestion',
                headers=self.headers,
                json={'batch': batch},
                timeout=30
            )

            if response.status_code == 207:
                # Multi-status response
                result = response.json()
                successes = len(result.get('successes', []))
                errors = result.get('errors', [])

                if self.verbose:
                    print(f"  ✓ Created trace with {successes} successful items")

                if errors:
                    print(f"  ⚠️  {len(errors)} errors:")
                    for error in errors[:3]:  # Show first 3 errors
                        print(f"     - {error.get('id')}: {error.get('message')}")
            else:
                print(f"  ❌ API error: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"  ❌ Failed to send batch: {e}")
            raise

    def _format_timestamp(self, timestamp_str: str) -> str:
        """Format timestamp for Langfuse API (ISO 8601 with Z)."""
        if not timestamp_str:
            return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

        # Parse timestamp
        if timestamp_str.endswith('Z'):
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        else:
            dt = datetime.fromisoformat(timestamp_str)

        # Ensure UTC and format with Z
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt.isoformat().replace('+00:00', 'Z')


def main():
    parser = argparse.ArgumentParser(
        description="Ingest Slack conversations into Langfuse for observability",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry-run to preview without ingesting
  %(prog)s slack_sessions.json --dry-run --verbose

  # Ingest all sessions
  %(prog)s slack_sessions.json --verbose

  # Ingest specific session
  %(prog)s slack_sessions.json --session-id 4631508563808747520 --verbose

  # Ingest with custom tags
  %(prog)s slack_sessions.json --tags production feb-2026 --verbose
        """
    )
    parser.add_argument(
        "input_file",
        help="Path to slack_sessions.json file"
    )
    parser.add_argument(
        "--session-id",
        help="Ingest only specific session ID"
    )
    parser.add_argument(
        "--tags",
        nargs="+",
        default=[],
        help="Additional tags for traces (beyond default: slack, historical, vertex-ai)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be ingested without sending to Langfuse"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose output with detailed progress"
    )

    args = parser.parse_args()

    # Verify input file exists
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"❌ Error: Input file not found: {args.input_file}")
        sys.exit(1)

    # Load sessions
    try:
        with open(input_path) as f:
            sessions = json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in {args.input_file}: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading {args.input_file}: {e}")
        sys.exit(1)

    if not isinstance(sessions, list):
        print(f"❌ Error: Expected JSON array in {args.input_file}, got {type(sessions).__name__}")
        sys.exit(1)

    # Filter if session-id specified
    if args.session_id:
        original_count = len(sessions)
        sessions = [s for s in sessions if s.get('session_short_id') == args.session_id]
        if not sessions:
            print(f"❌ Error: Session ID {args.session_id} not found in {args.input_file}")
            print(f"   File contains {original_count} sessions")
            sys.exit(1)
        print(f"Filtered to 1 session (out of {original_count} total)")

    print(f"{'='*60}")
    print(f"Langfuse Ingestion Tool (Native API)")
    print(f"{'='*60}")
    print(f"Input file: {args.input_file}")
    print(f"Sessions to process: {len(sessions)}")
    print(f"Mode: {'DRY RUN (preview only)' if args.dry_run else 'LIVE (will send to Langfuse)'}")
    if args.tags:
        print(f"Custom tags: {', '.join(args.tags)}")
    print(f"{'='*60}\n")

    # Ingest
    try:
        ingester = LangfuseIngester(dry_run=args.dry_run, verbose=args.verbose)
        ingester.ingest_sessions(sessions, tags=args.tags)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error during ingestion: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

    print(f"\n✅ Ingestion complete! {'(DRY RUN - no data sent)' if args.dry_run else ''}")

    if not args.dry_run:
        print("\nNext steps:")
        base_url = os.getenv('LANGFUSE_BASE_URL', 'https://cloud.langfuse.com').strip('"').strip("'")
        print(f"1. Visit Langfuse dashboard: {base_url}")
        print("2. Filter traces by tags: 'slack', 'historical', 'vertex-ai'")
        print("3. Explore conversations by user or session")


if __name__ == "__main__":
    main()
