# Langfuse Ingestion Script

## Overview

`ingest_to_langfuse.py` ingests historical Slack conversation data from Vertex AI sessions into Langfuse for retroactive analysis and observability.

## Features

- Ingests Slack sessions from `slack_sessions.json` as Langfuse traces
- Maps session events to OpenTelemetry spans with correct timestamps
- Preserves user IDs, session IDs, and conversation metadata
- Supports dry-run mode for preview
- Batch processing with progress reporting
- Error handling and retry logic

## Requirements

- Python 3.8+
- Langfuse instance (local or cloud)
- OpenTelemetry packages (already installed in this project)
- Environment variables configured in `.env`

## Configuration

Add to `.env`:

```bash
# Langfuse Configuration
LANGFUSE_PUBLIC_KEY=pk-lf-your-public-key
LANGFUSE_SECRET_KEY=sk-lf-your-secret-key
LANGFUSE_BASE_URL=http://localhost:3000  # or https://cloud.langfuse.com
```

## Usage

### Dry-Run (Preview)

Preview what would be ingested without sending data:

```bash
python scripts/ingest_to_langfuse.py slack_sessions.json --dry-run --verbose
```

### Ingest Single Session (Testing)

Test ingestion with one session:

```bash
python scripts/ingest_to_langfuse.py slack_sessions.json \
  --session-id 4631508563808747520 \
  --verbose
```

### Ingest All Sessions

Ingest all 22 sessions:

```bash
python scripts/ingest_to_langfuse.py slack_sessions.json --verbose
```

### Add Custom Tags

```bash
python scripts/ingest_to_langfuse.py slack_sessions.json \
  --tags production feb-2026 \
  --verbose
```

## Data Mapping

### Session → Trace (Root Span)

```
Vertex AI Session → OpenTelemetry Root Span → Langfuse Trace
  - session_id → span trace_id
  - Slack user → user_id attribute
  - Session metadata → span attributes
  - Created time → span start_time
```

### Event → Span (Generation)

```
Session Event → OpenTelemetry Span → Langfuse Generation
  - User message → INPUT span
  - Agent response → LLM span
  - Function calls → embedded in attributes
  - Event timestamp → span start_time/end_time
```

## Output

After successful ingestion:

- **22 traces** (one per session)
- **~334 spans** (one per event)
- **Tags**: `slack`, `historical`, `vertex-ai` (plus custom tags)
- **User IDs**: 8 distinct Slack users
- **Date range**: 2026-01-27 to 2026-02-23

## Viewing Results

1. Open Langfuse dashboard:
   - Local: http://localhost:3000
   - Cloud: https://cloud.langfuse.com

2. Filter traces:
   - By tag: `slack`, `historical`, `vertex-ai`
   - By user: Slack user ID (e.g., `U02G20T0B25`)
   - By session: Session ID

3. Explore:
   - View conversation flow
   - Analyze tool usage
   - Check timestamps
   - Inspect metadata

## Troubleshooting

### Authentication Failed

**Error**: `401 Unauthorized`

**Solution**: Check `.env` file:
- Verify `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are correct
- Ensure no extra quotes or spaces
- Confirm `LANGFUSE_BASE_URL` matches your instance

### Invalid Input

**Error**: `400 Invalid request data`

**Solution**: This may be due to complex attributes. The script handles this by JSON-encoding complex data.

### Connection Refused

**Error**: Connection refused to localhost:3000

**Solution**: Start local Langfuse instance:

```bash
docker run -p 3000:3000 -p 5432:5432 langfuse/langfuse:latest
```

Or check if running:
```bash
curl http://localhost:3000/api/public/health
```

### No Data Appearing

1. Check flush completed successfully
2. Wait 30-60 seconds for batch processing
3. Refresh Langfuse dashboard
4. Check Langfuse logs for errors

## Implementation Notes

### OpenTelemetry Approach

This script uses OpenTelemetry OTLP exporter instead of the Langfuse Python SDK because:

1. **Custom Timestamps**: OpenTelemetry allows setting custom `start_time` and `end_time` for historical data
2. **Standard Format**: OTLP is the standard protocol Langfuse supports
3. **Automatic Instrumentation**: Compatible with existing OpenInference instrumentation

### Timestamp Handling

- All timestamps are preserved from original Vertex AI events
- Timestamps are converted to nanoseconds for OpenTelemetry
- Timezone-aware datetime objects ensure correct UTC handling
- End times are estimated from next event timestamp or same as start

### Limitations

1. **No Token Counts**: Historical data doesn't include token usage metrics
2. **No True Latency**: Latency is estimated from event gaps
3. **60-Day Window**: Langfuse optimizes for updates within 60 days
4. **Batch Size**: Large batches may timeout; use `--session-id` to test first

## Future Enhancements

- [ ] Add progress bar with `tqdm`
- [ ] Support dataset creation for evaluations
- [ ] Add quality scoring to generations
- [ ] Estimate token costs
- [ ] Support incremental updates
- [ ] Add sentiment analysis tags

## See Also

- [Langfuse Documentation](https://langfuse.com/docs)
- [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/)
- [OpenInference Semantic Conventions](https://github.com/Arize-ai/openinference)
