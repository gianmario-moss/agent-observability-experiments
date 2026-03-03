#!/usr/bin/env python3
"""
Analyze downloaded session data from Vertex AI Reasoning Engine.

This script analyzes session data downloaded by download_sessions_rest.py
and provides insights into conversation patterns, tool usage, and more.

Usage:
    python scripts/analyze_sessions.py sessions.json
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, List


def categorize_session(session: Dict[str, Any]) -> str:
    """Categorize a session by its origin.

    Args:
        session: Session dictionary

    Returns:
        Category: 'playground', 'slack', or 'api_test'
    """
    raw = session.get("raw_session", {})
    user_id = raw.get("userId", "")
    session_state = raw.get("sessionState", {})
    slack_user_id = session_state.get("slack_user_id", "") if session_state else ""

    if user_id == "vais-query-reasoning-engine":
        return "playground"
    elif slack_user_id:
        return "slack"
    else:
        return "api_test"


def load_sessions(filename: str) -> List[Dict[str, Any]]:
    """Load session data from JSON file.

    Args:
        filename: Path to JSON file

    Returns:
        List of session dictionaries
    """
    with open(filename, "r") as f:
        return json.load(f)


def analyze_sessions(sessions: List[Dict[str, Any]], filter_category: str = None) -> Dict[str, Any]:
    """Analyze session data and extract insights.

    Args:
        sessions: List of session dictionaries
        filter_category: Optional category filter ('playground', 'slack', 'api_test')

    Returns:
        Dictionary with analysis results
    """
    # Filter sessions if category specified
    if filter_category:
        sessions = [s for s in sessions if categorize_session(s) == filter_category]

    analysis = {
        "total_sessions": len(sessions),
        "sessions_with_events": 0,
        "total_events": 0,
        "date_range": {"earliest": None, "latest": None},
        "user_ids": Counter(),
        "event_types": Counter(),
        "tool_usage": Counter(),
        "conversations": [],
        "categories": {
            "playground": {"count": 0, "events": 0},
            "slack": {"count": 0, "events": 0, "users": Counter(), "orgs": Counter()},
            "api_test": {"count": 0, "events": 0},
        },
        "slack_users": Counter(),
        "message_types": {"human": 0, "automated": 0},
    }

    all_timestamps = []

    for session in sessions:
        # Categorize session
        category = categorize_session(session)
        analysis["categories"][category]["count"] += 1
        session_id = session.get("session_short_id", "unknown")
        events = session.get("events", [])

        if events:
            analysis["sessions_with_events"] += 1
            analysis["total_events"] += len(events)
            analysis["categories"][category]["events"] += len(events)

        # Track user IDs
        raw_session = session.get("raw_session", {})
        user_id = raw_session.get("userId", "unknown")
        analysis["user_ids"][user_id] += 1

        # Track Slack-specific data
        if category == "slack":
            session_state = raw_session.get("sessionState", {})
            slack_user_id = session_state.get("slack_user_id", "unknown")
            org_id = session_state.get("organisation_id", "unknown")
            analysis["slack_users"][slack_user_id] += 1
            analysis["categories"]["slack"]["users"][slack_user_id] += 1
            analysis["categories"]["slack"]["orgs"][org_id] += 1

        # Track timestamps
        created_time = session.get("created_time")
        if created_time:
            all_timestamps.append(created_time)

        # Analyze events
        conversation = {
            "session_id": session_id,
            "created_time": created_time,
            "event_count": len(events),
            "category": category,
            "turns": [],
        }

        for event in events:
            # Track event timestamps
            event_time = event.get("timestamp")
            if event_time:
                all_timestamps.append(event_time)

            # Get message text and author
            text = event.get("text", "")
            author = event.get("author", "")

            # Detect automated messages (JSON-formatted webhook messages)
            is_automated = False
            if author == "user" and text and text.strip().startswith("{"):
                try:
                    json.loads(text)
                    is_automated = True
                    analysis["message_types"]["automated"] += 1
                except:
                    analysis["message_types"]["human"] += 1
            elif author == "user" and text:
                analysis["message_types"]["human"] += 1

            # Build conversation turn
            user_input = text if author == "user" else None
            agent_response = text if author != "user" else None

            turn = {
                "timestamp": event_time,
                "user_input": user_input,
                "agent_response": agent_response,
                "tool_calls": event.get("function_calls", []),
                "is_automated": is_automated,
            }
            conversation["turns"].append(turn)

            # Count tool usage
            for tool_call in event.get("function_calls", []):
                if isinstance(tool_call, dict):
                    tool_name = tool_call.get("function_name") or tool_call.get("name")
                    if tool_name:
                        analysis["tool_usage"][tool_name] += 1

        if conversation["turns"]:
            analysis["conversations"].append(conversation)

    # Determine date range
    if all_timestamps:
        all_timestamps.sort()
        analysis["date_range"]["earliest"] = all_timestamps[0]
        analysis["date_range"]["latest"] = all_timestamps[-1]

    return analysis


def print_analysis(analysis: Dict[str, Any]) -> None:
    """Print analysis results in a readable format.

    Args:
        analysis: Analysis results dictionary
    """
    print("\n" + "=" * 70)
    print("SESSION DATA ANALYSIS")
    print("=" * 70)

    print(f"\nOverall Statistics:")
    print(f"  Total Sessions: {analysis['total_sessions']}")
    print(f"  Sessions with Events: {analysis['sessions_with_events']}")
    print(f"  Total Events: {analysis['total_events']}")

    if analysis["total_events"] > 0:
        avg_events = analysis["total_events"] / analysis["sessions_with_events"]
        print(f"  Average Events per Session: {avg_events:.2f}")

    # Category breakdown
    print(f"\nSession Categories:")
    for category, stats in analysis["categories"].items():
        count = stats["count"]
        events = stats["events"]
        if count > 0:
            pct = (count / analysis["total_sessions"] * 100) if analysis["total_sessions"] > 0 else 0
            print(f"  {category.capitalize()}: {count} sessions ({pct:.1f}%), {events} events")

    # Slack-specific statistics
    if analysis["categories"]["slack"]["count"] > 0:
        print(f"\nSlack User Breakdown:")
        for user_id, count in analysis["slack_users"].most_common():
            print(f"  {user_id}: {count} sessions")

    # Message type analysis
    total_messages = analysis["message_types"]["human"] + analysis["message_types"]["automated"]
    if total_messages > 0:
        human_pct = (analysis["message_types"]["human"] / total_messages * 100)
        auto_pct = (analysis["message_types"]["automated"] / total_messages * 100)
        print(f"\nMessage Types:")
        print(f"  Human: {analysis['message_types']['human']} ({human_pct:.1f}%)")
        print(f"  Automated: {analysis['message_types']['automated']} ({auto_pct:.1f}%)")

    # Date range
    if analysis["date_range"]["earliest"]:
        print(f"\nDate Range:")
        print(f"  Earliest: {analysis['date_range']['earliest']}")
        print(f"  Latest: {analysis['date_range']['latest']}")

    # User IDs
    if analysis["user_ids"]:
        print(f"\nUser IDs:")
        for user_id, count in analysis["user_ids"].most_common():
            print(f"  {user_id}: {count} sessions")

    # Tool usage
    if analysis["tool_usage"]:
        print(f"\nTool Usage:")
        for tool, count in analysis["tool_usage"].most_common(10):
            print(f"  {tool}: {count} calls")

    # Sample conversations
    if analysis["conversations"]:
        print(f"\nSample Conversations ({min(3, len(analysis['conversations']))} of {len(analysis['conversations'])}):")
        for i, conv in enumerate(analysis["conversations"][:3], 1):
            print(f"\n  Conversation {i} (Session: {conv['session_id']})")
            print(f"    Created: {conv['created_time']}")
            print(f"    Turns: {conv['event_count']}")

            for j, turn in enumerate(conv["turns"][:3], 1):
                print(f"\n    Turn {j}:")
                if turn["user_input"]:
                    user_preview = turn["user_input"][:100] + "..." if len(turn["user_input"]) > 100 else turn["user_input"]
                    print(f"      User: {user_preview}")
                if turn["agent_response"]:
                    agent_preview = turn["agent_response"][:100] + "..." if len(turn["agent_response"]) > 100 else turn["agent_response"]
                    print(f"      Agent: {agent_preview}")
                if turn["tool_calls"]:
                    print(f"      Tools: {len(turn['tool_calls'])} called")

    print("\n" + "=" * 70)


def export_conversations(analysis: Dict[str, Any], output_file: str) -> None:
    """Export conversations to a readable text format.

    Args:
        analysis: Analysis results
        output_file: Output file path
    """
    with open(output_file, "w") as f:
        f.write("VERTEX AI REASONING ENGINE CONVERSATIONS\n")
        f.write("=" * 70 + "\n\n")

        for i, conv in enumerate(analysis["conversations"], 1):
            f.write(f"Conversation {i}\n")
            f.write("-" * 70 + "\n")
            f.write(f"Session ID: {conv['session_id']}\n")
            f.write(f"Created: {conv['created_time']}\n")
            f.write(f"Turns: {conv['event_count']}\n\n")

            for j, turn in enumerate(conv["turns"], 1):
                f.write(f"Turn {j} ({turn['timestamp']})\n")

                if turn["user_input"]:
                    f.write(f"USER:\n{turn['user_input']}\n\n")

                if turn["tool_calls"]:
                    f.write(f"TOOLS CALLED: {len(turn['tool_calls'])}\n")
                    for tool_call in turn["tool_calls"]:
                        f.write(f"  - {tool_call}\n")
                    f.write("\n")

                if turn["agent_response"]:
                    f.write(f"AGENT:\n{turn['agent_response']}\n\n")

                f.write("-" * 40 + "\n\n")

            f.write("\n" + "=" * 70 + "\n\n")

    print(f"Conversations exported to: {output_file}")


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Analyze session data from Vertex AI Reasoning Engine"
    )
    parser.add_argument(
        "input_file",
        help="Input JSON file with session data",
    )
    parser.add_argument(
        "--export",
        help="Export conversations to text file",
    )
    parser.add_argument(
        "--category",
        choices=["playground", "slack", "api_test"],
        help="Filter analysis to specific category",
    )
    parser.add_argument(
        "--by-category",
        action="store_true",
        help="Show detailed breakdown by category",
    )

    args = parser.parse_args()

    try:
        # Load session data
        print(f"Loading session data from: {args.input_file}")
        sessions = load_sessions(args.input_file)

        # Analyze sessions
        analysis = analyze_sessions(sessions, filter_category=args.category)

        # Print analysis
        print_analysis(analysis)

        # Export if requested
        if args.export:
            export_conversations(analysis, args.export)

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
