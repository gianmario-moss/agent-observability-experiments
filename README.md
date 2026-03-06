# Receipt Chasing Agent with Google ADK and LLM Observability

An intelligent receipt chasing agent built with Google's Agent Development Kit (ADK) with support for multiple LLM observability providers (Datadog, Langfuse, and Phoenix). The agent helps track credit card transactions, chase missing receipts, and maintain expense compliance.

**🎉 Successfully migrated to Google ADK!** See [ADR-001](./docs/adr/001-google-adk-migration.md) for migration details.

## Features

- **Google ADK Integration**: Uses Gemini models for natural language understanding and function calling
- **LLM Observability**: Support for multiple providers:
  - **Datadog LLM Observability**: Enterprise monitoring with automatic instrumentation
  - **Langfuse**: OpenTelemetry-based tracing with self-hosted option
  - **Phoenix**: Local development tracing with Arize Phoenix (OTLP-based)
- **Custom Tools**: Four specialized tools for transaction management
- **Multiple Modes**: Both proactive (agent-initiated) and reactive (user-initiated) conversations
- **Test Scenarios**: Four predefined scenarios for automated testing
- **Mock Database**: In-memory database with sample transactions

## Setup

### Prerequisites

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) package manager
- Google Cloud account with gcloud CLI authenticated
- Datadog account with API key (optional, for observability)

### Installation

1. Install uv (if not already installed):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Verify Google Cloud authentication:
```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

**Note:** No need to manually install dependencies - `uv run` will handle this automatically!

## Usage

### Interactive Mode with Datadog Tracing

**Two approaches available** for running with LLM Observability:

#### Option 1: Automatic Instrumentation (Recommended)
Uses Datadog's official `ddtrace-run` command:
```bash
./scripts/run_with_ddtrace.sh
```

#### Option 2: Manual Instrumentation
Explicit tracing with full control:
```bash
uv run python main.py
```

**See [Datadog Setup Guide](./docs/DATADOG_SETUP.md) for detailed comparison and configuration.**

### ADK CLI Tools

#### Interactive Mode (Basic - No Datadog)
```bash
# Run the agent in interactive mode
uv run adk run src.agent
```

#### Web Interface
```bash
# Start the web UI
uv run adk web

# Open http://localhost:8000 in your browser
# Select "receipt_chaser" agent from the dropdown
```

### Quick Test
```bash
uv run python tests/test_adk_simple.py
```

## Tools

1. **get_transactions_without_receipts**: Lists all transactions missing receipts
2. **get_transaction**: Gets detailed information about a specific transaction
3. **upload_receipt**: Simulates uploading a receipt for a transaction
4. **get_account_summary**: Provides account overview and compliance statistics

## Session Data Management

Download and analyze session data from deployed Vertex AI Reasoning Engines.

### Download Session Data

Download all sessions from your deployed agent:

```bash
uv run python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --output sessions.json \
  --verbose --stats
```

**Output:**
- JSON file with all sessions and metadata
- Session statistics (count, date range, user IDs)

### Analyze Sessions

Analyze downloaded session data:

```bash
# Show analysis
uv run python scripts/analyze_sessions.py sessions.json

# Export conversations to text
uv run python scripts/analyze_sessions.py sessions.json --export conversations.txt
```

**Note:** The current Sessions API (v1beta1) returns session metadata but no conversation events. See [Session Data Findings](./docs/SESSION_DATA_FINDINGS.md) for details and workarounds.

## Telemetry Analysis & Data Warehouse

### Overview

The `telemetry-analyzer` CLI provides comprehensive analysis of agent telemetry data with **local warehouse capabilities** for efficient data storage and analysis.

**Key Features:**
- 📊 Fetch sessions from Vertex AI and store in local warehouse
- 💾 Date-partitioned fact tables (CSV/JSONL/Parquet)
- 🚀 Analyze from warehouse without re-fetching (faster, offline-capable)
- 📈 DataFrame-based metrics calculation
- 🔄 Incremental data appends with automatic deduplication

### Quick Start

**Fetch and store in warehouse:**
```bash
uv run telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id YOUR_AGENT_ID \
  --start-date 2026-02-01 \
  --end-date 2026-03-01 \
  --warehouse-dir ./warehouse \
  --output-dir ./reports
```

**Analyze from warehouse (no API calls):**
```bash
uv run telemetry-analyze analyze \
  --use-warehouse \
  --warehouse-dir ./warehouse \
  --start-date 2026-02-01 \
  --end-date 2026-03-01 \
  --output-dir ./reports
