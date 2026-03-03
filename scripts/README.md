# Scripts Directory

This directory contains scripts for running, testing, and managing the Receipt Chaser Agent.

## Data Management Scripts

### ingest_to_langfuse.py
**Purpose:** Ingest historical Slack conversation data into Langfuse for retroactive analysis

**Usage:**
```bash
# Dry-run (preview)
python scripts/ingest_to_langfuse.py slack_sessions.json --dry-run --verbose

# Ingest all sessions
python scripts/ingest_to_langfuse.py slack_sessions.json --verbose

# Ingest single session
python scripts/ingest_to_langfuse.py slack_sessions.json --session-id 4631508563808747520 --verbose
```

**What it does:**
- Reads downloaded Vertex AI session data from `slack_sessions.json`
- Creates Langfuse traces using OpenTelemetry OTLP protocol
- Maps sessions to traces, events to spans
- Preserves timestamps, user IDs, and metadata
- Supports dry-run mode and batch processing

**Requirements:**
- Langfuse instance running (local or cloud)
- `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL` in `.env`

**Documentation:** [LANGFUSE_INGESTION.md](./LANGFUSE_INGESTION.md)

**Best for:**
- Analyzing historical conversations
- Understanding user behavior patterns
- Quality evaluation of past responses
- Training data collection

---

### download_sessions.py
**Purpose:** Download Vertex AI session data using GCP Python SDK

**Usage:**
```bash
python scripts/download_sessions.py
```

**Best for:**
- Fetching latest session data from Vertex AI
- Scheduled data collection

---

### download_sessions_rest.py
**Purpose:** Download Vertex AI session data using REST API

**Usage:**
```bash
python scripts/download_sessions_rest.py
```

**Best for:**
- When SDK is unavailable
- Custom filtering and pagination

---

### analyze_sessions.py
**Purpose:** Analyze downloaded session data and generate statistics

**Usage:**
```bash
python scripts/analyze_sessions.py slack_sessions.json
```

**Output:**
- Session counts by user
- Event type distribution
- Tool usage statistics
- Date range analysis

**Best for:**
- Understanding usage patterns
- Identifying active users
- Tool adoption metrics

---

### filter_sessions.py
**Purpose:** Filter sessions by criteria (user, date, category)

**Usage:**
```bash
python scripts/filter_sessions.py slack_sessions.json --user U02G20T0B25 --output filtered.json
```

**Best for:**
- Extracting specific user conversations
- Time-based analysis
- Category filtering

---

## Production Scripts

### run_with_ddtrace.sh
**Purpose:** Run the agent with automatic Datadog instrumentation (recommended for production)

**Usage:**
```bash
./scripts/run_with_ddtrace.sh
```

**What it does:**
- Loads environment variables from `.env`
- Validates required Datadog configuration
- Sets up SSL certificate verification (macOS Python 3.13 fix)
- Disables manual LLMObs initialization (sets `DD_LLMOBS_MANUAL_INIT=0`)
- Runs `ddtrace-run python main_auto.py` for automatic instrumentation

**Best for:**
- Production deployments
- CI/CD pipelines
- Docker/Kubernetes containers
- When you want zero code changes

**Documentation:** [Datadog Command-Line Setup](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup)

---

### run_ddtrace_direct.sh
**Purpose:** Simplified version of `run_with_ddtrace.sh` with minimal validation

**Usage:**
```bash
./scripts/run_ddtrace_direct.sh
```

**What it does:**
- Loads `.env` variables
- Sets SSL certificate fix
- Disables manual init
- Runs `ddtrace-run` directly (no validation output)

**Best for:**
- Quick testing
- When you don't need verbose validation output

---

### run_agent.sh
**Purpose:** Run the agent using Google ADK CLI without Datadog tracing

**Usage:**
```bash
./scripts/run_agent.sh
```

**What it does:**
- Runs `uv run adk run src/agent`
- No Datadog instrumentation (unless manually configured)
- Simple ADK development mode

**Best for:**
- Local development without observability
- Quick testing of agent behavior
- When Datadog is not needed

---

## Test Scripts

### test_adk_cli.sh
**Purpose:** Automated test of the ADK agent with CLI input

**Usage:**
```bash
./scripts/test_adk_cli.sh
```

**What it does:**
- Activates Python virtual environment
- Sends test query: "What's my account status for user test_user_001?"
- Automatically exits after response
- Uses `adk run` command

**Output:**
- Agent response to test query
- Exit confirmation

**Best for:**
- Smoke testing after code changes
- Verifying agent is functional
- Quick integration tests

---

### test_ssl_thorough.sh
**Purpose:** Test for SSL certificate verification errors when using Datadog

**Usage:**
```bash
./scripts/test_ssl_thorough.sh
```

**What it does:**
- Runs `main.py` with automated input
- Captures all output to `/tmp/test_output.txt`
- Searches for SSL-related errors:
  - `SSLCertVerificationError`
  - `certificate verify failed`
  - Connection failures
