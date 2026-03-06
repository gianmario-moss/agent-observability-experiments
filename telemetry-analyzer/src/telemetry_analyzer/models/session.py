"""Session data models."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field

from .event import Event


class SessionCategory(str, Enum):
    """Session category types."""

    PLAYGROUND = "playground"
    SLACK = "slack"
    API_TEST = "api_test"
    UNKNOWN = "unknown"


class Session(BaseModel):
    """Represents a telemetry session.

    Attributes:
        id: Full session identifier
        short_id: Short session ID (last 8 chars)
        created_time: Session creation timestamp
        updated_time: Session update timestamp
        category: Session category
        user_id: User identifier
        organisation_id: Organisation identifier (if applicable)
        slack_user_id: Slack user ID (if from Slack)
        events: List of events in this session
    """

    id: str
    short_id: str
    created_time: datetime
    updated_time: Optional[datetime] = None
    category: SessionCategory
    user_id: str
    organisation_id: Optional[str] = None
    slack_user_id: Optional[str] = None
    events: List[Event] = Field(default_factory=list)

    @property
    def event_count(self) -> int:
        """Get number of events in session."""
        return len(self.events)

    @property
    def has_events(self) -> bool:
        """Check if session has any events."""
        return len(self.events) > 0

    @property
    def user_message_count(self) -> int:
        """Count user messages in session."""
        return sum(1 for e in self.events if e.is_user_message)

    @property
    def agent_message_count(self) -> int:
        """Count agent messages in session."""
        return sum(1 for e in self.events if not e.is_user_message)

    @property
    def function_call_count(self) -> int:
        """Count total function calls in session."""
        return sum(len(e.function_calls) for e in self.events)

    def get_user_messages(self) -> List[Event]:
        """Get all user messages."""
        return [e for e in self.events if e.is_user_message]

    def get_agent_messages(self) -> List[Event]:
        """Get all agent messages."""
        return [e for e in self.events if not e.is_user_message]

    def get_all_function_names(self) -> List[str]:
        """Get all function names called in session."""
        names = []
        for event in self.events:
            names.extend(event.get_function_names())
        return names
