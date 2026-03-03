# Slack Sessions - Exploratory Data Analysis Report

**Generated:** 2026-02-25 13:42:23
**Data Source:** slack_sessions.json

---

## 1. Executive Summary

### Key Findings

- **Total Sessions Analyzed:** 22
- **Active Sessions (with events):** 19
- **Total Events:** 334
- **Total Function Calls:** 69
- **Unique Users:** 8
- **Unique Organizations:** 2
- **Date Range:** 2026-01-27 to 2026-02-20 (23 days)

### Critical Metrics Snapshot

- **Average Events per Session:** 17.6
- **Average Session Duration:** 4451.7 minutes
- **Average Agent Response Time:** 0.15 seconds
- **User to Agent Event Ratio:** 1:1.43
- **Most Common Function:** schedule_receipt_reminder (52 calls)

## 2. Session Analysis

### Session Overview

- Total sessions: 22
- Sessions with events: 19 (86.4%)
- Sessions without events: 3 (13.6%)
- Slack-category sessions: 22

### Session Duration Statistics

- Mean: 4451.66 minutes
- Median: 115.51 minutes
- Std Dev: 7872.93 minutes
- Min: 0.06 minutes
- Max: 21766.01 minutes
- 95th percentile: 21621.24 minutes

### Events per Session Distribution

- Mean: 17.6
- Median: 14.0
- Min: 2
- Max: 74
- Std Dev: 18.6

![Sessions Over Time](figures/slack_sessions/sessions_over_time.png)

![Events per Session Distribution](figures/slack_sessions/events_per_session_dist.png)

![Session Duration Distribution](figures/slack_sessions/session_duration_dist.png)

## 3. Event Analysis

### Event Overview

- Total events: 334
- User events: 134 (40.1%)
- Agent events: 191 (57.2%)
- Events with function calls: 69
- Unique invocations: 134
- Average events per invocation: 2.5

### Message Statistics

**User Messages:**
- Average word count: 4.9
- Median word count: 3.0
- Average character length: 78.2

**Agent Messages:**
- Average word count: 17.7
- Median word count: 17.0
- Average character length: 137.7

![Event Author Distribution](figures/slack_sessions/event_author_distribution.png)

![Conversation Length Distribution](figures/slack_sessions/conversation_length_dist.png)

![Message Length Comparison](figures/slack_sessions/message_length_comparison.png)

## 4. User Behavior Analysis

### User Activity

- Total unique users: 8
- Most active user: U07PTB8HCTV (8 sessions)
- Average sessions per user: 2.8
- Median sessions per user: 1.5

![Top 10 Users by Activity](figures/slack_sessions/user_activity_top10.png)

### Organization Activity

- Total unique organizations: 2
- Most active organization: e64e1506-eab7-4817-a... (21 sessions)
- Average sessions per organization: 11.0

![Top 10 Organizations by Activity](figures/slack_sessions/org_activity_top10.png)

## 5. Agent Performance

### Response Time Metrics

- Average response time: 0.15 seconds
- Median response time: 0.15 seconds
- Min response time: 0.09 seconds
- Max response time: 0.37 seconds
- 90th percentile: 0.18 seconds
- 95th percentile: 0.22 seconds

![Response Time Distribution](figures/slack_sessions/response_time_distribution.png)

![Response Time Over Time](figures/slack_sessions/response_time_over_time.png)

## 6. Temporal Patterns

### Time-Based Activity

- Peak hour: 10:00 (76 events)
- Peak day: Friday (142 events)
- Weekday events: 334
- Weekend events: 0
- Average events per day: 23.9
- Busiest date: 2026-02-06 (84 events)

![Hourly Activity Heatmap](figures/slack_sessions/hourly_activity_heatmap.png)

![Weekly Activity Pattern](figures/slack_sessions/weekly_activity_pattern.png)

## 7. Tool/Function Call Analysis

### Function Call Overview

- Total function calls: 69
- Unique functions: 3
- Sessions with function calls: 7
- Sessions without function calls: 12
- Average function calls per session: 3.6

