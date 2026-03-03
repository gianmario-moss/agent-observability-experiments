#!/usr/bin/env python3
"""
Filter downloaded session data by category.

This script loads existing session data and filters it by category,
exporting filtered subsets and generating category-specific reports.

Usage:
    # Filter to only Slack sessions
    python scripts/filter_sessions.py sessions.json \\
        --category slack \\
        --output slack_sessions.json

    # Exclude empty playground sessions
    python scripts/filter_sessions.py sessions.json \\
        --exclude-empty \\
        --output active_sessions.json

    # Generate report for specific category
    python scripts/filter_sessions.py sessions.json \\
        --category slack \\
        --report slack_report.txt
"""

import argparse
import json
import sys
from collections import Counter
from typing import Any, Dict, List


def categorize_session(session: Dict[str, Any]) -> str:
    """Categorize a session by its origin.

    Args:
        session: Session dictionary

    Returns:
        Category: 'playground', 'slack', or 'api_test'
    """
    # If category is already set, use it
    if "category" in session:
        return session["category"]

    # Otherwise, categorize from raw_session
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


def filter_sessions(
    sessions: List[Dict[str, Any]],
    category: str = None,
    exclude_empty: bool = False,
) -> List[Dict[str, Any]]:
    """Filter sessions by category and/or empty status.

    Args:
        sessions: List of session dictionaries
        category: Category to filter ('playground', 'slack', 'api_test', or None for all)
        exclude_empty: Exclude sessions with no events

    Returns:
        Filtered list of sessions
    """
    filtered = []

    for session in sessions:
        session_category = categorize_session(session)

        # Apply category filter
        if category and session_category != category:
            continue

        # Apply empty filter
        if exclude_empty and len(session.get("events", [])) == 0:
            continue

        # Add category if not present
        if "category" not in session:
            session["category"] = session_category

        filtered.append(session)

    return filtered


def generate_category_report(
    sessions: List[Dict[str, Any]],
    category: str = None,
) -> str:
    """Generate detailed report for a category.

    Args:
        sessions: List of session dictionaries
        category: Category being reported (for title)

    Returns:
        Report as string
    """
    lines = []
    lines.append("=" * 70)

    if category:
        lines.append(f"SESSION REPORT - {category.upper()} CATEGORY")
    else:
        lines.append("SESSION REPORT - ALL CATEGORIES")

    lines.append("=" * 70)
    lines.append("")

    # Overall statistics
    total_sessions = len(sessions)
    total_events = sum(len(s.get("events", [])) for s in sessions)
    sessions_with_events = sum(1 for s in sessions if len(s.get("events", [])) > 0)

    lines.append("Overall Statistics:")
    lines.append(f"  Total Sessions: {total_sessions}")
    lines.append(f"  Sessions with Events: {sessions_with_events}")
    lines.append(f"  Total Events: {total_events}")

    if sessions_with_events > 0:
        avg_events = total_events / sessions_with_events
        lines.append(f"  Average Events per Session: {avg_events:.2f}")

    # Category breakdown
    categories = Counter()
    for session in sessions:
        categories[categorize_session(session)] += 1

    if len(categories) > 1 or category is None:
        lines.append("")
        lines.append("Session Categories:")
        for cat, count in categories.most_common():
            pct = (count / total_sessions * 100) if total_sessions > 0 else 0
            lines.append(f"  {cat.capitalize()}: {count} ({pct:.1f}%)")

    # Slack-specific statistics
    if category == "slack" or (category is None and categories.get("slack", 0) > 0):
        slack_sessions = [s for s in sessions if categorize_session(s) == "slack"]
        slack_users = Counter()
        slack_orgs = Counter()

        for session in slack_sessions:
            raw = session.get("raw_session", {})
            session_state = raw.get("sessionState", {})
            if session_state:
                slack_user_id = session_state.get("slack_user_id", "unknown")
                org_id = session_state.get("organisation_id", "unknown")
                slack_users[slack_user_id] += 1
                slack_orgs[org_id] += 1

        if slack_users:
            lines.append("")
            lines.append("Slack User Breakdown:")
            for user_id, count in slack_users.most_common():
                lines.append(f"  {user_id}: {count} sessions")

        if len(slack_orgs) > 1:
            lines.append("")
            lines.append("Organization Breakdown:")
            for org_id, count in slack_orgs.most_common():
                lines.append(f"  {org_id}: {count} sessions")

    # Message type analysis
    human_messages = 0
    automated_messages = 0

    for session in sessions:
        for event in session.get("events", []):
            text = event.get("text", "")
            author = event.get("author", "")

            if author == "user" and text:
                if text.strip().startswith("{"):
                    try:
                        json.loads(text)
                        automated_messages += 1
                    except:
                        human_messages += 1
                else:
                    human_messages += 1

    total_messages = human_messages + automated_messages
    if total_messages > 0:
        lines.append("")
        lines.append("Message Type Analysis:")
        human_pct = (human_messages / total_messages * 100)
        auto_pct = (automated_messages / total_messages * 100)
        lines.append(f"  Human: {human_messages} ({human_pct:.1f}%)")
        lines.append(f"  Automated: {automated_messages} ({auto_pct:.1f}%)")

    # Date range
    all_timestamps = []
    for session in sessions:
        created_time = session.get("created_time")
        if created_time:
            all_timestamps.append(created_time)
        for event in session.get("events", []):
            timestamp = event.get("timestamp")
            if timestamp:
                all_timestamps.append(timestamp)

    if all_timestamps:
        all_timestamps.sort()
        lines.append("")
        lines.append("Date Range:")
        lines.append(f"  Earliest: {all_timestamps[0]}")
        lines.append(f"  Latest: {all_timestamps[-1]}")

    # Sample sessions
    if total_sessions > 0:
        lines.append("")
        lines.append(f"Sample Sessions (showing {min(5, total_sessions)}):")
        for session in sessions[:5]:
            session_id = session.get("session_short_id", "unknown")
            event_count = len(session.get("events", []))
            created = session.get("created_time", "unknown")
            lines.append(f"  - {session_id}: {event_count} events (created: {created})")

    lines.append("")
    lines.append("=" * 70)

    return "\n".join(lines)


