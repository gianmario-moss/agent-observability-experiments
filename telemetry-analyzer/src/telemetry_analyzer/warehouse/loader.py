"""Warehouse table loader for pandas DataFrames."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class WarehouseTables:
    """Container for loaded warehouse tables."""

    df_sessions: pd.DataFrame
    df_events: pd.DataFrame
    df_tools: pd.DataFrame

    def get_date_range(self) -> Tuple[str, str]:
        """Get min/max dates in loaded data.

        Returns:
            Tuple of (start_date, end_date) in ISO format
        """
        if self.df_sessions.empty:
            return ("", "")

        min_date = self.df_sessions["date"].min()
        max_date = self.df_sessions["date"].max()
        return (str(min_date), str(max_date))

    def filter_by_category(self, category: str) -> "WarehouseTables":
        """Filter all tables by category.

        Args:
            category: Session category to filter by

        Returns:
            New WarehouseTables instance with filtered data
        """
        return WarehouseTables(
            df_sessions=self.df_sessions[self.df_sessions["category"] == category].copy(),
            df_events=self.df_events[self.df_events["category"] == category].copy(),
            df_tools=self.df_tools[self.df_tools["category"] == category].copy(),
        )

    def get_session_count(self) -> int:
        """Get total number of sessions."""
        return len(self.df_sessions)

    def get_event_count(self) -> int:
        """Get total number of events."""
        return len(self.df_events)

    def get_tool_call_count(self) -> int:
        """Get total number of tool calls."""
        return len(self.df_tools)


class WarehouseLoader:
    """Load fact tables from local warehouse into pandas DataFrames."""

    def __init__(self, warehouse_path: Path):
        """Initialize loader.

        Args:
            warehouse_path: Base path to warehouse directory
        """
        self.warehouse_path = warehouse_path

    def load_date_range(
        self, start_date: str, end_date: str, format: str = "csv"
    ) -> WarehouseTables:
        """Load fact tables for date range.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            format: File format (csv, jsonl, or parquet)

        Returns:
            WarehouseTables with combined data from all dates
        """
        # Get all date folders in range
        date_folders = self._get_date_folders(start_date, end_date)

        if not date_folders:
            # Return empty tables
            return WarehouseTables(
                df_sessions=pd.DataFrame(),
                df_events=pd.DataFrame(),
                df_tools=pd.DataFrame(),
            )

        # Load and combine tables from each date
        all_sessions = []
        all_events = []
        all_tools = []

        for date_folder in date_folders:
            try:
                sessions, events, tools = self._load_date_folder(
                    date_folder, format
                )
                if not sessions.empty:
                    all_sessions.append(sessions)
                if not events.empty:
                    all_events.append(events)
                if not tools.empty:
                    all_tools.append(tools)
            except FileNotFoundError:
                # Skip dates with missing files
                continue

        # Combine all data
        df_sessions = (
            pd.concat(all_sessions, ignore_index=True) if all_sessions else pd.DataFrame()
        )
        df_events = (
            pd.concat(all_events, ignore_index=True) if all_events else pd.DataFrame()
        )
        df_tools = (
            pd.concat(all_tools, ignore_index=True) if all_tools else pd.DataFrame()
        )

        return WarehouseTables(
            df_sessions=df_sessions,
            df_events=df_events,
            df_tools=df_tools,
        )

    def _get_date_folders(self, start_date: str, end_date: str) -> list[Path]:
        """Get all date folders in range.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of Path objects for date folders
        """
        if not self.warehouse_path.exists():
            return []

        # Get all folders that look like dates
        date_folders = []
        for folder in self.warehouse_path.iterdir():
            if folder.is_dir() and len(folder.name) == 10:  # YYYY-MM-DD
                if start_date <= folder.name <= end_date:
                    date_folders.append(folder)

        return sorted(date_folders)

    def _load_date_folder(
        self, date_folder: Path, format: str
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Load all fact tables from a single date folder.

        Args:
            date_folder: Path to date folder
            format: File format (csv, jsonl, or parquet)

        Returns:
            Tuple of (sessions, events, tools) DataFrames
        """
        if format == "csv":
            df_sessions = self._load_csv(date_folder / "fact_sessions.csv")
            df_events = self._load_csv(date_folder / "fact_events.csv")
            df_tools = self._load_csv(date_folder / "fact_tool_calls.csv")

        elif format == "jsonl":
            df_sessions = self._load_jsonl(date_folder / "fact_sessions.jsonl")
            df_events = self._load_jsonl(date_folder / "fact_events.jsonl")
            df_tools = self._load_jsonl(date_folder / "fact_tool_calls.jsonl")

        elif format == "parquet":
            df_sessions = self._load_parquet(date_folder / "fact_sessions.parquet")
            df_events = self._load_parquet(date_folder / "fact_events.parquet")
            df_tools = self._load_parquet(date_folder / "fact_tool_calls.parquet")

        else:
            raise ValueError(f"Unsupported format: {format}")

        return df_sessions, df_events, df_tools

    def _load_csv(self, file_path: Path) -> pd.DataFrame:
        """Load CSV file into DataFrame.

        Args:
            file_path: Path to CSV file

        Returns:
            DataFrame (empty if file doesn't exist or is malformed)
        """
        if not file_path.exists():
            return pd.DataFrame()

        try:
            return pd.read_csv(file_path)
        except pd.errors.EmptyDataError:
            logger.warning(f"Empty CSV file (no data): {file_path}")
            return pd.DataFrame()
        except pd.errors.ParserError as e:
            logger.warning(f"Malformed CSV file: {file_path} - {e}")
            return pd.DataFrame()
        except Exception as e:
            logger.warning(f"Could not load CSV file: {file_path} - {e}")
            return pd.DataFrame()

    def _load_jsonl(self, file_path: Path) -> pd.DataFrame:
        """Load JSONL file into DataFrame.

        Args:
            file_path: Path to JSONL file

        Returns:
            DataFrame (empty if file doesn't exist or is malformed)
        """
        if not file_path.exists():
            return pd.DataFrame()

        try:
            return pd.read_json(file_path, lines=True)
        except ValueError as e:
            logger.warning(f"Malformed JSONL file: {file_path} - {e}")
            return pd.DataFrame()
        except Exception as e:
            logger.warning(f"Could not load JSONL file: {file_path} - {e}")
            return pd.DataFrame()

    def _load_parquet(self, file_path: Path) -> pd.DataFrame:
        """Load Parquet file into DataFrame.

        Args:
            file_path: Path to Parquet file

        Returns:
            DataFrame (empty if file doesn't exist or is malformed)
        """
        if not file_path.exists():
            return pd.DataFrame()

        try:
            return pd.read_parquet(file_path)
        except Exception as e:
            logger.warning(f"Could not load Parquet file: {file_path} - {e}")
            return pd.DataFrame()

    def get_available_dates(self) -> list[str]:
        """List all dates with data in warehouse.

        Returns:
            List of date strings (YYYY-MM-DD)
        """
        if not self.warehouse_path.exists():
            return []

        dates = []
        for folder in self.warehouse_path.iterdir():
            if folder.is_dir() and len(folder.name) == 10:  # YYYY-MM-DD
                dates.append(folder.name)

        return sorted(dates)
