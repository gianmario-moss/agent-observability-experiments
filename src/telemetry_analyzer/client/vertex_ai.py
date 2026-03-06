"""Vertex AI REST API client for fetching sessions and events."""

import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from google.auth import default
from google.auth.transport.requests import Request
from tqdm import tqdm

from ..models.event import Event, FunctionCall
from ..models.session import Session, SessionCategory


class VertexAIClient:
    """Client for fetching telemetry data from Vertex AI Reasoning Engine.

    Attributes:
        project_id: Google Cloud project ID
        location: Google Cloud location (e.g., 'europe-west3')
        agent_id: Reasoning Engine ID
        verbose: Enable verbose logging
    """

    def __init__(
        self,
        project_id: str,
        location: str,
        agent_id: str,
        verbose: bool = False,
    ):
        """Initialize Vertex AI client.

        Args:
            project_id: Google Cloud project ID
            location: Google Cloud location
            agent_id: Reasoning Engine ID
            verbose: Enable verbose logging
        """
        self.project_id = project_id
        self.location = location
        self.agent_id = agent_id
        self.verbose = verbose

        # API endpoint
        self.base_url = f"https://{location}-aiplatform.googleapis.com/v1beta1"
        self.parent = (
            f"projects/{project_id}/locations/{location}/"
            f"reasoningEngines/{agent_id}"
        )

        # Get credentials
        self.credentials, _ = default()

        if self.verbose:
            print(f"Initialized VertexAIClient for: {self.parent}")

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
            requests.HTTPError: If request fails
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

    def _categorize_session(self, raw_session: Dict[str, Any]) -> SessionCategory:
        """Categorize a session by its origin.

        Args:
            raw_session: Raw session object from API

        Returns:
            Session category
        """
        user_id = raw_session.get("userId", "")
        session_state = raw_session.get("sessionState", {})
        slack_user_id = (
            session_state.get("slack_user_id", "") if session_state else ""
        )

        if user_id == "vais-query-reasoning-engine":
            return SessionCategory.PLAYGROUND
        elif slack_user_id:
            return SessionCategory.SLACK
        else:
            return SessionCategory.API_TEST

    def _parse_event(self, raw_event: Dict[str, Any]) -> Event:
        """Parse raw event data into Event model.

        Args:
            raw_event: Raw event object from API

        Returns:
            Parsed Event object
        """
        author = raw_event.get("author", "")
        content = raw_event.get("content", {})
        parts = content.get("parts", [])

        # Extract text and function calls from parts
        text_content = ""
        function_calls = []

        for part in parts:
            if "text" in part:
                text_content += part["text"]
            elif "functionCall" in part:
                fc_data = part["functionCall"]
                function_calls.append(
                    FunctionCall(
                        name=fc_data.get("name", ""),
                        arguments=fc_data.get("args", {}),
                    )
                )
            elif "functionResponse" in part:
                fr_data = part["functionResponse"]
                function_calls.append(
                    FunctionCall(
                        name=fr_data.get("name", ""),
                        arguments={},
                        result=fr_data.get("response", {}),
                    )
                )

        return Event(
            id=raw_event.get("name", ""),
            timestamp=raw_event.get("timestamp", ""),
            author=author,
            text=text_content,
            function_calls=function_calls,
            invocation_id=raw_event.get("invocationId"),
        )

    def _list_all_sessions(self) -> List[Dict[str, Any]]:
        """List all sessions for the reasoning engine.

        Returns:
            List of raw session objects

        Raises:
            requests.HTTPError: If API call fails
        """
        if self.verbose:
            print(f"\nListing sessions for reasoning engine: {self.agent_id}")

        url = f"{self.base_url}/{self.parent}/sessions"

        try:
            response = self._make_request(url)
            sessions = response.get("sessions", [])

            if self.verbose:
                print(f"Total sessions found: {len(sessions)}")

            return sessions

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                print(
                    "Warning: Sessions endpoint not found. The API may not be available yet.",
                    file=sys.stderr,
                )
                print(f"Endpoint: {url}", file=sys.stderr)
            elif e.response.status_code == 403:
                print(
                    "Warning: Permission denied. Check IAM roles for this account.",
                    file=sys.stderr,
                )
                print(
                    "Required role: roles/aiplatform.user or roles/aiplatform.admin",
                    file=sys.stderr,
                )
            else:
                print(
                    f"HTTP Error {e.response.status_code}: {e.response.text}",
                    file=sys.stderr,
                )
            raise

    def _get_session_events(self, session_name: str) -> List[Event]:
        """Get all events for a specific session.

        Args:
            session_name: Full session resource name

        Returns:
            List of parsed Event objects
        """
        url = f"{self.base_url}/{session_name}/events"

        try:
            response = self._make_request(url)
            raw_events = response.get("sessionEvents", response.get("events", []))

            if self.verbose:
                print(f"  Found {len(raw_events)} events")

            return [self._parse_event(event) for event in raw_events]

        except requests.exceptions.HTTPError:
            if self.verbose:
                print(f"  Could not get events for session", file=sys.stderr)
            return []
        except Exception as e:
            if self.verbose:
                print(f"  Error parsing events: {e}", file=sys.stderr)
            return []

    def fetch_sessions(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        include_events: bool = True,
    ) -> List[Session]:
        """Fetch sessions from Vertex AI.

        Args:
            start_date: Optional start date filter (not yet supported by API)
            end_date: Optional end date filter (not yet supported by API)
            include_events: Whether to fetch events for each session

        Returns:
            List of Session objects with events populated
        """
        if self.verbose:
            print("\n" + "=" * 60)
            print("FETCHING SESSION DATA")
            print("=" * 60)

        # Fetch all sessions
        raw_sessions = self._list_all_sessions()

        sessions = []
        iterator = (
            tqdm(raw_sessions, desc="Processing sessions")
            if not self.verbose
            else raw_sessions
        )

        for i, raw_session in enumerate(iterator, 1):
            if self.verbose:
                print(f"\n[{i}/{len(raw_sessions)}] Processing: {raw_session.get('name')}")

            # Parse basic session info
            session_name = raw_session.get("name", "")
            session_id_parts = session_name.split("/")
            short_id = session_id_parts[-1] if session_id_parts else ""

            category = self._categorize_session(raw_session)

            # Extract user and organization info
            session_state = raw_session.get("sessionState", {})
            user_id = raw_session.get("userId", "")
            organisation_id = (
                session_state.get("organisation_id", "") if session_state else None
            )
            slack_user_id = (
                session_state.get("slack_user_id", "") if session_state else None
            )

            # Create session object
            session = Session(
                id=session_name,
                short_id=short_id,
                created_time=raw_session.get("createTime", ""),
                updated_time=raw_session.get("updateTime"),
                category=category,
                user_id=user_id,
                organisation_id=organisation_id,
                slack_user_id=slack_user_id,
                events=[],
            )

            # Fetch events if requested
            if include_events:
                try:
                    events = self._get_session_events(session_name)
                    session.events = events
                except Exception as e:
                    if self.verbose:
                        print(f"  Warning: Could not fetch events: {e}", file=sys.stderr)

            sessions.append(session)

        if self.verbose:
            print("\n" + "=" * 60)
            print(f"FETCH COMPLETE - {len(sessions)} sessions retrieved")
            print("=" * 60)

        return sessions
