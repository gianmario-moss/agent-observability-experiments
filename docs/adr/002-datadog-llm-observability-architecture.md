# ADR-002: Datadog LLM Observability Architecture

**Status:** Accepted
**Date:** 2026-02-02
**Deciders:** Development Team
**Technical Story:** Receipt Chaser Agent Observability Implementation

## Context

Building production-ready AI agents requires comprehensive observability to:
1. Monitor LLM interactions and token usage
2. Track tool calls and agent workflows
3. Debug conversation flows and errors
4. Measure performance and latency
5. Optimize costs and response times

The Receipt Chaser Agent, built on Google ADK and Gemini 2.5 Flash, needed an observability solution that could:
- Integrate seamlessly with Python-based ADK applications
- Support agentless deployment (no local agent required)
- Auto-instrument LLM frameworks like Google ADK
- Provide detailed traces of agent conversations and tool executions
- Work in containerized environments

### Initial Research

We evaluated several LLM observability platforms:

1. **Datadog LLM Observability** - Enterprise-grade APM vendor with LLM-specific features
2. **LangSmith** - LangChain's observability platform
3. **Weights & Biases** - ML experiment tracking with LLM support
4. **Custom OpenTelemetry** - Roll our own instrumentation
5. **No Observability** - Log-based debugging only

### Deployment Constraints

- No local Datadog Agent available (development environment)
- Need to work on macOS Python 3.13
- Containerized deployment planned (Docker/Kubernetes)
- Minimal code changes preferred
- Must support both development and production workflows

## Decision

**We decided to implement Datadog LLM Observability in agentless mode with dual instrumentation approaches (automatic ddtrace-run and manual SDK).**

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Receipt Chaser Agent                      │
│                    (Google ADK + Gemini)                     │
└────────────────────┬────────────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
    ┌────▼────┐            ┌─────▼─────┐
    │ Auto    │            │  Manual   │
    │ddtrace  │            │  LLMObs   │
    │-run     │            │   SDK     │
    └────┬────┘            └─────┬─────┘
         │                       │
         └───────────┬───────────┘
                     │
          ┌──────────▼──────────┐
          │ Datadog LLMObs SDK  │
          │   (ddtrace.llmobs)  │
          └──────────┬──────────┘
                     │
                     │ HTTPS (Agentless)
                     │
          ┌──────────▼──────────┐
          │ Datadog Cloud       │
          │ LLMObs Intake       │
          │ datadoghq.eu        │
          └─────────────────────┘
```

### Core Components

#### 1. DatadogObservability Wrapper Class
**Location:** `src/observability/datadog_integration.py`

**Purpose:** Environment-based configuration manager for Datadog LLMObs

**Key Features:**
- Reads configuration from environment variables
- Validates agentless mode requirements (DD_TRACE_ENABLED=0)
- Initializes LLMObs SDK with proper settings
- Provides helper methods for annotations and flushing
- Handles SSL certificate verification for macOS Python 3.13

**Architecture Decision:** Singleton-like initialization in `src/agent/__init__.py`

#### 2. Dual Instrumentation Approaches

##### Approach A: Automatic Instrumentation (ddtrace-run)
**Command:** `./scripts/run_with_ddtrace.sh`

**How it works:**
```bash
# Shell wrapper loads config and runs
uv run ddtrace-run python main_auto.py
```

**Pros:**
- Zero code changes to application
- Official Datadog pattern
- Production-ready
- Container-friendly
- Automatic framework detection

**Cons:**
- Less control over metadata
- Requires shell wrapper
- Debug output more verbose

**Best for:** Production deployments, CI/CD pipelines, Docker/K8s

##### Approach B: Manual Instrumentation (LLMObs SDK)
**Implementation:** `main.py`

**How it works:**
```python
from ddtrace.llmobs import LLMObs

# Wrap each conversation turn
with LLMObs.workflow(name="receipt-chaser-interaction"):
    LLMObs.annotate(
        input_data=user_input,
        metadata={
            "user_id": user_id,
            "session_id": session_id,
            "agent_name": root_agent.name
        }
    )

    # Run agent...

    LLMObs.annotate(
        output_data=full_response[:1000],
        metadata={"response_length": len(full_response)}
    )
```

**Pros:**
- Fine-grained control
- Custom metadata
- Easier debugging
- Direct API access

**Cons:**
- Code changes required
- Manual span management
- More verbose code

**Best for:** Development, debugging, custom analytics

#### 3. Configuration Layer

**Environment Variables (`.env`):**
```bash
# LLM Observability
DD_LLMOBS_ENABLED=1                    # Enable LLMObs
DD_LLMOBS_ML_APP=receipt-chaser-agent  # Application name
DD_LLMOBS_AGENTLESS_ENABLED=1          # Direct-to-cloud mode
DD_ENV=staging                          # Environment tag

