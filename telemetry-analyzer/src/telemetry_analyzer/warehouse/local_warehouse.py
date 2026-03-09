"""Local warehouse manager with date-based partitioning."""

import gzip
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Literal

import pandas as pd

from ..models.session import Session
from ..reporting.warehouse_exporter import WarehouseExporter
from .loader import WarehouseLoader, WarehouseTables


class LocalWarehouse:
    """Manage local warehouse with date-based partitioning.

    Stores fact tables in date-partitioned folders:
    warehouse/2026-02-27/fact_sessions.csv
    warehouse/2026-02-28/fact_sessions.csv
    """

    def __init__(self, base_path: Path):
        """Initialize warehouse.

        Args:
            base_path: Base path for warehouse storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.loader = WarehouseLoader(self.base_path)

    def write_sessions(
        self,
        sessions: List[Session],
        append: bool = True,
        format: Literal["csv", "jsonl", "parquet"] = "csv",
        store_session_objects: bool = True,
    ) -> Dict[str, List[Path]]:
        """Write session data to warehouse partitioned by date.

        Groups sessions by date and exports to separate folders.
        Optionally appends to existing data.

        Args:
            sessions: List of sessions to write
            append: If True, merge with existing data
            format: Export format (csv, jsonl, or parquet)
            store_session_objects: If True, store original Session objects as compressed JSON

        Returns:
            Dictionary mapping table names to list of file paths by date
        """
        if not sessions:
            return {}

        # Group sessions by date
        sessions_by_date = self._group_sessions_by_date(sessions)

        all_exports = defaultdict(list)

        # Export each date separately
        for date_str, date_sessions in sessions_by_date.items():
            date_folder = self.base_path / date_str
            date_folder.mkdir(parents=True, exist_ok=True)

            # Export fact tables
            exporter = WarehouseExporter(date_folder)
            exports = exporter.export(date_sessions, format=format)

            # Rename files to remove timestamp (use consistent names)
            for table_name, file_path in exports.items():
                target_name = f"{table_name}.{format}"
                target_path = date_folder / target_name

                # If appending, merge with existing data
                if append and target_path.exists():
                    merged_data = self._merge_table_data(
                        existing_path=target_path,
                        new_path=file_path,
                        format=format,
                        table_name=table_name,
                    )
                    # Write merged data
                    self._write_table(merged_data, target_path, format)
                    # Remove temporary file
                    file_path.unlink()
                else:
                    # Just rename the file
                    file_path.rename(target_path)

                all_exports[table_name].append(target_path)

            # Store original Session objects (compressed JSON)
            if store_session_objects:
                session_file = date_folder / "sessions.json.gz"
                self._store_session_objects(
                    date_sessions, session_file, append=append
                )
                all_exports["sessions"].append(session_file)

        return dict(all_exports)

    def load_tables(
        self,
        start_date: str,
        end_date: str,
        format: Literal["csv", "jsonl", "parquet"] = "csv",
    ) -> WarehouseTables:
        """Load fact tables for date range into pandas DataFrames.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            format: File format (csv, jsonl, or parquet)

        Returns:
            WarehouseTables with df_sessions, df_events, df_tools
        """
        return self.loader.load_date_range(start_date, end_date, format=format)

    def get_available_dates(self) -> List[str]:
        """List all dates with data in warehouse.

        Returns:
            List of date strings (YYYY-MM-DD)
        """
        return self.loader.get_available_dates()

    def load_session_objects(
        self, start_date: str, end_date: str
    ) -> List[Session]:
        """Load original Session objects for date range.

        Used for event text retrieval (not stored in fact tables).

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of Session objects
        """
        date_folders = self.loader._get_date_folders(start_date, end_date)
        all_sessions = []

        for date_folder in date_folders:
            session_file = date_folder / "sessions.json.gz"
            if session_file.exists():
                with gzip.open(session_file, "rt", encoding="utf-8") as f:
                    data = json.load(f)
                    sessions = [Session.model_validate(s) for s in data]
                    all_sessions.extend(sessions)

        return all_sessions

    def _group_sessions_by_date(
        self, sessions: List[Session]
    ) -> Dict[str, List[Session]]:
        """Group sessions by date.

        Args:
            sessions: List of sessions

        Returns:
            Dictionary mapping date strings to session lists
        """
        sessions_by_date = defaultdict(list)

        for session in sessions:
            date_str = session.created_time.date().isoformat()
            sessions_by_date[date_str].append(session)

        return dict(sessions_by_date)

    def _merge_table_data(
        self,
        existing_path: Path,
        new_path: Path,
        format: str,
        table_name: str,
    ) -> pd.DataFrame:
        """Merge existing and new table data, removing duplicates.

        Args:
            existing_path: Path to existing data file
            new_path: Path to new data file
            format: File format
            table_name: Name of table (for determining dedup key)

        Returns:
            Merged DataFrame with duplicates removed
        """
        # Check for empty files (no sessions case)
        existing_empty = existing_path.stat().st_size == 0
        new_empty = new_path.stat().st_size == 0

        # If both are empty, return empty DataFrame
        if existing_empty and new_empty:
            return pd.DataFrame()

        # If only existing is empty, use new data
        if existing_empty:
            if format == "csv":
                return pd.read_csv(new_path)
            elif format == "jsonl":
                return pd.read_json(new_path, lines=True)
            elif format == "parquet":
                return pd.read_parquet(new_path)
            else:
                raise ValueError(f"Unsupported format: {format}")

        # If only new is empty, use existing data
        if new_empty:
            if format == "csv":
                return pd.read_csv(existing_path)
            elif format == "jsonl":
                return pd.read_json(existing_path, lines=True)
            elif format == "parquet":
                return pd.read_parquet(existing_path)
            else:
                raise ValueError(f"Unsupported format: {format}")

        # Load existing and new data (both non-empty)
        if format == "csv":
            existing_df = pd.read_csv(existing_path)
            new_df = pd.read_csv(new_path)
        elif format == "jsonl":
            existing_df = pd.read_json(existing_path, lines=True)
            new_df = pd.read_json(new_path, lines=True)
        elif format == "parquet":
            existing_df = pd.read_parquet(existing_path)
            new_df = pd.read_parquet(new_path)
        else:
            raise ValueError(f"Unsupported format: {format}")

        # Combine and deduplicate
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)

        # Determine deduplication key based on table
        if table_name == "fact_sessions":
            dedup_key = "session_id"
        elif table_name == "fact_events":
            dedup_key = "event_id"
        elif table_name == "fact_tool_calls":
            dedup_key = "tool_call_id"
        else:
            # No deduplication
            return combined_df

        # Remove duplicates (keep last occurrence)
        combined_df = combined_df.drop_duplicates(subset=dedup_key, keep="last")

        return combined_df

    def _write_table(
        self, df: pd.DataFrame, file_path: Path, format: str
    ) -> None:
        """Write DataFrame to file.

        Args:
            df: DataFrame to write
            file_path: Target file path
            format: File format
        """
        if format == "csv":
            df.to_csv(file_path, index=False)
        elif format == "jsonl":
            df.to_json(file_path, orient="records", lines=True)
        elif format == "parquet":
            df.to_parquet(file_path, index=False)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _store_session_objects(
        self, sessions: List[Session], file_path: Path, append: bool
    ) -> None:
        """Store original Session objects as compressed JSON.

        Args:
            sessions: List of sessions to store
            file_path: Target file path
            append: If True, merge with existing sessions
        """
        # Convert sessions to dictionaries
        new_sessions_data = [s.model_dump(mode="json") for s in sessions]

        # If appending, load existing sessions
        if append and file_path.exists():
            with gzip.open(file_path, "rt", encoding="utf-8") as f:
                existing_sessions_data = json.load(f)

            # Merge and deduplicate by session_id
            sessions_by_id = {s["id"]: s for s in existing_sessions_data}
            for s in new_sessions_data:
                sessions_by_id[s["id"]] = s  # Keep latest version

            all_sessions_data = list(sessions_by_id.values())
        else:
            all_sessions_data = new_sessions_data

        # Write compressed JSON
        with gzip.open(file_path, "wt", encoding="utf-8") as f:
            json.dump(all_sessions_data, f, indent=2)
