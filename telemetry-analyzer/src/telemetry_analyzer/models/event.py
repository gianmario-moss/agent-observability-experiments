"""Event data models."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class FunctionCall(BaseModel):
    """Represents a function/tool call within an event.

    Attributes:
        name: Function name (e.g., 'get_transactions')
        arguments: Function arguments as dict
        result: Function result (if available)
    """

    name: str
    arguments: dict = Field(default_factory=dict)
    result: Optional[dict] = None


class Event(BaseModel):
    """Represents a single event in a session.

    Attributes:
        id: Unique event identifier
        timestamp: Event timestamp
        author: Event author ('user' or agent name)
        text: Event text content
        function_calls: List of function calls in this event
        invocation_id: Optional invocation identifier
    """

    id: str
    timestamp: datetime
    author: str
    text: str
    function_calls: List[FunctionCall] = Field(default_factory=list)
    invocation_id: Optional[str] = None

    @property
    def is_user_message(self) -> bool:
        """Check if event is from user."""
        return self.author == "user"

    @property
    def is_automated(self) -> bool:
        """Check if event is an automated webhook payload.

        Automated events are user messages that start with JSON.
        """
        return self.author == "user" and self.text.strip().startswith("{")

    @property
    def has_function_calls(self) -> bool:
        """Check if event contains function calls."""
        return len(self.function_calls) > 0

    def get_function_names(self) -> List[str]:
        """Get list of function names called in this event."""
        return [fc.name for fc in self.function_calls]