# APM Tracing (MUST be disabled for agentless)
DD_TRACE_ENABLED=0                      # Disable APM traces

# Datadog Cloud
DD_API_KEY=<key>                        # API authentication
DD_SITE=datadoghq.eu                    # EU datacenter

# Manual Init Control
DD_LLMOBS_MANUAL_INIT=1                 # Enable manual init (0 for ddtrace-run)
```

**Critical Configuration:**
- `DD_TRACE_ENABLED=0` is REQUIRED (not optional) for agentless mode
- Prevents APM tracer from trying to connect to localhost:8126
- Documented in [Datadog LLM Observability SDK](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/)

#### 4. SSL Certificate Fix (macOS)

**Issue:** Python 3.13 on macOS doesn't trust system certificates by default

**Solution:** Use certifi's CA bundle
```python
import certifi
import os

os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
```

**Location:** `src/observability/datadog_integration.py:4-12`

**Rationale:** Enables HTTPS connections to Datadog without SSL errors

## Alternatives Considered

### Alternative 1: Agent-Based Datadog (Local Agent)

**Description:** Install Datadog Agent locally and use agent-based tracing

**Pros:**
- Full APM + LLMObs capabilities
- Local aggregation and batching
- Supports custom metrics
- Standard Datadog deployment

**Cons:**
- Requires Datadog Agent installation
- Local daemon management
- More complex setup
- Not suitable for simple dev environments
- Container overhead

**Decision:** Rejected - Agentless is simpler for development and sufficient for LLMObs-only needs

### Alternative 2: LangSmith

**Description:** Use LangChain's observability platform

**Pros:**
- Built for LLM applications
- Good debugging UI
- Free tier available

**Cons:**
- Requires LangChain adoption
- Not using LangChain framework
- Another vendor relationship
- Less enterprise features

**Decision:** Rejected - Not needed since using Google ADK, Datadog provides enterprise features

### Alternative 3: Custom OpenTelemetry

**Description:** Build custom tracing with OpenTelemetry SDK

**Pros:**
- Vendor-neutral
- Full control
- Standards-based

**Cons:**
- Significant development effort
- Manual instrumentation required
- No LLM-specific features out-of-box
- Maintenance burden

**Decision:** Rejected - Reinventing the wheel, Datadog provides auto-instrumentation

### Alternative 4: No Observability (Logs Only)

**Description:** Use print statements and log files

**Pros:**
- Zero setup
- Simple
- No external dependencies

**Cons:**
- No structured traces
- Hard to debug multi-turn conversations
- No token usage tracking
- No performance metrics
- Not production-ready

**Decision:** Rejected - Insufficient for production AI agent monitoring

### Alternative 5: Weights & Biases

**Description:** Use W&B for LLM experiment tracking

**Pros:**
- Excellent for ML experiments
- Good visualization
- Free tier

**Cons:**
- Research/experiment focus (not production monitoring)
- Manual instrumentation
- Different use case (training vs production)

**Decision:** Rejected - Not designed for production agent monitoring

## Implementation

### Agentless Architecture Components

#### 1. Initialization Flow

```python
# src/agent/__init__.py
from dotenv import load_dotenv
load_dotenv()

import os
if os.getenv("DD_LLMOBS_ENABLED") and os.getenv("DD_LLMOBS_MANUAL_INIT", "1") == "1":
    from src.observability.datadog_integration import DatadogObservability
    _datadog_obs = DatadogObservability()
```

**Key Design Decisions:**
- Initialize on module import (happens once per process)
- Check `DD_LLMOBS_MANUAL_INIT` to prevent double initialization with ddtrace-run
- Fail gracefully if configuration is invalid

#### 2. Automatic Instrumentation Flow

```bash
# scripts/run_with_ddtrace.sh
export DD_LLMOBS_MANUAL_INIT=0  # Prevent double init
uv run ddtrace-run python main_auto.py
```

**How ddtrace-run works:**
1. Loads environment configuration
2. Patches Python runtime and libraries
3. Auto-instruments Google ADK calls
4. Captures LLM requests/responses
5. Sends traces to Datadog cloud

**What gets traced automatically:**
- LLM API calls (Gemini via Vertex AI)
- Agent conversation turns
- Tool calls and responses
- Token usage and costs
- Latency metrics

#### 3. Manual Instrumentation Flow

```python
# main.py
if LLMOBS_ENABLED:
    workflow_span = LLMObs.workflow(name="receipt-chaser-interaction")
    workflow_span.__enter__()
    LLMObs.annotate(input_data=user_input, metadata={...})

