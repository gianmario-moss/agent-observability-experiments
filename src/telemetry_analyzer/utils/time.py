"""Time-related utility functions."""

from datetime import datetime
from typing import Union


def parse_timestamp(timestamp: Union[str, datetime]) -> datetime:
    """Parse timestamp string to datetime object.

    Args:
        timestamp: Timestamp string or datetime object

    Returns:
        datetime object
    """
    if isinstance(timestamp, datetime):
        return timestamp

    # Try common ISO formats
    for fmt in [
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
    ]:
        try:
            return datetime.strptime(timestamp, fmt)
        except ValueError:
            continue

    # Fallback to dateutil parser
    from dateutil.parser import parse
    return parse(timestamp)


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string (e.g., '2h 15m', '45s', '1.5s')
    """
    if seconds < 1:
        return f"{seconds:.2f}s"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
