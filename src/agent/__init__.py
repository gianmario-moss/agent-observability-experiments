"""Receipt chasing agent module."""

from .receipt_chaser import root_agent

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Initialize observability provider based on environment configuration
# IMPORTANT: Only ONE provider can be enabled at a time to avoid conflicts
import os

# Check which observability providers are enabled
dd_enabled = os.getenv("DD_LLMOBS_ENABLED", "0").lower() in ("1", "true", "yes")
dd_manual_init = os.getenv("DD_LLMOBS_MANUAL_INIT", "1") == "1"
langfuse_enabled = os.getenv("LANGFUSE_ENABLED", "0").lower() in ("1", "true", "yes")
phoenix_enabled = os.getenv("PHOENIX_ENABLED", "0").lower() in ("1", "true", "yes")

# Count enabled providers (excluding Datadog when using ddtrace-run)
enabled_providers = []
if dd_enabled and dd_manual_init:
    enabled_providers.append("Datadog")
if langfuse_enabled:
    enabled_providers.append("Langfuse")
if phoenix_enabled:
    enabled_providers.append("Phoenix")

# Validate: Only one provider can be enabled
if len(enabled_providers) > 1:
    raise RuntimeError(
        f"❌ Multiple observability providers enabled: {', '.join(enabled_providers)}. "
        f"Only ONE provider can be enabled at a time to avoid instrumentation conflicts. "
        f"Please set only one of: DD_LLMOBS_ENABLED, LANGFUSE_ENABLED, or PHOENIX_ENABLED to 1."
    )

# Initialize the enabled provider
if dd_enabled and dd_manual_init:
    from src.observability.datadog_integration import DatadogObservability
    _datadog_obs = DatadogObservability()
elif langfuse_enabled:
    from src.observability.langfuse_integration import LangfuseObservability
    _langfuse_obs = LangfuseObservability()
elif phoenix_enabled:
    from src.observability.phoenix_integration import PhoenixObservability
    _phoenix_obs = PhoenixObservability()

__all__ = ['root_agent']
