"""Vertex AI REST API client for fetching sessions and events."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

import requests
from google.auth import default
from google.auth.transport.requests import Request
from tqdm import tqdm

from ..models.event import Event, FunctionCall
from ..models.session import Session, SessionCategory

logger = logging.getLogger(__name__)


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

        # Set logger level based on verbose flag
        if self.verbose:
            logger.setLevel(logging.DEBUG)

        logger.info(f"Initialized VertexAIClient for: {self.parent}")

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

        logger.debug(f"Making request to: {url}")

        response = requests.get(url, headers=headers)

        logger.debug(f"Response status: {response.status_code}")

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
            session_state.get("slack_user_id") if session_state else None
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

    def _build_date_filter(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> str:
        """Build filter expression for date range.

        Args:
            start_date: Optional start date
            end_date: Optional end date

        Returns:
            Filter expression string or empty string
        """
        if not start_date and not end_date:
            return ""

        filters = []

        if start_date:
            # Convert to ISO 8601 with timezone
            start_iso = start_date.isoformat()
            if not start_date.tzinfo:
                start_iso += "Z"
            filters.append(f'createTime>="{start_iso}"')

        if end_date:
            # Add 1 day to include the entire end date
            end_date_inclusive = end_date + timedelta(days=1)
            end_iso = end_date_inclusive.isoformat()
            if not end_date_inclusive.tzinfo:
                end_iso += "Z"
            filters.append(f'createTime<"{end_iso}"')

        return " AND ".join(filters)

    def _list_all_sessions(
        self,
        filter_expr: Optional[str] = None,
        order_by: Optional[str] = None,
        page_size: int = 100,
    ) -> List[Dict[str, Any]]:
        """List sessions for the reasoning engine with optional filtering.

        Args:
            filter_expr: Optional filter expression
            order_by: Optional order by clause
            page_size: Page size for pagination (default 100)

        Returns:
            List of raw session objects

        Raises:
            requests.HTTPError: If API call fails
        """
        logger.info(f"Listing sessions for reasoning engine: {self.agent_id}")

        # Build base URL
        url = f"{self.base_url}/{self.parent}/sessions"

        # Build query parameters
        params = {}

        if filter_expr:
            params["filter"] = filter_expr
            logger.info(f"Applying server-side filter: {filter_expr}")

        if order_by:
            params["orderBy"] = order_by

        params["pageSize"] = page_size

        # Fetch with pagination
        all_sessions = []
        page_token = None
        page_num = 1

        try:
            while True:
                if page_token:
                    params["pageToken"] = page_token

                # Build URL with query parameters
                if params:
                    query_string = urlencode(params)
                    request_url = f"{url}?{query_string}"
                else:
                    request_url = url

                logger.debug(f"Fetching page {page_num}...")
                response = self._make_request(request_url)
                sessions = response.get("sessions", [])
                all_sessions.extend(sessions)

                logger.debug(f"Page {page_num}: {len(sessions)} sessions (total: {len(all_sessions)})")

                # Check for next page
                page_token = response.get("nextPageToken")
                if not page_token:
                    break

                page_num += 1

            logger.info(f"Total sessions found: {len(all_sessions)}")
            return all_sessions

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.error("Warning: Sessions endpoint not found. The API may not be available yet.")
                logger.error(f"Endpoint: {url}")
            elif e.response.status_code == 403:
                logger.error("Warning: Permission denied. Check IAM roles for this account.")
                logger.error("Required role: roles/aiplatform.user or roles/aiplatform.admin")
            else:
                logger.error(f"HTTP Error {e.response.status_code}: {e.response.text}")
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

            logger.debug(f"  Found {len(raw_events)} events")

            return [self._parse_event(event) for event in raw_events]

        except requests.exceptions.HTTPError:
            logger.warning(f"  Could not get events for session")
            return []
        except Exception as e:
            logger.warning(f"  Error parsing events: {e}")
            return []

    def fetch_sessions(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        include_events: bool = True,
    ) -> List[Session]:
        """Fetch sessions from Vertex AI with server-side date filtering.

        Args:
            start_date: Optional start date filter (applied server-side)
            end_date: Optional end date filter (applied server-side)
            include_events: Whether to fetch events for each session

        Returns:
            List of Session objects with events populated
        """
        logger.info("=" * 60)
        logger.info("FETCHING SESSION DATA")
        logger.info("=" * 60)

        # Build filter expression
        filter_expr = self._build_date_filter(start_date, end_date)

        # Fetch sessions with filtering
        raw_sessions = self._list_all_sessions(
            filter_expr=filter_expr,
            order_by="createTime desc",
        )

        sessions = []
        iterator = (
            tqdm(raw_sessions, desc="Processing sessions")
            if not self.verbose
            else raw_sessions
        )

        for i, raw_session in enumerate(iterator, 1):
            logger.info(f"[{i}/{len(raw_sessions)}] Processing: {raw_session.get('name')}")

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
                    logger.warning(f"  Warning: Could not fetch events: {e}")

            sessions.append(session)

        logger.info("=" * 60)
        logger.info(f"FETCH COMPLETE - {len(sessions)} sessions retrieved")
        logger.info("=" * 60)

        return sessions
