"""User filter for sessions."""

from typing import List, Optional

from ..models.session import Session


class UserFilter:
    """Filter sessions by user ID."""

    def __init__(self, user_ids: Optional[List[str]] = None):
        """Initialize user filter.

        Args:
            user_ids: List of user IDs to include (None = all users)
        """
        self.user_ids = user_ids

    def apply(self, sessions: List[Session]) -> List[Session]:
        """Apply user filter.

        Args:
            sessions: List of sessions to filter

        Returns:
            Filtered list of sessions
        """
        if self.user_ids is None:
            return sessions

        return [s for s in sessions if s.user_id in self.user_ids]
