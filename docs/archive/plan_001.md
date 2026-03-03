# Receipt Chasing Agent with Google ADK and Datadog Observability

## Overview
Implement a Python script that simulates a receipt chasing agent using Google's Agent Development Kit (ADK) with Gemini models and Datadog LLM Observability integration. The agent chases credit card owners for missing receipts and responds to user queries.

**Note:** As of January 2026, Datadog provides automatic instrumentation for Google ADK, enabling automatic tracing of agent runs, tool calls, and code executions without manual span creation.

## Project Structure

```
agent-observability-experiments/
├── requirements.txt
├── .env.example
├── pyproject.toml
├── src/
│   ├── agent/
│   │   ├── receipt_chaser.py    # Main agent with ADK
│   │   ├── tools.py              # Tool definitions for ADK
│   │   └── config.py
│   ├── backend/
│   │   ├── mock_database.py      # In-memory transaction/receipt DB
│   │   └── models.py             # Pydantic models
│   ├── observability/
│   │   └── datadog_integration.py # Datadog LLMObs wrapper
│   └── scenarios/
│       ├── scenario_runner.py
│       └── test_scenarios.py     # 4 predefined scenarios
├── main.py                        # Interactive mode
└── run_scenarios.py               # Automated scenario testing
```

## Key Dependencies

```
# Google ADK
google-adk>=0.1.0

# Datadog Observability with ADK auto-instrumentation
ddtrace>=2.18.0

# Data models
pydantic>=2.0.0

# Environment management
python-dotenv>=1.0.0

# Testing
pytest>=8.0.0
pytest-asyncio>=0.23.0
```

## Implementation Steps

### Phase 1: Foundation (Models & Mock Data)

**File: src/backend/models.py**
- Create `Transaction` model with: id, amount, merchant, date, category, status, receipt_id
- Create `Receipt` model with: id, transaction_id, upload_date, file_url, verified
- Define `TransactionStatus` enum: PENDING_RECEIPT, RECEIPT_UPLOADED, VERIFIED

**File: src/backend/mock_database.py**
- Implement `MockDatabase` class with in-memory storage
- Initialize 10-15 sample transactions (mix of pending and completed receipts)
- Methods: `get_transactions_without_receipts()`, `get_transaction()`, `get_all_transactions()`, `upload_receipt()`, `get_account_summary()`

### Phase 2: Custom Tools with Google ADK

**File: src/agent/tools.py**
- Tool 1: `get_transactions_without_receipts` - Returns transactions missing receipts
- Tool 2: `get_transaction` - Get specific transaction details
- Tool 3: `upload_receipt` - Simulate receipt upload
- Tool 4: `get_account_summary` - Return account overview

Each tool should:
- Use ADK's `@tool` decorator or Tool class
- Include clear docstrings for LLM understanding
- Proper parameter type hints for automatic schema generation
- Return structured data (dicts or Pydantic models)
- **No manual Datadog instrumentation needed** - ADK auto-instrumentation captures tool calls automatically

### Phase 3: Datadog Observability Integration

**File: src/observability/datadog_integration.py**
- Create `DatadogObservability` class for initialization and configuration
- Initialize LLMObs with: ml_app="receipt-chaser-agent", agentless_enabled=True
- Read config from env: DD_API_KEY, DD_SITE, DD_LLMOBS_ENABLED
- **Enable ADK auto-instrumentation**: Set `integrations_enabled=True` or use `DD_LLMOBS_INTEGRATIONS_ENABLED=1`
- ADK auto-instrumentation will automatically capture:
  - Agent runs (both run_live and run_async)
  - Tool calls with inputs/outputs
  - LLM calls with token usage and costs
  - Agent handoffs (if multiple agents)
- Optional: Add custom annotations for scenario metadata using `LLMObs.annotate()`

### Phase 4: Core Agent Implementation with Google ADK

