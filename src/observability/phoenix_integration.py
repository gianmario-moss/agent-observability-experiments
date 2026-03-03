import os
from typing import Optional


class PhoenixObservability:
    """Manages Arize Phoenix LLM Observability integration.

    Environment variables:
    - PHOENIX_ENABLED: Enable/disable Phoenix (1/0, true/false, yes/no)
    - PHOENIX_COLLECTOR_ENDPOINT: Phoenix collector endpoint (defaults to http://localhost:6006/v1/traces)
    - PHOENIX_PROJECT_NAME: Project name for Phoenix traces (defaults to "receipt-chaser-agent")

    Note: Phoenix automatically detects the collector endpoint from PHOENIX_COLLECTOR_ENDPOINT
    or defaults to localhost:6006.
    """

    def __init__(
        self,
        enabled: Optional[bool] = None,
        project_name: Optional[str] = None
    ):
        """Initialize Phoenix LLM Observability.

        Args:
            enabled: Whether Phoenix is enabled (defaults to PHOENIX_ENABLED env var)
            project_name: Project name for traces (defaults to PHOENIX_PROJECT_NAME env var)
        """
        # Parse enabled flag from environment
        if enabled is None:
            enabled_env = os.getenv("PHOENIX_ENABLED", "0")
            self.enabled = enabled_env.lower() in ("1", "true", "yes")
        else:
            self.enabled = enabled

        self.project_name = project_name or os.getenv("PHOENIX_PROJECT_NAME", "receipt-chaser-agent")

        if self.enabled:
            self._initialize()

    def _initialize(self):
        """Initialize Phoenix instrumentation.

        Phoenix will automatically use PHOENIX_COLLECTOR_ENDPOINT environment variable
        or default to http://localhost:6006/v1/traces
        """
        try:
            # Import Phoenix OTEL components
            from phoenix.otel import register

            # Get collector endpoint from environment (Phoenix will use it automatically)
            collector_endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006/v1/traces")

            # Register Phoenix with OpenTelemetry
            # Phoenix automatically detects endpoint from PHOENIX_COLLECTOR_ENDPOINT env var
            # See: https://arize.com/docs/phoenix/integrations/python/google-adk/google-adk-tracing
            tracer_provider = register(
                project_name=self.project_name,
                auto_instrument=True,  # Automatically instrument Google ADK
            )

            print(f"✓ Phoenix observability enabled")
            print(f"  Collector: {collector_endpoint}")
            print(f"  Project: {self.project_name}")
            print(f"  Instrumentation: Google ADK (auto-instrumented)")

        except Exception as e:
            print(f"✗ Failed to initialize Phoenix: {e}")
            collector_endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006")
            print(f"  Make sure Phoenix is running at {collector_endpoint}")
            self.enabled = False

    def flush(self):
        """Flush any pending traces to Phoenix.

        Note: Phoenix uses OTLP which handles flushing automatically.
        This method is provided for API consistency with other observability integrations.
        """
        if self.enabled:
            try:
                # OTLP handles flushing automatically on shutdown
                # No explicit flush needed for Phoenix
                pass
            except Exception as e:
                print(f"Warning: Failed to flush Phoenix: {e}")