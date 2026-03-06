"""Example analysis using warehouse export data.

This script demonstrates common analytics use cases with the exported
warehouse fact tables.
"""

import pandas as pd
from pathlib import Path
from glob import glob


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
    print("=" * 60)
    print("DAILY TRENDS")
    print("=" * 60)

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

    print(daily)
    print()


def analyze_power_users(sessions: pd.DataFrame):
    """Find most active users."""
    print("=" * 60)
    print("POWER USERS (Top 10)")
    print("=" * 60)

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

    print(users.head(10))
    print()


def analyze_tool_usage(tools: pd.DataFrame):
    """Analyze tool usage patterns."""
    print("=" * 60)
    print("TOOL USAGE")
    print("=" * 60)

    tool_stats = tools.groupby("tool_name").agg({
        "tool_call_id": "count",
        "has_result": "mean",
    }).rename(columns={
        "tool_call_id": "calls",
        "has_result": "success_rate",
    }).sort_values("calls", ascending=False)

    print(tool_stats)
    print()


def analyze_completion_rates(sessions: pd.DataFrame):
    """Analyze session completion rates."""
    print("=" * 60)
    print("COMPLETION ANALYSIS")
    print("=" * 60)

    completion = sessions["completion_status"].value_counts()
    completion_pct = sessions["completion_status"].value_counts(normalize=True)

    print("Absolute counts:")
    print(completion)
    print("\nPercentages:")
    print(completion_pct.apply(lambda x: f"{x:.1%}"))
    print()

    # By date
    print("Completion rate by date:")
    daily_completion = sessions.groupby("date")["completion_status"].apply(
        lambda x: (x == "completed").mean()
    )
    print(daily_completion.apply(lambda x: f"{x:.1%}"))
    print()


def analyze_hourly_patterns(hourly: pd.DataFrame):
    """Analyze hourly activity patterns."""
    print("=" * 60)
    print("HOURLY ACTIVITY PATTERNS")
    print("=" * 60)

    hourly_avg = hourly.groupby("hour").agg({
        "session_count": "mean",
        "mean_response_time_seconds": "mean",
        "tool_call_count": "mean",
    }).round(2)

    print(hourly_avg)
    print()


def analyze_performance_metrics(sessions: pd.DataFrame):
    """Analyze performance metrics."""
    print("=" * 60)
    print("PERFORMANCE METRICS")
    print("=" * 60)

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
        print(f"  {metric:.<40} {value:>10}")
    print()


def analyze_quality_metrics(sessions: pd.DataFrame):
    """Analyze quality metrics."""
    print("=" * 60)
    print("QUALITY METRICS")
    print("=" * 60)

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
        print(f"  {metric:.<40} {value:>10}")
    print()


def analyze_cost_metrics(sessions: pd.DataFrame):
    """Analyze cost metrics."""
    print("=" * 60)
    print("COST METRICS")
    print("=" * 60)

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
        print(f"  {metric:.<40} {value:>15}")
    print()


def main():
    """Run all analyses."""
    print("\n")
    print("*" * 60)
    print("WAREHOUSE DATA ANALYSIS")
    print("*" * 60)
    print()

    # Load data
    data = load_warehouse_data()

    print(f"Loaded warehouse data:")
    print(f"  Sessions: {len(data['sessions'])} rows")
    print(f"  Events: {len(data['events'])} rows")
    print(f"  Tool Calls: {len(data['tools'])} rows")
    print(f"  Hourly Metrics: {len(data['hourly'])} rows")
    print()

    # Run analyses
    analyze_daily_trends(data["sessions"])
    analyze_power_users(data["sessions"])
    analyze_tool_usage(data["tools"])
    analyze_completion_rates(data["sessions"])
    analyze_hourly_patterns(data["hourly"])
    analyze_performance_metrics(data["sessions"])
    analyze_quality_metrics(data["sessions"])
    analyze_cost_metrics(data["sessions"])

    print("*" * 60)
    print("ANALYSIS COMPLETE")
    print("*" * 60)
    print()


if __name__ == "__main__":
    main()
