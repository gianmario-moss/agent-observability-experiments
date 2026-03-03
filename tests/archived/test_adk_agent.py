#!/usr/bin/env python3
"""Test ADK agent implementation."""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("="*80)
print("Testing ADK Agent Implementation")
print("="*80)

from src.agent.receipt_chaser import ReceiptChaserAgent
from src.observability.datadog_integration import DatadogObservability

# Initialize Datadog observability
datadog_obs = DatadogObservability()
print(f"\nDatadog enabled: {datadog_obs.enabled}")

# Initialize agent
print("\nInitializing ADK agent...")
agent = ReceiptChaserAgent(
    user_id="test_user_001",
    model=os.getenv("ADK_MODEL", "gemini-1.5-flash"),
    datadog_obs=datadog_obs,
    proactive_mode=False
)

print("✓ Agent initialized successfully!")
print(f"  Agent name: {agent.agent.name}")
print(f"  Model: {agent.model}")
print(f"  Tools: {len(agent.agent.tools)} tools configured")
print(f"  Runner configured: {agent.runner is not None}")

# Test a simple query
print("\n" + "="*80)
print("Testing Agent Query")
print("="*80)

query = "What's my account status?"
print(f"\nQuery: {query}\n")

try:
    response = agent.handle_user_query(query)
    print(f"Agent Response:\n{response}\n")
    print("="*80)
    print("✓ Test PASSED - Agent responded successfully")
    print("="*80)
except Exception as e:
    print(f"\n✗ Test FAILED with error: {e}")
    import traceback
    traceback.print_exc()
