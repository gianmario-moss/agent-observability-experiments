"""Base filter protocol."""

from typing import List, Protocol

from ..models.session import Session


class Filter(Protocol):
    """Protocol for session filters."""

    def apply(self, sessions: List[Session]) -> List[Session]:
        """Apply filter to sessions.

        Args:
            sessions: List of sessions to filter

        Returns:
            Filtered list of sessions
        """
        ...
