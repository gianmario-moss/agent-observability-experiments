"""Example analysis using warehouse export data.

This script demonstrates common analytics use cases with the exported
warehouse fact tables.
"""

import logging
import pandas as pd
from pathlib import Path
from glob import glob

logger = logging.getLogger(__name__)


def load_warehouse_data(warehouse_dir: Path = Path("test_warehouse_output")):
    """Load all warehouse fact tables.

    Args:
        warehouse_dir: Directory containing exported warehouse files

    Returns:
        Dictionary of DataFrames
    """
    data = {}

    # Load fact tables
    sessions_file = glob(f"{warehouse_dir}/fact_sessions_*.csv")[0]
    events_file = glob(f"{warehouse_dir}/fact_events_*.csv")[0]
    tools_file = glob(f"{warehouse_dir}/fact_tool_calls_*.csv")[0]
    hourly_file = glob(f"{warehouse_dir}/fact_hourly_metrics_*.csv")[0]

    data["sessions"] = pd.read_csv(sessions_file)
    data["events"] = pd.read_csv(events_file)
    data["tools"] = pd.read_csv(tools_file)
    data["hourly"] = pd.read_csv(hourly_file)

    # Parse dates
    data["sessions"]["date"] = pd.to_datetime(data["sessions"]["date"])
    data["events"]["date"] = pd.to_datetime(data["events"]["date"])
    data["tools"]["date"] = pd.to_datetime(data["tools"]["date"])
    data["hourly"]["date"] = pd.to_datetime(data["hourly"]["date"])

    return data


def analyze_daily_trends(sessions: pd.DataFrame):
    """Analyze daily session trends."""
    logger.info("=" * 60)
    logger.info("DAILY TRENDS")
    logger.info("=" * 60)

    daily = sessions.groupby("date").agg({
        "session_id": "count",
        "event_count": "sum",
        "tool_call_count": "sum",
        "mean_response_time_seconds": "mean",
    }).rename(columns={
        "session_id": "sessions",
        "event_count": "total_events",
        "tool_call_count": "total_tools",
    })

    logger.info(daily)
    logger.info()


def analyze_power_users(sessions: pd.DataFrame):
    """Find most active users."""
    logger.info("=" * 60)
    logger.info("POWER USERS (Top 10)")
    logger.info("=" * 60)

    users = sessions.groupby("user_id").agg({
        "session_id": "count",
        "event_count": "sum",
        "tool_call_count": "sum",
        "mean_response_time_seconds": "mean",
    }).rename(columns={
        "session_id": "sessions",
        "event_count": "total_events",
        "tool_call_count": "total_tools",
    }).sort_values("sessions", ascending=False)

    logger.info(users.head(10))
    logger.info()


def analyze_tool_usage(tools: pd.DataFrame):
    """Analyze tool usage patterns."""
    logger.info("=" * 60)
    logger.info("TOOL USAGE")
    logger.info("=" * 60)

    tool_stats = tools.groupby("tool_name").agg({
        "tool_call_id": "count",
        "has_result": "mean",
    }).rename(columns={
        "tool_call_id": "calls",
        "has_result": "success_rate",
    }).sort_values("calls", ascending=False)

    logger.info(tool_stats)
    logger.info()


def analyze_completion_rates(sessions: pd.DataFrame):
    """Analyze session completion rates."""
    logger.info("=" * 60)
    logger.info("COMPLETION ANALYSIS")
    logger.info("=" * 60)

    completion = sessions["completion_status"].value_counts()
    completion_pct = sessions["completion_status"].value_counts(normalize=True)

    logger.info("Absolute counts:")
    logger.info(completion)
    logger.info("\nPercentages:")
    logger.info(completion_pct.apply(lambda x: f"{x:.1%}"))
    logger.info()

    # By date
    logger.info("Completion rate by date:")
    daily_completion = sessions.groupby("date")["completion_status"].apply(
        lambda x: (x == "completed").mean()
    )
    logger.info(daily_completion.apply(lambda x: f"{x:.1%}"))
    logger.info()


def analyze_hourly_patterns(hourly: pd.DataFrame):
    """Analyze hourly activity patterns."""
    logger.info("=" * 60)
    logger.info("HOURLY ACTIVITY PATTERNS")
    logger.info("=" * 60)

    hourly_avg = hourly.groupby("hour").agg({
        "session_count": "mean",
        "mean_response_time_seconds": "mean",
        "tool_call_count": "mean",
    }).round(2)

    logger.info(hourly_avg)
    logger.info()


