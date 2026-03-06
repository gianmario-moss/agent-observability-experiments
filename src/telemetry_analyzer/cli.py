"""Command-line interface for telemetry analysis."""

import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

import click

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
def cli():
    """Telemetry analysis for Google Vertex AI agents."""
    pass


@cli.command()
@click.option("--project-id", help="GCP project ID")
@click.option("--location", help="GCP location (e.g., europe-west3)")
@click.option("--agent-id", help="Reasoning Engine ID")
@click.option("--start-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="Start date (YYYY-MM-DD)")
@click.option("--end-date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True, help="End date (YYYY-MM-DD)")
@click.option("--category", multiple=True, default=["slack"], help="Session categories to include")
@click.option("--output-dir", type=click.Path(), default="./analysis_output", help="Output directory")
@click.option("--notebook-name", default="telemetry_report.ipynb", help="Notebook filename")
@click.option("--no-performance", is_flag=True, help="Skip performance metrics")
@click.option("--no-quality", is_flag=True, help="Skip quality metrics")
@click.option("--no-usage", is_flag=True, help="Skip usage metrics")
@click.option("--no-content", is_flag=True, help="Skip content analysis")
@click.option("--warehouse-dir", type=click.Path(), help="Local warehouse directory")
@click.option("--use-warehouse", is_flag=True, help="Calculate metrics from warehouse instead of API")
@click.option("--warehouse-format", type=click.Choice(["csv", "jsonl", "parquet"]), default="csv", help="Warehouse format")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
def analyze(
    project_id: str,
    location: str,
    agent_id: str,
    start_date: datetime,
    end_date: datetime,
    category: tuple,
    output_dir: str,
    notebook_name: str,
    no_performance: bool,
    no_quality: bool,
    no_usage: bool,
    no_content: bool,
    warehouse_dir: str,
    use_warehouse: bool,
    warehouse_format: str,
    verbose: bool,
):
    """Run telemetry analysis and generate report."""

    # Validate arguments
    if use_warehouse:
        if not warehouse_dir:
            click.echo("Error: --warehouse-dir required when --use-warehouse is set", err=True)
            sys.exit(1)
    else:
        if not all([project_id, location, agent_id]):
            click.echo("Error: --project-id, --location, and --agent-id required when not using warehouse", err=True)
            sys.exit(1)

    # Build configuration
    config = AnalysisConfig(
        project_id=project_id or "",
        location=location or "",
        agent_id=agent_id or "",
        start_date=start_date,
        end_date=end_date,
        categories=list(category),
        output_dir=Path(output_dir),
        notebook_name=notebook_name,
        calculate_performance=not no_performance,
        calculate_quality=not no_quality,
        calculate_usage=not no_usage,
        calculate_content=not no_content,
    )

    # Create output directory
    config.output_dir.mkdir(parents=True, exist_ok=True)

    try:
        sessions = None
        metrics = {}

        if use_warehouse:
            # Load from warehouse
            click.echo(f"Loading data from warehouse: {warehouse_dir}")
            from .warehouse import LocalWarehouse, calculate_usage_metrics, calculate_performance_metrics, calculate_quality_metrics

            warehouse = LocalWarehouse(Path(warehouse_dir))
            tables = warehouse.load_tables(
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d"),
                format=warehouse_format,
            )

            click.echo(f"  Loaded {len(tables.df_sessions)} sessions from warehouse")

            if tables.df_sessions.empty:
                click.echo("No sessions found in warehouse for date range. Exiting.", err=True)
                sys.exit(1)

            # Calculate metrics from DataFrames
            click.echo("Calculating metrics from warehouse data...")
            if config.calculate_usage:
                metrics["usage"] = calculate_usage_metrics(tables)
            if config.calculate_performance:
                metrics["performance"] = calculate_performance_metrics(tables)
            if config.calculate_quality:
                metrics["quality"] = calculate_quality_metrics(tables)

            # Note: For visualizations and content analysis, we need Session objects
            # Load Session objects if needed
            if config.calculate_content or True:  # Always load for charts
                click.echo("Loading Session objects for visualizations...")
                sessions = warehouse.load_session_objects(
                    start_date.strftime("%Y-%m-%d"),
                    end_date.strftime("%Y-%m-%d"),
                )
                # Apply filters to Session objects
                sessions = apply_filters(sessions, config)

                # Calculate content metrics from Session objects if requested
                if config.calculate_content:
                    content_calc = ContentMetrics(
                        n_topics=config.n_topics,
                        topic_min_df=config.topic_min_df,
                    )
                    metrics["content"] = content_calc.calculate(sessions)

        else:
            # 1. Fetch sessions from API
            click.echo("Fetching sessions from Vertex AI...")
            client = VertexAIClient(project_id, location, agent_id, verbose=verbose)
            all_sessions = client.fetch_sessions(
                start_date=start_date,
                end_date=end_date,
                include_events=True,
            )
            click.echo(f"  Fetched {len(all_sessions)} sessions")

            # 2. Apply filters
            click.echo("Applying filters...")
            sessions = apply_filters(all_sessions, config)
            click.echo(f"  {len(sessions)} sessions after filtering")

            if not sessions:
                click.echo("No sessions found matching filters. Exiting.", err=True)
                sys.exit(1)

            # 3. Write to warehouse if specified
            if warehouse_dir:
                click.echo(f"Writing sessions to warehouse: {warehouse_dir}")
                from .warehouse import LocalWarehouse

                warehouse = LocalWarehouse(Path(warehouse_dir))
                exports = warehouse.write_sessions(
                    sessions,
                    append=True,
                    format=warehouse_format,
                    store_session_objects=True,
                )
                click.echo(f"  Wrote {len(sessions)} sessions to warehouse")

            # 4. Calculate metrics from Session objects
            click.echo("Calculating metrics...")
            metrics = calculate_metrics(sessions, config)

        # 4. Generate visualizations
        click.echo("Generating visualizations...")
        charts = generate_charts(sessions, metrics)
        click.echo(f"  Generated {len(charts)} charts")

        # 5. Generate notebook
        click.echo("Generating Jupyter notebook...")
        notebook_path = config.output_dir / config.notebook_name
        notebook_gen = NotebookGenerator()

        config_dict = {
            "project_id": config.project_id,
            "agent_id": config.agent_id,
            "start_date": config.start_date.isoformat(),
            "end_date": config.end_date.isoformat(),
            "categories": config.categories,
        }

        notebook_gen.generate(
            sessions=sessions,
            metrics=metrics,
            charts=charts,
            output_path=notebook_path,
            config=config_dict,
        )
        click.echo(f"  Notebook: {notebook_path}")

        # 6. Export JSON metrics
        if config.export_json:
            click.echo("Exporting metrics to JSON...")
            json_path = config.output_dir / "metrics.json"
            exporter = JSONExporter()
            exporter.export(metrics, json_path, config=config_dict)
            click.echo(f"  Metrics JSON: {json_path}")

        # Summary
        click.echo("\n" + "=" * 60)
        click.echo("Analysis complete!")
        click.echo("=" * 60)
        if sessions:
            click.echo(f"Sessions analyzed: {len(sessions)}")
        click.echo(f"Output directory: {config.output_dir}")
        click.echo(f"Notebook: {notebook_path}")
        if config.export_json:
            click.echo(f"Metrics JSON: {json_path}")
        if warehouse_dir:
            click.echo(f"Warehouse directory: {warehouse_dir}")
        click.echo("\nNext steps:")
        click.echo(f"  jupyter notebook {notebook_path}")
        if warehouse_dir and not use_warehouse:
            click.echo(f"  # Or analyze from warehouse next time:")
            click.echo(f"  telemetry-analyze analyze --use-warehouse --warehouse-dir {warehouse_dir} --start-date ... --end-date ...")

    except Exception as e:
        click.echo(f"\nError during analysis: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    cli()
