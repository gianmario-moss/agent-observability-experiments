# Phoenix Observability Setup Guide

## Overview

Phoenix is a local development observability tool from Arize that provides real-time tracing and debugging for LLM applications. This guide covers the setup and usage of Phoenix with the Receipt Chaser Agent.

## Why Phoenix?

- **Local Development**: No cloud dependencies, perfect for development
- **Real-Time UI**: See traces appear instantly as you develop
- **Zero Configuration**: Works out of the box with Docker
- **Free & Open Source**: No API keys or subscriptions needed
- **OpenTelemetry**: Uses OTLP standard protocol
- **Rich Debugging**: Deep insights into agent behavior

## Quick Start

### 1. Start Phoenix Server

**Using Docker (Recommended):**
```bash
docker run -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:latest
```

**Or install locally:**
```bash
pip install arize-phoenix
phoenix serve
```

### 2. Configure Environment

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

### 3. Run Your Agent

```bash
# Interactive mode
python main.py

# Or using ADK CLI
adk run src.agent

# Or using ADK Web UI
adk web --port 8000

# Or run the test script
python test_phoenix.py
```

### 4. View Traces

Open Phoenix UI at http://localhost:6006

## What Gets Traced

**Automatically captured:**
- ✅ Agent conversation turns
- ✅ LLM API calls (Gemini via Vertex AI)
- ✅ Tool executions with inputs/outputs
- ✅ Latency and performance metrics
- ✅ Token usage (when available)
- ✅ Error tracking and debugging info

## Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PHOENIX_ENABLED` | `0` | Enable/disable Phoenix (`1`/`0`, `true`/`false`, `yes`/`no`) |
| `PHOENIX_ENDPOINT` | `http://localhost:6006` | Phoenix server endpoint URL |
| `PHOENIX_PROJECT_NAME` | `receipt-chaser-agent` | Project name for traces |

### Important Notes

1. **Only One Provider**: Phoenix cannot be enabled simultaneously with Datadog or Langfuse. The application will raise an error if multiple providers are enabled.

2. **Port Requirements**: Phoenix requires two ports:
   - `6006`: Web UI
   - `4317`: OTLP endpoint for traces

3. **Docker Setup**: When running Phoenix in Docker, make sure both ports are exposed.

## Troubleshooting

### No traces appearing in Phoenix

**Solutions:**
1. Verify Phoenix is running at http://localhost:6006
2. Check `PHOENIX_ENABLED=1` in `.env`
3. Ensure `DD_LLMOBS_ENABLED=0` and `LANGFUSE_ENABLED=0`
4. Look for "✓ Phoenix observability enabled" message on startup
5. Check OTLP endpoint is accessible at http://localhost:4317

### Connection refused to Phoenix

**Solutions:**
1. Start Phoenix server:
   ```bash
   docker run -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:latest
   ```
2. Verify ports 6006 (UI) and 4317 (OTLP) are not blocked
3. Check Docker container is running: `docker ps`

### Getting "405 Method Not Allowed" errors

**Cause:** Phoenix server is not running or not accessible at the configured endpoint.

**Solution:**
1. Start Phoenix server (see above)
2. Verify endpoint in `.env` matches Phoenix server URL
3. Check firewall/network settings

### Want to switch to another provider

**Solution:**
```bash
# In .env - disable Phoenix and enable desired provider
PHOENIX_ENABLED=0
DD_LLMOBS_ENABLED=1  # For Datadog
# OR
LANGFUSE_ENABLED=1   # For Langfuse
```

### Getting conflict error on startup

**Error message:**
```
❌ Multiple observability providers enabled: Phoenix, Datadog.
Only ONE provider can be enabled at a time to avoid instrumentation conflicts.
```

**Solutions:**
1. Check `.env` file - only ONE provider should have `=1`
2. Verify all other providers are set to `=0`
3. Restart the application after changing settings

## Testing Phoenix Integration

Run the test script to verify Phoenix integration:

```bash
python test_phoenix.py
```

**Expected output:**
```
============================================================
Phoenix Observability Integration Test
============================================================

1. Importing receipt chaser agent (Phoenix will auto-initialize)...
✓ Phoenix observability enabled
  Endpoint: http://localhost:6006
  Project: receipt-chaser-agent
  Instrumentation: Google ADK (OpenInference)
✓ Agent imported: receipt_chaser

2. Testing agent interaction with Phoenix tracing...

User: Hello! I'm user_123. Can you give me a summary of my account?

Agent: [Response from agent...]

============================================================
✓ Test completed successfully!

Check Phoenix UI at http://localhost:6006 to see traces
============================================================
```

## Example Trace Structure

When viewing traces in Phoenix UI, you'll see:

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

## Implementation Details

### Files

- `src/observability/phoenix_integration.py` - Phoenix integration module
- `src/agent/__init__.py` - Provider initialization logic
- `test_phoenix.py` - Integration test script
- `.env` - Configuration

### Instrumentation

Phoenix integration uses:
- **phoenix.otel.register()** - Sets up OTLP exporter
- **GoogleADKInstrumentor** - Auto-instruments Google ADK
- **OpenInference** - Semantic conventions for LLM tracing

### Architecture

```
Your Agent
    ↓
Google ADK
    ↓
GoogleADKInstrumentor (OpenInference)
    ↓
OpenTelemetry Tracer
    ↓
OTLP Exporter
    ↓
Phoenix Server (localhost:6006)
```

## References

- [Phoenix Documentation](https://arize.com/docs/phoenix/)
- [Google ADK Tracing Guide](https://google.github.io/adk-docs/observability/phoenix/)
- [OpenInference Instrumentation](https://arize.com/docs/phoenix/integrations/python/google-adk/google-adk-tracing)
- [Phoenix GitHub](https://github.com/Arize-ai/phoenix)

## Next Steps

1. Start Phoenix server
2. Configure `.env` with Phoenix settings
3. Run your agent
4. Explore traces in Phoenix UI at http://localhost:6006
5. Debug and optimize your agent based on trace insights