try:
    # Run agent interaction
    async for event in runner.run_async(...):
        # Process events
        pass

    if LLMOBS_ENABLED:
        LLMObs.annotate(output_data=full_response, metadata={...})
finally:
    if LLMOBS_ENABLED:
        workflow_span.__exit__(None, None, None)
        LLMObs.flush()
```

**What gets traced manually:**
- Workflow spans (user interactions)
- Custom metadata (user_id, session_id)
- Input/output data
- Response length metrics
- Any custom annotations

### Configuration Validation

**Validation in DatadogObservability:**
```python
if self.agentless_enabled and os.getenv('DD_TRACE_ENABLED') != '0':
    print("⚠ Warning: DD_TRACE_ENABLED should be set to 0 when using agentless LLMObs")
    print("  See: https://docs.datadoghq.com/llm_observability/instrumentation/sdk/")
```

**Rationale:** Prevent common misconfiguration (forgetting DD_TRACE_ENABLED=0)

### Data Flow

```
User Input
    ↓
Agent (Google ADK)
    ↓
LLM Call (Gemini 2.5 Flash via Vertex AI)
    ↓
Tool Execution (get_account_summary, etc.)
    ↓
LLM Response
    ↓
[Instrumentation Layer]
    ├── Auto: ddtrace runtime patching
    └── Manual: LLMObs.workflow() calls
    ↓
Datadog LLMObs SDK
    ↓
HTTPS POST to llmobs-intake.datadoghq.eu
    ↓
Datadog Cloud (EU)
    ↓