**File: src/agent/receipt_chaser.py**
- Import ADK components: `from google.adk import Agent, Config`
- Create `ReceiptChaserAgent` class
- Initialize with: user_id, datadog_obs, proactive_mode flag
- Define agent using ADK's Agent class:
  - model: gemini-1.5-pro or gemini-1.5-flash
  - system_instruction: Define agent role and behavior
  - tools: List of custom tool functions
  - config: ADK Config with generation parameters
- Use ADK's execution methods:
  - `agent.run_live(user_input)` for synchronous execution
  - `agent.run_async(user_input)` for async execution (if preferred)
  - ADK handles conversation management and function calling automatically

Key methods:
- `start_proactive_chase()` - Agent initiates conversation, uses ADK's run method
- `handle_user_query(message)` - Process user questions via ADK
- `run_conversation()` - Full workflow execution

System instruction should emphasize:
- Friendly, professional tone
- Explain importance of receipts
- Always use available tools to fetch real data
- Be persistent but not annoying

**Datadog auto-instrumentation automatically traces all ADK agent runs and tool calls**

### Phase 5: Test Scenarios

**File: src/scenarios/test_scenarios.py**
Define 4 scenarios:
1. **Proactive Chase**: Agent initiates, user responds about uploading later
2. **User Initiated**: User asks which transactions missing receipts
3. **Account Status**: User asks for account summary
4. **Upload Workflow**: User uploads receipt with agent guidance

**File: src/scenarios/scenario_runner.py**
- Create `ConversationScenario` class with: name, description, user_id, initial_mode, turns
- Create `ScenarioRunner` class with `run_scenario()` method (decorated with `@workflow()`)
- Execute conversation turns, print output, annotate with Datadog tags

### Phase 6: Entry Points

**File: main.py**
- Interactive mode for manual testing
- Initialize Datadog observability
- Create agent in proactive mode
- Accept user input in loop, display agent responses

**File: run_scenarios.py**
- Automated scenario execution
- Initialize Datadog observability
- Run all 4 scenarios sequentially with 2s pauses
- Print formatted output for each scenario

**File: .env.example**
```
# Google Cloud Configuration (gcloud CLI already authenticated)
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=us-central1

# ADK Model Configuration
ADK_MODEL=gemini-1.5-pro

# Datadog Configuration (API key to be uploaded by user)
DD_API_KEY=your_datadog_api_key
DD_SITE=datadoghq.com
DD_LLMOBS_ENABLED=1
DD_LLMOBS_ML_APP=receipt-chaser-agent
DD_LLMOBS_AGENTLESS_ENABLED=1
DD_LLMOBS_INTEGRATIONS_ENABLED=1  # Enable ADK auto-instrumentation
```

## Google ADK Implementation Details

**Tool Definition Pattern (src/agent/tools.py):**
```python
from google.adk import tool
from src.backend.mock_database import get_database_instance

@tool
def get_transactions_without_receipts(user_id: str) -> dict:
    """Get all transactions that are missing receipts for a user.

    Args:
        user_id: The user ID to query transactions for

    Returns:
        Dictionary with list of transactions missing receipts
    """
    db = get_database_instance()
    transactions = db.get_transactions_without_receipts(user_id)

    return {
        "count": len(transactions),
        "transactions": [
            {
                "id": t.id,
                "merchant": t.merchant,
                "amount": t.amount,
                "date": t.date.isoformat(),
                "category": t.category
            }
            for t in transactions
        ]
    }
```

**Agent Pattern (src/agent/receipt_chaser.py):**
```python
from google.adk import Agent, Config
from src.agent.tools import (
    get_transactions_without_receipts,
    get_transaction,
    upload_receipt,
    get_account_summary
)

class ReceiptChaserAgent:
    def __init__(self, user_id: str, model: str = "gemini-1.5-pro"):
        self.user_id = user_id

        system_instruction = """You are a helpful receipt chasing assistant..."""

        self.agent = Agent(
            model=model,
            system_instruction=system_instruction,
            tools=[
                get_transactions_without_receipts,
                get_transaction,
                upload_receipt,
                get_account_summary
            ],
            config=Config(
                temperature=0.7,
                max_output_tokens=1024
            )
        )

    def handle_user_query(self, message: str) -> str:
        # ADK automatically handles function calling and conversation
        # Datadog auto-instrumentation automatically traces this
        result = self.agent.run_live(message)
        return result.text
```

