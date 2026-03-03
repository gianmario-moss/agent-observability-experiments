# Two Approaches for Datadog LLM Observability

**Date:** 2026-01-30
**Status:** ✅ Implemented and Tested

## Summary

Implemented two different approaches for running the Receipt Chaser Agent with Datadog LLM Observability, giving users flexibility based on their needs.

## The Two Approaches

### Option 1: ddtrace-run (Automatic Instrumentation)

**Command:** `./scripts/run_with_ddtrace.sh`

**How it works:**
- Uses Datadog's official `ddtrace-run` CLI tool
- Automatically instruments the application at runtime
- No changes to application code required
- Based on [official Datadog documentation](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup)

**Files:**
- `scripts/run_with_ddtrace.sh` - Bash script that runs ddtrace-run
- `main_auto.py` - Clean application code without tracing logic

**Best for:**
- ✅ Production deployments
- ✅ CI/CD pipelines
- ✅ Docker/Kubernetes containers
- ✅ When you want minimal code changes

**Configuration:**
```bash
# Environment variables in .env
DD_LLMOBS_ENABLED=1
DD_LLMOBS_ML_APP=receipt-chasing-agent-simulation
DD_LLMOBS_AGENTLESS_ENABLED=1
DD_API_KEY=your-api-key
DD_SITE=datadoghq.eu
DD_ENV=staging
DD_TRACE_ENABLED=0
```

**Command:**
```bash
uv run ddtrace-run python main_auto.py
```

### Option 2: Manual Instrumentation

**Command:** `python main.py`

**How it works:**
- Explicitly imports `ddtrace.llmobs.LLMObs`
- Manually wraps agent interactions with workflow spans
- Full control over what gets traced and annotated
- Custom metadata for each interaction

**Files:**
- `main.py` - Application code with explicit LLMObs calls

**Best for:**
- ✅ Development and debugging
- ✅ When you need custom metadata
- ✅ When auto-instrumentation doesn't capture everything
- ✅ When you want fine-grained control

**Code example:**
```python
from ddtrace.llmobs import LLMObs

# Wrap each agent interaction
with LLMObs.workflow(name="receipt-chaser-interaction"):
    LLMObs.annotate(
        input_data=user_input,
        metadata={"user_id": user_id, "session_id": session_id}
    )

    # Run agent...

    LLMObs.annotate(
        output_data=response,
        metadata={"response_length": len(response)}
    )
```

## Implementation Details

### Files Created/Modified

1. **`scripts/run_with_ddtrace.sh`** (New)
   - Bash script for running with ddtrace-run
   - Loads environment variables from .env
   - Validates configuration
   - Executes: `uv run ddtrace-run python main_auto.py`

2. **`main_auto.py`** (New)
   - Clean version of main.py without manual tracing
   - Relies on automatic instrumentation
   - Same functionality, cleaner code

3. **`main.py`** (Modified)
   - Added manual LLMObs workflow spans
   - Annotates input/output with metadata
   - Flushes data on exit

4. **`.env`** (Modified)
   - Added `DD_LLMOBS_AGENTLESS_ENABLED=1`
   - Already had other required variables

5. **`.env.example`** (Modified)
   - Added `DD_LLMOBS_AGENTLESS_ENABLED=1`
   - Updated with all required Datadog variables

6. **`src/observability/datadog_integration.py`** (Modified)
   - Reads `DD_LLMOBS_AGENTLESS_ENABLED` from environment
   - Defaults to True if not set
   - Added validation warning if DD_TRACE_ENABLED != 0

7. **`docs/DATADOG_SETUP.md`** (New)
   - Comprehensive guide explaining both approaches
   - Configuration details
   - Troubleshooting section
   - Comparison table

8. **`README.md`** (Modified)
   - Updated Usage section with both approaches
   - Links to Datadog Setup Guide

## Configuration Changes

### Environment Variables Added

```bash
DD_LLMOBS_AGENTLESS_ENABLED=1
```

This is the [official Datadog variable](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/) for enabling agentless mode.

