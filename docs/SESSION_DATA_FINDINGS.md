# Vertex AI Sessions API - Findings

**Date:** 2026-02-23
**Reasoning Engine:** `projects/174321067722/locations/europe-west3/reasoningEngines/4894251710672797696`

## Summary

Successfully implemented scripts to download session data from Vertex AI Reasoning Engine using the REST API. However, discovered that while sessions exist, they contain no events/conversation data.

## Implementation Status

✅ **Working:**
- REST API client for downloading sessions (`download_sessions_rest.py`)
- Session metadata retrieval (created time, user IDs, etc.)
- JSON export functionality
- Session analysis tools (`analyze_sessions.py`)

❌ **Not Working:**
- Python SDK for Sessions API (not yet implemented in `google-cloud-aiplatform`)
- Event retrieval (all sessions have 0 events)

## API Details

### Endpoint Structure

**List Sessions:**
```
GET https://europe-west3-aiplatform.googleapis.com/v1beta1/projects/{project_id}/locations/{location}/reasoningEngines/{engine_id}/sessions
```

**List Session Events:**
```
GET https://europe-west3-aiplatform.googleapis.com/v1beta1/{session_name}/events
```

### Session Object Structure

```json
{
  "name": "projects/174321067722/locations/europe-west3/reasoningEngines/4894251710672797696/sessions/4261931919387656192",
  "createTime": "2026-02-23T13:51:29.316210Z",
  "updateTime": "2026-02-23T13:51:29.421235Z",
  "userId": "vais-query-reasoning-engine",
  "expireTime": "2027-02-23T13:51:29.289298Z"
}
```

### Current Results

- **Total Sessions Found:** 53
- **Sessions with Events:** 22 (updated after proper analysis)
- **Total Events:** 342
- **Date Range:** 2026-01-27 to 2026-02-23
- **User IDs:**
  - `vais-query-reasoning-engine`: 28 sessions (playground sessions)
  - Various UUIDs: 25 sessions (API/SDK calls and Slack sessions)

## Session Categorization

After successful data retrieval, sessions can be categorized into three distinct types based on metadata:

### Category Types

#### 1. Playground Sessions (28 sessions, 0 events)
**Identifier:** `userId == "vais-query-reasoning-engine"`

These sessions are created when opening the Vertex AI playground UI but contain no conversation events. They appear to be UI session initialization artifacts.

**Characteristics:**
- Always empty (no events)
- No `sessionState` field
- Created when playground UI is accessed
- Not useful for conversation analysis

**Example:**
```json
{
  "userId": "vais-query-reasoning-engine",
  "sessionState": null,
  "events": []
}
```

#### 2. Slack Sessions (22 sessions, 334 events)
**Identifiers:**
- Has `sessionState.slack_user_id` field
- Has `sessionState.organisation_id` field
- `userId` is a UUID (not "vais-query-reasoning-engine")

These are real user conversations via the Slack integration. They contain both human messages and automated webhook messages.

**Characteristics:**
- Contains conversation events
- Mix of human and automated messages
- Tied to specific Slack users and organizations
- Most valuable for conversation analysis

**Slack Users Found:**
- U07PTB8HCTV: 8 sessions
- ABC12345: 5 sessions
- U02G20T0B25: 3 sessions
- U0A8TV408SJ: 2 sessions
- Others: 4 sessions

**Example:**
```json
{
  "userId": "76b92397-4f6c-4812-94fb-7bdb13e8e0fe",
  "sessionState": {
    "slack_user_id": "U02G20T0B25",
    "organisation_id": "e64e1506-eab7-4817-a80a-791c905c0a53"
  },
  "events": [...]
}
```

#### 3. Direct API/Test Sessions (3 sessions, 8 events)
**Identifiers:**
- Has `organisation_id` but NO `slack_user_id`
- May have `displayName` field
- Often test or development sessions

**Characteristics:**
- Small number of events
- May be named (e.g., "Anton's test session")
- Direct API calls or test runs
- Not from Slack integration

**Example:**
```json
{
  "userId": "00000000-0000-0000-0000-000000000000",
  "displayName": "Anton's test session",
  "sessionState": {
    "organisation_id": "00000000-0000-0000-0000-000000000000"
  },
  "events": [...]
}
```

### Message Types

Within Slack sessions, messages can be categorized as:

**Human Messages (110 messages, 79.7%):**
- Natural language: "wazzup robot", "What receipts are missing?"
- User questions and commands
- Conversational interactions

**Automated Messages (28 messages, 20.3%):**
- JSON-formatted webhook payloads
- System notifications: `{"new_expenses_missing_receipts": [...]}`
- Reminder triggers: `{"new_due_reminders": [...]}`

### Filtering Decision Tree

```
Session Categorization:
├─ userId == "vais-query-reasoning-engine"
│  └─> PLAYGROUND (always empty)
│
├─ sessionState.slack_user_id exists
│  └─> SLACK (contains conversations)
│
└─ else
   └─> API_TEST (direct API calls)
```

## Updated Findings: Events ARE Available!

**UPDATE:** Initial analysis was incorrect - events ARE available! The confusion stemmed from:

1. **Playground Sessions are Empty:** 28 of 53 sessions (52.8%) are playground UI artifacts with 0 events
2. **Slack Sessions Have Events:** 22 sessions contain 334 conversation events
3. **Filtering Needed:** Without filtering, the large number of empty playground sessions obscured the real data

### Key Insights

✅ **What Works:**
- Slack integration sessions contain full conversation history
- Events include user messages, agent responses, and tool calls
- Message metadata (timestamps, authors, function calls) is preserved
- Both human and automated messages are captured

❌ **What Doesn't Work:**
- Playground UI sessions have no events (only session initialization)
- Need to filter out playground sessions for useful analysis