## Critical Files to Create/Modify

1. `src/backend/models.py` - Pydantic data models (Transaction, Receipt, etc.)
2. `src/backend/mock_database.py` - Mock backend with 10-15 sample transactions
3. `src/agent/tools.py` - ADK tool definitions (4 tools with @tool decorator)
4. `src/observability/datadog_integration.py` - Datadog LLMObs initialization (simple wrapper)
5. `src/agent/receipt_chaser.py` - Core ADK agent implementation
6. `src/scenarios/test_scenarios.py` - 4 predefined conversation scenarios
7. `src/scenarios/scenario_runner.py` - Scenario execution framework
8. `run_scenarios.py` - Main entry point for automated testing
9. `main.py` - Interactive mode entry point
10. `requirements.txt` - Python dependencies (google-adk, ddtrace, pydantic)
11. `.env.example` - Configuration template with GCP and Datadog environment vars

## Datadog Observability Strategy

**Automatic Instrumentation (via ADK integration):**

Datadog automatically captures:
- **Agent Runs**: Both `run_live` and `run_async` method calls
- **Tool Calls**: All tool invocations with inputs/outputs
- **LLM Calls**: Gemini API calls with token usage and costs
- **Code Executions**: If using ADK's code execution tools

**Span Hierarchy (Auto-generated):**
```
Workflow/Scenario (optional custom span)
  └─ Agent Run (auto-instrumented)
      ├─ LLM Call (auto-instrumented)
      └─ Tool Call (auto-instrumented)
          └─ Nested LLM calls if tool makes them (auto-instrumented)
```

**Optional Custom Annotations:**
- Add scenario context with `LLMObs.annotate(tags={"scenario_name": "...", "user_id": "..."})`
- Add custom metadata for business logic tracking
- Wrap scenario runs with `@workflow` decorator for additional context

**Automatic Metadata Captured:**
- Model name and version
- Token usage (input/output tokens)
- Cost estimates
- Tool names and parameters
- Response times and latencies

## Verification Steps

1. Set up environment:
   ```bash
   # Verify gcloud authentication
   gcloud auth list
   gcloud config get-value project

   # Install dependencies
   pip install -r requirements.txt

   # Configure environment
   cp .env.example .env
   # Edit .env with:
   # - Your GCP project ID
   # - Datadog API key (to be uploaded)
   # - Preferred Gemini model (gemini-1.5-pro or gemini-1.5-flash)
   ```

2. Run automated scenarios:
   ```bash
   python run_scenarios.py
   ```

3. Check Datadog dashboard:
   - Navigate to APM → LLM Observability
   - Filter by `ml_app:receipt-chaser-agent`
   - View traces for each scenario
   - Verify spans: workflow → agent → tool → LLM
   - Check custom tags and metadata

4. Run interactive mode:
   ```bash
   python main.py
   ```

5. Expected observations in Datadog:
   - 4 traces (one per scenario)
   - Each trace contains automatically instrumented ADK agent runs
   - Agent runs contain LLM call spans with token usage and costs
   - Tool call spans with inputs/outputs automatically captured
   - Automatic metadata: model name, token counts, latencies, costs
   - Custom tags if added (user_id, scenario_name)

## Design Decisions

- **Google ADK**: High-level agent framework with built-in function calling and conversation management
- **Automatic Datadog instrumentation**: ADK has native Datadog integration (Jan 2026), no manual instrumentation needed
- **gcloud authentication**: Using existing gcloud CLI setup (already configured)
- **Mock database**: No external dependencies, sufficient for observability testing
- **Synchronous execution**: ADK's `run_live` method (simpler than async for demos)
- **Agentless Datadog**: Direct submission to Datadog, no local agent required
- **Both proactive & reactive modes**: Demonstrates different conversation patterns
