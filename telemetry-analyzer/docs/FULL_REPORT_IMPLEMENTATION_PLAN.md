# TEAM_REPORT Implementation Plan

**Date:** 2026-03-06
**Status:** Ready for Implementation
**Estimated Duration:** 10 weeks (1 engineer)
**Estimated Code Addition:** +3,100 lines
**Storage Impact:** 2.4x increase (10 MB/day → 24 MB/day)

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Architecture Overview](#architecture-overview)
3. [Phase 1: Foundation & Schema](#phase-1-foundation--schema-week-1-2)
4. [Phase 2: Topic Modeling Pipeline](#phase-2-topic-modeling-pipeline-week-3-4)
5. [Phase 3: User Segmentation](#phase-3-user-segmentation-week-5)
6. [Phase 4: Text Analysis Tools](#phase-4-text-analysis-tools-week-6)
7. [Phase 5: Visualization Pipeline](#phase-5-visualization-pipeline-week-7-8)
8. [Phase 6: Report Generation](#phase-6-report-generation-week-9)
9. [Phase 7: CLI Integration](#phase-7-cli-integration-week-9)
10. [Phase 8: Testing & Validation](#phase-8-testing--validation-week-10)
11. [Implementation Checklist](#implementation-checklist)
12. [Testing Strategy](#testing-strategy)
13. [Rollout Plan](#rollout-plan)

---

## Executive Summary

This plan details the implementation steps to achieve full parity with the TEAM_REPORT.md analysis, adding topic modeling, user segmentation, advanced text analysis, and 28 visualizations to the telemetry-analyzer module.

**Gap Analysis Summary:**
- Current module produces basic metrics and simple fact tables
- TEAM_REPORT contains 70% more features (topic modeling, NLP, user segmentation)
- Current fact tables lack message text content (blocker for NLP)
- Missing 28 visualizations (heatmaps, word clouds, transition matrices)

**Key Architecture Decision:** Two-stage approach
1. **Stage 1 (Warehouse Export):** Run topic modeling, store assignments in fact tables, preserve sessions.json.gz
2. **Stage 2 (Report Generation):** Load fact tables + sessions.json.gz, generate visualizations, export reports

**Storage Strategy:** NO raw text in fact tables (keeps storage lean at ~24 MB/day vs. 55 MB with text)

**Dependencies to Add:**
- jinja2 >= 3.1.0 (report templating)
- beautifulsoup4 >= 4.12.0 (HTML generation)
- All others already in `analysis` optional group

---

## Architecture Overview

### Two-Stage Processing Model

```
┌─────────────────────────────────────────────────────────────┐
│ STAGE 1: Warehouse Export (Daily/Hourly)                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Input: Raw sessions from Vertex AI                         │
│                                                             │
│  Process:                                                   │
│  1. Download sessions                                       │
│  2. Run topic modeling (LDA on user messages)               │
│  3. Assign topics to events                                 │
│  4. Calculate topic persistence/transitions                 │
│  5. Classify user segments                                  │
│  6. Generate fact tables                                    │
│                                                             │
│  Output:                                                    │
│  - fact_sessions.csv (with user_segment)                    │
│  - fact_events.csv (with word_count)                        │
│  - fact_tool_calls.csv                                      │
│  - fact_topics.csv (NEW)                                    │
│  - fact_event_topics.csv (NEW)                              │
│  - fact_topic_transitions.csv (NEW)                         │
│  - fact_user_segments.csv (NEW)                             │
│  - sessions.json.gz (original Session objects)              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│ STAGE 2: Report Generation (Weekly/On-Demand)              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Input:                                                     │
│  - Fact tables (metrics, topics, aggregates)                │
│  - sessions.json.gz (for text analysis)                     │
│                                                             │
│  Process:                                                   │
│  1. Load fact tables for metrics/topics                     │
│  2. Load sessions.json.gz for text content                  │
│  3. Generate word clouds from Session objects               │
│  4. Extract bigrams from Session objects                    │
│  5. Create 28 visualizations                                │
│  6. Generate markdown report                                │
│  7. Generate HTML report                                    │
│                                                             │
│  Output:                                                    │
│  - TEAM_REPORT.md                                           │
│  - TEAM_REPORT.html                                         │
│  - figures/ (28 PNG charts)                                 │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

```
Vertex AI Sessions
       │
       ▼
┌──────────────┐
│ Session      │ ─────────────────┐
│ Objects      │                  │
│ (with text)  │                  │
└──────────────┘                  │
       │                          │
       │ Topic Modeling           │ Preserve
       │ (LDA)                    │ for later
       ▼                          │
┌──────────────┐                  │
│ Topic        │                  │
│ Assignments  │                  │
└──────────────┘                  │
       │                          │
       ▼                          ▼
┌──────────────┐        ┌──────────────┐
│ Fact Tables  │        │ sessions.    │
│ (no text)    │        │ json.gz      │
└──────────────┘        └──────────────┘
       │                          │
       │                          │
       └────────┬─────────────────┘
                │
                ▼
      ┌──────────────────┐
      │ Report Generator │
      └──────────────────┘
                │
                ▼
      ┌──────────────────┐
      │ TEAM_REPORT.md   │
      │ + 28 charts      │
      └──────────────────┘
```

---

## Phase 1: Foundation & Schema (Week 1-2)

### Objective
Establish warehouse schema with topic modeling support (NO raw text storage in fact tables)

### Files to Create

#### 1. Schema Documentation
**File:** `docs/warehouse_schema.md`

**Content:**
```markdown
# Telemetry Analyzer Warehouse Schema

## Overview
The warehouse uses a star schema optimized for topic analysis and BI tools.

## Fact Tables

### fact_sessions (existing - add user_segment)
- session_id (PK)
- user_id
- date (partition key)
- hour
- event_count
- user_message_count
- agent_message_count
- tool_call_count
- duration_seconds
- mean_response_time_seconds
- total_input_tokens
- total_output_tokens
- estimated_cost_usd
- has_errors
- completion_status
- **user_segment** (NEW: "power_user" | "casual_user" | "specialist")

### fact_events (existing - add word_count)
- event_id (PK)
- session_id (FK)
- timestamp
- date (partition key)
- hour
- author
- is_user_message
- text_length (character count)
- **word_count** (NEW: word count, NOT character count)
- function_call_count
- response_time_seconds

### fact_tool_calls (existing - no changes)
- tool_call_id (PK)
- event_id (FK)
- session_id (FK)
- timestamp
- date
- hour
- tool_name
- has_result
- argument_count

### fact_topics (NEW)
- date (partition key)
- topic_id (0-4 for 5 topics)
- topic_label ("Greetings & Casual Queries")
- topic_keywords (comma-separated: "hey,receipts,robot")
- model_version ("lda-5-topics-v1")
- message_count
- persistence_rate (0.0-1.0)
- created_at

### fact_event_topics (NEW)
- event_id (PK, FK to fact_events)
- session_id
- user_id
- timestamp
- date (partition key)
- hour
- word_count
- topic_id (FK to fact_topics)
- topic_label (denormalized)
- probability (0.0-1.0, LDA confidence)
- is_dominant (bool)

### fact_topic_transitions (NEW)
- transition_id (PK)
- session_id
- user_id
- from_event_id
- to_event_id
- from_topic_id
- to_topic_id
- from_topic_label
- to_topic_label
- timestamp
- date (partition key)

### fact_user_segments (NEW)
- user_id (PK)
- segment ("power_user" | "casual_user" | "specialist")
- dominant_topic_id
- dominant_topic_label
- total_sessions
- total_events
- avg_tools_per_session
- first_seen
- last_seen

## Support Files

### sessions.json.gz
- Original Session objects (preserved for text analysis)
- Contains full message text for word clouds/bigrams
- Loaded during report generation (NOT during warehouse queries)

## Hourly Aggregation Strategy
**NO fact_hourly_metrics table** - compute on-demand during reporting:
```sql
SELECT hour, COUNT(*) as event_count, AVG(response_time_seconds)
FROM fact_events
GROUP BY hour
```

## Storage Estimates
- Per day (1000 sessions): ~24 MB total
- Annual: ~8.8 GB
- 60% smaller than storing text in fact tables
```

---

## Phase 1: Foundation & Schema (Week 1-2)

### Objective
Establish warehouse schema with topic modeling support (NO raw text storage in fact tables).

### Tasks

#### 1.1 Update warehouse_exporter.py

**File:** `src/telemetry_analyzer/reporting/warehouse_exporter.py`

**Changes:**
- Add `user_segment` field to fact_sessions
- Add `word_count` field to fact_events
- Add method `_generate_topic_facts()`
- Add method `_generate_event_topic_facts()`
- Add method `_generate_topic_transition_facts()`
- Add method `_generate_user_segment_facts()`
- Remove all references to fact_hourly_metrics

**Pseudocode:**
```python
class WarehouseExporter:
    def export_partitioned(self, sessions, format="csv"):
        # NEW: Run topic modeling FIRST
        topic_results = self._run_topic_modeling(sessions)
        user_segments = self._segment_users(sessions, topic_results)
        
        # Generate fact tables WITH topic assignments
        session_facts = self._generate_session_facts(sessions, user_segments)
        event_facts = self._generate_event_facts(sessions)  # Add word_count
        tool_facts = self._generate_tool_facts(sessions)
        
        # NEW fact tables
        topic_facts = self._generate_topic_facts(topic_results)
        event_topic_facts = self._generate_event_topic_facts(topic_results)
        transition_facts = self._generate_topic_transition_facts(topic_results)
        segment_facts = self._generate_user_segment_facts(user_segments)
        
        # Export all tables
        self._export_tables(...)
        
        # Preserve original sessions for text analysis
        self._export_sessions_json(sessions, output_dir)
    
    def _run_topic_modeling(self, sessions) -> TopicResults:
        """Placeholder - will be implemented in Phase 2."""
        from telemetry_analyzer.analysis.topic_modeling import TopicModeler
        modeler = TopicModeler(n_topics=5, random_state=42)
        return modeler.fit_predict(sessions)
    
    def _segment_users(self, sessions, topic_results) -> Dict:
        """Placeholder - will be implemented in Phase 3."""
        from telemetry_analyzer.analysis.user_segmentation import UserSegmenter
        segmenter = UserSegmenter()
        return segmenter.segment_users(sessions, topic_results)
```

**Estimated Lines:** +400

#### 1.2 Create Schema Documentation

**File:** `docs/warehouse_schema.md`

**Content:** (See Phase 1 intro for full schema)

**Estimated Lines:** 150

#### 1.3 Update Tests

**File:** `tests/test_warehouse_export.py`

**Changes:**
- Add tests for new fact tables
- Remove tests for fact_hourly_metrics
- Add test for sessions.json.gz export
- Add test for word_count field

**Pseudocode:**
```python
def test_export_fact_topics():
    """Test that fact_topics table is generated with correct schema."""
    exporter = WarehouseExporter()
    exporter.export_partitioned(sessions, format="csv")
    
    topics_df = pd.read_csv("warehouse/2026-01-27/fact_topics.csv")
    assert len(topics_df) == 5  # 5 topics
    assert "topic_label" in topics_df.columns
    assert "topic_keywords" in topics_df.columns
    assert "persistence_rate" in topics_df.columns

def test_export_event_topics():
    """Test that fact_event_topics assigns topics to events."""
    # ... test logic

def test_word_count_in_fact_events():
    """Test that word_count field is added to fact_events."""
    # ... test logic
```

**Estimated Lines:** +100

### Deliverables

- [ ] Updated warehouse_exporter.py (+400 lines)
- [ ] docs/warehouse_schema.md (150 lines)
- [ ] Updated tests/test_warehouse_export.py (+100 lines)
- [ ] Backward compatibility verified
- [ ] All existing tests passing

### Success Criteria

- Warehouse export generates 7 fact tables (not 4)
- sessions.json.gz preserved with original Session objects
- No text content in fact tables
- All tests passing

---

## Phase 2: Topic Modeling Pipeline (Week 3-4)

### Objective
Implement LDA topic modeling during warehouse export (NOT after).

### Tasks

#### 2.1 Create topic_modeling.py Module

**File:** `src/telemetry_analyzer/analysis/topic_modeling.py`

**Classes:**
1. `TopicModeler` - Main LDA wrapper
2. `TopicResults` - Container for results
3. `TopicMetadata` - Per-topic metadata
4. `TopicAssignment` - Per-event assignment

**Pseudocode:**
```python
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer
from typing import List, Dict
from dataclasses import dataclass

@dataclass
class TopicMetadata:
    topic_id: int
    topic_label: str
    keywords: List[str]
    message_count: int
    persistence_rate: float

@dataclass
class TopicAssignment:
    event_id: str
    topic_id: int
    probability: float
    is_dominant: bool

@dataclass
class TopicResults:
    topic_metadata: Dict[int, TopicMetadata]
    event_assignments: Dict[str, TopicAssignment]
    topic_transitions: List[Tuple[int, int]]  # (from_topic, to_topic)

class TopicModeler:
    """LDA topic modeling for conversation analysis."""
    
    def __init__(self, n_topics=5, random_state=42, max_iter=50):
        self.n_topics = n_topics
        self.random_state = random_state
        self.max_iter = max_iter
        self.vectorizer = None
        self.lda_model = None
    
    def fit_predict(self, sessions: List[Session]) -> TopicResults:
        """
        Extract user messages, fit LDA, assign topics.
        
        Steps:
        1. Extract all user messages from sessions
        2. Vectorize text using CountVectorizer
        3. Fit LDA model
        4. Assign topics to each message
        5. Calculate persistence rates
        6. Extract topic transitions
        7. Label topics automatically
        
        Returns:
            TopicResults with all metadata and assignments
        """
        # Step 1: Extract user messages
        user_messages = []
        event_ids = []
        for session in sessions:
            for event in session.events:
                if event.author != "agent":  # User messages only
                    user_messages.append(event.text)
                    event_ids.append(event.event_id)
        
        # Step 2: Vectorize
        self.vectorizer = CountVectorizer(
            max_features=1000,
            stop_words='english',
            min_df=2,
            max_df=0.8
        )
        doc_term_matrix = self.vectorizer.fit_transform(user_messages)
        
        # Step 3: Fit LDA
        self.lda_model = LatentDirichletAllocation(
            n_components=self.n_topics,
            random_state=self.random_state,
            max_iter=self.max_iter,
            learning_method='batch'
        )
        doc_topics = self.lda_model.fit_transform(doc_term_matrix)
        
        # Step 4: Assign topics
        event_assignments = {}
        for i, event_id in enumerate(event_ids):
            topic_probs = doc_topics[i]
            dominant_topic = topic_probs.argmax()
            event_assignments[event_id] = TopicAssignment(
                event_id=event_id,
                topic_id=int(dominant_topic),
                probability=float(topic_probs[dominant_topic]),
                is_dominant=True
            )
        
        # Step 5: Extract keywords
        topic_keywords = self._extract_keywords(n_keywords=10)
        
        # Step 6: Calculate persistence
        topic_persistence = self._calculate_persistence(sessions, event_assignments)
        
        # Step 7: Extract transitions
        topic_transitions = self._extract_transitions(sessions, event_assignments)
        
        # Step 8: Label topics
        topic_labels = self._label_topics(topic_keywords)
        
        # Build metadata
        topic_metadata = {}
        for topic_id in range(self.n_topics):
            topic_metadata[topic_id] = TopicMetadata(
                topic_id=topic_id,
                topic_label=topic_labels[topic_id],
                keywords=topic_keywords[topic_id],
                message_count=sum(1 for a in event_assignments.values() if a.topic_id == topic_id),
                persistence_rate=topic_persistence.get(topic_id, 0.0)
            )
        
        return TopicResults(
            topic_metadata=topic_metadata,
            event_assignments=event_assignments,
            topic_transitions=topic_transitions
        )
    
    def _extract_keywords(self, n_keywords=10) -> Dict[int, List[str]]:
        """Extract top keywords per topic using LDA components."""
        feature_names = self.vectorizer.get_feature_names_out()
        topic_keywords = {}
        for topic_idx, topic in enumerate(self.lda_model.components_):
            top_indices = topic.argsort()[-n_keywords:][::-1]
            topic_keywords[topic_idx] = [feature_names[i] for i in top_indices]
        return topic_keywords
    
    def _calculate_persistence(self, sessions, event_assignments) -> Dict[int, float]:
        """
        Calculate topic persistence rate.
        
        Persistence = How often a topic appears consecutively in a session.
        
        Algorithm:
        1. For each session, get topic sequence
        2. Count consecutive pairs (same topic)
        3. Persistence rate = consecutive_pairs / total_pairs
        """
        topic_sequences = {}
        for topic_id in range(self.n_topics):
            consecutive = 0
            total_transitions = 0
            
            for session in sessions:
                topic_seq = []
                for event in session.events:
                    if event.event_id in event_assignments:
                        topic_seq.append(event_assignments[event.event_id].topic_id)
                
                for i in range(len(topic_seq) - 1):
                    if topic_seq[i] == topic_id:
                        total_transitions += 1
                        if topic_seq[i+1] == topic_id:
                            consecutive += 1
            
            if total_transitions > 0:
                topic_sequences[topic_id] = consecutive / total_transitions
            else:
                topic_sequences[topic_id] = 0.0
        
        return topic_sequences
    
    def _extract_transitions(self, sessions, event_assignments) -> List[Tuple]:
        """Extract topic transitions (from_topic, to_topic) pairs."""
        transitions = []
        for session in sessions:
            topic_seq = []
            event_seq = []
            for event in session.events:
                if event.event_id in event_assignments:
                    topic_seq.append(event_assignments[event.event_id].topic_id)
                    event_seq.append(event.event_id)
            
            for i in range(len(topic_seq) - 1):
                transitions.append((
                    event_seq[i],      # from_event_id
                    event_seq[i+1],    # to_event_id
                    topic_seq[i],      # from_topic_id
                    topic_seq[i+1]     # to_topic_id
                ))
        
        return transitions
    
    def _label_topics(self, topic_keywords: Dict[int, List[str]]) -> Dict[int, str]:
        """
        Auto-generate topic labels based on top keywords.
        
        Strategy: Use first 2-3 keywords as label
        Example: ["reminder", "meeting", "calendar"] → "Reminder & Meeting Management"
        """
        labels = {}
        for topic_id, keywords in topic_keywords.items():
            # Simple heuristic: capitalize and join top 2 keywords
            top_words = keywords[:2]
            label = " & ".join(word.capitalize() for word in top_words)
            labels[topic_id] = label
        return labels
```

**Estimated Lines:** 300

#### 2.2 Create __init__.py for analysis Module

**File:** `src/telemetry_analyzer/analysis/__init__.py`

**Content:**
```python
"""Analysis modules for topic modeling, user segmentation, and text analysis."""

from telemetry_analyzer.analysis.topic_modeling import TopicModeler, TopicResults

__all__ = ["TopicModeler", "TopicResults"]
```

**Estimated Lines:** 10

#### 2.3 Update warehouse_exporter.py Integration

**File:** `src/telemetry_analyzer/reporting/warehouse_exporter.py`

**Changes:**
Replace placeholder `_run_topic_modeling()` with actual implementation:

```python
def _run_topic_modeling(self, sessions) -> TopicResults:
    """Run LDA topic modeling on all sessions."""
    from telemetry_analyzer.analysis.topic_modeling import TopicModeler
    
    modeler = TopicModeler(
        n_topics=5,
        random_state=42,
        max_iter=50
    )
    
    logger.info(f"Running topic modeling on {len(sessions)} sessions...")
    topic_results = modeler.fit_predict(sessions)
    logger.info(f"Topic modeling complete. Generated {len(topic_results.topic_metadata)} topics")
    
    return topic_results

def _generate_topic_facts(self, topic_results: TopicResults, date: str) -> List[Dict]:
    """Generate fact_topics table from TopicResults."""
    topic_facts = []
    for topic_id, metadata in topic_results.topic_metadata.items():
        topic_facts.append({
            "date": date,
            "topic_id": metadata.topic_id,
            "topic_label": metadata.topic_label,
            "topic_keywords": ",".join(metadata.keywords[:5]),  # Top 5 keywords
            "model_version": "lda-5-topics-v1",
            "message_count": metadata.message_count,
            "persistence_rate": metadata.persistence_rate,
            "created_at": datetime.now().isoformat(),
        })
    return topic_facts

def _generate_event_topic_facts(self, topic_results: TopicResults, sessions: List[Session]) -> List[Dict]:
    """Generate fact_event_topics table from TopicResults."""
    event_topic_facts = []
    
    # Build event metadata lookup
    event_metadata = {}
    for session in sessions:
        for event in session.events:
            event_metadata[event.event_id] = {
                "session_id": session.session_id,
                "user_id": session.user_id,
                "timestamp": event.timestamp,
                "date": event.timestamp.date(),
                "hour": event.timestamp.hour,
                "word_count": len(event.text.split()) if event.text else 0
            }
    
    # Generate facts
    for event_id, assignment in topic_results.event_assignments.items():
        if event_id not in event_metadata:
            continue
        
        metadata = event_metadata[event_id]
        topic_label = topic_results.topic_metadata[assignment.topic_id].topic_label
        
        event_topic_facts.append({
            "event_id": event_id,
            "session_id": metadata["session_id"],
            "user_id": metadata["user_id"],
            "timestamp": metadata["timestamp"].isoformat(),
            "date": metadata["date"].isoformat(),
            "hour": metadata["hour"],
            "word_count": metadata["word_count"],
            "topic_id": assignment.topic_id,
            "topic_label": topic_label,
            "probability": assignment.probability,
            "is_dominant": assignment.is_dominant,
        })
    
    return event_topic_facts

def _generate_topic_transition_facts(self, topic_results: TopicResults, sessions: List[Session]) -> List[Dict]:
    """Generate fact_topic_transitions table."""
    transition_facts = []
    
    # Build event metadata
    event_metadata = {}
    for session in sessions:
        for event in session.events:
            event_metadata[event.event_id] = {
                "session_id": session.session_id,
                "user_id": session.user_id,
                "timestamp": event.timestamp,
            }
    
    # Generate facts
    for from_event_id, to_event_id, from_topic, to_topic in topic_results.topic_transitions:
        from_meta = event_metadata.get(from_event_id)
        to_meta = event_metadata.get(to_event_id)
        if not from_meta or not to_meta:
            continue
        
        from_label = topic_results.topic_metadata[from_topic].topic_label
        to_label = topic_results.topic_metadata[to_topic].topic_label
        
        transition_facts.append({
            "transition_id": f"{from_event_id}_{to_event_id}",
            "session_id": from_meta["session_id"],
            "user_id": from_meta["user_id"],
            "from_event_id": from_event_id,
            "to_event_id": to_event_id,
            "from_topic_id": from_topic,
            "to_topic_id": to_topic,
            "from_topic_label": from_label,
            "to_topic_label": to_label,
            "timestamp": to_meta["timestamp"].isoformat(),
            "date": to_meta["timestamp"].date().isoformat(),
        })
    
    return transition_facts
```

**Estimated Lines:** +150

#### 2.4 Create Tests

**File:** `tests/test_topic_modeling.py`

**Content:**
```python
import pytest
from telemetry_analyzer.analysis.topic_modeling import TopicModeler, TopicResults
from telemetry_analyzer.models.session import Session, Event

def test_topic_modeler_fit_predict():
    """Test that TopicModeler can fit and predict topics."""
    # Create mock sessions with user messages
    sessions = [
        Session(
            session_id="s1",
            events=[
                Event(event_id="e1", author="user", text="I need help with receipts"),
                Event(event_id="e2", author="agent", text="I can help"),
                Event(event_id="e3", author="user", text="Show me missing receipts"),
            ]
        ),
        # ... more sessions
    ]
    
    modeler = TopicModeler(n_topics=5)
    results = modeler.fit_predict(sessions)
    
    assert isinstance(results, TopicResults)
    assert len(results.topic_metadata) == 5
    assert len(results.event_assignments) > 0
    
    # Check metadata structure
    for topic_id, metadata in results.topic_metadata.items():
        assert 0 <= topic_id < 5
        assert len(metadata.keywords) > 0
        assert 0.0 <= metadata.persistence_rate <= 1.0

def test_topic_persistence_calculation():
    """Test persistence rate calculation."""
    # ... test logic

def test_topic_transitions():
    """Test transition extraction."""
    # ... test logic
```

**Estimated Lines:** 200

### Deliverables

- [ ] src/telemetry_analyzer/analysis/topic_modeling.py (300 lines)
- [ ] src/telemetry_analyzer/analysis/__init__.py (10 lines)
- [ ] Updated warehouse_exporter.py (+150 lines)
- [ ] tests/test_topic_modeling.py (200 lines)
- [ ] Integration test passing

### Success Criteria

- Topic modeling runs during warehouse export
- 5 topics generated with labels and keywords
- Topic assignments stored in fact_event_topics
- Persistence rates calculated correctly
- All tests passing

---

## Phase 3: User Segmentation (Week 5)

### Objective
Classify users into power_user, casual_user, and specialist segments.

### Tasks

#### 3.1 Create user_segmentation.py Module

**File:** `src/telemetry_analyzer/analysis/user_segmentation.py`

**Pseudocode:**
```python
from dataclasses import dataclass
from typing import Dict, List
from collections import Counter

@dataclass
class UserSegment:
    user_id: str
    segment: str  # "power_user" | "casual_user" | "specialist"
    dominant_topic_id: int
    dominant_topic_label: str
    total_sessions: int
    total_events: int
    avg_tools_per_session: float
    first_seen: datetime
    last_seen: datetime

class UserSegmenter:
    """Classify users into behavioral segments."""
    
    POWER_USER_THRESHOLD = 10  # sessions
    SPECIALIST_TOPIC_DOMINANCE = 0.7  # 70% of messages in one topic
    
    def segment_users(self, sessions: List[Session], topic_results: TopicResults) -> Dict[str, UserSegment]:
        """
        Segment users based on activity and topic preferences.
        
        Segments:
        - power_user: >= 10 sessions
        - specialist: >= 70% of messages in one topic
        - casual_user: everyone else
        """
        # Group sessions by user
        sessions_by_user = {}
        for session in sessions:
            user_id = session.user_id or session.slack_user_id or "unknown"
            if user_id not in sessions_by_user:
                sessions_by_user[user_id] = []
            sessions_by_user[user_id].append(session)
        
        # Calculate user stats
        user_segments = {}
        for user_id, user_sessions in sessions_by_user.items():
            stats = self._calculate_user_stats(user_sessions, topic_results)
            segment = self._classify_user(stats)
            
            user_segments[user_id] = UserSegment(
                user_id=user_id,
                segment=segment,
                dominant_topic_id=stats["dominant_topic_id"],
                dominant_topic_label=topic_results.topic_metadata[stats["dominant_topic_id"]].topic_label,
                total_sessions=stats["total_sessions"],
                total_events=stats["total_events"],
                avg_tools_per_session=stats["avg_tools_per_session"],
                first_seen=stats["first_seen"],
                last_seen=stats["last_seen"],
            )
        
        return user_segments
    
    def _calculate_user_stats(self, user_sessions: List[Session], topic_results: TopicResults) -> Dict:
        """Calculate statistics for a single user."""
        total_sessions = len(user_sessions)
        total_events = sum(len(s.events) for s in user_sessions)
        total_tools = sum(len([e for e in s.events if e.function_call_count > 0]) for s in user_sessions)
        
        # Calculate topic distribution
        topic_counts = Counter()
        for session in user_sessions:
            for event in session.events:
                if event.event_id in topic_results.event_assignments:
                    topic_id = topic_results.event_assignments[event.event_id].topic_id
                    topic_counts[topic_id] += 1
        
        dominant_topic_id = topic_counts.most_common(1)[0][0] if topic_counts else 0
        dominant_topic_ratio = topic_counts[dominant_topic_id] / total_events if total_events > 0 else 0
        
        return {
            "total_sessions": total_sessions,
            "total_events": total_events,
            "avg_tools_per_session": total_tools / total_sessions if total_sessions > 0 else 0,
            "dominant_topic_id": dominant_topic_id,
            "dominant_topic_ratio": dominant_topic_ratio,
            "first_seen": min(s.created_at for s in user_sessions),
            "last_seen": max(s.updated_at or s.created_at for s in user_sessions),
        }
    
    def _classify_user(self, stats: Dict) -> str:
        """Classify user into segment based on stats."""
        if stats["total_sessions"] >= self.POWER_USER_THRESHOLD:
            return "power_user"
        elif stats["dominant_topic_ratio"] >= self.SPECIALIST_TOPIC_DOMINANCE:
            return "specialist"
        else:
            return "casual_user"
```

**Estimated Lines:** 150

#### 3.2 Update warehouse_exporter.py

**File:** `src/telemetry_analyzer/reporting/warehouse_exporter.py`

**Changes:**
```python
def _segment_users(self, sessions, topic_results) -> Dict[str, UserSegment]:
    """Segment users based on topic preferences and activity."""
    from telemetry_analyzer.analysis.user_segmentation import UserSegmenter
    
    segmenter = UserSegmenter()
    return segmenter.segment_users(sessions, topic_results)

def _generate_user_segment_facts(self, user_segments: Dict[str, UserSegment]) -> List[Dict]:
    """Generate fact_user_segments table."""
    segment_facts = []
    for user_id, segment in user_segments.items():
        segment_facts.append({
            "user_id": user_id,
            "segment": segment.segment,
            "dominant_topic_id": segment.dominant_topic_id,
            "dominant_topic_label": segment.dominant_topic_label,
            "total_sessions": segment.total_sessions,
            "total_events": segment.total_events,
            "avg_tools_per_session": segment.avg_tools_per_session,
            "first_seen": segment.first_seen.isoformat(),
            "last_seen": segment.last_seen.isoformat(),
        })
    return segment_facts

def _generate_session_facts(self, sessions, user_segments):
    """Add user_segment field to fact_sessions."""
    # ... existing code ...
    
    for session in sessions:
        user_id = session.user_id or session.slack_user_id
        user_segment = user_segments.get(user_id)
        segment_value = user_segment.segment if user_segment else "unknown"
        
        session_facts.append({
            # ... existing fields ...
            "user_segment": segment_value,  # NEW
        })
```

**Estimated Lines:** +50

#### 3.3 Create Tests

**File:** `tests/test_user_segmentation.py`

**Estimated Lines:** 150

### Deliverables

- [ ] src/telemetry_analyzer/analysis/user_segmentation.py (150 lines)
- [ ] Updated warehouse_exporter.py (+50 lines)
- [ ] tests/test_user_segmentation.py (150 lines)
- [ ] Integration test passing

### Success Criteria

- Users classified into 3 segments
- fact_user_segments table generated
- fact_sessions includes user_segment field
- Segment distribution makes sense (e.g., ~10% power users)

---

## Phase 4: Text Analysis Tools (Week 6)

### Objective
Create text analysis tools that read from sessions.json.gz during report generation.

### Tasks

#### 4.1 Create text_analysis.py Module

**File:** `src/telemetry_analyzer/analysis/text_analysis.py`

**Pseudocode:**
```python
from wordcloud import WordCloud
from sklearn.feature_extraction.text import TfidfVectorizer
from nltk import bigrams
from typing import List, Dict, Tuple
import matplotlib.pyplot as plt

class TextAnalyzer:
    """Text analysis tools for report generation (reads from Session objects)."""
    
    def generate_word_cloud(
        self, 
        sessions: List[Session], 
        filter_user_only=True,
        width=800,
        height=400
    ) -> WordCloud:
        """
        Generate word cloud from Session objects (not from fact tables).
        
        Args:
            sessions: List of Session objects (loaded from sessions.json.gz)
            filter_user_only: If True, only include user messages
        
        Returns:
            WordCloud object (can be saved with .to_file())
        """
        # Extract text
        texts = []
        for session in sessions:
            for event in session.events:
                if filter_user_only and event.author == "agent":
                    continue
                if event.text:
                    texts.append(event.text)
        
        # Combine all text
        combined_text = " ".join(texts)
        
        # Generate word cloud
        wordcloud = WordCloud(
            width=width,
            height=height,
            background_color='white',
            stopwords=self._get_stopwords(),
            colormap='viridis'
        ).generate(combined_text)
        
        return wordcloud
    
    def extract_bigrams(self, sessions: List[Session], top_n=20) -> List[Tuple[str, int]]:
        """
        Extract bigrams from messages in Session objects.
        
        Returns:
            List of (bigram, count) tuples sorted by frequency
        """
        # Extract user messages
        user_messages = []
        for session in sessions:
            for event in session.events:
                if event.author != "agent" and event.text:
                    user_messages.append(event.text.lower())
        
        # Tokenize and extract bigrams
        from nltk.tokenize import word_tokenize
        all_bigrams = []
        for message in user_messages:
            tokens = word_tokenize(message)
            # Filter stopwords
            tokens = [t for t in tokens if t not in self._get_stopwords()]
            all_bigrams.extend(list(bigrams(tokens)))
        
        # Count frequencies
        from collections import Counter
        bigram_counts = Counter(all_bigrams)
        
        return bigram_counts.most_common(top_n)
    
    def calculate_tfidf(self, sessions: List[Session]) -> Dict[str, float]:
        """
        Calculate TF-IDF scores from messages in Session objects.
        
        Returns:
            Dictionary of {word: tfidf_score}
        """
        # Extract user messages
        documents = []
        for session in sessions:
            for event in session.events:
                if event.author != "agent" and event.text:
                    documents.append(event.text)
        
        # Calculate TF-IDF
        vectorizer = TfidfVectorizer(
            max_features=100,
            stop_words='english'
        )
        tfidf_matrix = vectorizer.fit_transform(documents)
        
        # Get feature scores
        feature_names = vectorizer.get_feature_names_out()
        scores = tfidf_matrix.sum(axis=0).A1
        
        return dict(zip(feature_names, scores))
    
    def get_top_keywords(self, sessions: List[Session], n=20) -> List[str]:
        """Get top keywords from Session objects using TF-IDF."""
        tfidf_scores = self.calculate_tfidf(sessions)
        sorted_keywords = sorted(tfidf_scores.items(), key=lambda x: x[1], reverse=True)
        return [word for word, score in sorted_keywords[:n]]
    
    def generate_message_stats(self, sessions: List[Session]) -> Dict:
        """
        Calculate message length statistics (user vs agent).
        
        Returns:
            {
                "user_avg_length": float,
                "agent_avg_length": float,
                "user_avg_words": float,
                "agent_avg_words": float,
            }
        """
        user_lengths = []
        agent_lengths = []
        user_word_counts = []
        agent_word_counts = []
        
        for session in sessions:
            for event in session.events:
                if not event.text:
                    continue
                
                length = len(event.text)
                word_count = len(event.text.split())
                
                if event.author == "agent":
                    agent_lengths.append(length)
                    agent_word_counts.append(word_count)
                else:
                    user_lengths.append(length)
                    user_word_counts.append(word_count)
        
        return {
            "user_avg_length": sum(user_lengths) / len(user_lengths) if user_lengths else 0,
            "agent_avg_length": sum(agent_lengths) / len(agent_lengths) if agent_lengths else 0,
            "user_avg_words": sum(user_word_counts) / len(user_word_counts) if user_word_counts else 0,
            "agent_avg_words": sum(agent_word_counts) / len(agent_word_counts) if agent_word_counts else 0,
        }
    
    def _get_stopwords(self):
        """Get extended stopword list."""
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
        custom_stopwords = {"hey", "hi", "hello", "thanks", "please"}
        return ENGLISH_STOP_WORDS.union(custom_stopwords)
```

**Estimated Lines:** 250

#### 4.2 Create Tests

**File:** `tests/test_text_analysis.py`

**Estimated Lines:** 200

### Deliverables

- [ ] src/telemetry_analyzer/analysis/text_analysis.py (250 lines)
- [ ] tests/test_text_analysis.py (200 lines)
- [ ] Example word clouds generated

### Success Criteria

- Word clouds generated from Session objects
- Bigrams extracted correctly
- TF-IDF scores calculated
- Message stats match TEAM_REPORT (user: ~4.9 words, agent: ~17.7 words)

---

## Phase 5: Visualization Pipeline (Week 7-8)

### Objective
Generate all 28 charts from TEAM_REPORT.

### Tasks

#### 5.1 Create team_report_charts.py Module

**File:** `src/telemetry_analyzer/visualization/team_report_charts.py`

**Structure:**
```python
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from pathlib import Path
from typing import Dict

class TeamReportCharts:
    """Generate TEAM_REPORT-style visualizations."""
    
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (10, 6)
    
    # ===== Performance Charts (5) =====
    
    def response_time_distribution(self, fact_events: pd.DataFrame) -> Path:
        """Chart 1: Response time distribution histogram."""
        fig, ax = plt.subplots()
        fact_events['response_time_seconds'].hist(bins=50, ax=ax)
        ax.set_xlabel('Response Time (seconds)')
        ax.set_ylabel('Frequency')
        ax.set_title('Response Time Distribution')
        
        output_path = self.output_dir / "response_time_distribution.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def event_author_distribution(self, fact_events: pd.DataFrame) -> Path:
        """Chart 2: Event author distribution pie chart."""
        author_counts = fact_events['author'].value_counts()
        
        fig, ax = plt.subplots()
        ax.pie(author_counts.values, labels=author_counts.index, autopct='%1.1f%%')
        ax.set_title('Event Author Distribution')
        
        output_path = self.output_dir / "event_author_distribution.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def message_length_comparison(self, fact_event_topics: pd.DataFrame) -> Path:
        """Chart 3: Message length comparison (user vs agent)."""
        # Group by author and calculate mean word count
        # ... implementation
        pass
    
    def function_call_frequency(self, fact_tool_calls: pd.DataFrame) -> Path:
        """Chart 4: Function call frequency bar chart."""
        tool_counts = fact_tool_calls['tool_name'].value_counts().head(10)
        
        fig, ax = plt.subplots()
        tool_counts.plot(kind='barh', ax=ax)
        ax.set_xlabel('Frequency')
        ax.set_ylabel('Tool Name')
        ax.set_title('Top 10 Tool Calls')
        
        output_path = self.output_dir / "function_call_frequency.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def weekly_activity_pattern(self, fact_events: pd.DataFrame) -> Path:
        """Chart 5: Weekly activity pattern line chart."""
        # ... implementation
        pass
    
    # ===== User Behavior Charts (5) =====
    
    def hourly_activity_heatmap(self, fact_events: pd.DataFrame) -> Path:
        """Chart 6: Hourly activity heatmap."""
        # Pivot table: hour vs. day of week
        fact_events['day_of_week'] = pd.to_datetime(fact_events['timestamp']).dt.dayofweek
        pivot = fact_events.pivot_table(
            values='event_id',
            index='hour',
            columns='day_of_week',
            aggfunc='count',
            fill_value=0
        )
        
        fig, ax = plt.subplots(figsize=(12, 6))
        sns.heatmap(pivot, cmap='YlOrRd', ax=ax, cbar_kws={'label': 'Event Count'})
        ax.set_xlabel('Day of Week')
        ax.set_ylabel('Hour of Day')
        ax.set_title('Hourly Activity Heatmap')
        
        output_path = self.output_dir / "hourly_activity_heatmap.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def user_activity_top10(self, fact_sessions: pd.DataFrame) -> Path:
        """Chart 7: Top 10 users by session count."""
        user_counts = fact_sessions['user_id'].value_counts().head(10)
        
        fig, ax = plt.subplots()
        user_counts.plot(kind='barh', ax=ax)
        ax.set_xlabel('Session Count')
        ax.set_ylabel('User ID')
        ax.set_title('Top 10 Most Active Users')
        
        output_path = self.output_dir / "user_activity_top10.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    # ===== Topic Analysis Charts (10) =====
    
    def topic_distribution_overall(self, fact_event_topics: pd.DataFrame) -> Path:
        """Chart 8: Overall topic distribution bar chart."""
        topic_counts = fact_event_topics.groupby('topic_label').size()
        
        fig, ax = plt.subplots()
        topic_counts.plot(kind='bar', ax=ax)
        ax.set_xlabel('Topic')
        ax.set_ylabel('Message Count')
        ax.set_title('Topic Distribution (Overall)')
        ax.tick_params(axis='x', rotation=45)
        
        output_path = self.output_dir / "topic_distribution_overall.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def topic_word_importance(self, fact_topics: pd.DataFrame) -> Path:
        """Chart 9: Topic word importance (keywords per topic)."""
        # ... implementation
        pass
    
    def topic_persistence(self, fact_topics: pd.DataFrame) -> Path:
        """Chart 10: Topic persistence rates bar chart."""
        fig, ax = plt.subplots()
        fact_topics.plot(x='topic_label', y='persistence_rate', kind='bar', ax=ax)
        ax.set_xlabel('Topic')
        ax.set_ylabel('Persistence Rate')
        ax.set_title('Topic Persistence Rates')
        ax.tick_params(axis='x', rotation=45)
        
        output_path = self.output_dir / "topic_persistence.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def topic_transition_heatmap(self, fact_topic_transitions: pd.DataFrame, fact_topics: pd.DataFrame) -> Path:
        """Chart 11: Topic transition matrix heatmap."""
        # Build transition matrix
        topic_labels = fact_topics['topic_label'].tolist()
        transition_matrix = pd.DataFrame(0, index=topic_labels, columns=topic_labels)
        
        for _, row in fact_topic_transitions.iterrows():
            from_label = row['from_topic_label']
            to_label = row['to_topic_label']
            transition_matrix.loc[from_label, to_label] += 1
        
        fig, ax = plt.subplots(figsize=(10, 8))
        sns.heatmap(transition_matrix, annot=True, fmt='d', cmap='Blues', ax=ax)
        ax.set_xlabel('To Topic')
        ax.set_ylabel('From Topic')
        ax.set_title('Topic Transition Matrix')
        
        output_path = self.output_dir / "topic_transition_heatmap.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def topic_distribution_by_user(self, fact_event_topics: pd.DataFrame, top_n=10) -> Path:
        """Chart 12: Topic distribution by top N users."""
        # ... implementation
        pass
    
    def topic_distribution_over_time(self, fact_event_topics: pd.DataFrame) -> Path:
        """Chart 13: Topic distribution over time (stacked area chart)."""
        # ... implementation
        pass
    
    def topic_distribution_by_hour(self, fact_event_topics: pd.DataFrame) -> Path:
        """Chart 14: Topic distribution by hour of day."""
        # ... implementation
        pass
    
    # ===== Text Analysis Charts (5) =====
    
    def user_query_wordcloud(self, wordcloud: WordCloud) -> Path:
        """Chart 15: User query word cloud."""
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.imshow(wordcloud, interpolation='bilinear')
        ax.axis('off')
        ax.set_title('User Query Word Cloud', fontsize=16)
        
        output_path = self.output_dir / "user_query_wordcloud.png"
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
    
    def agent_response_wordcloud(self, wordcloud: WordCloud) -> Path:
        """Chart 16: Agent response word cloud."""
        # ... similar to user_query_wordcloud
        pass
    
    def bigrams_frequency(self, bigrams: List[Tuple[str, int]]) -> Path:
        """Chart 17: Top bigrams frequency bar chart."""
        # ... implementation
        pass
    
    # ===== Additional Charts =====
    
    # ... (implement remaining 11 charts to reach 28 total)
    
    def generate_all_charts(
        self, 
        fact_sessions: pd.DataFrame,
        fact_events: pd.DataFrame,
        fact_tool_calls: pd.DataFrame,
        fact_topics: pd.DataFrame,
        fact_event_topics: pd.DataFrame,
        fact_topic_transitions: pd.DataFrame,
        user_wordcloud: WordCloud,
        agent_wordcloud: WordCloud,
        bigrams: List[Tuple[str, int]]
    ) -> Dict[str, Path]:
        """
        Generate all 28 charts at once.
        
        Returns:
            Dictionary mapping chart name to output path
        """
        charts = {}
        
        # Performance
        charts['response_time_distribution'] = self.response_time_distribution(fact_events)
        charts['event_author_distribution'] = self.event_author_distribution(fact_events)
        # ... (call all 28 chart methods)
        
        return charts
```

**Estimated Lines:** 600

#### 5.2 Update visualization/__init__.py

**File:** `src/telemetry_analyzer/visualization/__init__.py`

**Content:**
```python
from telemetry_analyzer.visualization.charts import create_performance_charts
from telemetry_analyzer.visualization.team_report_charts import TeamReportCharts

__all__ = ["create_performance_charts", "TeamReportCharts"]
```

**Estimated Lines:** 10

#### 5.3 Create Tests

**File:** `tests/test_team_report_charts.py`

**Estimated Lines:** 200

### Deliverables

- [ ] src/telemetry_analyzer/visualization/team_report_charts.py (600 lines)
- [ ] Updated visualization/__init__.py (10 lines)
- [ ] tests/test_team_report_charts.py (200 lines)
- [ ] All 28 charts generated successfully

### Success Criteria

- 28 PNG charts generated
- Charts match TEAM_REPORT.md style
- All charts saved to figures/ directory
- File sizes reasonable (<500 KB each)

---

## Phase 6: Report Generation (Week 9)

### Objective
Generate TEAM_REPORT.md and TEAM_REPORT.html programmatically.

### Tasks

#### 6.1 Create team_report_generator.py Module

**File:** `src/telemetry_analyzer/reporting/team_report_generator.py`

**Structure:**
```python
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from typing import Dict
import pandas as pd

class TeamReportGenerator:
    """Generate TEAM_REPORT-style markdown and HTML reports."""
    
    def __init__(self, template_dir: Path):
        self.env = Environment(loader=FileSystemLoader(str(template_dir)))
    
    def generate_markdown(
        self,
        metrics: Dict,
        charts: Dict[str, Path],
        output_path: Path
    ) -> Path:
        """
        Generate TEAM_REPORT.md.
        
        Args:
            metrics: Dictionary of all metrics (from warehouse)
            charts: Dictionary of chart paths
            output_path: Where to save the report
        
        Returns:
            Path to generated report
        """
        template = self.env.get_template('team_report.md.j2')
        
        # Prepare data for template
        context = {
            'executive_summary': self.generate_executive_summary(metrics),
            'data_overview': self._format_data_overview(metrics),
            'performance_analysis': self._format_performance_analysis(metrics),
            'user_behavior_analysis': self._format_user_behavior(metrics),
            'topic_analysis': self._format_topic_analysis(metrics),
            'tool_usage_analysis': self._format_tool_usage(metrics),
            'text_analysis': self._format_text_analysis(metrics),
            'temporal_patterns': self._format_temporal_patterns(metrics),
            'key_insights': self.generate_insights_section(metrics),
            'recommendations': self.generate_recommendations(metrics),
            'charts': charts,
        }
        
        # Render template
        markdown_content = template.render(**context)
        
        # Write to file
        output_path.write_text(markdown_content)
        return output_path
    
    def generate_html(
        self,
        metrics: Dict,
        charts: Dict[str, Path],
        output_path: Path
    ) -> Path:
        """Generate TEAM_REPORT.html with embedded charts."""
        template = self.env.get_template('team_report.html.j2')
        
        # Convert charts to base64 for embedding
        embedded_charts = {}
        for chart_name, chart_path in charts.items():
            import base64
            with open(chart_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode()
                embedded_charts[chart_name] = f"data:image/png;base64,{image_data}"
        
        # Prepare context (same as markdown)
        context = {
            'executive_summary': self.generate_executive_summary(metrics),
            # ... (same as generate_markdown)
            'charts': embedded_charts,
        }
        
        # Render template
        html_content = template.render(**context)
        
        # Write to file
        output_path.write_text(html_content)
        return output_path
    
    def generate_executive_summary(self, metrics: Dict) -> str:
        """Generate executive summary section."""
        summary = f"""
## Executive Summary

This report analyzes {metrics['total_sessions']} agent sessions with {metrics['total_events']} events 
from {metrics['start_date']} to {metrics['end_date']}.

**Key Findings:**
- {metrics['total_users']} unique users engaged with the agent
- {metrics['top_topic_label']} was the most common topic ({metrics['top_topic_pct']:.1f}% of conversations)
- Average response time: {metrics['avg_response_time']:.2f} seconds
- {metrics['power_user_count']} power users identified ({metrics['power_user_pct']:.1f}% of users)
"""
        return summary
    
    def generate_insights_section(self, metrics: Dict) -> str:
        """Generate key insights section."""
        # ... implementation
        pass
    
    def generate_recommendations(self, metrics: Dict) -> str:
        """Generate recommendations section."""
        # ... implementation
        pass
    
    # Helper methods for formatting each section
    def _format_data_overview(self, metrics: Dict) -> Dict:
        # ... implementation
        pass
```

**Estimated Lines:** 400

#### 6.2 Create Jinja2 Templates

**File:** `src/telemetry_analyzer/templates/team_report.md.j2`

**Content:**
```jinja2
# Team Report: Agent Performance Analysis

**Generated:** {{ generated_date }}
**Period:** {{ start_date }} to {{ end_date }}
**Total Sessions:** {{ total_sessions }}
**Total Events:** {{ total_events }}

---

{{ executive_summary }}

---

## 1. Data Overview

{{ data_overview }}

---

## 2. Agent Performance Analysis

### 2.1 Response Time Distribution

![Response Time Distribution](figures/response_time_distribution.png)

{{ performance_analysis.response_time_analysis }}

### 2.2 Event Author Distribution

![Event Author Distribution](figures/event_author_distribution.png)

{{ performance_analysis.author_distribution_analysis }}

---

## 3. User Behavior Analysis

### 3.1 Hourly Activity Heatmap

![Hourly Activity Heatmap](figures/hourly_activity_heatmap.png)

{{ user_behavior_analysis.hourly_activity_analysis }}

---

## 4. Conversation Topics Analysis

### 4.1 Topic Distribution

![Topic Distribution](figures/topic_distribution_overall.png)

{{ topic_analysis.distribution_analysis }}

### 4.2 Topic Persistence

![Topic Persistence](figures/topic_persistence.png)

{{ topic_analysis.persistence_analysis }}

### 4.3 Topic Transitions

![Topic Transition Matrix](figures/topic_transition_heatmap.png)

{{ topic_analysis.transition_analysis }}

---

## 5. Function/Tool Usage Analysis

![Function Call Frequency](figures/function_call_frequency.png)

{{ tool_usage_analysis }}

---

## 6. Text Analysis

### 6.1 User Query Word Cloud

![User Query Word Cloud](figures/user_query_wordcloud.png)

### 6.2 Agent Response Word Cloud

![Agent Response Word Cloud](figures/agent_response_wordcloud.png)

{{ text_analysis }}

---

## 7. Temporal Patterns

{{ temporal_patterns }}

---

## 8. Key Insights Summary

{{ key_insights }}

---

## 9. Recommendations

{{ recommendations }}

---

**Report generated with telemetry-analyzer v{{ version }}**
```

**Estimated Lines:** 200

**File:** `src/telemetry_analyzer/templates/team_report.html.j2`

**Content:** (Similar structure to MD, with Bootstrap styling)

**Estimated Lines:** 100

#### 6.3 Create Tests

**File:** `tests/test_team_report_generator.py`

**Estimated Lines:** 200

### Deliverables

- [ ] src/telemetry_analyzer/reporting/team_report_generator.py (400 lines)
- [ ] src/telemetry_analyzer/templates/team_report.md.j2 (200 lines)
- [ ] src/telemetry_analyzer/templates/team_report.html.j2 (100 lines)
- [ ] tests/test_team_report_generator.py (200 lines)
- [ ] Example reports generated

### Success Criteria

- TEAM_REPORT.md generated programmatically
- TEAM_REPORT.html generated with embedded charts
- Reports match TEAM_REPORT.md structure
- All sections populated correctly

---

## Phase 7: CLI Integration (Week 9)

### Objective
Add CLI commands for TEAM_REPORT generation.

### Tasks

#### 7.1 Update cli.py

**File:** `src/telemetry_analyzer/cli.py`

**Add Commands:**
```python
@cli.command()
@click.option('--warehouse-dir', type=click.Path(exists=True), required=True)
@click.option('--start-date', type=str, required=True)
@click.option('--end-date', type=str, required=True)
@click.option('--output-dir', type=click.Path(), required=True)
@click.option('--n-topics', type=int, default=5)
def generate_team_report(warehouse_dir, start_date, end_date, output_dir, n_topics):
    """Generate TEAM_REPORT-style analysis."""
    import pandas as pd
    from telemetry_analyzer.analysis.text_analysis import TextAnalyzer
    from telemetry_analyzer.visualization.team_report_charts import TeamReportCharts
    from telemetry_analyzer.reporting.team_report_generator import TeamReportGenerator
    import json
    import gzip
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Step 1: Load fact tables from warehouse
    click.echo("Loading fact tables...")
    fact_sessions = pd.read_csv(f"{warehouse_dir}/*/fact_sessions.csv")
    fact_events = pd.read_csv(f"{warehouse_dir}/*/fact_events.csv")
    fact_tool_calls = pd.read_csv(f"{warehouse_dir}/*/fact_tool_calls.csv")
    fact_topics = pd.read_csv(f"{warehouse_dir}/*/fact_topics.csv")
    fact_event_topics = pd.read_csv(f"{warehouse_dir}/*/fact_event_topics.csv")
    fact_topic_transitions = pd.read_csv(f"{warehouse_dir}/*/fact_topic_transitions.csv")
    
    # Step 2: Load sessions.json.gz for text analysis
    click.echo("Loading sessions for text analysis...")
    sessions = []
    for sessions_file in Path(warehouse_dir).glob("*/sessions.json.gz"):
        with gzip.open(sessions_file, 'rt') as f:
            sessions.extend(json.load(f))
    
    # Step 3: Generate word clouds and bigrams
    click.echo("Generating text analysis...")
    text_analyzer = TextAnalyzer()
    user_wordcloud = text_analyzer.generate_word_cloud(sessions, filter_user_only=True)
    agent_wordcloud = text_analyzer.generate_word_cloud(sessions, filter_user_only=False)
    bigrams = text_analyzer.extract_bigrams(sessions)
    message_stats = text_analyzer.generate_message_stats(sessions)
    
    # Step 4: Generate all charts
    click.echo("Generating visualizations...")
    charts_gen = TeamReportCharts(output_dir / "figures")
    charts = charts_gen.generate_all_charts(
        fact_sessions=fact_sessions,
        fact_events=fact_events,
        fact_tool_calls=fact_tool_calls,
        fact_topics=fact_topics,
        fact_event_topics=fact_event_topics,
        fact_topic_transitions=fact_topic_transitions,
        user_wordcloud=user_wordcloud,
        agent_wordcloud=agent_wordcloud,
        bigrams=bigrams
    )
    click.echo(f"Generated {len(charts)} charts")
    
    # Step 5: Prepare metrics
    metrics = {
        'total_sessions': len(fact_sessions),
        'total_events': len(fact_events),
        'total_users': fact_sessions['user_id'].nunique(),
        'start_date': start_date,
        'end_date': end_date,
        'avg_response_time': fact_events['response_time_seconds'].mean(),
        # ... (add more metrics)
    }
    
    # Step 6: Generate reports
    click.echo("Generating reports...")
    report_gen = TeamReportGenerator(template_dir=Path(__file__).parent / "templates")
    
    md_path = report_gen.generate_markdown(
        metrics=metrics,
        charts=charts,
        output_path=output_dir / "TEAM_REPORT.md"
    )
    click.echo(f"Generated: {md_path}")
    
    html_path = report_gen.generate_html(
        metrics=metrics,
        charts=charts,
        output_path=output_dir / "TEAM_REPORT.html"
    )
    click.echo(f"Generated: {html_path}")
    
    click.echo(f"\n✅ TEAM_REPORT generated in {output_dir}")


@cli.command()
@click.option('--warehouse-dir', type=click.Path(exists=True), required=True)
@click.option('--start-date', type=str, required=True)
@click.option('--end-date', type=str, required=True)
@click.option('--n-topics', type=int, default=5)
@click.option('--output', type=click.Path(), required=True)
def analyze_topics(warehouse_dir, start_date, end_date, n_topics, output):
    """Run topic modeling only (no full report)."""
    # ... implementation


@cli.command()
@click.option('--warehouse-dir', type=click.Path(exists=True), required=True)
@click.option('--start-date', type=str, required=True)
@click.option('--end-date', type=str, required=True)
@click.option('--output', type=click.Path(), required=True)
def segment_users(warehouse_dir, start_date, end_date, output):
    """Segment users (no full report)."""
    # ... implementation
```

**Estimated Lines:** +200

#### 7.2 Update docs/QUICKSTART.md

**File:** `docs/QUICKSTART.md`

**Add Section:**
```markdown
## Generate TEAM_REPORT

Generate a comprehensive analysis report with topic modeling, user segmentation, and visualizations:

```bash
# Full TEAM_REPORT
uv run telemetry-analyzer generate-team-report \
  --warehouse-dir ./warehouse \
  --start-date 2026-01-27 \
  --end-date 2026-02-20 \
  --output-dir ./reports/team-report

# Output:
# reports/team-report/
#   TEAM_REPORT.md
#   TEAM_REPORT.html
#   figures/ (28 charts)
```

**Estimated Lines:** +50

### Deliverables

- [ ] Updated cli.py (+200 lines)
- [ ] Updated docs/QUICKSTART.md (+50 lines)
- [ ] Example usage documented
- [ ] CLI help text complete

### Success Criteria

- `generate-team-report` command works end-to-end
- `analyze-topics` command works
- `segment-users` command works
- All commands documented
- Help text clear and useful

---

## Phase 8: Testing & Validation (Week 10)

### Objective
Ensure all features work end-to-end and validate against TEAM_REPORT.md.

### Tasks

#### 8.1 Create Integration Test

**File:** `tests/integration/test_full_team_report_pipeline.py`

**Content:**
```python
import pytest
from pathlib import Path
import pandas as pd

def test_full_pipeline():
    """Test full pipeline from warehouse export to report generation."""
    
    # Step 1: Download sessions (or use test data)
    # ... setup
    
    # Step 2: Export to warehouse
    from telemetry_analyzer.reporting.warehouse_exporter import WarehouseExporter
    exporter = WarehouseExporter()
    exporter.export_partitioned(sessions, format="csv", output_dir="test_warehouse")
    
    # Verify all fact tables created
    assert Path("test_warehouse/2026-01-27/fact_sessions.csv").exists()
    assert Path("test_warehouse/2026-01-27/fact_topics.csv").exists()
    assert Path("test_warehouse/2026-01-27/fact_event_topics.csv").exists()
    assert Path("test_warehouse/2026-01-27/sessions.json.gz").exists()
    
    # Step 3: Generate TEAM_REPORT
    # ... (call generate_team_report logic)
    
    # Verify reports generated
    assert Path("test_output/TEAM_REPORT.md").exists()
    assert Path("test_output/TEAM_REPORT.html").exists()
    assert len(list(Path("test_output/figures").glob("*.png"))) == 28
    
    # Step 4: Validate report structure
    report_content = Path("test_output/TEAM_REPORT.md").read_text()
    assert "Executive Summary" in report_content
    assert "Topic Distribution" in report_content
    assert "User Behavior Analysis" in report_content
```

**Estimated Lines:** 200

#### 8.2 Create Validation Script

**File:** `tests/integration/validate_team_report.py`

**Content:**
```python
"""
Validate generated TEAM_REPORT against original TEAM_REPORT.md structure.
"""
import argparse
from pathlib import Path

def validate_report_structure(report_path: Path, expected_path: Path):
    """Compare section headers and structure."""
    # ... implementation
    pass

def validate_topic_assignments(warehouse_dir: Path):
    """Validate topic assignments are consistent."""
    # ... implementation
    pass

def validate_chart_count(figures_dir: Path, expected_count=28):
    """Validate all charts were generated."""
    # ... implementation
    pass

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--actual", type=Path, required=True)
    args = parser.parse_args()
    
    validate_report_structure(args.actual, args.expected)
    print("✅ Validation passed")
```

**Estimated Lines:** 150

#### 8.3 Update Existing Unit Tests

- tests/test_warehouse_export.py (+50 lines)
- tests/test_metrics.py (+50 lines)

**Estimated Lines:** +100

### Deliverables

- [ ] tests/integration/test_full_team_report_pipeline.py (200 lines)
- [ ] tests/integration/validate_team_report.py (150 lines)
- [ ] Updated unit tests (+100 lines)
- [ ] 95%+ test coverage on new code
- [ ] All tests passing

### Success Criteria

- Full pipeline test passes
- Validation script confirms structure matches TEAM_REPORT.md
- All 28 charts generated
- Topic assignments consistent
- Test coverage >= 95% on new code

---

## Implementation Checklist

### Phase 1: Foundation & Schema
- [ ] Update warehouse_exporter.py (+400 lines)
- [ ] Create docs/warehouse_schema.md (150 lines)
- [ ] Update tests/test_warehouse_export.py (+100 lines)
- [ ] Verify backward compatibility
- [ ] All existing tests passing

### Phase 2: Topic Modeling
- [ ] Create src/telemetry_analyzer/analysis/topic_modeling.py (300 lines)
- [ ] Create src/telemetry_analyzer/analysis/__init__.py (10 lines)
- [ ] Update warehouse_exporter.py (+150 lines)
- [ ] Create tests/test_topic_modeling.py (200 lines)
- [ ] Integration test passing

### Phase 3: User Segmentation
- [ ] Create src/telemetry_analyzer/analysis/user_segmentation.py (150 lines)
- [ ] Update warehouse_exporter.py (+50 lines)
- [ ] Create tests/test_user_segmentation.py (150 lines)
- [ ] Integration test passing

### Phase 4: Text Analysis
- [ ] Create src/telemetry_analyzer/analysis/text_analysis.py (250 lines)
- [ ] Create tests/test_text_analysis.py (200 lines)
- [ ] Example word clouds generated

### Phase 5: Visualizations
- [ ] Create src/telemetry_analyzer/visualization/team_report_charts.py (600 lines)
- [ ] Update visualization/__init__.py (10 lines)
- [ ] Create tests/test_team_report_charts.py (200 lines)
- [ ] All 28 charts generated

### Phase 6: Report Generation
- [ ] Create src/telemetry_analyzer/reporting/team_report_generator.py (400 lines)
- [ ] Create src/telemetry_analyzer/templates/team_report.md.j2 (200 lines)
- [ ] Create src/telemetry_analyzer/templates/team_report.html.j2 (100 lines)
- [ ] Create tests/test_team_report_generator.py (200 lines)
- [ ] Example reports generated

### Phase 7: CLI Integration
- [ ] Update cli.py (+200 lines)
- [ ] Update docs/QUICKSTART.md (+50 lines)
- [ ] All commands documented

### Phase 8: Testing & Validation
- [ ] Create tests/integration/test_full_team_report_pipeline.py (200 lines)
- [ ] Create tests/integration/validate_team_report.py (150 lines)
- [ ] Update unit tests (+100 lines)
- [ ] 95%+ test coverage
- [ ] Validation passed

### Dependencies
- [ ] Update pyproject.toml (add jinja2, beautifulsoup4)
- [ ] Run `uv lock`
- [ ] Test all imports

---

## Testing Strategy

### Unit Tests
- **topic_modeling.py:** Test LDA fitting, keyword extraction, persistence calculation
- **user_segmentation.py:** Test segment classification logic
- **text_analysis.py:** Test word cloud generation, bigram extraction
- **team_report_charts.py:** Test chart generation for each of 28 charts
- **team_report_generator.py:** Test report generation, template rendering

### Integration Tests
- **test_full_team_report_pipeline.py:** End-to-end test from warehouse export to report
- **test_warehouse_export.py:** Test all fact table generation
- **validate_team_report.py:** Compare generated report with expected structure

### Validation Tests
- **Structure validation:** Check all sections present in TEAM_REPORT.md
- **Chart validation:** Verify all 28 charts generated
- **Topic validation:** Check topic assignments consistent
- **Metrics validation:** Compare key metrics with expected values

---

## Rollout Plan

### Week 1-2: Foundation
1. Update dependencies
2. Implement schema changes
3. Test warehouse export with new tables

### Week 3-4: Topic Modeling
1. Implement LDA pipeline
2. Test topic assignments
3. Validate persistence calculations

### Week 5: User Segmentation
1. Implement segmentation logic
2. Test segment classification
3. Validate segment distribution

### Week 6: Text Analysis
1. Implement text analysis tools
2. Test word cloud generation
3. Test bigram extraction

### Week 7-8: Visualizations
1. Implement chart generation (batch 1: 14 charts)
2. Implement chart generation (batch 2: 14 charts)
3. Test all charts

### Week 9: Report Generation & CLI
1. Implement report generator
2. Create Jinja2 templates
3. Add CLI commands
4. Test end-to-end

### Week 10: Testing & Validation
1. Run full integration tests
2. Validate against TEAM_REPORT.md
3. Fix any bugs
4. Final documentation review

---

## Success Metrics

### Quantitative
- ✅ All 7 fact tables generated
- ✅ All 28 charts generated
- ✅ Test coverage >= 95% on new code
- ✅ Storage increase <= 3x (target: 2.4x)
- ✅ Report generation time < 5 minutes

### Qualitative
- ✅ Report structure matches TEAM_REPORT.md
- ✅ Topic labels make sense
- ✅ User segments align with expectations
- ✅ Charts are clear and informative
- ✅ CLI is intuitive and well-documented

---

## Risk Mitigation

### Technical Risks
1. **LDA topic quality:** Mitigate with keyword validation and manual review
2. **Storage growth:** Monitor closely, implement compression if needed
3. **Performance:** Profile and optimize slow queries
4. **Dependencies:** Pin versions in pyproject.toml

### Process Risks
1. **Scope creep:** Stick to 28 charts, no more
2. **Timeline slippage:** Prioritize core features, defer polish
3. **Testing gaps:** Maintain 95% coverage threshold

---

**Plan Prepared By:** Claude Sonnet 4.5
**Date:** 2026-03-06
**Next Steps:** Begin Phase 1 implementation

