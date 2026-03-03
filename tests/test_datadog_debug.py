#!/usr/bin/env python3
"""Test Datadog LLMObs with debug logging."""

import os
import sys

# Enable debug logging BEFORE any imports
os.environ['DD_TRACE_DEBUG'] = 'true'
os.environ['DD_LLMOBS_ENABLED'] = '1'

from dotenv import load_dotenv
load_dotenv()

print("="*80)
print("Testing Datadog LLMObs Integration")
print("="*80)
print()

# Import agent (this triggers Datadog initialization)
print("Importing agent...")
from src.agent import root_agent
print(f"✅ Agent loaded: {root_agent.name}")
print()

# Check LLMObs status
from ddtrace.llmobs import LLMObs

print("Creating a test LLM observation...")
try:
    # Create a simple span
    with LLMObs.llm(
        model_name="gemini-2.5-flash",
        name="test-call",
        model_provider="google"
    ):
        LLMObs.annotate(
            input_data="test question",
            output_data="test answer",
        )

    print("✅ Test span created")

    # Flush immediately
    print("Flushing data to Datadog...")
    LLMObs.flush()
    print("✅ Data flushed")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print()
print("Check Datadog UI: https://datadoghq.eu/llm/applications")
