# Plan: Export Telemetry Data to Google Cloud Logging

**Date:** 2026-03-04
**Status:** Proposed
**Author:** Claude Code

## Overview

Add capability to export Vertex AI agent telemetry data (sessions, events, metrics) to Google Cloud Logging for centralized log analytics, querying, and long-term storage.

**Target Service:** Google Cloud Logging (https://cloud.google.com/logging)
**Data Source:** Vertex AI Reasoning Engine telemetry (sessions + events)
**Integration Pattern:** Follow existing export patterns (JSONExporter, WarehouseExporter)

## Context

### Current State

The telemetry analyzer currently supports:
- **Data ingestion**: Vertex AI REST API → Session/Event models
- **Analysis**: Usage, quality, performance, content metrics
- **Export formats**:
  - JSON metrics export (`JSONExporter`)
  - Warehouse fact tables (`WarehouseExporter`) - CSV, JSONL, Parquet
  - Jupyter notebooks (`NotebookGenerator`)

### Target Architecture

```
Vertex AI API
     ↓
VertexAIClient (fetch sessions/events)
     ↓
Session/Event Models (Pydantic)
     ↓
Metrics Calculators (usage, quality, performance)
     ↓
[NEW] CloudLoggingExporter
     ↓
Google Cloud Logging API
     ↓
Cloud Logging (Log Analytics)
```

### Why Google Cloud Logging?

1. **Native GCP integration** - Already using Vertex AI, natural fit
2. **Log Explorer UI** - Powerful query language for ad-hoc analysis
3. **Long-term retention** - Centralized storage with configurable retention
4. **Alerting** - Create log-based metrics and alerts
5. **BigQuery integration** - Export logs to BigQuery for SQL analysis
6. **Cost-effective** - More economical than Datadog for high-volume logs

## Design Decisions

### 1. Log Structure

Export telemetry as **structured logs** using Cloud Logging's JSON payload format:

**Session-level logs** (one log entry per session):
```json
{
  "severity": "INFO",
  "logName": "projects/vanta-staging/logs/vertex-ai-telemetry-sessions",
  "resource": {
    "type": "generic_task",
    "labels": {
      "project_id": "vanta-staging",
      "location": "europe-west3",
      "agent_id": "4894251710672797696"
    }
  },
  "jsonPayload": {
    "session_id": "1040873023399264256",
    "session_short_id": "1040873023399264256",
    "created_at": "2026-02-27T10:15:30Z",
    "category": "slack",
    "user_id": "76b92397-4f6c-4812-94fb-7bdb13e8e0fe",
    "organisation_id": "vanta",
    "slack_user_id": "U07PTB8HCTV",
    "metrics": {
      "event_count": 15,
      "user_message_count": 5,
      "agent_message_count": 10,
      "tool_call_count": 8,
      "duration_seconds": 45.2,
      "mean_response_time_seconds": 0.15,
      "total_tokens": 450,
      "estimated_cost_usd": 0.00015,
      "has_errors": false,
      "error_count": 0,
      "completion_status": "completed"
    }
  },
  "timestamp": "2026-02-27T10:15:30Z",
  "labels": {
    "category": "slack",
    "environment": "staging",
    "agent_name": "receipt-chaser"
  }
}
```

**Event-level logs** (optional, one log entry per event):
```json
{
  "severity": "INFO",
  "logName": "projects/vanta-staging/logs/vertex-ai-telemetry-events",
  "resource": {...},
  "jsonPayload": {
    "event_id": "evt_12345",
    "session_id": "1040873023399264256",
    "timestamp": "2026-02-27T10:15:32Z",
    "author": "user",
    "is_user_message": true,
    "text": "Hey, remind me about missing receipts",
    "function_call_count": 0,
    "text_length": 35,
    "response_time_seconds": 0.14
  },
  "timestamp": "2026-02-27T10:15:32Z",
  "labels": {
    "category": "slack",
    "message_type": "user"
  }
}
```

**Tool call logs** (optional, one log entry per tool execution):
```json
{
  "severity": "INFO",
  "logName": "projects/vanta-staging/logs/vertex-ai-telemetry-tools",
  "jsonPayload": {
    "tool_call_id": "evt_12345_0",
    "tool_name": "format_expense_url",
    "session_id": "1040873023399264256",
    "event_id": "evt_12345",
    "timestamp": "2026-02-27T10:15:33Z",
    "has_result": true,
    "argument_count": 2
  }
}
```

### 2. Batching Strategy

Use **batch write** API to optimize performance:
- Group log entries in batches of 100-1000
- Write batch per log type (sessions, events, tools)
- Handles rate limits and retries

### 3. Error Logs

Sessions with errors get `severity: "WARNING"`:
```json
{
  "severity": "WARNING",
  "logName": "projects/.../vertex-ai-telemetry-sessions",
  "jsonPayload": {
    "session_id": "...",
    "has_errors": true,
    "error_count": 2,
    "error_messages": ["I cannot generate links...", "..."]
  }
}
```

### 4. Configuration

Add CLI flags to control export behavior:
```bash
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-01 \
  --end-date 2026-02-28 \
  --category slack \
  --export-cloud-logging \              # Enable Cloud Logging export
  --log-level session \                 # Options: session, event, tool, all
  --log-name-prefix vertex-ai-telemetry # Log name prefix
  --batch-size 500                      # Entries per batch
```

Environment variables (optional override):
```bash
GCP_LOGGING_ENABLED=1
GCP_LOGGING_PROJECT_ID=vanta-staging  # Defaults to --project-id
GCP_LOGGING_LOG_LEVEL=session
```

## Implementation Plan

### Phase 1: Create Cloud Logging Exporter

**File:** `src/telemetry_analyzer/reporting/cloud_logging_exporter.py`

**Components:**

1. **CloudLoggingExporter class**
   - Constructor: project_id, log_name_prefix, batch_size, log_level
   - Method: `export(sessions, config)` → writes logs to Cloud Logging
   - Method: `_write_session_logs(sessions)` → batch write session entries
   - Method: `_write_event_logs(sessions)` → batch write event entries
   - Method: `_write_tool_logs(sessions)` → batch write tool entries
   - Method: `_create_log_entry(payload, severity, timestamp)` → create entry
   - Method: `_batch_write(log_name, entries)` → batch API call

2. **Dependencies**
   - `google-cloud-logging` SDK
   - Reuse `google-auth` (already installed)
   - Use existing Session/Event models

3. **Error Handling**
   - Graceful degradation if Cloud Logging unavailable
   - Retry logic with exponential backoff
   - Log export errors to stderr

**Data transformations:**
- Convert Session → session log payload (reuse WarehouseExporter patterns)
- Convert Event → event log payload
- Convert FunctionCall → tool log payload
- Map severity: ERROR (errors) / WARNING (has errors) / INFO (normal)

### Phase 2: Update CLI

**File:** `src/telemetry_analyzer/cli.py`

**Changes:**

1. Add CLI options (in `analyze` command):
   ```python
   @click.option("--export-cloud-logging", is_flag=True, help="Export to Google Cloud Logging")
   @click.option("--log-level", type=click.Choice(["session", "event", "tool", "all"]), default="session")
   @click.option("--log-name-prefix", default="vertex-ai-telemetry")
   @click.option("--batch-size", type=int, default=500)
   ```

2. Update `analyze()` function:
   ```python
   # After metrics calculation, before notebook generation
   if export_cloud_logging:
       click.echo("Exporting to Google Cloud Logging...")
       from .reporting.cloud_logging_exporter import CloudLoggingExporter

       exporter = CloudLoggingExporter(
           project_id=config.project_id,
           log_name_prefix=log_name_prefix,
           batch_size=batch_size,
           log_level=log_level,
       )

       logs_written = exporter.export(sessions, config=config_dict)
       click.echo(f"  Wrote {logs_written} log entries to Cloud Logging")
   ```

3. Update success summary to show Cloud Logging export

### Phase 3: Update Dependencies

**File:** `telemetry-analyzer/telemetry-analyzer/pyproject.toml`

**Changes:**

Add to dependencies:
```toml
dependencies = [
    # ... existing ...
    "google-cloud-logging>=3.5.0",
]
```

Install:
```bash
cd telemetry-analyzer/telemetry-analyzer
uv pip install google-cloud-logging
```

### Phase 4: Update Configuration Model

**File:** `src/telemetry_analyzer/config.py`

**Changes:**

Add fields to `AnalysisConfig`:
```python
@dataclass
class AnalysisConfig:
    # ... existing fields ...

    # Cloud Logging export
    export_cloud_logging: bool = False
    log_level: str = "session"  # session, event, tool, all
    log_name_prefix: str = "vertex-ai-telemetry"
    logging_batch_size: int = 500
```

### Phase 5: Documentation

**Files to update:**

1. **README.md** (telemetry-analyzer package)
   - Add Cloud Logging export section
   - Show example CLI usage
   - Document log structure

2. **TELEMETRY_ANALYZER_IMPLEMENTATION.md**
   - Update feature list to include Cloud Logging
   - Add implementation notes

3. **docs/specs/telemetry-analyzer/plan.md** (if exists)
   - Add Cloud Logging exporter to architecture

## Critical Files to Modify

### New Files
1. `src/telemetry_analyzer/reporting/cloud_logging_exporter.py` - Main exporter

### Modified Files
1. `src/telemetry_analyzer/cli.py` - Add CLI options
2. `src/telemetry_analyzer/config.py` - Add config fields
3. `telemetry-analyzer/telemetry-analyzer/pyproject.toml` - Add dependency
4. `telemetry-analyzer/telemetry-analyzer/README.md` - Documentation
5. `TELEMETRY_ANALYZER_IMPLEMENTATION.md` - Update status

## Example Usage

### Basic export (session-level logs only)
```bash
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-01 \
  --end-date 2026-02-28 \
  --category slack \
  --export-cloud-logging
```

### Export all log levels
```bash
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-01 \
  --end-date 2026-02-28 \
  --category slack \
  --export-cloud-logging \
  --log-level all \
  --batch-size 1000
```

### Query logs in Cloud Console

**Find error sessions:**
```sql
resource.type="generic_task"
jsonPayload.has_errors=true
logName="projects/vanta-staging/logs/vertex-ai-telemetry-sessions"
```

**Tool usage analysis:**
```sql
logName="projects/vanta-staging/logs/vertex-ai-telemetry-tools"
jsonPayload.tool_name="format_expense_url"
timestamp >= "2026-02-01"
```

**High-latency sessions:**
```sql
logName="projects/vanta-staging/logs/vertex-ai-telemetry-sessions"
jsonPayload.metrics.mean_response_time_seconds > 0.5
```

## Verification Plan

### Unit Tests
1. Test CloudLoggingExporter class
2. Test log entry creation
3. Test batch writing (mock google-cloud-logging)

### Integration Tests
1. Export real sessions to Cloud Logging
2. Verify logs appear in Log Explorer
3. Query logs using example queries
4. Test all log levels (session, event, tool, all)

### Manual Testing
```bash
# 1. Export test data
cd telemetry-analyzer/telemetry-analyzer
telemetry-analyze analyze \
  --project-id vanta-staging \
  --location europe-west3 \
  --agent-id 4894251710672797696 \
  --start-date 2026-02-27 \
  --end-date 2026-02-28 \
  --category slack \
  --export-cloud-logging \
  --log-level all \
  --verbose

# 2. Open Cloud Console
# https://console.cloud.google.com/logs/query?project=vanta-staging

# 3. Run queries
logName="projects/vanta-staging/logs/vertex-ai-telemetry-sessions"
severity >= "WARNING"  # Find sessions with errors
```

## Alternative Approaches Considered

### Alternative 1: BigQuery Direct Export
**Approach:** Write directly to BigQuery tables instead of Cloud Logging

**Pros:**
- Optimized for analytics (SQL queries)
- Better cost for large volumes
- Faster complex queries

**Cons:**
- Requires schema management
- Less real-time than Cloud Logging
- Separate system from other logs
- No log-based alerting

**Decision:** Rejected - Cloud Logging provides better integration with GCP logging ecosystem and supports log-based metrics/alerts

### Alternative 2: Cloud Pub/Sub + Dataflow
**Approach:** Publish events to Pub/Sub, process with Dataflow, write to BigQuery

**Pros:**
- Highly scalable
- Real-time processing
- Flexible transformations

**Cons:**
- Much more complex
- Higher cost
- Over-engineered for current needs
- Multiple services to manage

**Decision:** Rejected - Too complex for current requirements

### Alternative 3: Local Files + Cloud Logging Agent
**Approach:** Write JSON files locally, use Cloud Logging Agent to tail and upload

**Pros:**
- Decoupled export
- Standard log collection pattern

**Cons:**
- Requires agent installation
- More moving parts
- Not suitable for CLI tool
- Delayed upload

**Decision:** Rejected - Not suitable for CLI tool architecture

### Alternative 4: OpenTelemetry Logging
**Approach:** Use OpenTelemetry SDK to export logs

**Pros:**
- Vendor-neutral
- Supports multiple backends
- Standards-based

**Cons:**
- Extra abstraction layer
- More complex setup
- Overkill for single backend
- Limited GCP-specific features

**Decision:** Rejected - Direct Cloud Logging SDK is simpler for GCP-only export

## Future Enhancements

1. **Log-based metrics:** Create Cloud Monitoring metrics from logs
2. **Alerting:** Set up alerts on error rates, latency spikes
3. **BigQuery sink:** Auto-export logs to BigQuery for long-term analytics
4. **Log sampling:** Add sampling for high-volume production workloads
5. **Custom log names:** Support configurable log name templates
6. **Dry-run mode:** Preview logs without writing to Cloud Logging
7. **Async export:** Use async/await for faster batch writes
8. **Log correlation:** Add trace IDs to correlate with Datadog traces

## Rollout Plan

1. ✅ **Design review** - Get approval on log structure
2. 🔨 **Implement CloudLoggingExporter** - Core exporter class
3. 🔨 **Update CLI** - Add export flags
4. 🔨 **Add dependencies** - Install google-cloud-logging
5. 🔨 **Update config** - Add config fields
6. ✅ **Test manually** - Verify logs in Cloud Console
7. 📝 **Document** - Update README and guides
8. 🚀 **Release** - Publish new version

## Success Criteria

- ✅ Sessions exported to Cloud Logging as structured logs
- ✅ Logs queryable in Log Explorer with example queries
- ✅ Support for session-level, event-level, and tool-level logs
- ✅ Batch API for efficient writes (100+ sessions/second)
- ✅ Graceful error handling (no crash on export failure)
- ✅ Clear documentation with usage examples
- ✅ CLI integration with flags and environment variables

## Summary

This plan adds Google Cloud Logging export to the telemetry analyzer, enabling centralized log analytics for Vertex AI agent telemetry. The implementation follows existing export patterns (WarehouseExporter, JSONExporter), uses the official Cloud Logging SDK, and provides flexible export options via CLI flags.

**Key benefits:**
- Native GCP integration
- Powerful query capabilities
- Log-based alerting
- Long-term retention
- BigQuery integration path

**Implementation effort:** ~4-6 hours
- CloudLoggingExporter: 2-3 hours
- CLI integration: 1 hour
- Testing & documentation: 1-2 hours