### Why Both DD_LLMOBS_AGENTLESS_ENABLED and DD_TRACE_ENABLED?

- **DD_LLMOBS_AGENTLESS_ENABLED=1**: Tells LLMObs to send data directly to Datadog cloud
- **DD_TRACE_ENABLED=0**: Disables APM tracing (required for agentless mode)

Both are required according to [Datadog documentation](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/).

## Testing Results

### Test 1: ddtrace-run Approach

```bash
$ ./scripts/run_with_ddtrace.sh
Configuration:
  DD_LLMOBS_ENABLED: 1
  DD_LLMOBS_ML_APP: receipt-chasing-agent-simulation
  DD_LLMOBS_AGENTLESS_ENABLED: 1
  DD_SITE: datadoghq.eu
  DD_ENV: staging
  DD_TRACE_ENABLED: 0

Launching agent with ddtrace-run...
✓ Datadog LLM Observability enabled for app: receipt-chasing-agent-simulation
```

✅ **Success** - Agent runs with automatic instrumentation

### Test 2: Manual Tracing Approach

```bash
$ python main.py
✓ Datadog LLM Observability enabled for app: receipt-chasing-agent-simulation
  Site: datadoghq.eu
  Env: staging
  Agentless: True
  Integrations: True
```

✅ **Success** - Agent runs with manual instrumentation

### Test 3: Traces Sent to Datadog

```bash
$ echo "test" | DD_TRACE_DEBUG=true python main.py 2>&1 | grep "sent.*LLMObs"
sent 1 LLMObs span events to https://llmobs-intake.datadoghq.eu/api/v2/llmobs
```

✅ **Success** - Traces are being sent to Datadog

## Comparison Table

| Aspect | ddtrace-run (Auto) | Manual Tracing |
|--------|-------------------|----------------|
| **Setup Complexity** | Low (just run script) | Medium (code changes needed) |
| **Code Changes** | None required | Explicit LLMObs calls |
| **Instrumentation** | Automatic | Manual |
| **Control** | Limited | Full |
| **Metadata** | Standard | Custom |
| **Production Ready** | ✅ Yes | ✅ Yes |
| **Debugging** | Harder | Easier |
| **Container-Friendly** | ✅ Yes | ✅ Yes |
| **Recommended For** | Production | Development |

## Which Should You Use?

### Use ddtrace-run if:
- You're deploying to production
- You want the simplest setup
- You're using containers (Docker/K8s)
- You don't need custom metadata
- You want to follow Datadog's official pattern

### Use manual tracing if:
- You're developing locally
- You need custom metadata and annotations
- You want fine-grained control
- You're debugging instrumentation issues
- Auto-instrumentation isn't capturing everything you need

## Future Enhancements

Potential improvements:

1. **Hybrid Approach**: Use ddtrace-run + manual annotations for best of both
2. **Tool-Level Tracing**: Add LLMObs.tool() spans for each tool call
3. **Error Tracking**: Add LLMObs.annotate() calls in error handlers
4. **Custom Evaluations**: Implement Datadog evaluators for response quality
5. **Performance Metrics**: Add custom metrics for response time, token usage

## Documentation

Created comprehensive documentation:

- **[docs/DATADOG_SETUP.md](../DATADOG_SETUP.md)** - Main setup guide
- **[DATADOG_TRACING_GUIDE.md](../../DATADOG_TRACING_GUIDE.md)** - Troubleshooting guide
- **[README.md](../../../README.md)** - Updated with both approaches

## References

- [Datadog LLM Observability SDK Reference](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/)
- [Command-Line Setup Documentation](https://docs.datadoghq.com/llm_observability/instrumentation/sdk/#command-line-setup)
- [Automatic Instrumentation Guide](https://docs.datadoghq.com/llm_observability/instrumentation/auto_instrumentation/)
- [LLMObs Python API](https://ddtrace.readthedocs.io/en/stable/llmobs.html)

---

**Implementation:** 2026-01-30
**Status:** ✅ Complete and Tested
**Both Approaches:** Working and documented
