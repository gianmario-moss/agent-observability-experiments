"""Helper functions for metrics calculation."""

import re
from typing import List, Optional

from ..models.event import Event
from ..models.session import Session


def calculate_response_times(events: List[Event]) -> List[float]:
    """Calculate response times between consecutive events.

    Response time is the time between a user message and the agent's response.

    Args:
        events: List of events in chronological order

    Returns:
        List of response times in seconds
    """
    response_times = []

    for i in range(len(events) - 1):
        current = events[i]
        next_event = events[i + 1]

        # Only measure user -> agent response time
        if current.is_user_message and not next_event.is_user_message:
            if current.timestamp and next_event.timestamp:
                delta = (next_event.timestamp - current.timestamp).total_seconds()
                if delta > 0:  # Ensure positive duration
                    response_times.append(delta)

    return response_times


def has_errors(session: Session) -> bool:
    """Check if session contains error indicators.

    Args:
        session: Session to check

    Returns:
        True if session has errors
    """
    error_patterns = [
        r"error",
        r"exception",
        r"failed",
        r"traceback",
        r"unable to",
        r"could not",
        r"cannot",
    ]

    combined_pattern = re.compile("|".join(error_patterns), re.IGNORECASE)

    for event in session.events:
        if not event.is_user_message:  # Check agent messages
            if combined_pattern.search(event.text):
                return True

    return False


def count_errors(session: Session) -> int:
    """Count number of error messages in session.

    Args:
        session: Session to check

    Returns:
        Number of error messages
    """
    error_patterns = [
        r"error",
        r"exception",
        r"failed",
        r"traceback",
    ]

    combined_pattern = re.compile("|".join(error_patterns), re.IGNORECASE)
    count = 0

    for event in session.events:
        if not event.is_user_message:
            if combined_pattern.search(event.text):
                count += 1

    return count


def get_completion_status(session: Session) -> str:
    """Determine session completion status.

    Args:
        session: Session to check

    Returns:
        Status: "empty", "single_turn", "abandoned", or "completed"
    """
    if not session.has_events:
        return "empty"

    if session.event_count == 1:
        return "single_turn"

    # Check if last message is from user (abandoned)
    if session.events[-1].is_user_message:
        return "abandoned"

    # Check if session has meaningful interaction (at least 2 turns)
    if session.user_message_count >= 2 and session.agent_message_count >= 2:
        return "completed"

    return "abandoned"


def calc_automation_rate(session: Session) -> float:
    """Calculate automation rate for session.

    Automation rate is the percentage of user messages that are automated
    (webhook payloads).

    Args:
        session: Session to check

    Returns:
        Automation rate (0.0 to 1.0)
    """
    if session.user_message_count == 0:
        return 0.0

    automated_count = sum(1 for e in session.events if e.is_automated)
    return automated_count / session.user_message_count


def calculate_session_duration(session: Session) -> Optional[float]:
    """Calculate session duration in seconds.

    Args:
        session: Session to check

    Returns:
        Duration in seconds, or None if cannot be calculated
    """
    if not session.has_events or len(session.events) < 2:
        return None

    first_event = session.events[0]
    last_event = session.events[-1]

    if first_event.timestamp and last_event.timestamp:
        duration = (last_event.timestamp - first_event.timestamp).total_seconds()
        return max(duration, 0.0)  # Ensure non-negative

    return None


def estimate_tokens(text: str) -> int:
    """Estimate token count for text.

    Uses simple heuristic: ~4 characters per token.

    Args:
        text: Input text

    Returns:
        Estimated token count
    """
    return max(len(text) // 4, 1)  # At least 1 token
