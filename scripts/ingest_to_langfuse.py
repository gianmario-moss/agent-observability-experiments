#!/usr/bin/env python3
"""
Ingest Slack conversation data into Langfuse matching ADK auto-instrumentation format.

This script creates traces that match the exact structure produced by Google ADK
with OpenInference auto-instrumentation.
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

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class LangfuseIngester:
    """Ingests Slack sessions into Langfuse matching ADK instrumentation pattern."""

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
        """Ingest a single session as multiple traces (one per turn)."""
        session_id = session['session_short_id']
        raw_session = session.get('raw_session', {})
        session_state = raw_session.get('sessionState', {})

        slack_user_id = session_state.get('slack_user_id', 'unknown')
        org_id = session_state.get('organisation_id', 'unknown')
        events = session.get('events', [])

        # Group events by invocation_id
        invocations = defaultdict(list)
        for event in events:
            inv_id = event.get('invocation_id', 'unknown')
            invocations[inv_id].append(event)

        if self.verbose:
            print(f"  User: {slack_user_id}")
            print(f"  Invocations: {len(invocations)}")

        if self.dry_run:
            print(f"  [DRY RUN] Would create {len(invocations)} traces")
            return len(invocations)

        traces_created = 0

        for inv_idx, (inv_id, inv_events) in enumerate(sorted(invocations.items()), 1):
            try:
                self._ingest_invocation(
                    session_id=session_id,
                    invocation_id=inv_id,
                    invocation_index=inv_idx,
                    events=inv_events,
                    slack_user_id=slack_user_id,
                    org_id=org_id,
                    tags=tags
                )
                traces_created += 1
            except Exception as e:
                print(f"  ⚠️  Error for invocation {inv_idx}: {e}")

        if self.verbose:
            print(f"  ✓ Created {traces_created} traces")

        return traces_created

    def _ingest_invocation(
        self,
        session_id: str,
        invocation_id: str,
        invocation_index: int,
        events: List[Dict],
        slack_user_id: str,
        org_id: str,
        tags: List[str]
    ):
        """Create trace matching ADK auto-instrumentation format."""

        # Find user and agent events
        user_events = [e for e in events if e.get('author') == 'user']
        agent_events = [e for e in events if e.get('author') != 'user']

        if not user_events:
            return

        user_event = user_events[0]
        user_message = user_event.get('text', '')

        # Get timestamps
        start_time = self._format_timestamp(events[0].get('timestamp'))
        end_time = self._format_timestamp(events[-1].get('timestamp'))

        # Trace ID
        trace_id = invocation_id or f"vertex-{session_id}-inv-{invocation_index}"

        # Build input matching ADK format
        trace_input = {
            "user_id": slack_user_id,
            "session_id": session_id,
            "invocation_id": invocation_id,
            "new_message": {
                "parts": [{"text": user_message}],
                "role": "user"
            },
            "state_delta": None,
            "run_config": None
        }

        # Build output matching ADK format
        agent_text = ""
        function_calls_data = []

        for agent_event in agent_events:
            text = agent_event.get('text', '')
            if text:
                agent_text = text

            for fc in agent_event.get('function_calls', []):
                function_calls_data.append(fc)

        trace_output = {
            "model_version": "gemini-2.5-flash",
            "content": {
                "parts": [{"text": agent_text}] if agent_text else [],
                "role": "model"
            },
            "finish_reason": "STOP",
            "invocation_id": invocation_id,
            "author": "receipt_chaser"
        }

        # Build batch
        batch = []

        # 1. Create trace
        batch.append({
            'id': f"{trace_id}-create",
            'type': 'trace-create',
            'timestamp': start_time,
            'body': {
                'id': trace_id,
                'name': 'invocation [receipt_chaser]',
                'userId': slack_user_id,
                'sessionId': session_id,
                'input': trace_input,
                'output': trace_output,
                'metadata': {
                    'attributes': {
                        'input.mime_type': 'application/json',
                        'user.id': slack_user_id,
                        'session.id': session_id,
                        'output.mime_type': 'application/json',
                        'openinference.span.kind': 'CHAIN'
                    },
                    'source': 'vertex-ai-sessions',
                    'organisation_id': org_id,
                    'invocation_index': invocation_index
                },
                'tags': tags
            }
        })

        # 2. Create root CHAIN observation
        obs_chain_id = f"{trace_id}-obs-chain"
        batch.append({
            'id': obs_chain_id,
            'type': 'span-create',
            'timestamp': start_time,
            'body': {
                'id': obs_chain_id,
                'traceId': trace_id,
                'name': 'invocation [receipt-chaser-agent]',
                'startTime': start_time,
                'endTime': end_time,
                'input': trace_input,
                'output': trace_output,
                'metadata': {
                    'openinference.span.kind': 'CHAIN'
                }
            }
        })

        # 3. Create AGENT observation
        obs_agent_id = f"{trace_id}-obs-agent"
        batch.append({
            'id': obs_agent_id,
            'type': 'span-create',
            'timestamp': start_time,
            'body': {
                'id': obs_agent_id,
                'traceId': trace_id,
                'parentObservationId': obs_chain_id,
                'name': 'agent_run [receipt_chaser]',
                'startTime': start_time,
                'endTime': end_time,
                'metadata': {
                    'openinference.span.kind': 'AGENT'
                }
            }
        })

        # 4. Create GENERATION observations (one or more)
        for gen_idx, agent_event in enumerate(agent_events):
            if agent_event.get('text') or agent_event.get('function_calls'):
                obs_gen_id = f"{trace_id}-obs-gen-{gen_idx}"
                batch.append({
                    'id': obs_gen_id,
                    'type': 'generation-create',
                    'timestamp': start_time,
                    'body': {
                        'id': obs_gen_id,
                        'traceId': trace_id,
                        'parentObservationId': obs_agent_id,
                        'name': 'call_llm',
                        'startTime': start_time,
                        'endTime': end_time,
                        'model': 'gemini-2.5-flash',
                        'input': user_message,
                        'output': agent_event.get('text', ''),
                        'metadata': {
                            'openinference.span.kind': 'LLM'
                        }
                    }
                })

        # 5. Create TOOL observations
        for tool_idx, fc in enumerate(function_calls_data):
            obs_tool_id = f"{trace_id}-obs-tool-{tool_idx}"
            batch.append({
                'id': obs_tool_id,
                'type': 'span-create',
                'timestamp': start_time,
                'body': {
                    'id': obs_tool_id,
                    'traceId': trace_id,
                    'parentObservationId': obs_agent_id,
                    'name': fc.get('name', 'unknown_tool'),
                    'startTime': start_time,
                    'endTime': start_time,
                    'input': fc.get('args', {}),
                    'output': fc.get('response', {}),
                    'metadata': {
                        'openinference.span.kind': 'TOOL',
                        'tool_name': fc.get('name', 'unknown')
                    }
                }
            })

        # Send batch
        try:
            response = requests.post(
                f'{self.base_url}/api/public/ingestion',
                headers=self.headers,
                json={'batch': batch},
                timeout=30
            )

            if response.status_code != 207:
                print(f"    ❌ API error: {response.status_code}")

        except Exception as e:
            print(f"    ❌ Failed to send: {e}")
            raise

    def _format_timestamp(self, timestamp_str: str) -> str:
        """Format timestamp for Langfuse API."""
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
        description="Ingest Slack conversations matching ADK auto-instrumentation format"
    )
    parser.add_argument("input_file", help="Path to slack_sessions.json")
    parser.add_argument("--session-id", help="Ingest only specific session")
    parser.add_argument("--tags", nargs="+", default=[], help="Additional tags")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")

    args = parser.parse_args()

    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"❌ Error: File not found: {args.input_file}")
        sys.exit(1)

    try:
        with open(input_path) as f:
            sessions = json.load(f)
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        sys.exit(1)

    if args.session_id:
        sessions = [s for s in sessions if s.get('session_short_id') == args.session_id]
        if not sessions:
            print(f"❌ Session {args.session_id} not found")
            sys.exit(1)

    print(f"{'='*60}")
    print(f"Langfuse Ingestion (ADK Format)")
    print(f"{'='*60}")
    print(f"Sessions: {len(sessions)}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print(f"Pattern: ADK auto-instrumentation format")
    print(f"{'='*60}\n")

    try:
        ingester = LangfuseIngester(dry_run=args.dry_run, verbose=args.verbose)
        ingester.ingest_sessions(sessions, tags=args.tags)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

    print(f"\n✅ Complete!")


if __name__ == "__main__":
    main()
