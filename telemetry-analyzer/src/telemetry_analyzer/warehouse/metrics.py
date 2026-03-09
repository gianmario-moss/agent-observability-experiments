"""DataFrame-based metrics calculators for warehouse data."""

import statistics
from collections import Counter
from typing import Any, Dict

import pandas as pd

from .loader import WarehouseTables


def calculate_usage_metrics(tables: WarehouseTables) -> Dict[str, Any]:
    """Calculate usage metrics from DataFrames.

    Args:
        tables: WarehouseTables with loaded data

    Returns:
        Usage metrics matching the structure from UsageMetrics calculator
    """
    if tables.df_sessions.empty:
        return _empty_usage_metrics()

    df_sessions = tables.df_sessions
    df_tools = tables.df_tools

    # Session metrics
    category_counter = df_sessions["category"].value_counts().to_dict()

    # Sessions by date
    sessions_by_date = df_sessions.groupby("date").size().to_dict()

    # User metrics
    unique_users = df_sessions["user_id"].nunique()
    sessions_per_user = df_sessions.groupby("user_id").size()

    # Slack-specific metrics
    slack_sessions = df_sessions[df_sessions["slack_user_id"].notna()]
    unique_slack_users = slack_sessions["slack_user_id"].nunique() if not slack_sessions.empty else 0
    unique_orgs = df_sessions[df_sessions["organisation_id"].notna()]["organisation_id"].nunique()

    # Tool usage metrics
    total_tools = len(df_tools)
    tool_counter = df_tools["tool_name"].value_counts().to_dict() if not df_tools.empty else {}
    sessions_with_tools = df_sessions[df_sessions["tool_call_count"] > 0].shape[0]

    avg_tools_per_session = total_tools / len(df_sessions) if len(df_sessions) > 0 else 0

    # Most active users (top 10)
    most_active = sessions_per_user.nlargest(10).to_dict()

    return {
        "sessions": {
            "total": len(df_sessions),
            "by_category": category_counter,
            "by_date": sessions_by_date,
            "with_events": df_sessions[df_sessions["event_count"] > 0].shape[0],
            "empty": df_sessions[df_sessions["event_count"] == 0].shape[0],
        },
        "users": {
            "unique_users": unique_users,
            "unique_slack_users": int(unique_slack_users),
            "unique_organisations": int(unique_orgs),
            "sessions_per_user": {
                "mean": float(sessions_per_user.mean()),
                "max": int(sessions_per_user.max()),
                "min": int(sessions_per_user.min()),
            },
            "most_active_users": [
                {"user_id": user, "session_count": int(count)}
                for user, count in most_active.items()
            ],
        },
        "tools": {
            "total_calls": total_tools,
            "unique_tools": len(tool_counter),
            "sessions_with_tools": sessions_with_tools,
            "tool_usage_rate": sessions_with_tools / len(df_sessions) if len(df_sessions) > 0 else 0,
            "avg_tools_per_session": avg_tools_per_session,
            "calls_by_tool": tool_counter,
            "top_tools": [
                {"name": tool, "count": int(count)}
                for tool, count in sorted(tool_counter.items(), key=lambda x: x[1], reverse=True)[:10]
            ],
        },
    }


