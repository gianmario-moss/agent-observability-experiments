"""Quality metrics calculator."""

from collections import Counter
from typing import Any, Dict, List

from .base import MetricCalculator
from ..models.session import Session


class QualityMetrics(MetricCalculator):
    """Calculate quality metrics from sessions."""

    def name(self) -> str:
        return "quality"

    def calculate(self, sessions: List[Session]) -> Dict[str, Any]:
        """Calculate quality metrics.

        Args:
            sessions: List of sessions

        Returns:
            Quality metrics dictionary
        """
        if not sessions:
            return self._empty_metrics()

        # Completion metrics
        sessions_with_events = [s for s in sessions if s.has_events]
        completed_sessions = len(sessions_with_events)
        completion_rate = completed_sessions / len(sessions) if sessions else 0

        # Conversation health
        turn_counts = [s.event_count for s in sessions_with_events]
        mean_turns = sum(turn_counts) / len(turn_counts) if turn_counts else 0

        single_turn_sessions = sum(1 for s in sessions_with_events if s.event_count == 1)
        single_turn_rate = single_turn_sessions / len(sessions_with_events) if sessions_with_events else 0

        # Abandoned sessions (empty or very short)
        abandoned = len([s for s in sessions if not s.has_events or s.event_count == 1])
        abandoned_rate = abandoned / len(sessions) if sessions else 0

        # User message patterns
        total_user_messages = sum(s.user_message_count for s in sessions)
        total_agent_messages = sum(s.agent_message_count for s in sessions)

        # Automated vs human messages
        automated_count = 0
        human_count = 0
        for session in sessions:
            for event in session.events:
                if event.is_automated:
                    automated_count += 1
                elif event.is_user_message:
                    human_count += 1

        # Error detection (basic heuristics)
        # In a real implementation, you'd parse actual error messages
        error_keywords = ["error", "failed", "exception", "sorry"]
        sessions_with_potential_errors = 0
        error_messages = []

        for session in sessions:
            for event in session.events:
                text_lower = event.text.lower()
                if any(keyword in text_lower for keyword in error_keywords):
                    sessions_with_potential_errors += 1
                    error_messages.append({
                        "session_id": session.short_id,
                        "text": event.text[:100],  # First 100 chars
                    })
                    break

        error_rate = sessions_with_potential_errors / len(sessions) if sessions else 0

        return {
            "success_rate": {
                "total_sessions": len(sessions),
                "completed_sessions": completed_sessions,
                "completion_rate": completion_rate,
                "empty_sessions": len(sessions) - completed_sessions,
            },
            "errors": {
                "sessions_with_potential_errors": sessions_with_potential_errors,
                "error_rate": error_rate,
                "sample_error_messages": error_messages[:10],  # First 10
            },
            "conversation_health": {
                "mean_turns_per_session": mean_turns,
                "max_turns": max(turn_counts) if turn_counts else 0,
                "min_turns": min(turn_counts) if turn_counts else 0,
                "single_turn_sessions": single_turn_sessions,
                "single_turn_rate": single_turn_rate,
                "abandoned_sessions": abandoned,
                "abandoned_rate": abandoned_rate,
            },
            "message_patterns": {
                "total_user_messages": total_user_messages,
                "total_agent_messages": total_agent_messages,
                "user_to_agent_ratio": (
                    total_user_messages / total_agent_messages
                    if total_agent_messages > 0
                    else 0
                ),
                "automated_messages": automated_count,
                "human_messages": human_count,
                "automation_rate": (
                    automated_count / (automated_count + human_count)
                    if (automated_count + human_count) > 0
                    else 0
                ),
            },
        }

    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics structure."""
        return {
            "success_rate": {
                "total_sessions": 0,
                "completed_sessions": 0,
                "completion_rate": 0,
                "empty_sessions": 0,
            },
            "errors": {
                "sessions_with_potential_errors": 0,
                "error_rate": 0,
                "sample_error_messages": [],
            },
            "conversation_health": {
                "mean_turns_per_session": 0,
                "max_turns": 0,
                "min_turns": 0,
                "single_turn_sessions": 0,
                "single_turn_rate": 0,
                "abandoned_sessions": 0,
                "abandoned_rate": 0,
            },
            "message_patterns": {
                "total_user_messages": 0,
                "total_agent_messages": 0,
                "user_to_agent_ratio": 0,
                "automated_messages": 0,
                "human_messages": 0,
                "automation_rate": 0,
            },
        }