- Reports pass/fail status

**Output:**
- ✅ Success if no SSL errors found
- ❌ Failure with error details if SSL issues detected

**Best for:**
- Verifying macOS Python 3.13 SSL fix
- Debugging Datadog connection issues
- Validating certifi integration

---

## Script Usage Patterns

### Development Workflow
```bash
# 1. Test agent is working (no tracing)
./scripts/run_agent.sh

# 2. Test with automated query
./scripts/test_adk_cli.sh

# 3. Run with full Datadog tracing
./scripts/run_with_ddtrace.sh
```

### Debugging Workflow
```bash
# 1. Check for SSL errors
./scripts/test_ssl_thorough.sh

# 2. Run with verbose tracing
DD_TRACE_DEBUG=true ./scripts/run_ddtrace_direct.sh
```

### Production Deployment
```bash
# Use the full validation script
./scripts/run_with_ddtrace.sh
```

## Environment Variables

All scripts expect a `.env` file in the project root with:

**Required for Datadog:**
```bash
DD_LLMOBS_ENABLED=1
DD_API_KEY=<your-key>
DD_SITE=datadoghq.eu
DD_LLMOBS_ML_APP=receipt-chaser-agent
DD_ENV=staging
DD_TRACE_ENABLED=0  # Required for agentless mode
```

**Required for Google ADK:**
```bash
GOOGLE_CLOUD_PROJECT=your-project
GOOGLE_CLOUD_LOCATION=europe-west3
GOOGLE_GENAI_USE_VERTEXAI=TRUE
```

See `.env.example` for full configuration template.

## Common Issues

### SSL Certificate Errors (macOS Python 3.13)
**Symptom:** `SSLCertVerificationError` when sending traces to Datadog

**Solution:** The `run_with_ddtrace.sh` and `run_ddtrace_direct.sh` scripts automatically set:
```bash
export SSL_CERT_FILE=$(uv run python -c "import certifi; print(certifi.where())")
export REQUESTS_CA_BUNDLE=$SSL_CERT_FILE
```

**Verify fix:** Run `./scripts/test_ssl_thorough.sh`

### Double LLMObs Initialization
**Symptom:** Warning about LLMObs already being enabled

**Solution:** The ddtrace scripts set `DD_LLMOBS_MANUAL_INIT=0` to prevent `src/agent/__init__.py` from initializing LLMObs manually when using `ddtrace-run`.

### Missing .env File
**Symptom:** `Error: .env file not found`

**Solution:**
```bash
cp .env.example .env
# Edit .env with your credentials
```

## Session Data Management Scripts

### download_sessions_rest.py
**Purpose:** Download session data from deployed Vertex AI Reasoning Engine with filtering

**Usage:**
```bash
# Download all sessions
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --output sessions.json \
  --verbose --stats

# Download only Slack sessions (recommended)
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --filter slack \
  --output slack_sessions.json \
  --stats

# Exclude empty playground sessions
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --exclude-empty \
  --output active_sessions.json
```

**What it does:**
- Uses Vertex AI REST API to download session data
- Categorizes sessions (playground/slack/api_test)
- Filters sessions by category or empty status
- Retrieves events for each session
- Exports to JSON with category labels
- Shows category breakdown statistics

**Parameters:**
- `--project`: Google Cloud project ID
- `--location`: GCP region (e.g., europe-west3)
- `--engine-id`: Reasoning Engine ID
- `--output`: Output JSON file path (default: sessions.json)
- `--filter`: Filter by category (playground, slack, api_test)
- `--exclude-empty`: Skip sessions with no events
- `--verbose`: Enable detailed logging
- `--stats`: Show summary statistics

**Session Categories:**
- **Playground** (52.8%): Empty UI sessions, 0 events
- **Slack** (41.5%): Real conversations, 334 events
- **API/Test** (5.7%): Direct API calls, 8 events

**Output:**
- JSON file with sessions and events
- Category labels for each session
- Session metadata (created time, user ID, Slack user, etc.)
- Events with user input, agent responses, tool calls

**Best for:**
- Downloading Slack conversation history (`--filter slack`)
- Excluding empty playground sessions (`--exclude-empty`)
- Analyzing production agent usage by category
- Backing up session data with filtering

**Requirements:**
- Google Cloud authentication (`gcloud auth application-default login`)
- IAM role: `roles/aiplatform.user` or higher

---

### analyze_sessions.py
**Purpose:** Analyze downloaded session data with category breakdowns

**Usage:**
```bash
# Analyze all sessions with category breakdown
python scripts/analyze_sessions.py sessions.json

# Analyze only Slack sessions
python scripts/analyze_sessions.py sessions.json --category slack

# Export conversations to text
python scripts/analyze_sessions.py sessions.json --export conversations.txt

# Analyze specific category and export
python scripts/analyze_sessions.py sessions.json \
  --category slack \
  --export slack_conversations.txt
```