### Why Filtering is Critical

Without filtering:
- 53% of sessions are empty playground artifacts
- Noise obscures real conversation data
- Analysis shows "0 events" when 342 events exist

With filtering:
- Focus on 22 Slack sessions with 334 real events
- Clear user activity patterns emerge
- Tool usage and conversation analysis possible

## Implications

### What We Can Do
✅ List all sessions for the reasoning engine
✅ Retrieve full conversation history from Slack sessions
✅ Analyze tool calls and agent responses
✅ Export conversations for analysis and training
✅ Track user activity patterns by Slack user
✅ Distinguish between human and automated messages
✅ Filter sessions by category (playground/slack/api_test)
✅ Generate category-specific reports

### What We Cannot Do
❌ Retrieve conversation content from playground UI sessions
❌ Access playground conversations (they're not persisted as events)

## Alternatives for Conversation Data

### 1. Local Observability (Current Approach)
Use local development with observability tools:
- **Phoenix:** Local UI for conversation tracking
- **Langfuse:** Session recording for development runs
- **Datadog:** LLM Observability for instrumented runs

**Limitation:** Only captures local development runs, not deployed agent sessions

### 2. Custom Session Recording
Implement custom session recording in the agent:
```python
# In agent tools
def record_conversation(user_input, agent_response, tool_calls):
    # Save to Cloud Storage, BigQuery, or database
    pass
```

**Trade-off:** Additional code and infrastructure

### 3. Cloud Logging/Cloud Trace
Enable verbose logging for the reasoning engine:
- May capture conversation data in Cloud Logging
- Cloud Trace captures performance data but not full conversations

**Limitation:** Log retention limits, parsing required

### 4. Wait for API Maturity
The Sessions API is in beta (v1beta1). Future versions might:
- Add event creation from playground
- Support conversation export
- Provide historical event retrieval

## Recommendations

### Recommended Workflow

1. **Download with filtering:**
   ```bash
   # Download only Slack sessions (exclude empty playground sessions)
   python scripts/download_sessions_rest.py \
     --project vanta-staging \
     --location europe-west3 \
     --engine-id 4894251710672797696 \
     --filter slack \
     --output slack_sessions.json \
     --stats
   ```

2. **Analyze conversations:**
   ```bash
   # Get detailed analysis with user breakdown
   python scripts/analyze_sessions.py slack_sessions.json

   # Export readable conversations
   python scripts/analyze_sessions.py slack_sessions.json \
     --export slack_conversations.txt
   ```

3. **Generate reports:**
   ```bash
   # Category-specific report
   python scripts/filter_sessions.py sessions.json \
     --category slack \
     --report slack_report.txt
   ```

### Best Practices

1. **Always filter:** Use `--filter slack` or `--exclude-empty` to focus on real conversations
2. **Track users:** Monitor Slack user activity to understand adoption
3. **Analyze messages:** Distinguish between human interactions and automated webhooks
4. **Export regularly:** Download session data periodically for analysis and backup

## Scripts Created

### download_sessions_rest.py
Downloads sessions using REST API with filtering capabilities.

**Features:**
- REST API authentication and session retrieval
- Category-based filtering (playground/slack/api_test)
- Option to exclude empty sessions
- JSON export with category labels
- Statistics and summary reports

**Usage:**
```bash
# Download all sessions
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --output sessions.json \
  --verbose --stats

# Download only Slack sessions
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --filter slack \
  --output slack_sessions.json

# Exclude empty playground sessions
python scripts/download_sessions_rest.py \
  --project vanta-staging \
  --location europe-west3 \
  --engine-id 4894251710672797696 \
  --exclude-empty \
  --output active_sessions.json
```

### analyze_sessions.py
Analyzes session data with category breakdowns.

**Features:**
- Session categorization (playground/slack/api_test)
- Category-specific statistics
- Slack user activity breakdown
- Human vs automated message detection
- Tool usage analysis
- Conversation export

**Usage:**
```bash
# Analyze all sessions with category breakdown
python scripts/analyze_sessions.py sessions.json

# Analyze only Slack sessions
python scripts/analyze_sessions.py sessions.json --category slack

# Export conversations to text file
python scripts/analyze_sessions.py sessions.json --export conversations.txt
```

### filter_sessions.py
Filters existing session data by category.

**Features:**
- Load and filter downloaded sessions
- Export filtered subsets to JSON
- Generate category-specific reports
- Statistics for filtered data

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

# Generate Slack user report
python scripts/filter_sessions.py sessions.json \
  --category slack \
  --report slack_report.txt

# Show stats without exporting
python scripts/filter_sessions.py sessions.json --category slack --stats
```

## Next Steps

1. **Monitor API evolution:** Check Vertex AI documentation regularly
2. **Test with programmatic sessions:** Try creating sessions via SDK with explicit event creation
3. **Implement custom logging:** If conversation data needed, add to agent code
4. **Document workaround:** Update project docs with current limitations

## References

- [Vertex AI Agent Engine Sessions Overview](https://docs.cloud.google.com/agent-builder/agent-engine/sessions/overview)
- [Manage Sessions API](https://cloud.google.com/agent-builder/agent-engine/sessions/manage-sessions-api)
- [ADK Sessions Guide](https://google.github.io/adk-docs/sessions/session/)
- [REST API Reference (v1beta1)](https://cloud.google.com/vertex-ai/docs/reference/rest)

---

**Status:** ✅ Session download working, ✅ Event data available (for Slack sessions)
**Categories:** Playground (28, empty) | Slack (22, 334 events) | API/Test (3, 8 events)
**API Version:** v1beta1 (beta)
**Last Updated:** 2026-02-24
