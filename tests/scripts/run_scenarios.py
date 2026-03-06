#!/usr/bin/env python3
"""Run automated test scenarios for receipt chaser agent."""

import os
from dotenv import load_dotenv
from src.scenarios.test_scenarios import get_scenarios
from src.scenarios.scenario_runner import ScenarioRunner
from src.observability.datadog_integration import DatadogObservability


def main():
    """Run all test scenarios."""
    # Load environment variables
    load_dotenv()

    print("="*80)
    print("Receipt Chaser Agent - Automated Scenario Testing")
    print("="*80)
    print()

    # Initialize Datadog observability
    datadog_obs = DatadogObservability()
    print()

    # Get model configuration
    model = os.getenv("ADK_MODEL", "gemini-1.5-pro")
    print(f"Using model: {model}")
    print()

    # Load scenarios
    scenarios = get_scenarios()
    print(f"Loaded {len(scenarios)} scenarios:")
    for scenario in scenarios:
        print(f"  - {scenario.name}: {scenario.description}")
    print()

    # Create scenario runner
    runner = ScenarioRunner(datadog_obs)

    # Run all scenarios
    print("Starting scenario execution...")
    print("="*80)

    try:
        results = runner.run_all_scenarios(scenarios, pause_between=2.0)

        # Print summary
        print("\n" + "="*80)
        print("EXECUTION SUMMARY")
        print("="*80)
        for result in results:
            print(f"✓ {result['scenario_name']}: {result['turns']} turns, {result['status']}")
        print("="*80)

        if datadog_obs.enabled:
            print("\nCheck Datadog LLM Observability dashboard for traces:")
            print(f"  Filter by: ml_app:receipt-chaser-agent")
            print(f"  Expected traces: {len(scenarios)}")
        else:
            print("\nDatadog observability was disabled. No traces sent.")

    except Exception as e:
        print(f"\nError during scenario execution: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