LLM Observability Dashboard
```

## Consequences

### Positive

1. **Zero Infrastructure:** No Datadog Agent installation required
2. **Dual Approaches:** Flexibility for dev (manual) and prod (auto)
3. **Auto-Instrumentation:** ddtrace-run captures everything automatically
4. **Production-Ready:** Agentless mode designed for cloud deployments
5. **Container-Friendly:** No daemon/sidecar needed
6. **Development-Friendly:** Manual mode enables custom debugging
7. **Vendor Confidence:** Datadog is established enterprise vendor
8. **LLM-Specific:** Purpose-built for LLM application observability
9. **macOS Compatible:** SSL fix enables Python 3.13 support
10. **Cost Transparency:** Token usage and cost tracking built-in

### Negative

1. **Vendor Lock-In:** Tied to Datadog platform
2. **Cost:** Datadog pricing can be significant at scale
3. **Configuration Complexity:** Two environment variables (DD_TRACE_ENABLED=0, DD_LLMOBS_AGENTLESS_ENABLED=1) required
4. **Double Init Risk:** Must manage DD_LLMOBS_MANUAL_INIT to prevent conflicts
5. **Limited Offline:** No local caching if Datadog unavailable
6. **SSL Workaround:** macOS requires certifi fix (Python 3.13 issue)
7. **Documentation Gaps:** Some agentless behaviors poorly documented

### Neutral

1. **Two Approaches:** Adds flexibility but also choice complexity
2. **API Key Management:** Need to secure DD_API_KEY (standard practice)
3. **Network Dependency:** Requires internet connectivity (expected for cloud service)
4. **Learning Curve:** Team needs to learn Datadog LLMObs UI and concepts

## Compliance

### Requirements Met

- ✅ LLM interaction tracing
- ✅ Tool call monitoring
- ✅ Token usage tracking
- ✅ Performance metrics
- ✅ Error tracking
- ✅ Development and production workflows
- ✅ No local agent requirement
- ✅ Container deployment support

### Security Considerations

1. **API Key Protection:**
   - Store in `.env` (gitignored)
   - Use environment variables in production
   - Rotate keys periodically

2. **Data Privacy:**
   - LLM inputs/outputs sent to Datadog cloud
   - Review Datadog data processing agreement
   - Consider PII scrubbing for sensitive data

3. **Network Security:**
   - HTTPS only (TLS encryption)
   - SSL certificate validation (via certifi)
   - EU datacenter (GDPR compliance)

### Operational Checklist

- ✅ `.env` contains required variables
- ✅ `.env.example` documents configuration
- ✅ `DD_TRACE_ENABLED=0` set for agentless mode
- ✅ SSL certificates configured for macOS
- ✅ Both instrumentation approaches tested
- ✅ Validation warnings implemented
- ✅ Documentation created

## Monitoring

### Success Metrics

1. **Trace Coverage:** % of agent interactions traced
2. **Trace Delivery:** % of traces successfully sent to Datadog
3. **Instrumentation Overhead:** Latency added by tracing
4. **Error Rate:** Failed trace submissions
5. **Developer Adoption:** Usage of manual vs auto instrumentation

### Current Status

- ✅ Agentless mode working on macOS Python 3.13
- ✅ Both instrumentation approaches functional
- ✅ SSL certificate verification resolved
- ✅ Traces successfully sent to Datadog EU
- ✅ No connection errors (localhost:8126 issue fixed)
- ✅ Configuration validation working
- ✅ Documentation complete

### Datadog Dashboard Setup

**To verify traces:**
1. Navigate to [Datadog EU](https://datadoghq.eu)
2. Go to: LLM Observability → Applications
3. Select: `receipt-chaser-agent`
4. View:
   - Agent conversation traces
   - LLM API calls (Gemini 2.5 Flash)
   - Tool executions
   - Token usage and costs
   - Latency distributions
   - Error rates

## References

### Datadog Documentation
- [LLM Observability SDK Reference](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/)
- [Command-Line Setup (ddtrace-run)](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup)
- [Automatic Instrumentation](https://docs.datadoghq.com/llm_observability/instrumentation/auto_instrumentation/)
- [Python Configuration Reference](https://docs.datadoghq.com/tracing/trace_collection/library_config/python/)
- [LLMObs Python API](https://ddtrace.readthedocs.io/en/stable/llmobs.html)

### Project Documentation
- [Datadog Agentless Implementation](../specs/receipt-chaser-agent/datadog_agentless_implementation.md)
- [Two Approaches Guide](../specs/receipt-chaser-agent/datadog_two_approaches.md)
- [ADR-001: Google ADK Migration](001-google-adk-migration.md)
- [Receipt Chaser Plan](../specs/receipt-chaser-agent/plan.md)

### External Resources
- [certifi - SSL Certificates for Python](https://github.com/certifi/python-certifi)
- [ddtrace - Datadog Python Tracing](https://github.com/DataDog/dd-trace-py)

## Notes

### Key Learnings

1. **DD_TRACE_ENABLED=0 is Required:** Not a workaround, it's the documented pattern for agentless LLMObs
2. **Agentless vs Agent-Based:** Different modes for different use cases (dev vs full APM)
3. **Double Initialization:** Carefully manage manual init vs ddtrace-run auto-init
4. **SSL on macOS:** Python 3.13 requires certifi CA bundle
5. **Auto-Instrumentation Works:** ddtrace-run successfully captures Google ADK interactions

### Trade-offs Made

1. **Chose Simplicity over Control:** Agentless mode is simpler than running local agent
2. **Dual Approaches:** More complexity but better flexibility
3. **Datadog Vendor Lock-In:** Accepted for enterprise features and reliability
4. **Configuration over Code:** Used environment variables instead of code-based config

### Future Considerations

1. **Hybrid Approach:** Combine ddtrace-run auto-instrumentation with manual annotations
2. **Custom Evaluators:** Implement Datadog evaluators for response quality scoring
3. **Cost Optimization:** Monitor token usage and optimize prompts
4. **PII Scrubbing:** Add data sanitization before sending to Datadog
5. **Multi-Environment:** Set up separate apps for dev/staging/prod
6. **Alert Configuration:** Create Datadog monitors for errors and latency
7. **Agent Migration:** Consider local Datadog Agent if APM tracing needed later

### Known Limitations

1. **macOS SSL Fix:** Requires certifi (Python 3.13 issue, may be fixed in future versions)
2. **Manual Init Flag:** Requires DD_LLMOBS_MANUAL_INIT coordination between approaches
3. **Output Truncation:** Manual approach truncates output to 1000 chars (configurable)
4. **Network Dependency:** No offline mode (traces lost if Datadog unreachable)

### Testing Performed

- ✅ Environment variable loading
- ✅ Agent import without errors
- ✅ Interactive agent conversation
- ✅ Tool call execution
- ✅ ddtrace-run automatic instrumentation
- ✅ Manual LLMObs SDK instrumentation
- ✅ Trace delivery to Datadog cloud
- ✅ SSL certificate verification
- ✅ Configuration validation warnings

---

**Document Control:**
- ADR Number: 002
- Status: Accepted
- Date: 2026-02-02
- Supersedes: None
- Superseded By: None
- Related: ADR-001 (Google ADK Migration)