def analyze_performance_metrics(sessions: pd.DataFrame):
    """Analyze performance metrics."""
    logger.info("=" * 60)
    logger.info("PERFORMANCE METRICS")
    logger.info("=" * 60)

    perf = {
        "Avg Response Time": f"{sessions['mean_response_time_seconds'].mean():.3f}s",
        "P50 Response Time": f"{sessions['mean_response_time_seconds'].median():.3f}s",
        "P95 Response Time": f"{sessions['mean_response_time_seconds'].quantile(0.95):.3f}s",
        "Max Response Time": f"{sessions['max_response_time_seconds'].max():.3f}s",
        "Avg Session Duration": f"{sessions['duration_seconds'].mean():.0f}s",
        "Avg Events per Session": f"{sessions['event_count'].mean():.1f}",
        "Avg Tools per Session": f"{sessions['tool_call_count'].mean():.1f}",
    }

    for metric, value in perf.items():
        logger.info(f"  {metric:.<40} {value:>10}")
    logger.info()


def analyze_quality_metrics(sessions: pd.DataFrame):
    """Analyze quality metrics."""
    logger.info("=" * 60)
    logger.info("QUALITY METRICS")
    logger.info("=" * 60)

    quality = {
        "Total Sessions": len(sessions),
        "Sessions with Errors": sessions["has_errors"].sum(),
        "Error Rate": f"{sessions['has_errors'].mean():.1%}",
        "Avg Errors per Session": f"{sessions['error_count'].mean():.2f}",
        "Completion Rate": f"{(sessions['completion_status'] == 'completed').mean():.1%}",
        "Abandoned Rate": f"{(sessions['completion_status'] == 'abandoned').mean():.1%}",
        "Automation Rate": f"{sessions['automation_rate'].mean():.1%}",
    }

    for metric, value in quality.items():
        logger.info(f"  {metric:.<40} {value:>10}")
    logger.info()


def analyze_cost_metrics(sessions: pd.DataFrame):
    """Analyze cost metrics."""
    logger.info("=" * 60)
    logger.info("COST METRICS")
    logger.info("=" * 60)

    total_cost = sessions["estimated_cost_usd"].sum()
    avg_cost = sessions["estimated_cost_usd"].mean()
    total_tokens = sessions["total_tokens"].sum()

    cost = {
        "Total Estimated Cost": f"${total_cost:.4f}",
        "Avg Cost per Session": f"${avg_cost:.6f}",
        "Total Tokens": f"{total_tokens:,}",
        "Avg Tokens per Session": f"{sessions['total_tokens'].mean():.0f}",
        "Total Input Tokens": f"{sessions['total_input_tokens'].sum():,}",
        "Total Output Tokens": f"{sessions['total_output_tokens'].sum():,}",
    }

    for metric, value in cost.items():
        logger.info(f"  {metric:.<40} {value:>15}")
    logger.info()


def main():
    """Run all analyses."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    logger.info("\n")
    logger.info("*" * 60)
    logger.info("WAREHOUSE DATA ANALYSIS")
    logger.info("*" * 60)
    logger.info()

    # Load data
    data = load_warehouse_data()

    logger.info(f"Loaded warehouse data:")
    logger.info(f"  Sessions: {len(data['sessions'])} rows")
    logger.info(f"  Events: {len(data['events'])} rows")
    logger.info(f"  Tool Calls: {len(data['tools'])} rows")
    logger.info(f"  Hourly Metrics: {len(data['hourly'])} rows")
    logger.info()

    # Run analyses
    analyze_daily_trends(data["sessions"])
    analyze_power_users(data["sessions"])
    analyze_tool_usage(data["tools"])
    analyze_completion_rates(data["sessions"])
    analyze_hourly_patterns(data["hourly"])
    analyze_performance_metrics(data["sessions"])
    analyze_quality_metrics(data["sessions"])
    analyze_cost_metrics(data["sessions"])

    logger.info("*" * 60)
    logger.info("ANALYSIS COMPLETE")
    logger.info("*" * 60)
    logger.info()


if __name__ == "__main__":
    main()
