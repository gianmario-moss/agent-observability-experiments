#!/usr/bin/env python3
"""Quick test script to verify the agent works end-to-end."""

import os
from dotenv import load_dotenv
from src.agent.receipt_chaser import ReceiptChaserAgent
from src.observability.datadog_integration import DatadogObservability


def test_basic_query():
    """Test a simple query to verify the agent works."""
    load_dotenv()

    print("="*80)
    print("Testing Receipt Chaser Agent")
    print("="*80)

    # Initialize Datadog observability
    datadog_obs = DatadogObservability()
    print(f"\nDatadog enabled: {datadog_obs.enabled}")

    # Create agent in reactive mode
    agent = ReceiptChaserAgent(
        user_id="test_user_001",
        model=os.getenv("ADK_MODEL", "gemini-1.5-flash"),  # Use flash for faster testing
        datadog_obs=datadog_obs,
        proactive_mode=False
    )

    print("\nAgent initialized successfully")
    print(f"Model: {agent.model}")
    print(f"User ID: {agent.user_id}")

    # Test query
    query = "What's my account status?"
    print(f"\n{'='*80}")
    print(f"Test Query: {query}")
    print(f"{'='*80}\n")

    try:
        response = agent.handle_user_query(query)
        print(f"Agent Response:\n{response}\n")
        print("="*80)
        print("✓ Test PASSED - Agent responded successfully")
        print("="*80)

        if datadog_obs.enabled:
            print("\nFlushing Datadog spans...")
            datadog_obs.flush()

        return True
    except Exception as e:
        print(f"\n✗ Test FAILED with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_tool_invocation():
    """Test that the agent properly invokes tools."""
    load_dotenv()

    print("\n" + "="*80)
    print("Testing Tool Invocation")
    print("="*80)

    datadog_obs = DatadogObservability()
    agent = ReceiptChaserAgent(
        user_id="test_user_001",
        model=os.getenv("ADK_MODEL", "gemini-1.5-flash"),
        datadog_obs=datadog_obs,
        proactive_mode=False
    )

    query = "Show me all transactions that are missing receipts"
    print(f"\nTest Query: {query}\n")

    try:
        response = agent.handle_user_query(query)
        print(f"Agent Response:\n{response}\n")

        # Check if response contains expected information
        if "transaction" in response.lower() or "receipt" in response.lower():
            print("="*80)
            print("✓ Test PASSED - Agent invoked tools and provided relevant response")
            print("="*80)
            return True
        else:
            print("="*80)
            print("⚠ Test WARNING - Response may not contain expected information")
            print("="*80)
            return False

    except Exception as e:
        print(f"\n✗ Test FAILED with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🧪 Running Agent Tests\n")

    # Test 1: Basic query
    test1_passed = test_basic_query()

    # Test 2: Tool invocation
    test2_passed = test_tool_invocation()

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Test 1 (Basic Query): {'✓ PASSED' if test1_passed else '✗ FAILED'}")
    print(f"Test 2 (Tool Invocation): {'✓ PASSED' if test2_passed else '✗ FAILED'}")
    print("="*80)

    if test1_passed and test2_passed:
        print("\n🎉 All tests passed!")
        exit(0)
    else:
        print("\n❌ Some tests failed")
        exit(1)
