# Quick Start: Session Data Download

Download and analyze session data from your deployed Vertex AI Reasoning Engine.

## Prerequisites

1. **Google Cloud Authentication:**
```bash
gcloud auth application-default login
```

2. **Required IAM Role:**
- `roles/aiplatform.user` or higher

3. **Install Dependencies:**
```bash
pip install google-cloud-aiplatform requests
# or
uv pip install google-cloud-aiplatform requests
```

## Step 1: Download Sessions

Download all sessions from your reasoning engine:

```bash
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --output sessions.json \
  --verbose --stats
```

**Parameters:**
- `--project`: Your Google Cloud project ID
- `--location`: GCP region where reasoning engine is deployed
- `--engine-id`: Your reasoning engine ID
- `--output`: Output JSON file (default: sessions.json)
- `--verbose`: Show detailed progress
- `--stats`: Display summary statistics

**Output:**
```
============================================================
SESSION DATA SUMMARY
============================================================
Total Sessions: 53
Sessions with Events: 0
Total Events: 0

Date Range:
  Earliest: 2026-01-27T14:09:18.178404Z
  Latest: 2026-02-23T13:51:29.316210Z

User IDs:
  vais-query-reasoning-engine: 28 sessions
  76b92397-4f6c-4812-94fb-7bdb13e8e0fe: 8 sessions
  ...
============================================================

✅ Successfully downloaded session data to: sessions.json
```

## Step 2: Analyze Sessions

Analyze the downloaded data:

```bash
python scripts/analyze_sessions.py sessions.json
```

**With conversation export:**
```bash
python scripts/analyze_sessions.py sessions.json --export conversations.txt
```

**Output:**
```
======================================================================
SESSION DATA ANALYSIS
======================================================================

Overall Statistics:
  Total Sessions: 53
  Sessions with Events: 0
  Total Events: 0

Date Range:
  Earliest: 2026-01-27T14:09:18.178404Z
  Latest: 2026-02-23T13:51:29.316210Z

User IDs:
  vais-query-reasoning-engine: 28 sessions
  76b92397-4f6c-4812-94fb-7bdb13e8e0fe: 8 sessions
  ...
======================================================================
```

## Step 3: Inspect JSON Data

The downloaded JSON file contains:

```json
[
  {
    "session_id": "projects/.../sessions/4261931919387656192",
    "session_short_id": "4261931919387656192",
    "created_time": "2026-02-23T13:51:29.316210Z",
    "updated_time": "2026-02-23T13:51:29.421235Z",
    "metadata": {},
    "events": [],
    "raw_session": {
      "name": "projects/.../sessions/4261931919387656192",
      "createTime": "2026-02-23T13:51:29.316210Z",
      "updateTime": "2026-02-23T13:51:29.421235Z",
      "userId": "vais-query-reasoning-engine",
      "expireTime": "2027-02-23T13:51:29.289298Z"
    }
  }
]
```

## Finding Your Reasoning Engine ID

### Option 1: From Console UI
1. Go to [Vertex AI Agent Builder](https://console.cloud.google.com/vertex-ai/agent-builder)
2. Navigate to your deployed agent
3. Copy the Reasoning Engine ID from the URL or details page

### Option 2: Using gcloud CLI
```bash
gcloud ai reasoning-engines list \
  --project=vanta-staging \
  --location=europe-west3
```

### Option 3: From Resource Name
If you have the full resource name:
```
projects/174321067722/locations/europe-west3/reasoningEngines/4894251710672797696
```

The engine ID is: `4894251710672797696`

## Current Limitations

⚠️ **Important:** The Sessions API (v1beta1) currently returns:
- ✅ Session metadata (created time, user IDs, expiration)
- ❌ Conversation events (user queries, agent responses, tool calls)

All downloaded sessions will have `events: []` (empty array).

**Why?**
- The playground UI stores conversations differently
- Events API endpoint returns empty responses
- API is in beta and may not be fully implemented

**See:** [Session Data Findings](./SESSION_DATA_FINDINGS.md) for details and workarounds.

## Workarounds for Conversation Data

### 1. Local Development (Recommended)
Use observability tools during development:
```bash
# Run agent locally with Phoenix tracing
PHOENIX_ENABLED=1 adk run src.agent
```

Then view conversations at: http://localhost:6006

### 2. Custom Logging
Add conversation logging to your agent:
```python
def log_conversation(user_input, agent_response):
    # Save to Cloud Storage or BigQuery
    pass
```

### 3. Cloud Logging
Enable verbose logging in your reasoning engine deployment and query Cloud Logging for conversation data.

## Troubleshooting

### Authentication Error
```
Error: Could not authenticate with Google Cloud
```

**Solution:**
```bash
gcloud auth application-default login
```

### Permission Denied (403)
```
Warning: Permission denied. Check IAM roles for this account.
```

**Solution:**
Grant the required IAM role:
```bash
gcloud projects add-iam-policy-binding vanta-staging \
  --member="user:your-email@example.com" \
  --role="roles/aiplatform.user"
```

### Reasoning Engine Not Found (404)
```
Warning: Sessions endpoint not found.
```

**Solutions:**
- Verify the engine ID is correct
- Confirm the reasoning engine is deployed
- Check project and location are correct

## Next Steps

1. **Monitor API updates:** Check Vertex AI release notes for Sessions API improvements
2. **Use local observability:** Continue using Phoenix/Langfuse for development
3. **Implement custom logging:** Add conversation tracking if needed
4. **Request feature:** File feature request with Google Cloud Support

## References

- [Scripts README](../scripts/README.md)
- [Session Data Findings](./SESSION_DATA_FINDINGS.md)
- [Vertex AI Sessions API Docs](https://cloud.google.com/vertex-ai/docs/generative-ai/agent-builder/sessions)
- [ADK Sessions Guide](https://google.github.io/adk-docs/sessions/session/)

---

**Last Updated:** 2026-02-23
