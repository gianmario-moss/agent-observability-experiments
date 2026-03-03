# How to View Analysis Results

## Quick Links

### Main Report
📊 **[Slack Sessions EDA Report](slack_sessions_eda_report.md)**

Comprehensive analysis with:
- Executive summary
- Session, event, and user analysis
- Agent performance metrics
- Temporal patterns
- Tool usage analysis
- NLP insights
- Data quality assessment
- Recommendations

### Implementation Details
📝 **[EDA Implementation Summary](EDA_IMPLEMENTATION_SUMMARY.md)**

Technical documentation covering:
- What was implemented
- Key findings
- Technical architecture
- Usage instructions
- Next steps

### Raw Metrics
📋 **[Metrics JSON](slack_sessions_metrics.json)**

Structured data export of all computed metrics for programmatic access.

## Visualizations

All visualizations are in: `figures/slack_sessions/`

### Session Analysis (5 charts)
- `sessions_over_time.png` - Timeline of session creation
- `events_per_session_dist.png` - Distribution of events per session
- `session_duration_dist.png` - Session duration distribution
- `user_activity_top10.png` - Top 10 most active users
- `org_activity_top10.png` - Top 10 organizations

### Event & Conversation Analysis (3 charts)
- `event_author_distribution.png` - User vs agent events
- `conversation_length_dist.png` - Events per session
- `message_length_comparison.png` - User vs agent message length

### Temporal Analysis (3 charts)
- `hourly_activity_heatmap.png` - Activity by hour and day of week
- `weekly_activity_pattern.png` - Daily event trends
- `response_time_over_time.png` - Agent response time over time

### Function Call Analysis (3 charts)
- `function_call_frequency.png` - Most frequently called functions
- `function_calls_per_session.png` - Distribution of function calls
- `tools_over_time.png` - Function call trends

### Text & NLP Analysis (4 charts)
- `user_query_wordcloud.png` - Word cloud of user queries
- `agent_response_wordcloud.png` - Word cloud of agent responses
- `top_keywords_tfidf.png` - Top keywords by TF-IDF score
- `bigrams_frequency.png` - Most common bigrams

### Telemetry & Performance (3 charts)
- `duration_breakdown.png` - Timing metrics breakdown
- `inter_event_time_dist.png` - Time between events
- `response_time_distribution.png` - Agent response time distribution

## Re-running the Analysis

If you have new data or want to regenerate the analysis:

```bash
# Install dependencies (first time only)
uv pip install pandas numpy matplotlib seaborn wordcloud scikit-learn nltk

# Run analysis
python scripts/eda_slack_sessions.py
```

The script will:
1. Load `slack_sessions.json`
2. Process and analyze the data
3. Generate all visualizations
4. Create the markdown report
5. Export metrics to JSON

**Runtime:** ~15 seconds

## Key Metrics at a Glance

| Metric | Value |
|--------|-------|
| Total Sessions | 22 |
| Active Sessions | 19 (86.4%) |
| Total Events | 334 |
| Total Function Calls | 69 |
| Unique Users | 8 |
| Date Range | 2026-01-27 to 2026-02-20 (23 days) |
| Avg Events/Session | 17.6 |
| Avg Response Time | 0.15 seconds |
| Peak Activity | Friday 10:00 AM |
| Most Used Function | schedule_receipt_reminder (75%) |

## Navigation

- **Start here:** [slack_sessions_eda_report.md](slack_sessions_eda_report.md)
- **For developers:** [EDA_IMPLEMENTATION_SUMMARY.md](EDA_IMPLEMENTATION_SUMMARY.md)
- **For automation:** [slack_sessions_metrics.json](slack_sessions_metrics.json)
- **For presentations:** Browse `figures/slack_sessions/`

---

**Generated:** 2026-02-25
**Data Source:** slack_sessions.json
**Analysis Script:** scripts/eda_slack_sessions.py
