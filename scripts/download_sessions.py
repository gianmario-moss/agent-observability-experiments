#!/usr/bin/env python3
"""
Download session data from Vertex AI Reasoning Engine.

This script downloads all sessions and events from a deployed Vertex AI
Reasoning Engine (Agent Engine) and exports them to JSON format for analysis.

Usage:
    python scripts/download_sessions.py \\
        --project vanta-staging \\
        --location europe-west3 \\
        --engine-id 4894251710672797696 \\
        --output sessions.json
"""

import argparse
import json
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

from google.cloud import aiplatform
from google.api_core import exceptions as api_exceptions


class SessionDownloader:
    """Downloads session data from Vertex AI Reasoning Engine."""

    def __init__(
        self,
        project_id: str,
        location: str,
        reasoning_engine_id: str,
        verbose: bool = False,
    ):
        """Initialize the session downloader.

        Args:
            project_id: Google Cloud project ID
            location: Google Cloud region (e.g., 'europe-west3')
            reasoning_engine_id: Reasoning engine ID
            verbose: Enable verbose output
        """
        self.project_id = project_id
        self.location = location
        self.engine_id = reasoning_engine_id
        self.verbose = verbose
        self.parent = (
            f"projects/{project_id}/locations/{location}/"
            f"reasoningEngines/{reasoning_engine_id}"
        )

        # Initialize Vertex AI client
        aiplatform.init(project=project_id, location=location)

        if self.verbose:
            print(f"Initialized SessionDownloader for: {self.parent}")

    def list_all_sessions(self) -> List[Any]:
        """List all sessions for the reasoning engine.

        Returns:
            List of session objects

        Raises:
            Exception: If API call fails
        """
        if self.verbose:
            print(f"Listing sessions for reasoning engine: {self.engine_id}")

        try:
            # Try using the reasoning engine client
            from google.cloud.aiplatform_v1beta1 import (
                ReasoningEngineExecutionServiceClient,
            )

            client = ReasoningEngineExecutionServiceClient(
                client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
            )

            # List sessions using the v1beta1 API
            request = {"parent": self.parent}
            sessions = []

            try:
                response = client.list_sessions(request=request)
                for session in response:
                    sessions.append(session)
                    if self.verbose:
                        print(f"  Found session: {session.name}")
            except AttributeError:
                # Method might not exist - try alternative approach
                if self.verbose:
                    print("list_sessions method not available, trying alternative approach")
                raise NotImplementedError("Sessions API not yet implemented in SDK")

            if self.verbose:
                print(f"Total sessions found: {len(sessions)}")

            return sessions

        except Exception as e:
            print(f"Error listing sessions: {e}", file=sys.stderr)
            print("\nNote: The Sessions API may not be available yet in the Python SDK.", file=sys.stderr)
            print("You may need to use the REST API directly or wait for SDK support.", file=sys.stderr)
            raise

    def get_session_events(self, session_name: str) -> List[Any]:
        """Get all events for a specific session.

        Args:
            session_name: Full session resource name

        Returns:
            List of event objects

        Raises:
            Exception: If API call fails
        """
        if self.verbose:
            print(f"Getting events for session: {session_name}")

        try:
            from google.cloud.aiplatform_v1beta1 import (
                ReasoningEngineExecutionServiceClient,
            )

            client = ReasoningEngineExecutionServiceClient(
                client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
            )

            # List session events
            request = {"parent": session_name}
            events = []

            try:
                response = client.list_session_events(request=request)
                for event in response:
                    events.append(event)
                    if self.verbose:
                        print(f"  Found event: {event.name}")
            except AttributeError:
                if self.verbose:
                    print("list_session_events method not available")
                raise NotImplementedError("Session Events API not yet implemented in SDK")

            if self.verbose:
                print(f"Total events found: {len(events)}")

            return events

        except Exception as e:
            print(f"Error getting session events: {e}", file=sys.stderr)
            raise

    def download_all_data(self) -> List[Dict[str, Any]]:
        """Download all sessions and their events.

        Returns:
            List of session dictionaries with nested events

        Raises:
            Exception: If download fails
        """
        if self.verbose:
            print("\nStarting session data download...")

        all_data = []
        sessions = self.list_all_sessions()

        for session in sessions:
            if self.verbose:
                print(f"\nProcessing session: {session.name}")

            session_data = {
                "session_id": session.name,
                "created_time": str(session.create_time) if hasattr(session, "create_time") else None,
                "updated_time": str(session.update_time) if hasattr(session, "update_time") else None,
                "events": [],
            }

            try:
                events = self.get_session_events(session.name)
                for event in events:
                    event_data = {
                        "event_id": event.name,
                        "timestamp": str(event.create_time) if hasattr(event, "create_time") else None,
                        "user_input": getattr(event, "query", getattr(event, "user_message", None)),
                        "agent_response": getattr(event, "response", getattr(event, "agent_response", None)),
                        "tool_calls": getattr(event, "actions", getattr(event, "tool_calls", [])),
                    }
                    session_data["events"].append(event_data)
            except Exception as e:
                print(f"Warning: Could not get events for session {session.name}: {e}", file=sys.stderr)
                session_data["error"] = str(e)

            all_data.append(session_data)

        if self.verbose:
            print(f"\nDownload complete. Total sessions: {len(all_data)}")

        return all_data

    def export_to_json(self, data: List[Dict[str, Any]], output_file: str) -> None:
        """Export session data to JSON file.

        Args:
            data: Session data to export
            output_file: Path to output JSON file
        """
        if self.verbose:
            print(f"\nExporting to: {output_file}")

        with open(output_file, "w") as f:
            json.dump(data, f, indent=2, default=str)

        if self.verbose:
            print(f"Export complete: {output_file}")

    def print_stats(self, data: List[Dict[str, Any]]) -> None:
        """Print summary statistics about the downloaded data.

        Args:
            data: Session data
        """
        print("\n" + "=" * 60)
        print("SESSION DATA SUMMARY")
        print("=" * 60)

        total_sessions = len(data)
        total_events = sum(len(session.get("events", [])) for session in data)
        sessions_with_errors = sum(1 for session in data if "error" in session)

        print(f"Total Sessions: {total_sessions}")
        print(f"Total Events: {total_events}")
        print(f"Sessions with Errors: {sessions_with_errors}")

        if total_sessions > 0:
            avg_events = total_events / total_sessions
            print(f"Average Events per Session: {avg_events:.2f}")

            # Find date range
            all_timestamps = []
            for session in data:
                if session.get("created_time"):
                    all_timestamps.append(session["created_time"])
                for event in session.get("events", []):
                    if event.get("timestamp"):
                        all_timestamps.append(event["timestamp"])

            if all_timestamps:
                all_timestamps.sort()
                print(f"Earliest Timestamp: {all_timestamps[0]}")
                print(f"Latest Timestamp: {all_timestamps[-1]}")

        print("=" * 60)


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Download session data from Vertex AI Reasoning Engine"
    )
    parser.add_argument(
        "--project",
        required=True,
        help="Google Cloud project ID",
    )
    parser.add_argument(
        "--location",
        required=True,
        help="Google Cloud location (e.g., europe-west3)",
    )
    parser.add_argument(
        "--engine-id",
        required=True,
        help="Reasoning Engine ID",
    )
    parser.add_argument(
        "--output",
        default="sessions.json",
        help="Output JSON file path (default: sessions.json)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show summary statistics",
    )

    args = parser.parse_args()

    try:
        # Create downloader instance
        downloader = SessionDownloader(
            project_id=args.project,
            location=args.location,
            reasoning_engine_id=args.engine_id,
            verbose=args.verbose,
        )

        # Download all session data
        data = downloader.download_all_data()

        # Export to JSON
        downloader.export_to_json(data, args.output)

        # Print statistics if requested
        if args.stats or args.verbose:
            downloader.print_stats(data)

        print(f"\n✅ Successfully downloaded session data to: {args.output}")

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
