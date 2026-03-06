"""Category filter for sessions."""

from typing import List

from ..models.session import Session, SessionCategory


class CategoryFilter:
    """Filter sessions by category."""

    def __init__(self, categories: List[SessionCategory]):
        """Initialize category filter.

        Args:
            categories: List of categories to include
        """
        self.categories = categories

    def apply(self, sessions: List[Session]) -> List[Session]:
        """Apply category filter.

        Args:
            sessions: List of sessions to filter

        Returns:
            Filtered list of sessions
        """
        return [s for s in sessions if s.category in self.categories]


class EmptySessionFilter:
    """Filter out sessions with no events."""

    def __init__(self, exclude_empty: bool = True):
        """Initialize empty session filter.

        Args:
            exclude_empty: If True, exclude sessions with no events
        """
        self.exclude_empty = exclude_empty

    def apply(self, sessions: List[Session]) -> List[Session]:
        """Apply empty session filter.

        Args:
            sessions: List of sessions to filter

        Returns:
            Filtered list of sessions
        """
        if not self.exclude_empty:
            return sessions

        return [s for s in sessions if s.has_events]
