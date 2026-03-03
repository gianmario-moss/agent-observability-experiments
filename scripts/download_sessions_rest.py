#!/usr/bin/env python3
"""
Download session data from Vertex AI Reasoning Engine using REST API.

This script downloads all sessions and events from a deployed Vertex AI
Reasoning Engine (Agent Engine) using the REST API and exports them to JSON.

Usage:
    python scripts/download_sessions_rest.py \\
        --project vanta-staging \\
        --location europe-west3 \\
        --engine-id 4894251710672797696 \\
        --output sessions.json
"""

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from google.auth import default
from google.auth.transport.requests import Request
import requests


def categorize_session(session: Dict[str, Any]) -> str:
    """Categorize a session by its origin.

    Args:
        session: Raw session object from API

    Returns:
        Category: 'playground', 'slack', or 'api_test'
    """
    user_id = session.get("userId", "")
    session_state = session.get("sessionState", {})
    slack_user_id = session_state.get("slack_user_id", "") if session_state else ""

    if user_id == "vais-query-reasoning-engine":
        return "playground"
    elif slack_user_id:
        return "slack"
    else:
        return "api_test"


class SessionDownloaderREST:
    """Downloads session data from Vertex AI Reasoning Engine using REST API."""

    def __init__(
        self,
        project_id: str,
        location: str,
        reasoning_engine_id: str,
        verbose: bool = False,
        filter_category: Optional[str] = None,
        exclude_empty: bool = False,
    ):
        """Initialize the session downloader.

        Args:
            project_id: Google Cloud project ID
            location: Google Cloud region (e.g., 'europe-west3')
            reasoning_engine_id: Reasoning engine ID
            verbose: Enable verbose output
            filter_category: Filter sessions by category ('playground', 'slack', 'api_test')
            exclude_empty: Exclude sessions with no events (typically playground)
        """
        self.project_id = project_id
        self.location = location
        self.engine_id = reasoning_engine_id
        self.verbose = verbose
        self.filter_category = filter_category
        self.exclude_empty = exclude_empty

        # API endpoint
        self.base_url = f"https://{location}-aiplatform.googleapis.com/v1beta1"
        self.parent = (
            f"projects/{project_id}/locations/{location}/"
            f"reasoningEngines/{reasoning_engine_id}"
        )

        # Get credentials
        self.credentials, _ = default()
        if self.verbose:
            print(f"Initialized SessionDownloaderREST for: {self.parent}")

    def _get_access_token(self) -> str:
        """Get access token for API authentication.

        Returns:
            Access token string
        """
        if not self.credentials.valid:
            self.credentials.refresh(Request())
        return self.credentials.token

    def _make_request(self, url: str) -> Dict[str, Any]:
        """Make authenticated GET request to Vertex AI API.

        Args:
            url: Full API URL

        Returns:
            JSON response

        Raises:
            Exception: If request fails
        """
        headers = {
            "Authorization": f"Bearer {self._get_access_token()}",
            "Content-Type": "application/json",
        }

        if self.verbose:
            print(f"Making request to: {url}")

        response = requests.get(url, headers=headers)

        if self.verbose:
            print(f"Response status: {response.status_code}")

        response.raise_for_status()
        return response.json()

    def list_all_sessions(self) -> List[Dict[str, Any]]:
        """List all sessions for the reasoning engine.

        Returns:
            List of session objects

        Raises:
            Exception: If API call fails
        """
        if self.verbose:
            print(f"\nListing sessions for reasoning engine: {self.engine_id}")

        url = f"{self.base_url}/{self.parent}/sessions"

        try:
            response = self._make_request(url)
            sessions = response.get("sessions", [])

            if self.verbose:
                print(f"Total sessions found: {len(sessions)}")
                for session in sessions:
                    print(f"  - {session.get('name', 'unknown')}")

            return sessions

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                print(f"Warning: Sessions endpoint not found. The API may not be available yet.", file=sys.stderr)
                print(f"Endpoint: {url}", file=sys.stderr)
            elif e.response.status_code == 403:
                print(f"Warning: Permission denied. Check IAM roles for this account.", file=sys.stderr)
                print(f"Required role: roles/aiplatform.user or roles/aiplatform.admin", file=sys.stderr)
            else:
                print(f"HTTP Error {e.response.status_code}: {e.response.text}", file=sys.stderr)
            raise

        except Exception as e:
            print(f"Error listing sessions: {e}", file=sys.stderr)
            raise

    def get_session_events(self, session_name: str) -> List[Dict[str, Any]]:
        """Get all events for a specific session.

        Args:
            session_name: Full session resource name

        Returns:
            List of event objects

        Raises:
            Exception: If API call fails
        """
        if self.verbose:
            print(f"\nGetting events for session: {session_name}")

        # The session name already includes the full path
        url = f"{self.base_url}/{session_name}/events"

        try:
            response = self._make_request(url)
            # API returns "sessionEvents" not "events"
            events = response.get("sessionEvents", response.get("events", []))

            if self.verbose:
                print(f"Total events found: {len(events)}")

            return events

        except requests.exceptions.HTTPError as e:
            if self.verbose:
                print(f"Could not get events: HTTP {e.response.status_code}", file=sys.stderr)
            return []

        except Exception as e:
            if self.verbose:
                print(f"Error getting session events: {e}", file=sys.stderr)
            return []

    def download_all_data(self) -> List[Dict[str, Any]]:
        """Download all sessions and their events.

        Returns:
            List of session dictionaries with nested events

        Raises:
            Exception: If download fails
        """
        if self.verbose:
            print("\n" + "=" * 60)
            print("STARTING SESSION DATA DOWNLOAD")
            if self.filter_category:
                print(f"Filter: category={self.filter_category}")
            if self.exclude_empty:
                print("Filter: exclude_empty=True")
            print("=" * 60)

        all_data = []
        sessions = self.list_all_sessions()
        filtered_count = 0
        excluded_count = 0

        for i, session in enumerate(sessions, 1):
            # Categorize session
            category = categorize_session(session)

            # Apply category filter
            if self.filter_category and category != self.filter_category:
                filtered_count += 1
                if self.verbose:
                    print(f"\n[{i}/{len(sessions)}] Skipping session (category={category}): {session.get('name')}")
                continue

            if self.verbose:
                print(f"\n[{i}/{len(sessions)}] Processing session (category={category}): {session.get('name')}")

            session_data = {
                "session_id": session.get("name"),
                "session_short_id": session.get("name", "").split("/")[-1] if session.get("name") else None,
                "created_time": session.get("createTime"),
                "updated_time": session.get("updateTime"),
                "metadata": session.get("metadata", {}),
                "category": category,  # Add category to exported data
                "events": [],
                "raw_session": session,  # Include full session object for debugging
            }

            try:
                events = self.get_session_events(session.get("name"))
                for event in events:
                    # Extract content based on author and structure
                    author = event.get("author", "")
                    content = event.get("content", {})
                    parts = content.get("parts", [])

                    # Extract text from parts
                    text_content = ""
                    function_calls = []
                    for part in parts:
                        if "text" in part:
                            text_content += part["text"]
                        elif "functionCall" in part:
                            function_calls.append(part["functionCall"])
                        elif "functionResponse" in part:
                            function_calls.append(part["functionResponse"])

                    event_data = {
                        "event_id": event.get("name"),
                        "timestamp": event.get("timestamp"),
                        "author": author,
                        "text": text_content,
                        "function_calls": function_calls,
                        "invocation_id": event.get("invocationId"),
                        "raw_event": event,  # Include full event for debugging
                    }
                    session_data["events"].append(event_data)

                if self.verbose and events:
                    print(f"  ✓ {len(events)} events downloaded")

            except Exception as e:
                print(f"  Warning: Could not get events for session {session.get('name')}: {e}", file=sys.stderr)
                session_data["error"] = str(e)

            # Apply exclude_empty filter
            if self.exclude_empty and len(session_data["events"]) == 0:
                excluded_count += 1
                if self.verbose:
                    print(f"  Excluding empty session")
                continue

            all_data.append(session_data)

        if self.verbose:
            print("\n" + "=" * 60)
            print(f"DOWNLOAD COMPLETE - {len(all_data)} sessions retrieved")
            if filtered_count > 0:
                print(f"  Filtered out: {filtered_count} sessions (by category)")
            if excluded_count > 0:
                print(f"  Excluded: {excluded_count} empty sessions")
            print("=" * 60)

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

        file_size = len(json.dumps(data, indent=2, default=str))
        if self.verbose:
            print(f"Export complete: {output_file} ({file_size:,} bytes)")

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
        sessions_with_events = sum(1 for session in data if len(session.get("events", [])) > 0)

        print(f"Total Sessions: {total_sessions}")
        print(f"Sessions with Events: {sessions_with_events}")
        print(f"Sessions with Errors: {sessions_with_errors}")
        print(f"Total Events: {total_events}")

        if total_sessions > 0 and total_events > 0:
            avg_events = total_events / sessions_with_events if sessions_with_events > 0 else 0
            print(f"Average Events per Session: {avg_events:.2f}")

        # Category breakdown
        categories = {"playground": 0, "slack": 0, "api_test": 0}
        for session in data:
            category = session.get("category", "unknown")
            if category in categories:
                categories[category] += 1

        if any(categories.values()):
            print(f"\nSession Categories:")
            for category, count in categories.items():
                if count > 0:
                    pct = (count / total_sessions * 100) if total_sessions > 0 else 0
                    print(f"  {category.capitalize()}: {count} ({pct:.1f}%)")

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
                print(f"\nDate Range:")
                print(f"  Earliest: {all_timestamps[0]}")
                print(f"  Latest: {all_timestamps[-1]}")

        # Sample session info
        if total_sessions > 0:
            print(f"\nSample Sessions:")
            for session in data[:3]:
                session_id = session.get("session_short_id") or session.get("session_id", "unknown")
                event_count = len(session.get("events", []))
                print(f"  - {session_id}: {event_count} events")

        print("=" * 60)


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Download session data from Vertex AI Reasoning Engine (REST API)"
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
    parser.add_argument(
        "--filter",
        choices=["playground", "slack", "api_test"],
        help="Filter sessions by category",
    )
    parser.add_argument(
        "--exclude-empty",
        action="store_true",
        help="Exclude sessions with no events (typically playground)",
    )

    args = parser.parse_args()

    try:
        # Create downloader instance
        downloader = SessionDownloaderREST(
            project_id=args.project,
            location=args.location,
            reasoning_engine_id=args.engine_id,
            verbose=args.verbose,
            filter_category=args.filter,
            exclude_empty=args.exclude_empty,
        )

        # Download all session data
        data = downloader.download_all_data()

        # Export to JSON
        downloader.export_to_json(data, args.output)

        # Print statistics if requested
        if args.stats or args.verbose:
            downloader.print_stats(data)

        print(f"\n✅ Successfully downloaded session data to: {args.output}")
        return 0

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
