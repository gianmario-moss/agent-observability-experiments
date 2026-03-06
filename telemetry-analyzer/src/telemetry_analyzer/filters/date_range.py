"""Date range filter for sessions."""

from datetime import datetime, timezone
from typing import List

from ..models.session import Session


class DateRangeFilter:
    """Filter sessions by date range."""

    def __init__(self, start: datetime, end: datetime):
        """Initialize date range filter.

        Args:
            start: Start of date range (inclusive)
            end: End of date range (inclusive)
        """
        # Ensure dates are timezone-aware (use UTC if naive)
        if start.tzinfo is None:
            self.start = start.replace(tzinfo=timezone.utc)
        else:
            self.start = start

        if end.tzinfo is None:
            self.end = end.replace(tzinfo=timezone.utc)
        else:
            self.end = end

    def apply(self, sessions: List[Session]) -> List[Session]:
        """Apply date range filter.

        Args:
            sessions: List of sessions to filter

        Returns:
            Filtered list of sessions
        """
        filtered = []
        for s in sessions:
            session_time = s.created_time

            # Make session time timezone-aware if needed
            if session_time.tzinfo is None:
                session_time = session_time.replace(tzinfo=timezone.utc)

            if self.start <= session_time <= self.end:
                filtered.append(s)

        return filtered
