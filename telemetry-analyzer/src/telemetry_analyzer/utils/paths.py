"""Path utilities for project/agent partitioning."""
from pathlib import Path
from typing import Optional


def get_partition_path(
    base_dir: str,
    project_id: str,
    agent_id: str,
    subdir: Optional[str] = None
) -> Path:
    """Construct partitioned path with Hive-style key=value format.

    Args:
        base_dir: Base directory (e.g., "./data")
        project_id: Google Cloud project ID
        agent_id: Agent/Reasoning Engine ID
        subdir: Optional subdirectory (e.g., "raw_data", "warehouse", "reports")

    Returns:
        Path: {base_dir}/project_id={project_id}/agent_id={agent_id}/{subdir}

    Example:
        >>> get_partition_path("./data", "12345", "67890", "warehouse")
        PosixPath('data/project_id=12345/agent_id=67890/warehouse')
    """
    path = Path(base_dir) / f"project_id={project_id}" / f"agent_id={agent_id}"
    if subdir:
        path = path / subdir
    return path
