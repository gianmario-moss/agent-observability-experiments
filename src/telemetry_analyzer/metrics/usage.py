"""Usage metrics calculator."""

from collections import Counter
from datetime import datetime
from typing import Any, Dict, List

from .base import MetricCalculator
from ..models.session import Session


class UsageMetrics(MetricCalculator):
    """Calculate usage metrics from sessions."""

    def name(self) -> str:
        return "usage"

    def calculate(self, sessions: List[Session]) -> Dict[str, Any]:
        """Calculate usage metrics.

        Args:
            sessions: List of sessions

        Returns:
            Usage metrics dictionary
        """
        if not sessions:
            return self._empty_metrics()

        # Session metrics
        category_counter = Counter(s.category.value for s in sessions)

        # Date-based grouping
        sessions_by_date = Counter()
        for s in sessions:
            date_key = s.created_time.date().isoformat()
            sessions_by_date[date_key] += 1

        # User metrics
        unique_users = set(s.user_id for s in sessions)
        sessions_per_user = Counter(s.user_id for s in sessions)

        # Slack-specific metrics
        slack_sessions = [s for s in sessions if s.slack_user_id]
        unique_slack_users = set(s.slack_user_id for s in slack_sessions)
        unique_orgs = set(s.organisation_id for s in sessions if s.organisation_id)

        # Tool usage metrics
        all_function_names = []
        for session in sessions:
            all_function_names.extend(session.get_all_function_names())

        tool_counter = Counter(all_function_names)
        sessions_with_tools = sum(1 for s in sessions if s.function_call_count > 0)

        # Calculate averages
        total_tools = len(all_function_names)
        avg_tools_per_session = total_tools / len(sessions) if sessions else 0

        # Most active users (top 10)
        most_active = sessions_per_user.most_common(10)

        return {
            "sessions": {
                "total": len(sessions),
                "by_category": dict(category_counter),
                "by_date": dict(sessions_by_date.most_common(30)),  # Last 30 days
                "with_events": sum(1 for s in sessions if s.has_events),
                "empty": sum(1 for s in sessions if not s.has_events),
            },
            "users": {
                "unique_users": len(unique_users),
                "unique_slack_users": len(unique_slack_users),
                "unique_organisations": len(unique_orgs),
                "sessions_per_user": {
                    "mean": len(sessions) / len(unique_users) if unique_users else 0,
                    "max": max(sessions_per_user.values()) if sessions_per_user else 0,
                    "min": min(sessions_per_user.values()) if sessions_per_user else 0,
                },
                "most_active_users": [
                    {"user_id": user, "session_count": count}
                    for user, count in most_active
                ],
            },
            "tools": {
                "total_calls": total_tools,
                "unique_tools": len(tool_counter),
                "sessions_with_tools": sessions_with_tools,
                "tool_usage_rate": sessions_with_tools / len(sessions) if sessions else 0,
                "avg_tools_per_session": avg_tools_per_session,
                "calls_by_tool": dict(tool_counter.most_common()),
                "top_tools": [
                    {"name": tool, "count": count}
                    for tool, count in tool_counter.most_common(10)
                ],
            },
        }

    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics structure."""
        return {
            "sessions": {
                "total": 0,
                "by_category": {},
                "by_date": {},
                "with_events": 0,
                "empty": 0,
            },
            "users": {
                "unique_users": 0,
                "unique_slack_users": 0,
                "unique_organisations": 0,
                "sessions_per_user": {"mean": 0, "max": 0, "min": 0},
                "most_active_users": [],
            },
            "tools": {
                "total_calls": 0,
                "unique_tools": 0,
                "sessions_with_tools": 0,
                "tool_usage_rate": 0,
                "avg_tools_per_session": 0,
                "calls_by_tool": {},
                "top_tools": [],
            },
        }
