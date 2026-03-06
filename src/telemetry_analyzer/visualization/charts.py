"""Chart generation for telemetry visualizations."""

from collections import Counter
from datetime import datetime
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.figure import Figure

from ..models.session import Session


class ChartGenerator:
    """Generate charts for telemetry analysis."""

    def __init__(self, style: str = "seaborn-v0_8-darkgrid"):
        """Initialize chart generator.

        Args:
            style: Matplotlib style to use
        """
        self.style = style
        try:
            plt.style.use(style)
        except:
            # Fallback to default if style not available
            plt.style.use("default")

        # Set seaborn defaults
        sns.set_palette("husl")

    def plot_sessions_over_time(
        self,
        sessions: List[Session],
        groupby: str = "day"
    ) -> Figure:
        """Plot session counts over time.

        Args:
            sessions: List of sessions
            groupby: Time grouping ('day', 'week', 'month')

        Returns:
            Matplotlib figure
        """
        if not sessions:
            return self._empty_figure("No sessions to plot")

        # Group sessions by date
        date_counter = Counter()
        for session in sessions:
            if groupby == "day":
                date_key = session.created_time.date()
            elif groupby == "week":
                date_key = session.created_time.isocalendar()[:2]  # (year, week)
            else:  # month
                date_key = (session.created_time.year, session.created_time.month)

            date_counter[date_key] += 1

        # Sort by date
        sorted_dates = sorted(date_counter.keys())
        counts = [date_counter[d] for d in sorted_dates]

        # Create figure
        fig, ax = plt.subplots(figsize=(12, 5))

        ax.plot(range(len(sorted_dates)), counts, marker='o', linewidth=2)
        ax.set_xlabel(f"Date ({groupby})")
        ax.set_ylabel("Session Count")
        ax.set_title(f"Sessions Over Time (grouped by {groupby})")
        ax.grid(True, alpha=0.3)

        # Format x-axis labels
        if len(sorted_dates) <= 30:
            ax.set_xticks(range(len(sorted_dates)))
            ax.set_xticklabels([str(d) for d in sorted_dates], rotation=45, ha='right')
        else:
            # Show fewer labels for readability
            step = len(sorted_dates) // 10
            ax.set_xticks(range(0, len(sorted_dates), step))
            ax.set_xticklabels([str(sorted_dates[i]) for i in range(0, len(sorted_dates), step)], rotation=45, ha='right')

        plt.tight_layout()
        return fig

    def plot_category_distribution(self, sessions: List[Session]) -> Figure:
        """Plot session distribution by category.

        Args:
            sessions: List of sessions

        Returns:
            Matplotlib figure
        """
        if not sessions:
            return self._empty_figure("No sessions to plot")

        # Count by category
        category_counter = Counter(s.category.value for s in sessions)
        categories = list(category_counter.keys())
        counts = list(category_counter.values())

        # Create figure
        fig, ax = plt.subplots(figsize=(8, 6))

        colors = sns.color_palette("husl", len(categories))
        ax.bar(categories, counts, color=colors)
        ax.set_xlabel("Category")
        ax.set_ylabel("Session Count")
        ax.set_title("Session Distribution by Category")
        ax.grid(True, axis='y', alpha=0.3)

        # Add count labels on bars
        for i, count in enumerate(counts):
            ax.text(i, count, str(count), ha='center', va='bottom')

        plt.tight_layout()
        return fig

    def plot_tool_usage(self, sessions: List[Session], top_n: int = 10) -> Figure:
        """Plot tool usage distribution.

        Args:
            sessions: List of sessions
            top_n: Number of top tools to show

        Returns:
            Matplotlib figure
        """
        if not sessions:
            return self._empty_figure("No sessions to plot")

        # Count tool usage
        all_function_names = []
        for session in sessions:
            all_function_names.extend(session.get_all_function_names())

        if not all_function_names:
            return self._empty_figure("No tool calls found")

        tool_counter = Counter(all_function_names)
        top_tools = tool_counter.most_common(top_n)

        tools = [t[0] for t in top_tools]
        counts = [t[1] for t in top_tools]

        # Create figure
        fig, ax = plt.subplots(figsize=(10, 6))

        colors = sns.color_palette("husl", len(tools))
        ax.barh(tools, counts, color=colors)
        ax.set_xlabel("Number of Calls")
        ax.set_ylabel("Tool Name")
        ax.set_title(f"Top {top_n} Tool Usage")
        ax.grid(True, axis='x', alpha=0.3)

        # Add count labels
        for i, count in enumerate(counts):
            ax.text(count, i, f' {count}', va='center')

        plt.tight_layout()
        return fig

    def plot_response_time_distribution(self, response_times: List[float]) -> Figure:
        """Plot distribution of response times.

        Args:
            response_times: List of response times in seconds

        Returns:
            Matplotlib figure
        """
        if not response_times:
            return self._empty_figure("No response times to plot")

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

        # Histogram
        ax1.hist(response_times, bins=30, color='skyblue', edgecolor='black', alpha=0.7)
        ax1.set_xlabel("Response Time (seconds)")
        ax1.set_ylabel("Frequency")
        ax1.set_title("Response Time Distribution")
        ax1.grid(True, alpha=0.3)

        # Box plot
        ax2.boxplot(response_times, vert=True)
        ax2.set_ylabel("Response Time (seconds)")
        ax2.set_title("Response Time Box Plot")
        ax2.grid(True, axis='y', alpha=0.3)

        plt.tight_layout()
        return fig

    def plot_events_per_session(self, sessions: List[Session]) -> Figure:
        """Plot distribution of events per session.

        Args:
            sessions: List of sessions

        Returns:
            Matplotlib figure
        """
        if not sessions:
            return self._empty_figure("No sessions to plot")

        event_counts = [s.event_count for s in sessions if s.has_events]

        if not event_counts:
            return self._empty_figure("No events to plot")

        fig, ax = plt.subplots(figsize=(10, 6))

        ax.hist(event_counts, bins=range(1, max(event_counts) + 2), color='lightgreen', edgecolor='black', alpha=0.7)
        ax.set_xlabel("Events per Session")
        ax.set_ylabel("Number of Sessions")
        ax.set_title("Distribution of Events per Session")
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        return fig

    def _empty_figure(self, message: str) -> Figure:
        """Create an empty figure with a message.

        Args:
            message: Message to display

        Returns:
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(8, 6))
        ax.text(0.5, 0.5, message, ha='center', va='center', fontsize=14)
        ax.axis('off')
        return fig
