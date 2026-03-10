"""Command-line interface for telemetry analysis."""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

import click
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from .client.vertex_ai import VertexAIClient
from .config import AnalysisConfig
from .filters.category import CategoryFilter, EmptySessionFilter
from .filters.date_range import DateRangeFilter
from .filters.user import UserFilter
from .metrics.content import ContentMetrics
from .metrics.performance import PerformanceMetrics
from .metrics.quality import QualityMetrics
from .metrics.usage import UsageMetrics
from .models.session import Session, SessionCategory
from .reporting.json_exporter import JSONExporter
from .reporting.notebook import NotebookGenerator
from .utils.paths import get_partition_path
from .utils.session_parser import validate_sessions_same_agent
from .visualization.charts import ChartGenerator


def apply_filters(sessions: List[Session], config: AnalysisConfig) -> List[Session]:
    """Apply configured filters to sessions.

    Args:
        sessions: List of sessions
        config: Analysis configuration

    Returns:
        Filtered list of sessions
    """
    filtered = sessions

    # Date range filter
    date_filter = DateRangeFilter(config.start_date, config.end_date)
    filtered = date_filter.apply(filtered)

    # Category filter
    if config.categories:
        categories = [SessionCategory(cat) for cat in config.categories]
        category_filter = CategoryFilter(categories)
        filtered = category_filter.apply(filtered)

    # Empty session filter
    empty_filter = EmptySessionFilter(exclude_empty=config.exclude_empty)
    filtered = empty_filter.apply(filtered)

    # User filter
    if config.user_ids:
        user_filter = UserFilter(config.user_ids)
        filtered = user_filter.apply(filtered)

    return filtered


def calculate_metrics(sessions: List[Session], config: AnalysisConfig) -> Dict[str, Any]:
    """Calculate all configured metrics.

    Args:
        sessions: List of sessions
        config: Analysis configuration

    Returns:
        Dictionary with all metrics
    """
    metrics = {}

    if config.calculate_usage:
        usage_calc = UsageMetrics()
        metrics[usage_calc.name()] = usage_calc.calculate(sessions)

    if config.calculate_quality:
        quality_calc = QualityMetrics()
        metrics[quality_calc.name()] = quality_calc.calculate(sessions)

    if config.calculate_performance:
        perf_calc = PerformanceMetrics()
        metrics[perf_calc.name()] = perf_calc.calculate(sessions)

    if config.calculate_content:
        content_calc = ContentMetrics(
            n_topics=config.n_topics,
            topic_min_df=config.topic_min_df,
        )
        metrics[content_calc.name()] = content_calc.calculate(sessions)

    return metrics