**What it does:**
- Loads session data from JSON file
- Categorizes sessions (playground/slack/api_test)
- Analyzes conversation patterns by category
- Detects human vs automated messages
- Tracks Slack user activity
- Counts tool usage
- Calculates category-specific statistics
- Exports conversations to readable text format

**Parameters:**
- `input_file`: Path to JSON file with session data
- `--category`: Filter to specific category (playground, slack, api_test)
- `--export`: Export conversations to text file
- `--by-category`: Show detailed category breakdown

**Output:**
- Total sessions and events
- Category breakdown (playground/slack/api_test percentages)
- Slack user activity (sessions per user)
- Message type analysis (human vs automated)
- Date range of conversations
- Tool usage statistics
- Sample conversations

**Best for:**
- Understanding agent usage by category
- Tracking Slack user adoption
- Identifying human vs automated interactions
- Analyzing conversation flows
- Generating usage reports

---

### filter_sessions.py
**Purpose:** Filter existing session data by category

**Usage:**
```bash
# Filter to only Slack sessions
python scripts/filter_sessions.py sessions.json \
  --category slack \
  --output slack_sessions.json

# Exclude empty sessions
python scripts/filter_sessions.py sessions.json \
  --exclude-empty \
  --output active_sessions.json

# Generate detailed Slack report
python scripts/filter_sessions.py sessions.json \
  --category slack \
  --report slack_report.txt

# Show statistics without exporting
python scripts/filter_sessions.py sessions.json --category slack --stats
```

**What it does:**
- Loads previously downloaded session data
- Filters by category (playground/slack/api_test)
- Excludes empty sessions if requested
- Exports filtered subset to new JSON file
- Generates detailed category reports
- Shows Slack user breakdowns and message analysis

**Parameters:**
- `input_file`: Path to existing JSON session data
- `--category`: Filter to specific category (playground, slack, api_test)
- `--exclude-empty`: Skip sessions with no events
- `--output`: Export filtered sessions to JSON file
- `--report`: Generate detailed report to text file
- `--stats`: Print summary statistics to stdout

**Output:**
- Filtered JSON file with sessions
- Detailed category report including:
  - Session and event counts
  - Slack user activity breakdown
  - Organization distribution
  - Human vs automated message analysis
  - Date range
  - Sample sessions

**Best for:**
- Creating category-specific datasets
- Generating user activity reports
- Analyzing Slack adoption patterns
- Preparing data for training or analysis

---

### download_sessions.py
**Purpose:** Download sessions using Python SDK (experimental)

**Status:** Not working - Vertex AI Sessions API not yet available in Python SDK

**Note:** Use `download_sessions_rest.py` instead, which uses the REST API directly.

---

## Related Documentation

- [Datadog Setup Guide](../docs/DATADOG_SETUP.md)
- [ADR-002: Datadog Observability Architecture](../docs/adr/002-datadog-llm-observability-architecture.md)
- [Datadog Two Approaches Guide](../docs/specs/receipt-chaser-agent/datadog_two_approaches.md)
- [Project README](../README.md)

## Session Data Workflow

### Recommended Workflow for Session Analysis

1. **Download Slack sessions only** (recommended):
   ```bash
   python scripts/download_sessions_rest.py \
     --project vanta-staging \
     --location europe-west3 \
     --engine-id 4894251710672797696 \
     --filter slack \
     --output slack_sessions.json \
     --stats
   ```

2. **Analyze with category breakdown**:
   ```bash
   python scripts/analyze_sessions.py slack_sessions.json
   ```

3. **Export readable conversations**:
   ```bash
   python scripts/analyze_sessions.py slack_sessions.json \
     --export slack_conversations.txt
   ```

4. **Generate detailed report**:
   ```bash
   python scripts/filter_sessions.py slack_sessions.json \
     --report slack_report.txt
   ```

### Understanding Session Categories

The scripts automatically categorize sessions into three types:

**Playground Sessions (52.8%, 0 events)**
- Created when opening Vertex AI playground UI
- Always empty - no conversation data
- Identifier: `userId == "vais-query-reasoning-engine"`
- **Recommendation:** Filter these out with `--filter slack` or `--exclude-empty`

**Slack Sessions (41.5%, 334 events)**
- Real user conversations via Slack integration
- Contains both human messages and automated webhooks
- Identifiers: Has `slack_user_id` in `sessionState`
- **Recommendation:** Focus analysis on these sessions

**API/Test Sessions (5.7%, 8 events)**
- Direct API calls or development tests
- Small number of events
- May have `displayName` field
- **Recommendation:** Include if analyzing test coverage

### Message Type Detection

Within Slack sessions, messages are categorized as:

- **Human Messages (79.7%):** Natural language user interactions
- **Automated Messages (20.3%):** JSON webhook payloads from system

The scripts automatically detect and count these message types.

---

**Last Updated:** 2026-02-24
**Directory:** `/scripts`