```

**Warehouse structure:**
```
warehouse/
├── 2026-02-01/
│   ├── fact_sessions.csv        # One row per session
│   ├── fact_events.csv          # One row per event
│   ├── fact_tool_calls.csv      # One row per tool call
│   └── sessions.json.gz         # Original Session objects
├── 2026-02-02/
│   └── ...
└── 2026-03-01/
    └── ...
```

### Documentation

For detailed warehouse documentation, see the Python API examples in `tests/examples/example_warehouse_analysis.py`.

### Use Cases

1. **Daily monitoring**: Fetch yesterday's data and append to warehouse
2. **Historical analysis**: Analyze months of data without re-fetching
3. **Cost tracking**: Calculate LLM API costs from warehouse data
4. **BigQuery export**: Upload fact tables to cloud for dashboards
5. **Offline analysis**: Work with cached data when offline

## LLM Observability

This project supports three observability providers. Choose the one that best fits your needs.

**⚠️ IMPORTANT:** Enable ONLY ONE provider at a time to avoid instrumentation conflicts. The application will raise an error if multiple providers are enabled simultaneously.

### Option 1: Datadog LLM Observability

**Two instrumentation approaches available:**

1. **ddtrace-run (Automatic)** - Official Datadog CLI tool (recommended for production)
2. **Manual Tracing** - Explicit LLMObs API calls (recommended for development)

**Configuration:**
```bash
DD_LLMOBS_ENABLED=1
DD_API_KEY=your_datadog_api_key
DD_SITE=datadoghq.com
DD_LLMOBS_ML_APP=receipt-chaser-agent
```

**Quick Start:**
```bash
# Automatic instrumentation
./scripts/run_with_ddtrace.sh

# Manual instrumentation
python main.py
```

**View Traces:**
- Dashboard: https://datadoghq.eu/llm/applications
- Application: `receipt-chasing-agent-simulation`
- Environment: `staging`

**📖 See [Datadog Setup Guide](./docs/DATADOG_SETUP.md) for detailed instructions.**

### Option 2: Langfuse

**OpenTelemetry-based observability with automatic tracing.**

#### Setup Langfuse

**Step 1: Get Credentials**

**Cloud (Recommended for getting started):**
1. Sign up at [https://cloud.langfuse.com](https://cloud.langfuse.com)
2. Create a new project
3. Navigate to Settings → API Keys
4. Copy your Public Key (starts with `pk-lf-...`) and Secret Key (starts with `sk-lf-...`)

**Self-Hosted (For data sovereignty):**
1. Deploy Langfuse using [Docker](https://langfuse.com/docs/deployment/self-host):
   ```bash
   docker run -p 3000:3000 langfuse/langfuse
   ```
2. Access at `http://localhost:3000`
3. Create account and get API keys
4. Use your host URL in configuration

**Step 2: Configure Environment**

Edit your `.env` file:
```bash
# Langfuse Configuration
LANGFUSE_ENABLED=1
LANGFUSE_PUBLIC_KEY=pk-lf-your-actual-public-key
LANGFUSE_SECRET_KEY=sk-lf-your-actual-secret-key
LANGFUSE_BASE_URL=https://cloud.langfuse.com  # or your self-hosted URL

# Disable other providers (REQUIRED - only one provider at a time!)
DD_LLMOBS_ENABLED=0
PHOENIX_ENABLED=0
```

**Step 3: Run Agent**
```bash
# Environment variables are automatically loaded from .env
uv run python main.py

# Or using ADK CLI
uv run adk run src.agent

# Or using ADK Web UI
uv run adk web --port 8000
```

**Step 4: View Traces**
- Navigate to your Langfuse dashboard
- Go to "Traces" or "Sessions" tab
- See real-time traces of your agent interactions

#### What Gets Traced

**Automatically captured:**
- ✅ Agent conversation turns
- ✅ LLM API calls (Gemini via Vertex AI)
- ✅ Tool executions (get_transactions_without_receipts, get_transaction, upload_receipt, get_account_summary)
- ✅ Input/output data
- ✅ Latency and performance metrics
- ✅ Token usage (when available)

**Example Trace Structure:**
```
Trace: receipt-chaser-interaction
├── Span: Agent Run
│   ├── Input: "Show me transactions without receipts"
│   ├── Span: LLM Call (Gemini 2.5 Flash)
│   │   ├── Input: System instruction + user message
│   │   ├── Output: Function call request
│   │   └── Tokens: 150 input, 50 output
│   ├── Span: Tool Call (get_transactions_without_receipts)
│   │   ├── Input: {}
│   │   └── Output: [list of transactions]
│   ├── Span: LLM Call (Gemini 2.5 Flash)
│   │   ├── Input: Tool results
│   │   ├── Output: Natural language response
│   │   └── Tokens: 200 input, 100 output
│   └── Output: "I found 3 transactions missing receipts..."
└── Total Duration: 2.3s
```