def generate_charts(sessions: List[Session], metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Generate visualizations.

    Args:
        sessions: List of sessions
        metrics: Calculated metrics

    Returns:
        Dictionary with chart figures
    """
    chart_gen = ChartGenerator()
    charts = {}

    try:
        charts["sessions_over_time"] = chart_gen.plot_sessions_over_time(sessions)
        charts["category_distribution"] = chart_gen.plot_category_distribution(sessions)
        charts["tool_usage"] = chart_gen.plot_tool_usage(sessions)
        charts["events_per_session"] = chart_gen.plot_events_per_session(sessions)
    except Exception as e:
        click.echo(f"Warning: Could not generate some charts: {e}", err=True)

    return charts


@click.group()
@click.version_option(version="0.1.0", prog_name="telemetry-analyzer")
def cli():
    """Telemetry analysis for Google Vertex AI agents.

    This CLI follows the ELT (Extract-Load-Transform) pattern:

    \b
    ELT Pipeline:
      download (E)       Extract raw data from Vertex AI → JSON files
      transform (L)      Load JSON files → Warehouse fact tables
      calculate-metrics (T) Transform warehouse → Aggregated metrics
      generate-report    Generate analysis report from metrics

    \b
    Example Usage:
      # Daily job: Extract raw data
      telemetry-analyzer download \\
        --project-id vanta-staging \\
        --agent-id YOUR_AGENT_ID \\
        --start-date 2026-03-01 \\
        --end-date 2026-03-01 \\
        --output-dir ./raw_data

      # Daily job: Load to warehouse
      telemetry-analyzer transform \\
        --input-dir ./raw_data \\
        --warehouse-dir ./warehouse \\
        --start-date 2026-03-01 \\
        --end-date 2026-03-01 \\
        --format csv

      # Weekly job: Transform and report
      telemetry-analyzer calculate-metrics \\
        --warehouse-dir ./warehouse \\
        --start-date 2026-02-24 \\
        --end-date 2026-03-01 \\
        --output metrics.json

      telemetry-analyzer generate-report \\
        --metrics metrics.json \\
        --warehouse-dir ./warehouse \\
        --start-date 2026-02-24 \\
        --end-date 2026-03-01 \\
        --output-dir ./reports
    """
    pass


@cli.command()
@click.option("--project-id", default=lambda: os.getenv("GOOGLE_CLOUD_PROJECT"), help="GCP project ID (or set GOOGLE_CLOUD_PROJECT env var)")
@click.option("--location", default=lambda: os.getenv("GOOGLE_CLOUD_LOCATION", "europe-west3"), help="GCP location (or set GOOGLE_CLOUD_LOCATION env var)")
@click.option("--agent-id", default=lambda: os.getenv("AGENT_ID"), help="Reasoning Engine ID (or set AGENT_ID env var)")
@click.option("--start-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="Start date (YYYY-MM-DD)")
@click.option("--end-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="End date (YYYY-MM-DD)")
@click.option("--output-dir", type=click.Path(), default=None, help="Output directory (default: ./data/project_id={project_id}/agent_id={agent_id}/raw_data)")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
def download(
    project_id: Optional[str],
    location: str,
    agent_id: Optional[str],
    start_date: datetime,
    end_date: datetime,
    output_dir: Optional[str],
    verbose: bool,
):
    """EXTRACT: Download raw session data from Vertex AI.

    This command fetches raw session data from Vertex AI and saves it as JSON files
    organized by date. This is the Extract step in the ELT (Extract-Load-Transform) pipeline.

    \b
    Example:
      telemetry-analyzer download \\
        --start-date 2026-03-01 \\
        --end-date 2026-03-04

    \b
    This creates (with automatic partitioning):
      data/{project_id}/{agent_id}/raw_data/
      ├── 2026-03-01.json
      ├── 2026-03-02.json
      ├── 2026-03-03.json
      └── 2026-03-04.json
    """
    # Validate required parameters
    if not project_id:
        raise click.UsageError(
            "Missing --project-id. Either provide it as a CLI argument or set GOOGLE_CLOUD_PROJECT environment variable."
        )
    if not agent_id:
        raise click.UsageError(
            "Missing --agent-id. Either provide it as a CLI argument or set AGENT_ID environment variable."
        )

    # Use partitioned path if not specified
    if output_dir is None:
        output_dir = str(get_partition_path("./data", project_id, agent_id, "raw_data"))

    try:
        click.echo("=" * 60)
        click.echo("EXTRACT: Downloading raw data from Vertex AI")
        click.echo("=" * 60)
        click.echo(f"Project: {project_id}")
        click.echo(f"Location: {location}")
        click.echo(f"Agent ID: {agent_id}")
        click.echo(f"Date range: {start_date.date()} to {end_date.date()}")
        click.echo(f"Output: {output_dir}/")
        click.echo()

        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Fetch sessions from API
        click.echo("Fetching sessions from Vertex AI API...")
        client = VertexAIClient(project_id, location, agent_id, verbose=verbose)
        all_sessions = client.fetch_sessions(
            start_date=start_date,
            end_date=end_date,
            include_events=True,
        )
        click.echo(f"  ✓ Fetched {len(all_sessions)} sessions")

        if not all_sessions:
            click.echo("  ⚠ No sessions found for date range")
            sys.exit(0)

        # Group sessions by date
        from collections import defaultdict
        from datetime import timedelta

        sessions_by_date = defaultdict(list)
        for session in all_sessions:
            # Use session created_time for date grouping
            session_date = session.created_time.date()
            sessions_by_date[session_date].append(session)

        # Save each date's sessions to separate JSON file
        click.echo()
        click.echo("Saving raw data by date...")

        current_date = start_date.date()
        end = end_date.date()

        while current_date <= end:
            date_str = current_date.strftime("%Y-%m-%d")
            date_sessions = sessions_by_date.get(current_date, [])

            output_file = output_path / f"{date_str}.json"

            with open(output_file, 'w') as f:
                json.dump(
                    [s.model_dump() for s in date_sessions],
                    f,
                    indent=2,
                    default=str
                )

            file_size = output_file.stat().st_size / 1024  # KB
            click.echo(f"  ✓ {date_str}.json: {len(date_sessions)} sessions ({file_size:.1f} KB)")

            current_date += timedelta(days=1)

        click.echo()
        click.echo("=" * 60)
        click.echo("✓ Extract complete!")
        click.echo("=" * 60)
        click.echo(f"Total sessions: {len(all_sessions)}")
        click.echo(f"Raw data directory: {output_dir}/")
        click.echo()
        click.echo("Next step:")
        click.echo(f"  telemetry-analyzer transform --start-date {start_date.strftime('%Y-%m-%d')} --end-date {end_date.strftime('%Y-%m-%d')}")

    except Exception as e:
        click.echo(f"\n✗ Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.option("--input-dir", type=click.Path(exists=True), default=None, help="Input directory (default: ./data/project_id={project_id}/agent_id={agent_id}/raw_data)")
@click.option("--warehouse-dir", type=click.Path(), default=None, help="Warehouse directory (default: ./data/project_id={project_id}/agent_id={agent_id}/warehouse)")
@click.option("--project-id", default=lambda: os.getenv("GOOGLE_CLOUD_PROJECT"), help="GCP project ID (or set GOOGLE_CLOUD_PROJECT env var)")
@click.option("--agent-id", default=lambda: os.getenv("AGENT_ID"), help="Reasoning Engine ID (or set AGENT_ID env var)")
@click.option("--format", "warehouse_format", type=click.Choice(["csv", "jsonl", "parquet"]), default="csv", help="Warehouse format")
@click.option("--start-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="Start date (YYYY-MM-DD) - process files from this date onwards")
@click.option("--end-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="End date (YYYY-MM-DD) - process files up to this date")
@click.option("--category", multiple=True, help="Filter by session categories")
@click.option("--overwrite", is_flag=True, help="Overwrite existing date partitions")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
def transform(
    input_dir: Optional[str],
    warehouse_dir: Optional[str],
    project_id: Optional[str],
    agent_id: Optional[str],
    warehouse_format: str,
    start_date: datetime,
    end_date: datetime,
    category: tuple,
    overwrite: bool,
    verbose: bool,
):
    """LOAD: Transform raw JSON to warehouse fact tables.

    This command loads raw session JSON files and transforms them into
    date-partitioned warehouse fact tables. This is the Load step in the
    ELT (Extract-Load-Transform) pipeline.

    Date parameters are required to ensure you know exactly which data is being processed.

    \b
    Example:
      telemetry-analyzer transform \\
        --start-date 2026-03-01 \\
        --end-date 2026-03-04 \\
        --format csv

    \b
    This creates (with automatic partitioning):
      data/{project_id}/{agent_id}/warehouse/
      ├── 2026-03-01/
      │   ├── fact_sessions.csv
      │   ├── fact_events.csv
      │   ├── fact_tool_calls.csv
      │   └── sessions.json.gz
      ├── 2026-03-02/
      └── 2026-03-03/
    """
    # Validate required parameters
    if not project_id:
        raise click.UsageError(
            "Missing --project-id. Either provide it as a CLI argument or set GOOGLE_CLOUD_PROJECT environment variable."
        )
    if not agent_id:
        raise click.UsageError(
            "Missing --agent-id. Either provide it as a CLI argument or set AGENT_ID environment variable."
        )

    # Use partitioned paths if not specified
    if input_dir is None:
        input_dir = str(get_partition_path("./data", project_id, agent_id, "raw_data"))
    if warehouse_dir is None:
        warehouse_dir = str(get_partition_path("./data", project_id, agent_id, "warehouse"))

    try:
        from .warehouse import LocalWarehouse

        click.echo("=" * 60)
        click.echo("LOAD: Transforming raw JSON to warehouse tables")
        click.echo("=" * 60)
        click.echo(f"Project: {project_id}")
        click.echo(f"Agent: {agent_id}")
        click.echo(f"Input: {input_dir}/")
        click.echo(f"Warehouse: {warehouse_dir}/")
        click.echo(f"Format: {warehouse_format}")
        click.echo(f"Date range: {start_date.date()} to {end_date.date()}")
        click.echo(f"Mode: {'OVERWRITE' if overwrite else 'APPEND (deduplicate)'}")
        click.echo()

        # Find all JSON files in input directory
        input_path = Path(input_dir)
        all_json_files = sorted(input_path.glob("*.json"))

        if not all_json_files:
            click.echo(f"✗ No JSON files found in {input_dir}", err=True)
            sys.exit(1)

        # Filter JSON files by date range
        json_files = []
        for json_file in all_json_files:
            # Try to parse date from filename (e.g., "2026-03-01.json")
            try:
                file_date_str = json_file.stem  # Remove .json extension
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d").date()

                # Check if file date is within range
                if file_date < start_date.date():
                    if verbose:
                        click.echo(f"  Skipping {json_file.name} (before {start_date.date()})")
                    continue
                if file_date > end_date.date():
                    if verbose:
                        click.echo(f"  Skipping {json_file.name} (after {end_date.date()})")
                    continue

                json_files.append(json_file)
            except ValueError:
                # Not a date-formatted filename, warn but skip it
                if verbose:
                    click.echo(f"  Warning: Skipping {json_file.name} (doesn't match YYYY-MM-DD.json format)")

        if not json_files:
            click.echo(f"✗ No JSON files found in date range", err=True)
            sys.exit(1)

        if verbose and len(json_files) < len(all_json_files):
            click.echo(f"Filtered to {len(json_files)} of {len(all_json_files)} files based on date range")

        click.echo(f"Found {len(json_files)} JSON files")
        click.echo()

        # Load all sessions from JSON files
        all_sessions = []
        for json_file in json_files:
            with open(json_file, 'r') as f:
                session_data = json.load(f)

            file_sessions = [Session(**s) for s in session_data]
            all_sessions.extend(file_sessions)

            if verbose:
                click.echo(f"  Loaded {len(file_sessions)} sessions from {json_file.name}")

        click.echo(f"✓ Loaded {len(all_sessions)} total sessions")

        if not all_sessions:
            click.echo("  ⚠ No sessions to transform")
            sys.exit(0)

        # Apply category filter if specified
        filtered_sessions = all_sessions
        if category:
            categories = [SessionCategory(cat) for cat in category]
            category_filter = CategoryFilter(categories)
            filtered_sessions = category_filter.apply(filtered_sessions)
            click.echo(f"✓ Filtered to {len(filtered_sessions)} sessions in categories: {', '.join(category)}")

        # Validate all sessions from expected project/agent
        click.echo()
        click.echo("Validating sessions...")
        validate_sessions_same_agent(filtered_sessions, project_id, agent_id)
        click.echo("✓ All sessions from same project/agent")

        # Write to warehouse in date partitions
        click.echo()
        click.echo("Writing to warehouse...")

        # Delete existing date directories if overwrite mode
        if overwrite:
            click.echo("  Overwrite mode: Removing existing date partitions...")
            for date_dir in Path(warehouse_dir).glob("20*"):
                if date_dir.is_dir():
                    import shutil
                    shutil.rmtree(date_dir)
                    if verbose:
                        click.echo(f"    Deleted {date_dir.name}/")

        warehouse = LocalWarehouse(Path(warehouse_dir))
        exports = warehouse.write_sessions(
            filtered_sessions,
            append=not overwrite,
            format=warehouse_format,
            store_session_objects=True,
        )

        click.echo(f"✓ Wrote {len(filtered_sessions)} sessions to warehouse")
        click.echo()

        # Show warehouse structure
        click.echo("Warehouse structure:")
        for date_dir in sorted(Path(warehouse_dir).glob("20*")):
            click.echo(f"  {date_dir.name}/")
            fact_files = (
                list(date_dir.glob(f"fact_*.{warehouse_format}")) +
                list(date_dir.glob("sessions.json.gz"))
            )
            for file in sorted(fact_files):
                file_size = file.stat().st_size / 1024  # KB
                click.echo(f"    - {file.name} ({file_size:.1f} KB)")

        click.echo()
        click.echo("=" * 60)
        click.echo("✓ Load complete!")
        click.echo("=" * 60)
        click.echo()
        click.echo("Next step:")
        click.echo(f"  telemetry-analyzer calculate-metrics --start-date {start_date.strftime('%Y-%m-%d')} --end-date {end_date.strftime('%Y-%m-%d')}")

    except Exception as e:
        click.echo(f"\n✗ Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command("calculate-metrics")
@click.option("--warehouse-dir", type=click.Path(exists=True), default=None, help="Warehouse directory (default: ./data/project_id={project_id}/agent_id={agent_id}/warehouse)")
@click.option("--project-id", default=lambda: os.getenv("GOOGLE_CLOUD_PROJECT"), help="GCP project ID (or set GOOGLE_CLOUD_PROJECT env var)")
@click.option("--agent-id", default=lambda: os.getenv("AGENT_ID"), help="Reasoning Engine ID (or set AGENT_ID env var)")
@click.option("--start-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="Start date (YYYY-MM-DD)")
@click.option("--end-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="End date (YYYY-MM-DD)")
@click.option("--format", "warehouse_format", type=click.Choice(["csv", "jsonl", "parquet"]), default="csv", help="Warehouse format")
@click.option("--output", type=click.Path(), default=None, help="Output file (default: ./data/project_id={project_id}/agent_id={agent_id}/metrics/{timestamp}.json)")
@click.option("--no-usage", is_flag=True, help="Skip usage metrics")
@click.option("--no-performance", is_flag=True, help="Skip performance metrics")
@click.option("--no-quality", is_flag=True, help="Skip quality metrics")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
def calculate_metrics_cmd(
    warehouse_dir: Optional[str],
    project_id: Optional[str],
    agent_id: Optional[str],
    start_date: datetime,
    end_date: datetime,
    warehouse_format: str,
    output: Optional[str],
    no_usage: bool,
    no_performance: bool,
    no_quality: bool,
    verbose: bool,
):
    """Calculate metrics from warehouse data.

    This command loads data from the warehouse and calculates
    metrics without re-fetching from the API.

    \b
    Example:
      telemetry-analyzer calculate-metrics \\
        --start-date 2026-03-01 \\
        --end-date 2026-03-04
    """
    # Validate required parameters
    if not project_id:
        raise click.UsageError(
            "Missing --project-id. Either provide it as a CLI argument or set GOOGLE_CLOUD_PROJECT environment variable."
        )
    if not agent_id:
        raise click.UsageError(
            "Missing --agent-id. Either provide it as a CLI argument or set AGENT_ID environment variable."
        )

    # Use partitioned paths if not specified
    if warehouse_dir is None:
        warehouse_dir = str(get_partition_path("./data", project_id, agent_id, "warehouse"))
    if output is None:
        # Use timestamped metrics file in metrics/ folder
        metrics_dir = get_partition_path("./data", project_id, agent_id, "metrics")
        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H-%M-%SZ")
        output = str(metrics_dir / f"{timestamp}.json")

    try:
        from .warehouse import LocalWarehouse, calculate_usage_metrics, calculate_performance_metrics, calculate_quality_metrics

        click.echo("=" * 60)
        click.echo("CALCULATE METRICS: Analyzing warehouse data")
        click.echo("=" * 60)
        click.echo(f"Project: {project_id}")
        click.echo(f"Agent: {agent_id}")
        click.echo(f"Warehouse: {warehouse_dir}")
        click.echo(f"Date range: {start_date.date()} to {end_date.date()}")
        click.echo()

        # Load from warehouse
        warehouse = LocalWarehouse(Path(warehouse_dir))
        tables = warehouse.load_tables(
            start_date.strftime("%Y-%m-%d"),
            end_date.strftime("%Y-%m-%d"),
            format=warehouse_format,
        )

        click.echo(f"✓ Loaded {len(tables.df_sessions)} sessions from warehouse")
        click.echo(f"  Events: {len(tables.df_events)}")
        click.echo(f"  Tool calls: {len(tables.df_tools)}")
        click.echo()

        if tables.df_sessions.empty:
            click.echo("✗ No sessions found in warehouse for date range", err=True)
            sys.exit(1)

        # Calculate metrics
        metrics_data = {}

        if not no_usage:
            click.echo("Calculating usage metrics...")
            metrics_data["usage"] = calculate_usage_metrics(tables)
            click.echo("  ✓ Usage metrics")

        if not no_performance:
            click.echo("Calculating performance metrics...")
            metrics_data["performance"] = calculate_performance_metrics(tables)
            click.echo("  ✓ Performance metrics")

        if not no_quality:
            click.echo("Calculating quality metrics...")
            metrics_data["quality"] = calculate_quality_metrics(tables)
            click.echo("  ✓ Quality metrics")

        # Add metadata for traceability
        metrics_output = {
            "metadata": {
                "project_id": project_id,
                "agent_id": agent_id,
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "warehouse_path": warehouse_dir,
                "warehouse_format": warehouse_format,
                "calculated_at": datetime.utcnow().isoformat() + "Z",
                "session_count": len(tables.df_sessions),
                "event_count": len(tables.df_events),
                "tool_call_count": len(tables.df_tools),
            },
            "metrics": metrics_data,
        }

        # Save metrics
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(metrics_output, f, indent=2, default=str)

        click.echo()
        click.echo(f"✓ Saved metrics to {output_path}")
        click.echo()
        click.echo("Next step:")
        click.echo(f"  telemetry-analyzer generate-report --metrics {output} --start-date {start_date.strftime('%Y-%m-%d')} --end-date {end_date.strftime('%Y-%m-%d')}")

    except Exception as e:
        click.echo(f"\n✗ Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command("generate-report")
@click.option("--metrics", type=click.Path(exists=True), required=True, help="Metrics JSON file")
@click.option("--warehouse-dir", type=click.Path(exists=True), default=None, help="Warehouse directory (default: ./data/project_id={project_id}/agent_id={agent_id}/warehouse)")
@click.option("--project-id", default=lambda: os.getenv("GOOGLE_CLOUD_PROJECT"), help="GCP project ID (or set GOOGLE_CLOUD_PROJECT env var)")
@click.option("--agent-id", default=lambda: os.getenv("AGENT_ID"), help="Reasoning Engine ID (or set AGENT_ID env var)")
@click.option("--start-date", type=click.DateTime(formats=["%Y-%m-%d"]), help="Start date (YYYY-MM-DD)")
@click.option("--end-date", type=click.DateTime(formats=["%Y-%m-%d"]), help="End date (YYYY-MM-DD)")
@click.option("--output-dir", type=click.Path(), default=None, help="Output directory (default: ./data/project_id={project_id}/agent_id={agent_id}/reports)")
@click.option("--format", "report_format", type=click.Choice(["notebook", "html", "both"]), default="both", help="Report format")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
def generate_report_cmd(
    metrics: str,
    warehouse_dir: Optional[str],
    project_id: Optional[str],
    agent_id: Optional[str],
    start_date: Optional[datetime],
    end_date: Optional[datetime],
    output_dir: Optional[str],
    report_format: str,
    verbose: bool,
):
    """Generate analysis report from metrics.

    This command generates a Jupyter notebook and/or HTML report
    from pre-calculated metrics.

    \b
    Example:
      telemetry-analyzer generate-report \\
        --metrics ./data/{project_id}/{agent_id}/metrics.json \\
        --start-date 2026-03-01 \\
        --end-date 2026-03-04
    """
    # Validate required parameters
    if not project_id:
        raise click.UsageError(
            "Missing --project-id. Either provide it as a CLI argument or set GOOGLE_CLOUD_PROJECT environment variable."
        )
    if not agent_id:
        raise click.UsageError(
            "Missing --agent-id. Either provide it as a CLI argument or set AGENT_ID environment variable."
        )

    # Use partitioned paths if not specified
    if warehouse_dir is None:
        warehouse_dir = str(get_partition_path("./data", project_id, agent_id, "warehouse"))
    if output_dir is None:
        output_dir = str(get_partition_path("./data", project_id, agent_id, "reports"))

    # Extract timestamp from metrics filename to use for report
    metrics_path = Path(metrics)
    metrics_filename = metrics_path.stem  # e.g., "2026-03-10T08-31-28Z"

    try:
        click.echo("=" * 60)
        click.echo("GENERATE REPORT: Creating analysis report")
        click.echo("=" * 60)
        click.echo(f"Project: {project_id}")
        click.echo(f"Agent: {agent_id}")
        click.echo(f"Metrics: {metrics}")
        click.echo(f"Output: {output_dir}")
        click.echo()

        # Load metrics
        with open(metrics, 'r') as f:
            metrics_data = json.load(f)

        click.echo(f"✓ Loaded metrics")

        # Load sessions for visualizations if warehouse provided
        sessions = None
        if warehouse_dir and start_date and end_date:
            from .warehouse import LocalWarehouse

            click.echo("Loading sessions for visualizations...")
            warehouse = LocalWarehouse(Path(warehouse_dir))
            sessions = warehouse.load_session_objects(
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d"),
            )
            click.echo(f"  ✓ Loaded {len(sessions)} sessions")

        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Generate visualizations if we have sessions
        charts = {}
        if sessions:
            click.echo("Generating visualizations...")
            charts = generate_charts(sessions, metrics_data)
            click.echo(f"  ✓ Generated {len(charts)} charts")

        # Generate notebook
        if report_format in ("notebook", "both"):
            click.echo("Generating Jupyter notebook...")
            # Use same timestamp as metrics file
            notebook_path = output_path / f"{metrics_filename}.ipynb"
            notebook_gen = NotebookGenerator()

            config_dict = {
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
            }

            notebook_gen.generate(
                sessions=sessions or [],
                metrics=metrics_data,
                charts=charts,
                output_path=notebook_path,
                config=config_dict,
            )
            click.echo(f"  ✓ Notebook: {notebook_path}")

        # TODO: Generate HTML report
        if report_format in ("html", "both"):
            click.echo("HTML report generation not yet implemented")

        click.echo()
        click.echo("=" * 60)
        click.echo("✓ Report generation complete!")
        click.echo("=" * 60)
        click.echo(f"Output directory: {output_path}")
        if report_format in ("notebook", "both"):
            click.echo(f"\nView report:")
            click.echo(f"  jupyter notebook {output_path}/{metrics_filename}.ipynb")

    except Exception as e:
        click.echo(f"\n✗ Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


# REMOVED: analyze command - use modular pipeline for production workflows
# See examples/ directory for automation scripts


if __name__ == "__main__":
    cli()