def calculate_performance_metrics(tables: WarehouseTables) -> Dict[str, Any]:
    """Calculate performance metrics from DataFrames.

    Args:
        tables: WarehouseTables with loaded data

    Returns:
        Performance metrics matching the structure from PerformanceMetrics calculator
    """
    if tables.df_sessions.empty:
        return _empty_performance_metrics()

    df_sessions = tables.df_sessions

    # Response time statistics from session-level aggregates
    response_times = df_sessions[df_sessions["mean_response_time_seconds"].notna()]["mean_response_time_seconds"]

    latency_stats = {}
    if not response_times.empty:
        latency_stats = {
            "mean_response_time_seconds": float(response_times.mean()),
            "median_response_time_seconds": float(response_times.median()),
            "p95_response_time_seconds": float(response_times.quantile(0.95)),
            "p99_response_time_seconds": float(response_times.quantile(0.99)),
            "min_response_time_seconds": float(response_times.min()),
            "max_response_time_seconds": float(df_sessions["max_response_time_seconds"].max()),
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

    # Token metrics
    total_input_tokens = int(df_sessions["total_input_tokens"].sum())
    total_output_tokens = int(df_sessions["total_output_tokens"].sum())
    total_tokens = int(df_sessions["total_tokens"].sum())

    # Cost metrics
    total_cost = float(df_sessions["estimated_cost_usd"].sum())

    # Throughput metrics
    total_events = int(df_sessions["event_count"].sum())
    avg_events_per_session = total_events / len(df_sessions) if len(df_sessions) > 0 else 0

    # Calculate sessions per day from date range
    if "date" in df_sessions.columns and not df_sessions.empty:
        date_range = pd.to_datetime(df_sessions["date"])
        days_span = (date_range.max() - date_range.min()).days + 1
        sessions_per_day = len(df_sessions) / days_span if days_span > 0 else len(df_sessions)
    else:
        sessions_per_day = 0

    return {
        "latency": latency_stats,
        "tokens": {
            "estimated_input_tokens": total_input_tokens,
            "estimated_output_tokens": total_output_tokens,
            "estimated_total_tokens": total_tokens,
            "avg_tokens_per_session": total_tokens / len(df_sessions) if len(df_sessions) > 0 else 0,
            "note": "Token counts are estimated based on character count (1 token ≈ 4 chars)",
        },
        "cost": {
            "estimated_input_cost_usd": total_input_tokens * 0.000000075,  # Gemini 2.5 Flash pricing
            "estimated_output_cost_usd": total_output_tokens * 0.000000300,
            "estimated_total_cost_usd": total_cost,
            "avg_cost_per_session_usd": total_cost / len(df_sessions) if len(df_sessions) > 0 else 0,
            "pricing_model": "Gemini 2.5 Flash",
            "note": "Cost estimates based on Gemini 2.5 Flash pricing and token estimates",
        },
        "throughput": {
            "total_sessions": len(df_sessions),
            "total_events": total_events,
            "sessions_per_day": sessions_per_day,
            "events_per_session": avg_events_per_session,
        },
    }


def calculate_quality_metrics(tables: WarehouseTables) -> Dict[str, Any]:
    """Calculate quality metrics from DataFrames.

    Args:
        tables: WarehouseTables with loaded data

    Returns:
        Quality metrics matching the structure from QualityMetrics calculator
    """
    if tables.df_sessions.empty:
        return _empty_quality_metrics()

    df_sessions = tables.df_sessions

    # Completion metrics
    completed_sessions = df_sessions[df_sessions["event_count"] > 0].shape[0]
    completion_rate = completed_sessions / len(df_sessions) if len(df_sessions) > 0 else 0

    # Conversation health
    sessions_with_events = df_sessions[df_sessions["event_count"] > 0]
    mean_turns = float(sessions_with_events["event_count"].mean()) if not sessions_with_events.empty else 0
    max_turns = int(sessions_with_events["event_count"].max()) if not sessions_with_events.empty else 0
    min_turns = int(sessions_with_events["event_count"].min()) if not sessions_with_events.empty else 0

    single_turn_sessions = df_sessions[df_sessions["event_count"] == 1].shape[0]
    single_turn_rate = single_turn_sessions / len(sessions_with_events) if len(sessions_with_events) > 0 else 0

    abandoned = df_sessions[
        (df_sessions["event_count"] == 0) | (df_sessions["event_count"] == 1)
    ].shape[0]
    abandoned_rate = abandoned / len(df_sessions) if len(df_sessions) > 0 else 0

    # Message patterns
    total_user_messages = int(df_sessions["user_message_count"].sum())
    total_agent_messages = int(df_sessions["agent_message_count"].sum())

    # Error detection
    sessions_with_errors = df_sessions[df_sessions["has_errors"] == True].shape[0]
    error_rate = sessions_with_errors / len(df_sessions) if len(df_sessions) > 0 else 0

    # Automation metrics
    automation_rate = float(df_sessions["automation_rate"].mean()) if "automation_rate" in df_sessions.columns else 0

    return {
        "success_rate": {
            "total_sessions": len(df_sessions),
            "completed_sessions": completed_sessions,
            "completion_rate": completion_rate,
            "empty_sessions": len(df_sessions) - completed_sessions,
        },
        "errors": {
            "sessions_with_potential_errors": sessions_with_errors,
            "error_rate": error_rate,
            "sample_error_messages": [],  # Would need to load from Session objects
        },
        "conversation_health": {
            "mean_turns_per_session": mean_turns,
            "max_turns": max_turns,
            "min_turns": min_turns,
            "single_turn_sessions": single_turn_sessions,
            "single_turn_rate": single_turn_rate,
            "abandoned_sessions": abandoned,
            "abandoned_rate": abandoned_rate,
        },
        "message_patterns": {
            "total_user_messages": total_user_messages,
            "total_agent_messages": total_agent_messages,
            "user_to_agent_ratio": (
                total_user_messages / total_agent_messages if total_agent_messages > 0 else 0
            ),
            "automated_messages": 0,  # Would need event-level data
            "human_messages": total_user_messages,
            "automation_rate": automation_rate,
        },
    }


def calculate_topic_metrics(
    event_text_df: pd.DataFrame, n_topics: int = 5
) -> Dict[str, Any]:
    """Calculate topic metrics using LDA.

    NOTE: Requires event text DataFrame (not in fact tables).

    Args:
        event_text_df: DataFrame with columns: session_id, event_id, text, is_user_message
        n_topics: Number of topics to extract

    Returns:
        Topic metrics matching TEAM_REPORT.ipynb structure
    """
    try:
        from sklearn.decomposition import LatentDirichletAllocation
        from sklearn.feature_extraction.text import CountVectorizer
    except ImportError:
        return {
            "error": "sklearn not installed",
            "topics": {},
            "statistics": {},
        }

    if event_text_df.empty:
        return {"topics": {}, "statistics": {}}

    # Filter to user messages only
    user_messages = event_text_df[event_text_df["is_user_message"] == True]

    if len(user_messages) < n_topics:
        return {"topics": {}, "statistics": {}, "note": "Not enough messages for topic modeling"}

    # Extract text
    texts = user_messages["text"].tolist()

    # Vectorize
    vectorizer = CountVectorizer(
        max_features=1000,
        min_df=2,
        max_df=0.8,
        stop_words="english",
    )

    try:
        doc_term_matrix = vectorizer.fit_transform(texts)
    except ValueError:
        return {"topics": {}, "statistics": {}, "note": "Could not vectorize text"}

    # LDA model
    lda = LatentDirichletAllocation(
        n_components=n_topics,
        random_state=42,
        max_iter=10,
    )

    doc_topics = lda.fit_transform(doc_term_matrix)

    # Extract top keywords for each topic
    feature_names = vectorizer.get_feature_names_out()
    topics = {}

    for topic_idx, topic in enumerate(lda.components_):
        top_indices = topic.argsort()[-10:][::-1]
        top_words = [feature_names[i] for i in top_indices]

        # Calculate topic percentage
        topic_percentage = (doc_topics[:, topic_idx] > 0.3).sum() / len(doc_topics)

        topics[f"topic_{topic_idx}"] = {
            "label": f"Topic {topic_idx + 1}",
            "keywords": top_words[:5],
            "all_keywords": top_words,
            "percentage": float(topic_percentage),
        }

    # Topic statistics
    dominant_topics = doc_topics.argmax(axis=1)
    topic_counts = Counter(dominant_topics)
    topic_percentages = {
        f"topic_{k}": v / len(dominant_topics) for k, v in topic_counts.items()
    }

    return {
        "topics": topics,
        "statistics": {
            "topic_percentages": topic_percentages,
            "n_documents": len(doc_topics),
            "n_topics": n_topics,
        },
    }


def _empty_usage_metrics() -> Dict[str, Any]:
    """Return empty usage metrics structure."""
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


def _empty_performance_metrics() -> Dict[str, Any]:
    """Return empty performance metrics structure."""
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


def _empty_quality_metrics() -> Dict[str, Any]:
    """Return empty quality metrics structure."""
    return {
        "success_rate": {
            "total_sessions": 0,
            "completed_sessions": 0,
            "completion_rate": 0,
            "empty_sessions": 0,
        },
        "errors": {
            "sessions_with_potential_errors": 0,
            "error_rate": 0,
            "sample_error_messages": [],
        },
        "conversation_health": {
            "mean_turns_per_session": 0,
            "max_turns": 0,
            "min_turns": 0,
            "single_turn_sessions": 0,
            "single_turn_rate": 0,
            "abandoned_sessions": 0,
            "abandoned_rate": 0,
        },
        "message_patterns": {
            "total_user_messages": 0,
            "total_agent_messages": 0,
            "user_to_agent_ratio": 0,
            "automated_messages": 0,
            "human_messages": 0,
            "automation_rate": 0,
        },
    }
