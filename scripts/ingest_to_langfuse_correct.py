#!/usr/bin/env python3
"""
Ingest Slack conversation data into Langfuse matching ADK instrumentation pattern.

This script creates one trace per conversation turn (invocation), with all traces
linked by sessionId, matching how Google ADK auto-instrumentation works.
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
from collections import defaultdict

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class LangfuseIngester:
    """Ingests Slack sessions into Langfuse matching ADK pattern."""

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
        total_traces = 0

        for i, session in enumerate(sessions, 1):
            try:
                if self.verbose:
                    print(f"\n[{i}/{len(sessions)}] Processing session {session['session_short_id']}")

                traces_created = self.ingest_session(session, all_tags)
                success_count += 1
                total_traces += traces_created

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
        print(f"  Total traces created: {total_traces}")
        print(f"  Errors: {error_count}")
        print(f"{'='*60}")

    def ingest_session(self, session: Dict[str, Any], tags: List[str]) -> int:
        """Ingest a single session as multiple Langfuse traces (one per turn)."""
        # Extract session metadata
        session_id = session['session_short_id']
        raw_session = session.get('raw_session', {})
        session_state = raw_session.get('sessionState', {})

        slack_user_id = session_state.get('slack_user_id', 'unknown')
        org_id = session_state.get('organisation_id', 'unknown')
        events = session.get('events', [])

        # Group events by invocation_id (one invocation = one turn)
        invocations = defaultdict(list)
        for event in events:
            inv_id = event.get('invocation_id', 'unknown')
            invocations[inv_id].append(event)

        if self.verbose:
            print(f"  User: {slack_user_id}")
            print(f"  Organization: {org_id}")
            print(f"  Events: {len(events)}")
            print(f"  Invocations (turns): {len(invocations)}")

        if self.dry_run:
            print(f"  [DRY RUN] Would create {len(invocations)} traces for session {session_id}")
            return len(invocations)

        # Create one trace per invocation
        traces_created = 0
        conversation_history = []

        for inv_idx, (inv_id, inv_events) in enumerate(sorted(invocations.items()), 1):
            try:
                self._ingest_invocation(
                    session_id=session_id,
                    invocation_id=inv_id,
                    invocation_index=inv_idx,
                    events=inv_events,
                    conversation_history=conversation_history.copy(),
                    slack_user_id=slack_user_id,
                    org_id=org_id,
                    tags=tags
                )
                traces_created += 1

                # Add this turn to conversation history for next turn
                for event in inv_events:
                    author = event.get('author', '')
                    text = event.get('text', '')
                    if text:
                        conversation_history.append({
                            'role': 'user' if author == 'user' else 'assistant',
                            'content': text
                        })

            except Exception as e:
                print(f"  ⚠️  Error creating trace for invocation {inv_id}: {e}")
                if self.verbose:
                    import traceback
                    traceback.print_exc()

        if self.verbose:
            print(f"  ✓ Created {traces_created} traces")

        return traces_created

    def _ingest_invocation(
        self,
        session_id: str,
        invocation_id: str,
        invocation_index: int,
        events: List[Dict],
        conversation_history: List[Dict],
        slack_user_id: str,
        org_id: str,
        tags: List[str]
    ):
        """Create one trace for one invocation (turn)."""

        # Separate user and agent events
        user_events = [e for e in events if e.get('author') == 'user']
        agent_events = [e for e in events if e.get('author') != 'user']

        if not user_events:
            # Skip invocations without user message
            return

        user_event = user_events[0]
        user_message = user_event.get('text', '')

        # Get timestamps
        first_timestamp = self._format_timestamp(events[0].get('timestamp'))
        last_timestamp = self._format_timestamp(events[-1].get('timestamp'))

        # Trace ID based on invocation
        trace_id = f"vertex-{session_id}-inv-{invocation_index}"

        # Build input (conversation history + current message)
        input_messages = conversation_history + [{
            'role': 'user',
            'content': user_message
        }]

        # Get agent response and tool calls
        agent_output = ""
        tool_calls = []

        for agent_event in agent_events:
            text = agent_event.get('text', '')
            if text:
                agent_output = text  # Last non-empty text is the final response

            function_calls = agent_event.get('function_calls', [])
            tool_calls.extend(function_calls)

        # Build batch
        batch = []

        # 1. Create trace
        batch.append({
            'id': f"{trace_id}-create",
            'type': 'trace-create',
            'timestamp': first_timestamp,
            'body': {
                'id': trace_id,
                'name': f"invocation [receipt_agent] - Turn {invocation_index}",
                'userId': slack_user_id,
                'sessionId': session_id,  # All traces share same session
                'metadata': {
                    'source': 'vertex-ai-sessions',
                    'invocation_id': invocation_id,
                    'invocation_index': invocation_index,
                    'organisation_id': org_id,
                    'tool_calls_count': len(tool_calls)
                },
                'tags': tags,
                'input': input_messages,
                'output': agent_output
            }
        })

        # 2. Create LLM generation span
        generation_id = f"{trace_id}-generation"
        batch.append({
            'id': generation_id,
            'type': 'generation-create',
            'timestamp': first_timestamp,
            'body': {
                'id': generation_id,
                'traceId': trace_id,
                'name': 'LLM Generation',
                'startTime': first_timestamp,
                'endTime': last_timestamp,
                'model': 'gemini-2.5-flash',
                'input': input_messages,
                'output': agent_output,
                'metadata': {
                    'conversation_turn': invocation_index,
                    'tool_calls_count': len(tool_calls)
                }
            }
        })

        # 3. Create spans for tool calls
        for tool_idx, tool_call in enumerate(tool_calls):
            tool_name = tool_call.get('name', 'unknown')
            tool_args = tool_call.get('args', {})
            tool_response = tool_call.get('response', {})

            span_id = f"{trace_id}-tool-{tool_idx}"
            batch.append({
                'id': span_id,
                'type': 'span-create',
                'timestamp': first_timestamp,
                'body': {
                    'id': span_id,
                    'traceId': trace_id,
                    'parentObservationId': generation_id,  # Child of generation
                    'name': f"Tool: {tool_name}",
                    'startTime': first_timestamp,
                    'endTime': first_timestamp,  # Approximate
                    'input': tool_args,
                    'output': tool_response,
                    'metadata': {
                        'tool_name': tool_name
                    }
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
                result = response.json()
                errors = result.get('errors', [])
                if errors and self.verbose:
                    print(f"    ⚠️  {len(errors)} errors in invocation {invocation_index}")
            else:
                print(f"    ❌ API error for invocation {invocation_index}: {response.status_code}")

        except Exception as e:
            print(f"    ❌ Failed to send invocation {invocation_index}: {e}")
            raise

    def _format_timestamp(self, timestamp_str: str) -> str:
        """Format timestamp for Langfuse API (ISO 8601 with Z)."""
        if not timestamp_str:
            return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

        if timestamp_str.endswith('Z'):
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        else:
            dt = datetime.fromisoformat(timestamp_str)

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt.isoformat().replace('+00:00', 'Z')


def main():
    parser = argparse.ArgumentParser(
        description="Ingest Slack conversations into Langfuse (ADK-style: one trace per turn)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry-run to preview
  %(prog)s slack_sessions.json --dry-run --verbose

  # Ingest all sessions
  %(prog)s slack_sessions.json --verbose

  # Ingest specific session
  %(prog)s slack_sessions.json --session-id 4631508563808747520 --verbose
        """
    )
    parser.add_argument("input_file", help="Path to slack_sessions.json file")
    parser.add_argument("--session-id", help="Ingest only specific session ID")
    parser.add_argument("--tags", nargs="+", default=[], help="Additional tags")
    parser.add_argument("--dry-run", action="store_true", help="Preview without ingesting")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")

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
    except Exception as e:
        print(f"❌ Error reading {args.input_file}: {e}")
        sys.exit(1)

    # Filter if session-id specified
    if args.session_id:
        original_count = len(sessions)
        sessions = [s for s in sessions if s.get('session_short_id') == args.session_id]
        if not sessions:
            print(f"❌ Error: Session ID {args.session_id} not found")
            sys.exit(1)
        print(f"Filtered to 1 session (out of {original_count} total)")

    print(f"{'='*60}")
    print(f"Langfuse Ingestion Tool (ADK Pattern)")
    print(f"{'='*60}")
    print(f"Input file: {args.input_file}")
    print(f"Sessions to process: {len(sessions)}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print(f"Pattern: One trace per turn, linked by sessionId")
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
        print(f"\n❌ Fatal error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

    print(f"\n✅ Ingestion complete! {'(DRY RUN)' if args.dry_run else ''}")

    if not args.dry_run:
        base_url = os.getenv('LANGFUSE_BASE_URL', 'http://localhost:3000').strip('"').strip("'")
        print(f"\nView traces at: {base_url}")
        print("Filter by sessionId to see all turns in a conversation")


if __name__ == "__main__":
    main()
