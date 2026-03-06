"""Warehouse-friendly data export for telemetry metrics.

Exports telemetry data in formats optimized for data warehouses and BI tools:
- CSV: Compatible with most BI tools (Tableau, Looker, Metabase)
- JSONL: JSON Lines format for streaming imports
- Parquet: Columnar format for efficient storage (optional)

Fact Tables:
- fact_sessions: One row per session with aggregated metrics
- fact_events: One row per event with individual metrics
- fact_tool_calls: One row per tool call
"""

import csv
import json
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from ..models.session import Session
from ..utils.metrics_helpers import (
    calculate_response_times,
    calculate_session_duration,
    count_errors,
    estimate_tokens,
    get_completion_status,
    has_errors,
    calc_automation_rate,
)


class WarehouseExporter:
    """Export telemetry data to warehouse-friendly formats."""

    def __init__(self, output_dir: Path):
        """Initialize exporter.

        Args:
            output_dir: Directory to write exported files
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(
        self,
        sessions: List[Session],
        format: Literal["csv", "jsonl", "parquet"] = "csv",
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Path]:
        """Export all fact tables.

        Args:
            sessions: List of sessions to export
            format: Export format (csv, jsonl, or parquet)
            config: Optional configuration metadata

        Returns:
            Dictionary mapping table names to file paths
        """
        exports = {}
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Generate fact tables
        session_facts = self._generate_session_facts(sessions)
        event_facts = self._generate_event_facts(sessions)
        tool_facts = self._generate_tool_facts(sessions)

        # Export based on format
        if format == "csv":
            exports["fact_sessions"] = self._export_csv_legacy(
                session_facts, f"fact_sessions_{timestamp}.csv"
            )
            exports["fact_events"] = self._export_csv_legacy(
                event_facts, f"fact_events_{timestamp}.csv"
            )
            exports["fact_tool_calls"] = self._export_csv_legacy(
                tool_facts, f"fact_tool_calls_{timestamp}.csv"
            )

        elif format == "jsonl":
            exports["fact_sessions"] = self._export_jsonl_legacy(
                session_facts, f"fact_sessions_{timestamp}.jsonl"
            )
            exports["fact_events"] = self._export_jsonl_legacy(
                event_facts, f"fact_events_{timestamp}.jsonl"
            )
            exports["fact_tool_calls"] = self._export_jsonl_legacy(
                tool_facts, f"fact_tool_calls_{timestamp}.jsonl"
            )

        elif format == "parquet":
            exports["fact_sessions"] = self._export_parquet_legacy(
                session_facts, f"fact_sessions_{timestamp}.parquet"
            )
            exports["fact_events"] = self._export_parquet_legacy(
                event_facts, f"fact_events_{timestamp}.parquet"
            )
            exports["fact_tool_calls"] = self._export_parquet_legacy(
                tool_facts, f"fact_tool_calls_{timestamp}.parquet"
            )

        return exports

    def _generate_session_facts(self, sessions: List[Session]) -> List[Dict[str, Any]]:
        """Generate fact_sessions table data.

        Args:
            sessions: List of sessions

        Returns:
            List of dictionaries representing session facts
        """
        facts = []

        for session in sessions:
            # Calculate session-level metrics
            response_times = calculate_response_times(session.events)
            duration = calculate_session_duration(session)
            error_count = count_errors(session)

            # Calculate token estimates
            total_input_tokens = sum(
                estimate_tokens(e.text) for e in session.events if e.is_user_message
            )
            total_output_tokens = sum(
                estimate_tokens(e.text) for e in session.events if not e.is_user_message
            )

            facts.append({
                "session_id": session.id,
                "session_short_id": session.short_id,
                "created_at": session.created_time.isoformat(),
                "updated_at": session.updated_time.isoformat() if session.updated_time else None,
                "date": session.created_time.date().isoformat(),
                "hour": session.created_time.hour,
                "category": session.category.value,
                "user_id": session.user_id,
                "organisation_id": session.organisation_id,
                "slack_user_id": session.slack_user_id,
                # Metrics
                "event_count": session.event_count,
                "user_message_count": session.user_message_count,
                "agent_message_count": session.agent_message_count,
                "tool_call_count": session.function_call_count,
                "duration_seconds": duration,
                # Performance
                "mean_response_time_seconds": (
                    statistics.mean(response_times) if response_times else None
                ),
                "max_response_time_seconds": max(response_times) if response_times else None,
                "total_input_tokens": total_input_tokens,
                "total_output_tokens": total_output_tokens,
                "total_tokens": total_input_tokens + total_output_tokens,
                "estimated_cost_usd": self._estimate_cost(
                    total_input_tokens, total_output_tokens
                ),
                # Quality
                "has_errors": has_errors(session),
                "error_count": error_count,
                "automation_rate": calc_automation_rate(session),
                "completion_status": get_completion_status(session),
            })

        return facts

    def _generate_event_facts(self, sessions: List[Session]) -> List[Dict[str, Any]]:
        """Generate fact_events table data.

        Args:
            sessions: List of sessions

        Returns:
            List of dictionaries representing event facts
        """
        facts = []

        for session in sessions:
            for i, event in enumerate(session.events):
                # Calculate response time (time since previous event)
                response_time = None
                if i > 0 and event.timestamp and session.events[i - 1].timestamp:
                    response_time = (
                        event.timestamp - session.events[i - 1].timestamp
                    ).total_seconds()

                facts.append({
                    "event_id": event.id,
                    "session_id": session.id,
                    "session_short_id": session.short_id,
                    "timestamp": event.timestamp.isoformat(),
                    "date": event.timestamp.date().isoformat(),
                    "hour": event.timestamp.hour,
                    # Event attributes
                    "author": event.author,
                    "is_user_message": event.is_user_message,
                    "is_automated": event.is_automated,
                    "text_length": len(event.text),
                    "function_call_count": len(event.function_calls),
                    # Denormalized dimensions
                    "category": session.category.value,
                    "user_id": session.user_id,
                    "organisation_id": session.organisation_id,
                    "slack_user_id": session.slack_user_id,
                    # Performance
                    "response_time_seconds": response_time,
                    "estimated_input_tokens": (
                        estimate_tokens(event.text) if event.is_user_message else 0
                    ),
                    "estimated_output_tokens": (
                        estimate_tokens(event.text) if not event.is_user_message else 0
                    ),
                })

        return facts

    def _generate_tool_facts(self, sessions: List[Session]) -> List[Dict[str, Any]]:
        """Generate fact_tool_calls table data.

        Args:
            sessions: List of sessions

        Returns:
            List of dictionaries representing tool call facts
        """
        facts = []

        for session in sessions:
            for event in session.events:
                for i, func_call in enumerate(event.function_calls):
                    facts.append({
                        "tool_call_id": f"{event.id}_{i}",
                        "event_id": event.id,
                        "session_id": session.id,
                        "timestamp": event.timestamp.isoformat(),
                        "date": event.timestamp.date().isoformat(),
                        "hour": event.timestamp.hour,
                        # Tool attributes
                        "tool_name": func_call.name,
                        "has_result": func_call.result is not None,
                        "argument_count": len(func_call.arguments),
                        # Denormalized dimensions
                        "category": session.category.value,
                        "user_id": session.user_id,
                        "organisation_id": session.organisation_id,
                    })

        return facts

    def _export_csv_legacy(self, data: List[Dict[str, Any]], filename: str) -> Path:
        """Export data to CSV format (legacy method for timestamped exports).

        Args:
            data: List of dictionaries to export
            filename: Output filename

        Returns:
            Path to exported file
        """
        output_path = self.output_dir / filename

        if not data:
            # Write empty file with no headers
            output_path.write_text("")
            return output_path

        # Get all possible field names
        fieldnames = list(data[0].keys())

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        return output_path

    def _export_jsonl_legacy(self, data: List[Dict[str, Any]], filename: str) -> Path:
        """Export data to JSON Lines format (legacy method for timestamped exports).

        Args:
            data: List of dictionaries to export
            filename: Output filename

        Returns:
            Path to exported file
        """
        output_path = self.output_dir / filename

        with open(output_path, "w") as f:
            for row in data:
                json.dump(row, f)
                f.write("\n")

        return output_path

    def _export_parquet_legacy(self, data: List[Dict[str, Any]], filename: str) -> Path:
        """Export data to Parquet format (legacy method for timestamped exports).

        Args:
            data: List of dictionaries to export
            filename: Output filename

        Returns:
            Path to exported file

        Raises:
            ImportError: If pyarrow is not installed
        """
        try:
            import pandas as pd
        except ImportError:
            raise ImportError(
                "pandas is required for Parquet export. "
                "Install with: pip install pandas pyarrow"
            )

        output_path = self.output_dir / filename
        df = pd.DataFrame(data)
        df.to_parquet(output_path, index=False)

        return output_path

    def export_partitioned(
        self,
        sessions: List[Session],
        format: Literal["csv", "jsonl", "parquet"] = "csv",
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, List[Path]]:
        """Export sessions partitioned by date.

        Groups sessions by date and exports each date to separate folder:
        output_dir/2026-02-27/fact_sessions.csv
        output_dir/2026-02-28/fact_sessions.csv

        Args:
            sessions: List of sessions to export
            format: Export format (csv, jsonl, or parquet)
            config: Optional configuration metadata

        Returns:
            Dictionary mapping table names to list of file paths by date
        """
        from collections import defaultdict

        # Group sessions by date
        sessions_by_date = defaultdict(list)
        for session in sessions:
            date_str = session.created_time.date().isoformat()
            sessions_by_date[date_str].append(session)

        all_exports = defaultdict(list)

        # Export each date separately
        for date_str, date_sessions in sessions_by_date.items():
            date_folder = self.output_dir / date_str
            date_folder.mkdir(parents=True, exist_ok=True)

            # Generate fact tables
            session_facts = self._generate_session_facts(date_sessions)
            event_facts = self._generate_event_facts(date_sessions)
            tool_facts = self._generate_tool_facts(date_sessions)

            # Export based on format
            if format == "csv":
                all_exports["fact_sessions"].append(
                    self._export_csv(session_facts, date_folder / "fact_sessions.csv")
                )
                all_exports["fact_events"].append(
                    self._export_csv(event_facts, date_folder / "fact_events.csv")
                )
                all_exports["fact_tool_calls"].append(
                    self._export_csv(tool_facts, date_folder / "fact_tool_calls.csv")
                )

            elif format == "jsonl":
                all_exports["fact_sessions"].append(
                    self._export_jsonl(session_facts, date_folder / "fact_sessions.jsonl")
                )
                all_exports["fact_events"].append(
                    self._export_jsonl(event_facts, date_folder / "fact_events.jsonl")
                )
                all_exports["fact_tool_calls"].append(
                    self._export_jsonl(tool_facts, date_folder / "fact_tool_calls.jsonl")
                )

            elif format == "parquet":
                all_exports["fact_sessions"].append(
                    self._export_parquet(session_facts, date_folder / "fact_sessions.parquet")
                )
                all_exports["fact_events"].append(
                    self._export_parquet(event_facts, date_folder / "fact_events.parquet")
                )
                all_exports["fact_tool_calls"].append(
                    self._export_parquet(tool_facts, date_folder / "fact_tool_calls.parquet")
                )

        return dict(all_exports)

    def _export_csv(self, data: List[Dict[str, Any]], filename: Path) -> Path:
        """Export data to CSV format.

        Args:
            data: List of dictionaries to export
            filename: Output file path (can be Path or str)

        Returns:
            Path to exported file
        """
        output_path = Path(filename) if isinstance(filename, str) else filename

        if not data:
            # Write empty file with no headers
            output_path.write_text("")
            return output_path

        # Get all possible field names
        fieldnames = list(data[0].keys())

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        return output_path

    def _export_jsonl(self, data: List[Dict[str, Any]], filename: Path) -> Path:
        """Export data to JSON Lines format.

        Args:
            data: List of dictionaries to export
            filename: Output file path (can be Path or str)

        Returns:
            Path to exported file
        """
        output_path = Path(filename) if isinstance(filename, str) else filename

        with open(output_path, "w") as f:
            for row in data:
                json.dump(row, f)
                f.write("\n")

        return output_path

    def _export_parquet(self, data: List[Dict[str, Any]], filename: Path) -> Path:
        """Export data to Parquet format.

        Args:
            data: List of dictionaries to export
            filename: Output file path (can be Path or str)

        Returns:
            Path to exported file

        Raises:
            ImportError: If pyarrow is not installed
        """
        try:
            import pandas as pd
        except ImportError:
            raise ImportError(
                "pandas is required for Parquet export. "
                "Install with: pip install pandas pyarrow"
            )

        output_path = Path(filename) if isinstance(filename, str) else filename
        df = pd.DataFrame(data)
        df.to_parquet(output_path, index=False)

        return output_path

    def _estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate LLM API cost in USD.

        Uses Gemini 2.5 Flash pricing (approximate):
        - Input: $0.075 per 1M tokens
        - Output: $0.30 per 1M tokens

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        input_cost_per_million = 0.075
        output_cost_per_million = 0.30

        input_cost = (input_tokens / 1_000_000) * input_cost_per_million
        output_cost = (output_tokens / 1_000_000) * output_cost_per_million

        return input_cost + output_cost
