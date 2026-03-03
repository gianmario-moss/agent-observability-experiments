import os
from typing import Optional

# Fix SSL certificate verification on macOS by using certifi's CA bundle
try:
    import certifi

    os.environ['SSL_CERT_FILE'] = certifi.where()
    os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
except ImportError:
    # If certifi is not installed, SSL verification will use system certificates
    pass

from ddtrace.llmobs import LLMObs


class DatadogObservability:
    """Manages Datadog LLM Observability integration."""

    def __init__(
            self,
            ml_app: str = None,
            enabled: int = None,
            api_key: Optional[str] = None,
            site: Optional[str] = None,
            agentless_enabled: bool = None,
            integrations_enabled: bool = True,
            env: str = None
    ):
        """Initialize Datadog LLM Observability.

        Args:
            ml_app: Name of the ML application
            api_key: Datadog API key (defaults to DD_API_KEY env var)
            site: Datadog site (defaults to DD_SITE env var)
            enabled: Whether LLMObs is enabled (defaults to DD_LLMOBS_ENABLED env var)
            agentless_enabled: Send data directly to Datadog cloud.
                              Defaults to DD_LLMOBS_AGENTLESS_ENABLED env var, or True if not set.
                              Requires DD_TRACE_ENABLED=0 to disable APM tracing.
            integrations_enabled: Auto-instrument LLM frameworks like Google ADK (default: True)
            env: Environment name like "staging" or "production"
        """

        # Read configuration from environment if not provided
        self.ml_app = ml_app or os.getenv("DD_LLMOBS_ML_APP")
        self.enabled = enabled or os.getenv("DD_LLMOBS_ENABLED")
        self.api_key = api_key or os.getenv("DD_API_KEY")
        self.site = site or os.getenv("DD_SITE")
        self.env = env or os.getenv("DD_ENV")

        # Use env var for agentless_enabled, default to True if not specified
        if agentless_enabled is None:
            agentless_env = os.getenv("DD_LLMOBS_AGENTLESS_ENABLED", "1")
            self.agentless_enabled = agentless_env.lower() in ("1", "true", "yes")
        else:
            self.agentless_enabled = agentless_enabled

        self.integrations_enabled = integrations_enabled

        if self.enabled:
            self._initialize()

    def _initialize(self):
        """Initialize Datadog LLMObs."""
        try:
            # Validate configuration for agentless mode
            if self.agentless_enabled and os.getenv('DD_TRACE_ENABLED') != '0':
                print("⚠ Warning: DD_TRACE_ENABLED should be set to 0 when using agentless LLMObs")
                print("  See: https://docs.datadoghq.com/llm_observability/instrumentation/sdk/")

            # Enable LLMObs
            LLMObs.enable(
                ml_app=self.ml_app,
                api_key=self.api_key,
                site=self.site,
                agentless_enabled=self.agentless_enabled,
                integrations_enabled=self.integrations_enabled,
                env=self.env
            )
            print(f"✓ Datadog LLM Observability enabled for app: {self.ml_app}")
            print(f"  Site: {self.site}")
            print(f"  Env: {self.env}")
            print(f"  Agentless: {self.agentless_enabled}")
            print(f"  Integrations: {self.integrations_enabled}")
        except Exception as e:
            print(f"✗ Failed to initialize Datadog LLMObs: {e}")
            self.enabled = False

    def annotate(self, **kwargs):
        """Add custom annotations to the current span.

        Args:
            **kwargs: Key-value pairs to add as tags/metadata
        """
        if self.enabled:
            try:
                LLMObs.annotate(**kwargs)
            except Exception as e:
                print(f"Warning: Failed to annotate span: {e}")

    def flush(self):
        """Flush any pending spans to Datadog."""
        if self.enabled:
            try:
                LLMObs.flush()
            except Exception as e:
                print(f"Warning: Failed to flush LLMObs: {e}")
