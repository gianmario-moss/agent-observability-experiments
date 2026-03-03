from typing import List, Dict


class ConversationScenario:
    """Represents a conversation scenario for testing."""

    def __init__(
        self,
        name: str,
        description: str,
        user_id: str,
        initial_mode: str,
        turns: List[str]
    ):
        """Initialize a conversation scenario.

        Args:
            name: Scenario name
            description: Scenario description
            user_id: User ID for the scenario
            initial_mode: 'proactive' or 'reactive'
            turns: List of user messages (empty string for proactive opening)
        """
        self.name = name
        self.description = description
        self.user_id = user_id
        self.initial_mode = initial_mode
        self.turns = turns


# Define 4 test scenarios
SCENARIOS = [
    ConversationScenario(
        name="Proactive Chase",
        description="Agent initiates conversation and user responds about uploading later",
        user_id="user_001",
        initial_mode="proactive",
        turns=[
            "",  # Agent starts
            "Thanks for the reminder. I'll try to upload them later this week.",
            "What's the deadline for submitting these?",
        ]
    ),
    ConversationScenario(
        name="User Initiated Query",
        description="User asks which transactions are missing receipts",
        user_id="user_002",
        initial_mode="reactive",
        turns=[
            "Hi, can you show me which transactions are missing receipts?",
            "Can you give me more details about the Office Depot transaction?",
            "Thanks, I'll upload those receipts today.",
        ]
    ),
    ConversationScenario(
        name="Account Status Check",
        description="User asks for account summary and compliance status",
        user_id="user_003",
        initial_mode="reactive",
        turns=[
            "What's my current account status?",
            "How many receipts am I missing?",
            "What's my compliance rate?",
        ]
    ),
    ConversationScenario(
        name="Upload Workflow",
        description="User uploads receipt with agent guidance",
        user_id="user_004",
        initial_mode="reactive",
        turns=[
            "I want to upload a receipt for transaction txn_001",
            "Yes, please help me upload it. The file is starbucks_receipt.pdf",
            "Great! Are there any other receipts I need to upload?",
        ]
    ),
]


def get_scenarios() -> List[ConversationScenario]:
    """Get all test scenarios."""
    return SCENARIOS


def get_scenario_by_name(name: str) -> ConversationScenario:
    """Get a specific scenario by name."""
    for scenario in SCENARIOS:
        if scenario.name == name:
            return scenario
    raise ValueError(f"Scenario '{name}' not found")