def export_sessions(sessions: List[Dict[str, Any]], output_file: str) -> None:
    """Export filtered sessions to JSON file.

    Args:
        sessions: Filtered session list
        output_file: Output file path
    """
    with open(output_file, "w") as f:
        json.dump(sessions, f, indent=2, default=str)

    file_size = len(json.dumps(sessions, indent=2, default=str))
    print(f"Exported {len(sessions)} sessions to: {output_file} ({file_size:,} bytes)")


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Filter downloaded session data by category"
    )
    parser.add_argument(
        "input_file",
        help="Input JSON file with session data",
    )
    parser.add_argument(
        "--category",
        choices=["playground", "slack", "api_test"],
        help="Filter to specific category",
    )
    parser.add_argument(
        "--exclude-empty",
        action="store_true",
        help="Exclude sessions with no events",
    )
    parser.add_argument(
        "--output",
        help="Output JSON file for filtered sessions",
    )
    parser.add_argument(
        "--report",
        help="Generate detailed report to text file",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Print summary statistics to stdout",
    )

    args = parser.parse_args()

    try:
        # Load session data
        print(f"Loading session data from: {args.input_file}")
        sessions = load_sessions(args.input_file)
        print(f"Loaded {len(sessions)} sessions")

        # Filter sessions
        filtered = filter_sessions(
            sessions,
            category=args.category,
            exclude_empty=args.exclude_empty,
        )

        print(f"Filtered to {len(filtered)} sessions")

        if args.category:
            print(f"  Category: {args.category}")
        if args.exclude_empty:
            print(f"  Excluded empty sessions")

        # Export filtered data if requested
        if args.output:
            export_sessions(filtered, args.output)

        # Generate report if requested
        if args.report:
            report = generate_category_report(filtered, args.category)
            with open(args.report, "w") as f:
                f.write(report)
            print(f"Report generated: {args.report}")

        # Print stats if requested
        if args.stats or (not args.output and not args.report):
            report = generate_category_report(filtered, args.category)
            print("\n" + report)

        return 0

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
