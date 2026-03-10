"""Session ID parsing utilities."""
import re
from typing import List


def parse_session_id(session_id: str) -> tuple[str | None, str | None]:
    """Extract project_id and agent_id from Vertex AI session ID.

    Format: projects/{project_id}/locations/{location}/reasoningEngines/{agent_id}/sessions/{session_id}

    Args:
        session_id: Full session ID string

    Returns:
        Tuple of (project_id, agent_id) or (None, None) if parsing fails

    Example:
        >>> parse_session_id("projects/12345/locations/us/reasoningEngines/67890/sessions/111")
        ('12345', '67890')
    """
    pattern = r"projects/([^/]+)/locations/[^/]+/reasoningEngines/([^/]+)/sessions/[^/]+"
    match = re.match(pattern, session_id)
    if match:
        return match.group(1), match.group(2)
    return None, None


def validate_sessions_same_agent(sessions: List, expected_project_id: str, expected_agent_id: str) -> None:
    """Validate all sessions are from the same project/agent.

    Args:
        sessions: List of Session objects to validate
        expected_project_id: Expected Google Cloud project ID
        expected_agent_id: Expected agent/reasoning engine ID

    Raises:
        ValueError: If sessions from multiple projects/agents detected
    """
    if not sessions:
        return

    for session in sessions:
        project_id, agent_id = parse_session_id(session.id)

        if project_id is None or agent_id is None:
            raise ValueError(
                f"Could not parse project_id/agent_id from session ID: {session.id}"
            )

        if project_id != expected_project_id or agent_id != expected_agent_id:
            raise ValueError(
                f"Mixed agents detected!\n"
                f"Expected: {expected_project_id}/{expected_agent_id}\n"
                f"Found: {project_id}/{agent_id}\n"
                f"Session ID: {session.id}\n\n"
                f"All sessions in a single run must be from the same project and agent."
            )
