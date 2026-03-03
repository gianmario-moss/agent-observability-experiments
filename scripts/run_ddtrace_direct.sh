#!/bin/bash
# Direct ddtrace-run command following Datadog's official pattern
# https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup
#
# Simplest approach: Load .env and run ddtrace-run
# All environment variables are automatically inherited by ddtrace-run

set -e

# Check if .env exists
if [ ! -f .env ]; then
    echo "Error: .env file not found"
    exit 1
fi

# Load all environment variables from .env
set -a
source .env
set +a

# Fix SSL certificate verification for ddtrace (macOS Python 3.13 issue)
# This must be set BEFORE running ddtrace-run
export SSL_CERT_FILE=$(uv run python -c "import certifi; print(certifi.where())")
export REQUESTS_CA_BUNDLE=$SSL_CERT_FILE

# Disable manual LLMObs initialization (ddtrace-run handles it)
export DD_LLMOBS_MANUAL_INIT=0

# Run ddtrace-run (it will inherit all environment variables including SSL_CERT_FILE)
uv run ddtrace-run python main_auto.py
