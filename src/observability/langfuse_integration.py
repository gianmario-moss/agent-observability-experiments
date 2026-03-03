import os


class LangfuseObservability:
    """Manages Langfuse LLM Observability integration using OpenInference.

    Environment variables (automatically read by Langfuse SDK):
    - LANGFUSE_PUBLIC_KEY: Langfuse public key
    - LANGFUSE_SECRET_KEY: Langfuse secret key
    - LANGFUSE_BASE_URL: Langfuse host URL (defaults to https://cloud.langfuse.com)
    - LANGFUSE_ENABLED: Enable/disable Langfuse (1/0, true/false, yes/no)
    """

    def __init__(self):
        """Initialize Langfuse observability.

        Reads configuration from environment variables.
        """
        # Parse enabled flag from environment
        enabled_env = os.getenv("LANGFUSE_ENABLED", "0")
        self.enabled = enabled_env.lower() in ("1", "true", "yes")

        if self.enabled:
            self._initialize()

    def _initialize(self):
        """Initialize Langfuse instrumentation.

        Note: Langfuse SDK automatically reads LANGFUSE_PUBLIC_KEY,
        LANGFUSE_SECRET_KEY, and LANGFUSE_BASE_URL from environment.
        """
        try:
            # Verify authentication (SDK reads env vars automatically)
            from langfuse import get_client
            langfuse = get_client()

            if not langfuse.auth_check():
                raise ValueError("Langfuse authentication failed")

            # Get host from environment for display
            host = os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com")
            print(f"✓ Langfuse observability enabled")
            print(f"  Host: {host}")

            # Instrument Google ADK with OpenInference
            from openinference.instrumentation.google_adk import GoogleADKInstrumentor
            GoogleADKInstrumentor().instrument()

            print(f"  Instrumentation: Google ADK (OpenInference)")

        except Exception as e:
            print(f"✗ Failed to initialize Langfuse: {e}")
            self.enabled = False

    def flush(self):
        """Flush any pending traces to Langfuse."""
        if self.enabled:
            try:
                from langfuse import get_client
                get_client().flush()
            except Exception as e:
                print(f"Warning: Failed to flush Langfuse: {e}")
