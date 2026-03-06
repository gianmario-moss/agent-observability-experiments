"""Configuration models for telemetry analysis."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class AnalysisConfig:
    """Configuration for telemetry analysis.

    Attributes:
        project_id: Google Cloud project ID
        location: Google Cloud location (e.g., 'europe-west3')
        agent_id: Reasoning Engine ID
        start_date: Start of analysis period
        end_date: End of analysis period
        categories: Session categories to include (e.g., ['slack'])
        exclude_empty: Whether to exclude sessions with no events
        user_ids: Optional list of user IDs to filter by
        output_dir: Directory for output files
        notebook_name: Name of generated notebook
        export_json: Whether to export metrics as JSON
        calculate_performance: Whether to calculate performance metrics
        calculate_quality: Whether to calculate quality metrics
        calculate_usage: Whether to calculate usage metrics
        calculate_content: Whether to calculate content metrics
        n_topics: Number of topics for topic modeling
        topic_min_df: Minimum document frequency for topic modeling
    """

    # Google Cloud
    project_id: str
    location: str
    agent_id: str

    # Date range
    start_date: datetime
    end_date: datetime

    # Filters
    categories: List[str] = field(default_factory=lambda: ["slack"])
    exclude_empty: bool = True
    user_ids: Optional[List[str]] = None

    # Output
    output_dir: Path = Path("./analysis_output")
    notebook_name: str = "telemetry_report.ipynb"
    export_json: bool = True

    # Metrics
    calculate_performance: bool = True
    calculate_quality: bool = True
    calculate_usage: bool = True
    calculate_content: bool = True

    # Topic modeling
    n_topics: int = 5
    topic_min_df: int = 2

    def __post_init__(self):
        """Ensure output_dir is a Path object."""
        if not isinstance(self.output_dir, Path):
            self.output_dir = Path(self.output_dir)
