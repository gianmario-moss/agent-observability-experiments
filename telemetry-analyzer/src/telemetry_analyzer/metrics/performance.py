"""Performance metrics calculator."""

import statistics
from datetime import datetime
from typing import Any, Dict, List

from .base import MetricCalculator
from ..models.session import Session


class PerformanceMetrics(MetricCalculator):
    """Calculate performance metrics from sessions."""

    # Token pricing for Gemini 2.5 Flash (approximate)
    INPUT_TOKEN_COST = 0.000000125  # $0.125 per 1M tokens
    OUTPUT_TOKEN_COST = 0.000000375  # $0.375 per 1M tokens

    def name(self) -> str:
        return "performance"

    def calculate(self, sessions: List[Session]) -> Dict[str, Any]:
        """Calculate performance metrics.

        Args:
            sessions: List of sessions

        Returns:
            Performance metrics dictionary
        """
        if not sessions:
            return self._empty_metrics()

        # Response time calculation (time between user message and agent response)
        response_times = []
        for session in sessions:
            events = session.events
            for i in range(len(events) - 1):
                if events[i].is_user_message and not events[i + 1].is_user_message:
                    # Calculate time difference
                    time_diff = (
                        events[i + 1].timestamp - events[i].timestamp
                    ).total_seconds()
                    if time_diff > 0:
                        response_times.append(time_diff)

        # Token estimation (rough approximation based on text length)
        # In production, you'd get actual token counts from the API
        total_input_chars = 0
        total_output_chars = 0

        for session in sessions:
            for event in session.events:
                if event.is_user_message:
                    total_input_chars += len(event.text)
                else:
                    total_output_chars += len(event.text)

        # Rough token estimation (1 token ≈ 4 characters)
        estimated_input_tokens = total_input_chars // 4
        estimated_output_tokens = total_output_chars // 4
        total_tokens = estimated_input_tokens + estimated_output_tokens

        # Cost estimation
        estimated_input_cost = estimated_input_tokens * self.INPUT_TOKEN_COST
        estimated_output_cost = estimated_output_tokens * self.OUTPUT_TOKEN_COST
        total_cost = estimated_input_cost + estimated_output_cost

        # Throughput metrics
        if sessions:
            first_session_time = min(s.created_time for s in sessions)
            last_session_time = max(s.created_time for s in sessions)
            time_span_days = (last_session_time - first_session_time).total_seconds() / 86400
            sessions_per_day = len(sessions) / time_span_days if time_span_days > 0 else len(sessions)
        else:
            sessions_per_day = 0

        total_events = sum(s.event_count for s in sessions)
        avg_events_per_session = total_events / len(sessions) if sessions else 0

        # Latency statistics
        latency_stats = {}
        if response_times:
            latency_stats = {
                "mean_response_time_seconds": statistics.mean(response_times),
                "median_response_time_seconds": statistics.median(response_times),
                "p95_response_time_seconds": (
                    statistics.quantiles(response_times, n=20)[18]
                    if len(response_times) >= 20
                    else max(response_times)
                ),
                "p99_response_time_seconds": (
                    statistics.quantiles(response_times, n=100)[98]
                    if len(response_times) >= 100
                    else max(response_times)
                ),
                "min_response_time_seconds": min(response_times),
                "max_response_time_seconds": max(response_times),
            }
        else:
            latency_stats = {
                "mean_response_time_seconds": 0,
                "median_response_time_seconds": 0,
                "p95_response_time_seconds": 0,
                "p99_response_time_seconds": 0,
                "min_response_time_seconds": 0,
                "max_response_time_seconds": 0,
            }

        return {
            "latency": latency_stats,
            "tokens": {
                "estimated_input_tokens": estimated_input_tokens,
                "estimated_output_tokens": estimated_output_tokens,
                "estimated_total_tokens": total_tokens,
                "avg_tokens_per_session": total_tokens / len(sessions) if sessions else 0,
                "note": "Token counts are estimated based on character count (1 token ≈ 4 chars)",
            },
            "cost": {
                "estimated_input_cost_usd": estimated_input_cost,
                "estimated_output_cost_usd": estimated_output_cost,
                "estimated_total_cost_usd": total_cost,
                "avg_cost_per_session_usd": total_cost / len(sessions) if sessions else 0,
                "pricing_model": "Gemini 2.5 Flash",
                "note": "Cost estimates based on Gemini 2.5 Flash pricing and token estimates",
            },
            "throughput": {
                "total_sessions": len(sessions),
                "total_events": total_events,
                "sessions_per_day": sessions_per_day,
                "events_per_session": avg_events_per_session,
            },
        }

    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics structure."""
        return {
            "latency": {
                "mean_response_time_seconds": 0,
                "median_response_time_seconds": 0,
                "p95_response_time_seconds": 0,
                "p99_response_time_seconds": 0,
                "min_response_time_seconds": 0,
                "max_response_time_seconds": 0,
            },
            "tokens": {
                "estimated_input_tokens": 0,
                "estimated_output_tokens": 0,
                "estimated_total_tokens": 0,
                "avg_tokens_per_session": 0,
                "note": "Token counts are estimated based on character count (1 token ≈ 4 chars)",
            },
            "cost": {
                "estimated_input_cost_usd": 0,
                "estimated_output_cost_usd": 0,
                "estimated_total_cost_usd": 0,
                "avg_cost_per_session_usd": 0,
                "pricing_model": "Gemini 2.5 Flash",
                "note": "Cost estimates based on Gemini 2.5 Flash pricing and token estimates",
            },
            "throughput": {
                "total_sessions": 0,
                "total_events": 0,
                "sessions_per_day": 0,
                "events_per_session": 0,
            },
        }
