"""Jupyter notebook generator for telemetry reports."""

import base64
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from ..models.session import Session


class NotebookGenerator:
    """Generate Jupyter notebooks with analysis results."""

    def generate(
        self,
        sessions: List[Session],
        metrics: Dict[str, Any],
        charts: Dict[str, Any],
        output_path: Path,
        config: Dict[str, Any] = None,
    ) -> Path:
        """Generate Jupyter notebook with analysis results.

        Args:
            sessions: List of sessions analyzed
            metrics: Calculated metrics
            charts: Generated matplotlib figures
            output_path: Output notebook path
            config: Optional analysis configuration

        Returns:
            Path to generated notebook
        """
        nb = new_notebook()

        cells = []

        # Title and metadata
        cells.append(self._title_cell(metrics, config))

        # Executive summary
        cells.append(self._summary_cell(metrics))

        # Performance section
        if "performance" in metrics:
            cells.extend(self._performance_section(metrics["performance"], charts))

        # Quality section
        if "quality" in metrics:
            cells.extend(self._quality_section(metrics["quality"], charts))

        # Usage section
        if "usage" in metrics:
            cells.extend(self._usage_section(metrics["usage"], charts))

        # Content section
        if "content" in metrics:
            cells.extend(self._content_section(metrics["content"], charts))

        # Data exploration section
        cells.extend(self._data_exploration_section(sessions))

        # Appendix
        cells.append(self._appendix_cell(metrics))

        nb.cells = cells

        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write notebook
        with open(output_path, 'w') as f:
            nbformat.write(nb, f)

        return output_path

    def _title_cell(self, metrics: Dict[str, Any], config: Dict[str, Any] = None) -> Any:
        """Create title cell."""
        from datetime import datetime

        md = f"""# Telemetry Analysis Report

**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

**Tool:** telemetry-analyzer v1.0
"""

        if config:
            md += f"""
**Configuration:**
- Project: {config.get('project_id', 'N/A')}
- Agent: {config.get('agent_id', 'N/A')}
- Date Range: {config.get('start_date', 'N/A')} to {config.get('end_date', 'N/A')}
"""

        return new_markdown_cell(md)

    def _summary_cell(self, metrics: Dict[str, Any]) -> Any:
        """Create executive summary cell."""
        usage = metrics.get("usage", {})
        sessions_data = usage.get("sessions", {})
        quality = metrics.get("quality", {})

        total_sessions = sessions_data.get("total", 0)
        completion_rate = quality.get("success_rate", {}).get("completion_rate", 0) * 100

        md = f"""## Executive Summary

This report analyzes **{total_sessions}** telemetry sessions.

**Key Findings:**
- **Total Sessions:** {total_sessions}
- **Completion Rate:** {completion_rate:.1f}%
- **Unique Users:** {usage.get('users', {}).get('unique_users', 0)}
- **Total Tool Calls:** {usage.get('tools', {}).get('total_calls', 0)}

---
"""
        return new_markdown_cell(md)

    def _performance_section(self, perf: Dict[str, Any], charts: Dict[str, Any]) -> List[Any]:
        """Create performance metrics section."""
        cells = []

        cells.append(new_markdown_cell("## Performance Metrics"))

        # Latency metrics
        latency = perf.get("latency", {})
        md = f"""### Response Times

- **Mean:** {latency.get('mean_response_time_seconds', 0):.2f}s
- **Median:** {latency.get('median_response_time_seconds', 0):.2f}s
- **P95:** {latency.get('p95_response_time_seconds', 0):.2f}s
- **P99:** {latency.get('p99_response_time_seconds', 0):.2f}s
"""
        cells.append(new_markdown_cell(md))

        # Token and cost metrics
        tokens = perf.get("tokens", {})
        cost = perf.get("cost", {})

        md = f"""### Token Usage

- **Total Tokens:** {tokens.get('estimated_total_tokens', 0):,}
- **Input Tokens:** {tokens.get('estimated_input_tokens', 0):,}
- **Output Tokens:** {tokens.get('estimated_output_tokens', 0):,}

### Estimated Costs

- **Total Cost:** ${cost.get('estimated_total_cost_usd', 0):.4f}
- **Cost per Session:** ${cost.get('avg_cost_per_session_usd', 0):.6f}

_{cost.get('note', '')}_
"""
        cells.append(new_markdown_cell(md))

        return cells

    def _quality_section(self, quality: Dict[str, Any], charts: Dict[str, Any]) -> List[Any]:
        """Create quality metrics section."""
        cells = []

        cells.append(new_markdown_cell("## Quality Metrics"))

        success = quality.get("success_rate", {})
        health = quality.get("conversation_health", {})

        md = f"""### Success Rates

- **Completion Rate:** {success.get('completion_rate', 0) * 100:.1f}%
- **Completed Sessions:** {success.get('completed_sessions', 0)}
- **Empty Sessions:** {success.get('empty_sessions', 0)}

### Conversation Health

- **Mean Turns per Session:** {health.get('mean_turns_per_session', 0):.2f}
- **Single-turn Sessions:** {health.get('single_turn_sessions', 0)} ({health.get('single_turn_rate', 0) * 100:.1f}%)
- **Abandoned Rate:** {health.get('abandoned_rate', 0) * 100:.1f}%
"""
        cells.append(new_markdown_cell(md))

        return cells

    def _usage_section(self, usage: Dict[str, Any], charts: Dict[str, Any]) -> List[Any]:
        """Create usage metrics section."""
        cells = []

        cells.append(new_markdown_cell("## Usage Metrics"))

        sessions_data = usage.get("sessions", {})
        users = usage.get("users", {})
        tools = usage.get("tools", {})

        md = f"""### Session Statistics

- **Total Sessions:** {sessions_data.get('total', 0)}
- **Sessions by Category:** {sessions_data.get('by_category', {})}

### User Statistics

- **Unique Users:** {users.get('unique_users', 0)}
- **Unique Slack Users:** {users.get('unique_slack_users', 0)}
- **Unique Organizations:** {users.get('unique_organisations', 0)}

### Tool Usage

- **Total Tool Calls:** {tools.get('total_calls', 0)}
- **Unique Tools:** {tools.get('unique_tools', 0)}
- **Tool Usage Rate:** {tools.get('tool_usage_rate', 0) * 100:.1f}%
"""
        cells.append(new_markdown_cell(md))

        # Top tools
        if tools.get('top_tools'):
            md = "**Top 10 Tools:**\n\n"
            for tool in tools['top_tools'][:10]:
                md += f"- **{tool['name']}**: {tool['count']} calls\n"
            cells.append(new_markdown_cell(md))

        return cells

    def _content_section(self, content: Dict[str, Any], charts: Dict[str, Any]) -> List[Any]:
        """Create content analysis section."""
        cells = []

        cells.append(new_markdown_cell("## Content Analysis"))

        messages = content.get("messages", {})
        patterns = content.get("patterns", {})
        keywords = content.get("keywords", {})

        md = f"""### Message Statistics

- **Total User Messages:** {messages.get('total_user_messages', 0)}
- **Average Message Length:** {messages.get('avg_message_length', 0):.1f} characters

### Patterns

- **Greeting Rate:** {patterns.get('greeting_rate', 0) * 100:.1f}%
- **Question Rate:** {patterns.get('question_rate', 0) * 100:.1f}%

### Keywords

- **Unique Keywords:** {keywords.get('unique_keywords', 0)}
"""
        cells.append(new_markdown_cell(md))

        # Top keywords
        if keywords.get('top_keywords'):
            md = "**Top 20 Keywords:**\n\n"
            for kw in keywords['top_keywords'][:20]:
                md += f"- **{kw['keyword']}**: {kw['count']} occurrences\n"
            cells.append(new_markdown_cell(md))

        return cells

    def _data_exploration_section(self, sessions: List[Session]) -> List[Any]:
        """Create data exploration section."""
        cells = []

        cells.append(new_markdown_cell("""## Data Exploration

The cells below provide interactive access to the session data for further exploration.
"""))

        # Load session data
        code = f"""# Session data is available for exploration
# Total sessions: {len(sessions)}

# Example: Access first session
# sessions[0]

# Example: Get all user messages
# user_messages = []
# for session in sessions:
#     for event in session.events:
#         if event.is_user_message:
#             user_messages.append(event.text)
"""
        cells.append(new_code_cell(code))

        return cells

    def _appendix_cell(self, metrics: Dict[str, Any]) -> Any:
        """Create appendix with full metrics."""
        import json

        md = f"""## Appendix: Full Metrics

```json
{json.dumps(metrics, indent=2, default=str)}
```
"""
        return new_markdown_cell(md)