### Top Functions

- `schedule_receipt_reminder`: 52 calls
- `format_expense_url`: 14 calls
- `run_code`: 3 calls

![Function Call Frequency](figures/slack_sessions/function_call_frequency.png)

![Function Calls per Session](figures/slack_sessions/function_calls_per_session.png)

![Tool Usage Over Time](figures/slack_sessions/tools_over_time.png)

## 8. Text & NLP Insights

### Top Keywords (TF-IDF)

- **hey**: 0.1595
- **remind**: 0.1493
- **receipts**: 0.1341
- **id**: 0.0959
- **missing**: 0.0556
- **created**: 0.0538
- **expense**: 0.0503
- **new**: 0.0488
- **description**: 0.0488
- **2026**: 0.0451

### Top Bigrams

- "expense id": 30 occurrences
- "missing receipts": 21 occurrences
- "4dd3 90a2": 18 occurrences
- "90a2 b1f3b38d4627": 18 occurrences
- "abb8 4dd3": 18 occurrences
- "created user": 18 occurrences
- "currency eur": 18 occurrences
- "ed47c969 abb8": 18 occurrences
- "id ed47c969": 18 occurrences
- "user id": 18 occurrences

### Discovered Topics (LDA)

Number of topics identified: 5

**Topic 1:** receipts, id, created, missing, description
**Topic 2:** remind, minutes, 02, 2026, id
**Topic 3:** file, status, uploaded, png, ok
**Topic 4:** id, description, created, expense, provided
**Topic 5:** hey, robot, wazzup, yo, receipts

![User Query Word Cloud](figures/slack_sessions/user_query_wordcloud.png)

![Agent Response Word Cloud](figures/slack_sessions/agent_response_wordcloud.png)

![Top Keywords TF-IDF](figures/slack_sessions/top_keywords_tfidf.png)

![Top Bigrams](figures/slack_sessions/bigrams_frequency.png)

## 9. Telemetry Deep Dive

### Timing Metrics

- Average inter-event time: 16095.22 seconds
- Median inter-event time: 0.21 seconds
- 90th percentile inter-event time: 3856.31 seconds

### Engagement Metrics

- Average engagement score: 0.369
- Median engagement score: 0.390

*Engagement score is a composite metric (0-1) based on session duration, event count, and multi-turn conversation.*

![Duration Breakdown](figures/slack_sessions/duration_breakdown.png)

![Inter-Event Time Distribution](figures/slack_sessions/inter_event_time_dist.png)

## 10. Data Quality Assessment

### Completeness

**Session-level fields:**
- `session_id`: 22/22 (100.0%)
- `created_time`: 22/22 (100.0%)
- `organisation_id`: 22/22 (100.0%)
- `slack_user_id`: 22/22 (100.0%)

**Event-level fields:**
- `event_id`: 334/334 (100.0%)
- `timestamp`: 334/334 (100.0%)
- `author`: 334/334 (100.0%)
- `text`: 334/334 (100.0%)

### Anomalies

- Events with empty text: 69 (20.7%)
- Sessions with zero duration: 0 (0.0%)
- Sessions without events: 3 (13.6%)

## 11. Recommendations

### Based on Findings

- **Agent Response Time**: Response times are excellent (sub-second average). Maintain current performance.
- **Tool Usage**: 54.5% of sessions have no function calls. Investigate if users are getting value without tool usage or if prompts need improvement.

### Areas for Improvement

- **Peak Load Handling**: Ensure system can handle traffic during peak hours (see hourly heatmap)
- **Function Call Diversity**: Analyze if top functions dominate usage; promote underutilized but valuable tools
- **User Retention**: Track repeat users and session frequency to measure stickiness
- **Error Tracking**: Implement explicit error tracking in events for better failure analysis

### Data Collection Improvements

- Capture token usage per event for cost analysis
- Add explicit success/failure flags for function calls
- Track user satisfaction metrics (thumbs up/down on responses)
- Record model latency separately from total response time
- Include session metadata tags (e.g., user intent, conversation outcome)

---

**End of Report**
