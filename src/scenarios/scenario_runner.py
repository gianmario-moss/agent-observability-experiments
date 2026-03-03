import time
from typing import List, Dict
from ddtrace.llmobs import LLMObs
from ddtrace.llmobs.decorators import workflow
from src.agent.receipt_chaser import ReceiptChaserAgent
from src.scenarios.test_scenarios import ConversationScenario
from src.observability.datadog_integration import DatadogObservability


class ScenarioRunner:
    """Runs conversation scenarios and tracks them with Datadog."""

    def __init__(self, datadog_obs: DatadogObservability):
        """Initialize the scenario runner.

        Args:
            datadog_obs: Datadog observability instance
        """
        self.datadog_obs = datadog_obs

    @workflow(name="run_conversation_scenario")
    def run_scenario(self, scenario: ConversationScenario, model: str = "gemini-1.5-pro") -> Dict:
        """Run a single conversation scenario.

        Args:
            scenario: The scenario to run
            model: Gemini model to use

        Returns:
            Dictionary with scenario results
        """
        print(f"\n{'='*80}")
        print(f"SCENARIO: {scenario.name}")
        print(f"{'='*80}")
        print(f"Description: {scenario.description}")
        print(f"Mode: {scenario.initial_mode}")
        print(f"User ID: {scenario.user_id}")
        print(f"{'-'*80}\n")

        # Annotate with scenario metadata
        if self.datadog_obs.enabled:
            self.datadog_obs.annotate(
                tags={
                    "scenario_name": scenario.name,
                    "user_id": scenario.user_id,
                    "initial_mode": scenario.initial_mode,
                }
            )

        # Create agent
        agent = ReceiptChaserAgent(
            user_id=scenario.user_id,
            model=model,
            datadog_obs=self.datadog_obs,
            proactive_mode=(scenario.initial_mode == "proactive")
        )

        conversation = []

        # Handle proactive mode
        if scenario.initial_mode == "proactive":
            print("Agent: ", end="", flush=True)
            response = agent.start_proactive_chase()
            print(response)
            conversation.append({"role": "assistant", "content": response})
            print()
            time.sleep(0.5)

        # Process conversation turns
        for turn_idx, user_message in enumerate(scenario.turns):
            if not user_message and scenario.initial_mode == "proactive" and turn_idx == 0:
                # Skip empty first turn in proactive mode (already handled)
                continue

            if user_message:
                print(f"User: {user_message}")
                conversation.append({"role": "user", "content": user_message})

                print("Agent: ", end="", flush=True)
                response = agent.handle_user_query(user_message)
                print(response)
                conversation.append({"role": "assistant", "content": response})
                print()

                time.sleep(0.5)

        print(f"{'-'*80}")
        print(f"Scenario '{scenario.name}' completed with {len(conversation)} turns")
        print(f"{'='*80}\n")

        return {
            "scenario_name": scenario.name,
            "turns": len(conversation),
            "conversation": conversation,
            "status": "completed"
        }

    def run_all_scenarios(self, scenarios: List[ConversationScenario], pause_between: float = 2.0):
        """Run all scenarios with pauses between them.

        Args:
            scenarios: List of scenarios to run
            pause_between: Seconds to pause between scenarios
        """
        results = []

        for idx, scenario in enumerate(scenarios):
            result = self.run_scenario(scenario)
            results.append(result)

            # Pause between scenarios (except after the last one)
            if idx < len(scenarios) - 1:
                print(f"\nPausing for {pause_between} seconds before next scenario...\n")
                time.sleep(pause_between)

        # Flush any pending Datadog spans
        if self.datadog_obs.enabled:
            print("\nFlushing Datadog spans...")
            self.datadog_obs.flush()
            time.sleep(1)

        return results
