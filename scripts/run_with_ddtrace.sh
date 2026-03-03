#!/bin/bash
# Run the receipt chaser agent with automatic Datadog instrumentation using ddtrace-run
# Based on: https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup

set -e

echo "=================================="
echo "Starting Agent with ddtrace-run"
echo "=================================="
echo ""
echo "This uses Datadog's automatic instrumentation via ddtrace-run."
echo "For manual instrumentation, run: python main.py"
echo ""

# Ensure environment is loaded
if [ ! -f .env ]; then
    echo "Error: .env file not found"
    exit 1
fi

# Load environment variables from .env file
set -a
source .env
set +a

# Verify required environment variables
if [ -z "$DD_LLMOBS_ENABLED" ]; then
    echo "Error: DD_LLMOBS_ENABLED not set in .env"
    exit 1
fi

if [ -z "$DD_API_KEY" ]; then
    echo "Error: DD_API_KEY not set in .env"
    exit 1
fi

if [ -z "$DD_LLMOBS_ML_APP" ]; then
    echo "Error: DD_LLMOBS_ML_APP not set in .env"
    exit 1
fi

echo "Configuration:"
echo "  DD_LLMOBS_ENABLED: $DD_LLMOBS_ENABLED"
echo "  DD_LLMOBS_ML_APP: $DD_LLMOBS_ML_APP"
echo "  DD_LLMOBS_AGENTLESS_ENABLED: ${DD_LLMOBS_AGENTLESS_ENABLED:-1}"
echo "  DD_SITE: $DD_SITE"
echo "  DD_ENV: $DD_ENV"
echo "  DD_TRACE_ENABLED: $DD_TRACE_ENABLED"
echo ""

# Run with ddtrace-run (official Datadog command-line approach)
echo "Launching agent with ddtrace-run..."
echo ""

# Fix SSL certificate verification for ddtrace (macOS Python 3.13 issue)
# This must be set BEFORE running ddtrace-run
export SSL_CERT_FILE=$(uv run python -c "import certifi; print(certifi.where())")
export REQUESTS_CA_BUNDLE=$SSL_CERT_FILE
echo "SSL_CERT_FILE: $SSL_CERT_FILE"
echo ""

# Disable manual LLMObs initialization (ddtrace-run handles it automatically)
export DD_LLMOBS_MANUAL_INIT=0

# ddtrace-run automatically inherits all environment variables
# https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup
exec uv run ddtrace-run python main_auto.py
