#!/usr/bin/env python3
"""
Ingest Slack conversation data into Langfuse for observability.

This script reads downloaded Vertex AI session data and creates
Langfuse traces and generations using OpenTelemetry.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pathlib import Path

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not available, assume env vars are set
    pass


class LangfuseIngester:
    """Ingests Slack sessions into Langfuse using OpenTelemetry."""

    def __init__(self, dry_run: bool = False, verbose: bool = False):
        self.dry_run = dry_run
        self.verbose = verbose
        self.tracer = None
        self.provider = None

        if not dry_run:
            self._initialize_tracer()

    def _initialize_tracer(self):
        """Initialize OpenTelemetry tracer with Langfuse exporter."""
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
            from openinference.semconv.trace import SpanAttributes

            # Get Langfuse credentials
            public_key = os.getenv('LANGFUSE_PUBLIC_KEY')
            secret_key = os.getenv('LANGFUSE_SECRET_KEY')
            base_url = os.getenv('LANGFUSE_BASE_URL', 'https://cloud.langfuse.com')

            if not public_key or not secret_key:
                raise ValueError(
                    "LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY must be set in .env file"
                )

            # Remove quotes if present
            public_key = public_key.strip('"').strip("'")
            secret_key = secret_key.strip('"').strip("'")
            base_url = base_url.strip('"').strip("'")

            # Langfuse OTLP endpoint
            endpoint = f"{base_url}/api/public/ingestion"

            if self.verbose:
                print(f"✓ Connecting to Langfuse at {base_url}")

            # Create OTLP exporter
            # Langfuse uses Basic auth with public:secret key
            import base64
            auth_string = f"{public_key}:{secret_key}"
            auth_bytes = auth_string.encode('ascii')
            auth_b64 = base64.b64encode(auth_bytes).decode('ascii')

            exporter = OTLPSpanExporter(
                endpoint=endpoint,
                headers={
                    "Authorization": f"Basic {auth_b64}"
                }
            )

            # Set up tracer provider
            self.provider = TracerProvider()
            processor = BatchSpanProcessor(exporter)
            self.provider.add_span_processor(processor)
            trace.set_tracer_provider(self.provider)

            # Get tracer
            self.tracer = trace.get_tracer(__name__)

            if self.verbose:
                print("✓ OpenTelemetry tracer initialized")

        except ImportError as e:
            print(f"❌ Error: Required package not installed: {e}")
            print("Run: pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Error initializing tracer: {e}")
            sys.exit(1)

    def ingest_sessions(self, sessions: List[Dict[str, Any]], tags: List[str] = None):
        """Ingest all sessions into Langfuse."""
        tags = tags or []

        success_count = 0
        error_count = 0

        for i, session in enumerate(sessions, 1):
            try:
                if self.verbose:
                    print(f"\n[{i}/{len(sessions)}] Processing session {session['session_short_id']}")

                self.ingest_session(session, tags)
                success_count += 1

            except Exception as e:
                error_count += 1
                print(f"❌ Error processing session {session.get('session_short_id', 'unknown')}: {e}")
                if self.verbose:
                    import traceback
                    traceback.print_exc()

        # Flush all pending data
        if not self.dry_run and self.provider:
            if self.verbose:
                print("\nFlushing data to Langfuse...")
            self.provider.force_flush()

        print(f"\n{'='*60}")
        print(f"Ingestion Summary:")
        print(f"  Total sessions: {len(sessions)}")
        print(f"  Successfully processed: {success_count}")
        print(f"  Errors: {error_count}")
        print(f"{'='*60}")

    def ingest_session(self, session: Dict[str, Any], tags: List[str]):
        """Ingest a single session as a Langfuse trace."""
        from openinference.semconv.trace import SpanAttributes, OpenInferenceSpanKindValues
        from opentelemetry import trace
        from opentelemetry.trace import Status, StatusCode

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

        # Create trace (root span)
        trace_timestamp = self._parse_timestamp(session['created_time'])

        with self.tracer.start_as_current_span(
            f"Slack Conversation - {slack_user_id}",
            start_time=int(trace_timestamp.timestamp() * 1e9),  # nanoseconds
            attributes={
                SpanAttributes.OPENINFERENCE_SPAN_KIND: OpenInferenceSpanKindValues.CHAIN.value,
                SpanAttributes.SESSION_ID: session_id,
                SpanAttributes.USER_ID: slack_user_id,
                "slack_user_id": slack_user_id,
                "organisation_id": org_id,
                "source": "vertex-ai-sessions",
                "category": session.get('category', 'slack'),
                "vertex_session_id": session['session_id'],
                "event_count": len(events),
                "created_time": session['created_time'],
                "updated_time": session['updated_time'],
                "tags": ",".join(tags + ["slack", "historical", "vertex-ai"])
            }
        ) as trace_span:

            if self.verbose:
                print(f"  ✓ Created trace span: vertex-{session_id}")

            # Process events as child spans
            for i, event in enumerate(events):
                self._ingest_event(event, i, events)

            # Mark trace as successful
            trace_span.set_status(Status(StatusCode.OK))

            if self.verbose:
                print(f"  ✓ Created {len(events)} event spans")

    def _ingest_event(self, event: Dict[str, Any], index: int, all_events: List):
        """Ingest a single event as a span."""
        from openinference.semconv.trace import SpanAttributes, OpenInferenceSpanKindValues
        from opentelemetry.trace import Status, StatusCode

        author = event.get('author', '')
        text = event.get('text', '')
        timestamp = self._parse_timestamp(event.get('timestamp'))
        function_calls = event.get('function_calls', [])

        # Calculate end time
        next_event = all_events[index + 1] if index + 1 < len(all_events) else None
        end_time = self._parse_timestamp(next_event['timestamp']) if next_event else timestamp

        # Determine span type and attributes
        if author == 'user':
            # User message span
            span_name = "User Message"
            span_kind = OpenInferenceSpanKindValues.CHAIN.value
            attributes = {
                SpanAttributes.OPENINFERENCE_SPAN_KIND: span_kind,
                SpanAttributes.INPUT_VALUE: text,
                SpanAttributes.INPUT_MIME_TYPE: "text/plain",
                "author": author,
                "event_id": event.get('event_id', ''),
                "event_index": index,
                "invocation_id": event.get('invocation_id', '')
            }
        else:
            # Agent response span
            output_text = text if text else None
            if not output_text and function_calls:
                output_text = f"[Tool calls: {', '.join(fc.get('name', 'unknown') for fc in function_calls)}]"

            span_name = "Agent Response"
            span_kind = OpenInferenceSpanKindValues.LLM.value
            attributes = {
                SpanAttributes.OPENINFERENCE_SPAN_KIND: span_kind,
                SpanAttributes.LLM_MODEL_NAME: "gemini-2.5-flash",
                SpanAttributes.OUTPUT_VALUE: output_text or "",
                SpanAttributes.OUTPUT_MIME_TYPE: "text/plain",
                "author": author,
                "event_id": event.get('event_id', ''),
                "event_index": index,
                "invocation_id": event.get('invocation_id', ''),
                "function_calls_count": len(function_calls)
            }

            # Add function call details if present
            if function_calls:
                for j, fc in enumerate(function_calls):
                    attributes[f"function_call.{j}.name"] = fc.get('name', '')
                    attributes[f"function_call.{j}.args"] = json.dumps(fc.get('args', {}))
                    if fc.get('response'):
                        attributes[f"function_call.{j}.response"] = json.dumps(fc.get('response', {}))

        # Create span with custom timestamps
        # Note: We don't use context manager here because we need to set custom end time
        span = self.tracer.start_span(
            span_name,
            start_time=int(timestamp.timestamp() * 1e9),  # nanoseconds
            attributes=attributes
        )
        span.set_status(Status(StatusCode.OK))
        span.end(end_time=int(end_time.timestamp() * 1e9))

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse ISO timestamp string to datetime with timezone."""
        if not timestamp_str:
            return datetime.now(timezone.utc)

        # Handle ISO format with 'Z' or timezone info
        if timestamp_str.endswith('Z'):
            timestamp_str = timestamp_str.replace('Z', '+00:00')

        dt = datetime.fromisoformat(timestamp_str)

        # Ensure timezone aware
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt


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
    print(f"Langfuse Ingestion Tool")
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
