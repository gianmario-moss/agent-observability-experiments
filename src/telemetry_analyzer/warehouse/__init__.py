"""Local warehouse simulation for telemetry analysis.

This module provides a pandas-based warehouse simulation that:
- Stores fact tables in date-partitioned folders
- Supports incremental data appends
- Loads tables into pandas DataFrames
- Calculates metrics from warehouse data
"""

from .local_warehouse import LocalWarehouse
from .loader import WarehouseTables
from .metrics import (
    calculate_usage_metrics,
    calculate_performance_metrics,
    calculate_quality_metrics,
    calculate_topic_metrics,
)

__all__ = [
    "LocalWarehouse",
    "WarehouseTables",
    "calculate_usage_metrics",
    "calculate_performance_metrics",
    "calculate_quality_metrics",
    "calculate_topic_metrics",
]