#### Benefits

- **Automatic Instrumentation:** No manual span creation needed (powered by OpenInference)
- **Self-Hosted Option:** Run Langfuse internally for data sovereignty
- **OpenTelemetry Standard:** Uses open protocol, not vendor lock-in
- **Free Tier:** Cloud version has generous free tier for development
- **Rich UI:** Explore traces, sessions, and analytics
- **Open Source:** Full source code available on [GitHub](https://github.com/langfuse/langfuse)

#### Troubleshooting

**Issue:** No traces appearing in Langfuse

**Solutions:**
1. Verify credentials are correct in `.env`
2. Check `DD_LLMOBS_ENABLED=0` and `PHOENIX_ENABLED=0` (only one provider at a time)
3. Look for "✓ Langfuse observability enabled" message on startup
4. Check Langfuse project matches your credentials
5. Verify no error about multiple providers on startup

**Issue:** Authentication failed

**Solutions:**
1. Verify keys start with `pk-lf-` (public) and `sk-lf-` (secret)
2. Check keys are from same Langfuse project
3. Verify `LANGFUSE_BASE_URL` matches your instance (cloud vs self-hosted)

**Issue:** Want to switch to another provider

**Solution:**
```bash
# In .env - disable Langfuse and enable desired provider
LANGFUSE_ENABLED=0
DD_LLMOBS_ENABLED=1  # For Datadog
# OR
PHOENIX_ENABLED=1    # For Phoenix
```

### Option 3: Arize Phoenix

**Local development tracing with OpenTelemetry and real-time observability.**

#### Setup Phoenix

**Step 1: Start Phoenix Server**

**Using Docker (Recommended):**
```bash
docker run -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:latest
```

**Or install locally:**
```bash
pip install arize-phoenix
phoenix serve
```

**Step 2: Configure Environment**

Edit your `.env` file:
```bash
# Phoenix Configuration
PHOENIX_ENABLED=1
PHOENIX_ENDPOINT=http://localhost:6006
PHOENIX_PROJECT_NAME=receipt-chaser-agent

# Disable other providers (REQUIRED - only one provider at a time!)
DD_LLMOBS_ENABLED=0
LANGFUSE_ENABLED=0
```

**Step 3: Run Agent**
```bash
# Environment variables are automatically loaded from .env
uv run python main.py

# Or using ADK CLI
uv run adk run src.agent

# Or using ADK Web UI
uv run adk web --port 8000

# Or use the test script
uv run python tests/test_phoenix.py
```

**Step 4: View Traces**
- Open Phoenix UI at http://localhost:6006
- See real-time traces as your agent runs
- Explore spans, LLM calls, and tool executions

#### What Gets Traced

**Automatically captured:**
- ✅ Agent conversation turns
- ✅ LLM API calls (Gemini via Vertex AI)
- ✅ Tool executions with inputs/outputs
- ✅ Latency and performance metrics
- ✅ Token usage (when available)
- ✅ Error tracking and debugging info

**Example Trace Structure:**
```
Trace: receipt-chaser-agent
├── Span: Agent Run
│   ├── Input: "Show me my account summary"
│   ├── Span: LLM Call (Gemini 2.5 Flash)
│   │   ├── Prompt: System instruction + user message
│   │   ├── Response: Function call request
│   │   └── Tokens: 150 input, 50 output
│   ├── Span: Tool Call (get_account_summary)
│   │   ├── Input: {"user_id": "user_123"}
│   │   └── Output: {...account data...}
│   ├── Span: LLM Call (Gemini 2.5 Flash)
│   │   ├── Prompt: Tool results
│   │   ├── Response: Natural language answer
│   │   └── Tokens: 200 input, 100 output
│   └── Output: "Your account has 3 pending receipts..."
└── Duration: 2.1s
```

#### Benefits

- **Local Development:** No cloud dependencies, perfect for development
- **Real-Time UI:** See traces appear instantly as you develop
- **Zero Configuration:** Works out of the box with Docker
- **OpenTelemetry:** Uses OTLP standard protocol
- **Free & Open Source:** No API keys or subscriptions needed
- **Rich Debugging:** Deep insights into agent behavior
- **Docker Support:** Easy deployment with single command

#### Troubleshooting

**Issue:** No traces appearing in Phoenix

**Solutions:**
1. Verify Phoenix is running at http://localhost:6006
2. Check `PHOENIX_ENABLED=1` in `.env`
3. Ensure `DD_LLMOBS_ENABLED=0` and `LANGFUSE_ENABLED=0`
4. Look for "✓ Phoenix observability enabled" message on startup
5. Check OTLP endpoint is accessible at http://localhost:4317

**Issue:** Connection refused to Phoenix

**Solutions:**
1. Start Phoenix server:
   ```bash
   docker run -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:latest
   ```
2. Verify ports 6006 (UI) and 4317 (OTLP) are not blocked
3. Check Docker container is running: `docker ps`

**Issue:** Want to switch to another provider

**Solution:**
```bash
# In .env - disable Phoenix and enable desired provider
PHOENIX_ENABLED=0
DD_LLMOBS_ENABLED=1  # For Datadog
# OR
LANGFUSE_ENABLED=1   # For Langfuse
```

**Issue:** Getting conflict error on startup

**Solutions:**
1. Check `.env` file - only ONE provider should have `=1`
2. Verify all other providers are set to `=0`
3. Restart the application after changing settings

### Provider Selection

**⚠️ IMPORTANT:** Only ONE observability provider can be enabled at a time.

**To Switch Providers:**
```bash
# In .env - enable ONLY the provider you want to use

# For Datadog:
DD_LLMOBS_ENABLED=1
LANGFUSE_ENABLED=0
PHOENIX_ENABLED=0

# For Langfuse:
DD_LLMOBS_ENABLED=0
LANGFUSE_ENABLED=1
PHOENIX_ENABLED=0

# For Phoenix:
DD_LLMOBS_ENABLED=0
LANGFUSE_ENABLED=0
PHOENIX_ENABLED=1

# No observability:
DD_LLMOBS_ENABLED=0
LANGFUSE_ENABLED=0
PHOENIX_ENABLED=0
```

**Conflict Detection:**
If multiple providers are enabled, the application will raise an error:
```
❌ Multiple observability providers enabled: Datadog, Langfuse.
Only ONE provider can be enabled at a time to avoid instrumentation conflicts.
Please set only one of: DD_LLMOBS_ENABLED, LANGFUSE_ENABLED, or PHOENIX_ENABLED to 1.
```

**Traces Include (All Providers):**
- Agent interactions
- Tool calls
- LLM responses
- Token usage
- Custom metadata

## Documentation

This project follows **spec-driven development** with documentation organized by feature.

### Receipt Chaser Agent Specification
**Status:** ✅ Implemented | **Version:** 1.0

- **[Spec Overview](docs/specs/receipt-chaser-agent/README.md)** - Introduction to the spec
- **[Requirements](docs/specs/receipt-chaser-agent/requirements.md)** - WHAT to build (business needs)
- **[Plan](docs/specs/receipt-chaser-agent/plan.md)** - HOW to build it (technical design)
- **[Implementation](docs/specs/receipt-chaser-agent/implementation.md)** - WHAT was built (current state)

### Architecture Decisions
- **[ADR-001: Google ADK Migration](docs/adr/001-google-adk-migration.md)** - Migration rationale and impact
- **[ADR Index](docs/adr/README.md)** - All architecture decisions

### Quick Links
- [Documentation Index](docs/README.md) - Full documentation guide
- [User Stories](docs/specs/receipt-chaser-agent/requirements.md#4-user-stories)
- [Architecture](docs/specs/receipt-chaser-agent/plan.md#1-architecture-overview)
- [Tool Reference](docs/specs/receipt-chaser-agent/plan.md#3-tool-specifications)
- [Test Results](docs/specs/receipt-chaser-agent/implementation.md#3-testing--validation)
- [Deployment Guide](docs/specs/receipt-chaser-agent/implementation.md#9-deployment-readiness)

## Project Structure

```
agent-observability-experiments/
├── src/
│   ├── agent/          # ADK agent definition
│   ├── backend/        # Data models and database
│   ├── observability/  # Datadog integration
│   └── scenarios/      # Test scenarios
├── tests/              # Test files
│   ├── archived/       # Legacy tests (pre-ADK migration)
│   └── test_adk_simple.py  # Quick verification test
├── docs/
│   ├── specs/          # Technical specifications
│   ├── adr/            # Architecture Decision Records
│   └── archive/        # Historical documents
├── requirements.txt    # Python dependencies
├── .env               # Environment configuration
└── README.md          # This file
```

## License

MIT
