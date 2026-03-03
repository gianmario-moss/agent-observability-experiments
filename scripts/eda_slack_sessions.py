#!/usr/bin/env python3
"""
Exploratory Data Analysis for Slack Sessions

Analyzes downloaded Slack session data from a Google ADK receipt-chasing agent
to extract insights about user behavior, agent performance, conversation patterns,
and tool usage.

Author: Generated for agent-observability-experiments
Date: 2026-02-25
"""

import json
import re
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter, defaultdict
from typing import Dict, List, Any, Tuple
import warnings

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation, NMF

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Configuration
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# File paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR
DOCS_DIR = BASE_DIR / "docs"
FIGURES_DIR = DOCS_DIR / "figures" / "slack_sessions"

# Create output directories
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Matplotlib style configuration
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['savefig.bbox'] = 'tight'
plt.rcParams['font.size'] = 10


# ============================================================================
# DATA LOADING FUNCTIONS
# ============================================================================

def load_json_data(filepath: Path) -> List[Dict]:
    """Load and parse JSON data from file.

    Args:
        filepath: Path to JSON file

    Returns:
        List of parsed JSON objects
    """
    print(f"Loading {filepath.name}...")
    with open(filepath, 'r') as f:
        data = json.load(f)
    print(f"  Loaded {len(data)} records")
    return data


def parse_sessions(data: List[Dict]) -> pd.DataFrame:
    """Parse session-level data into DataFrame.

    Args:
        data: List of session dictionaries

    Returns:
        DataFrame with session-level fields
    """
    print("Parsing session data...")
    sessions = []

    for session in data:
        raw_session = session.get('raw_session', {})
        session_state = raw_session.get('sessionState', {})

        sessions.append({
            'session_id': session.get('session_short_id'),
            'session_full_id': session.get('session_id'),
            'created_time': session.get('created_time'),
            'updated_time': session.get('updated_time'),
            'category': session.get('category'),
            'organisation_id': session_state.get('organisation_id'),
            'slack_user_id': session_state.get('slack_user_id'),
            'user_id': raw_session.get('userId'),
            'event_count': len(session.get('events', [])),
            'has_events': len(session.get('events', [])) > 0,
        })

    df = pd.DataFrame(sessions)
    print(f"  Parsed {len(df)} sessions")
    return df


def parse_events(data: List[Dict]) -> pd.DataFrame:
    """Extract and flatten event data from sessions.

    Args:
        data: List of session dictionaries

    Returns:
        DataFrame with event-level fields
    """
    print("Parsing event data...")
    events = []

    for session in data:
        session_id = session.get('session_short_id')
        session_state = session.get('raw_session', {}).get('sessionState', {})

        for event in session.get('events', []):
            # Extract function calls
            function_calls = event.get('function_calls', [])
            function_names = [fc.get('name') for fc in function_calls]

            events.append({
                'session_id': session_id,
                'event_id': event.get('event_id'),
                'timestamp': event.get('timestamp'),
                'author': event.get('author'),
                'text': event.get('text', ''),
                'invocation_id': event.get('invocation_id'),
                'function_call_count': len(function_calls),
                'function_names': function_names,
                'has_function_calls': len(function_calls) > 0,
                'organisation_id': session_state.get('organisation_id'),
                'slack_user_id': session_state.get('slack_user_id'),
            })

    df = pd.DataFrame(events)
    print(f"  Parsed {len(df)} events")
    return df


def merge_session_events(sessions_df: pd.DataFrame, events_df: pd.DataFrame) -> pd.DataFrame:
    """Merge session metadata with events.

    Args:
        sessions_df: Session-level DataFrame
        events_df: Event-level DataFrame

    Returns:
        Merged DataFrame with both session and event fields
    """
    print("Merging session and event data...")
    merged = events_df.merge(
        sessions_df[['session_id', 'created_time', 'updated_time', 'category']],
        on='session_id',
        how='left',
        suffixes=('_event', '_session')
    )
    print(f"  Merged {len(merged)} records")
    return merged


# ============================================================================
# PREPROCESSING FUNCTIONS
# ============================================================================

def parse_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """Convert timestamp strings to datetime objects.

    Args:
        df: DataFrame with timestamp columns

    Returns:
        DataFrame with parsed datetime columns
    """
    print("Parsing timestamps...")

    # Session timestamps
    if 'created_time' in df.columns:
        df['created_time'] = pd.to_datetime(df['created_time'])
    if 'updated_time' in df.columns:
        df['updated_time'] = pd.to_datetime(df['updated_time'])

    # Event timestamps
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'])

    return df


def extract_time_features(df: pd.DataFrame, timestamp_col: str = 'timestamp') -> pd.DataFrame:
    """Extract time-based features from timestamps.

    Args:
        df: DataFrame with timestamp column
        timestamp_col: Name of timestamp column

    Returns:
        DataFrame with additional time features
    """
    print(f"Extracting time features from {timestamp_col}...")

    if timestamp_col in df.columns:
        df['hour'] = df[timestamp_col].dt.hour
        df['day_of_week'] = df[timestamp_col].dt.dayofweek  # 0=Monday, 6=Sunday
        df['day_name'] = df[timestamp_col].dt.day_name()
        df['date'] = df[timestamp_col].dt.date
        df['week'] = df[timestamp_col].dt.isocalendar().week
        df['is_weekend'] = df['day_of_week'].isin([5, 6])

    return df


def compute_durations(sessions_df: pd.DataFrame, events_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Compute duration metrics for sessions and events.

    Args:
        sessions_df: Session-level DataFrame
        events_df: Event-level DataFrame

    Returns:
        Tuple of (sessions_df with durations, events_df with durations)
    """
    print("Computing durations...")

    # Session duration
    if 'created_time' in sessions_df.columns and 'updated_time' in sessions_df.columns:
        sessions_df['session_duration_seconds'] = (
            sessions_df['updated_time'] - sessions_df['created_time']
        ).dt.total_seconds()
        sessions_df['session_duration_minutes'] = sessions_df['session_duration_seconds'] / 60
        sessions_df['session_duration_hours'] = sessions_df['session_duration_minutes'] / 60

    # Inter-event duration (time between consecutive events)
    if 'timestamp' in events_df.columns:
        events_df = events_df.sort_values(['session_id', 'timestamp'])
        events_df['prev_timestamp'] = events_df.groupby('session_id')['timestamp'].shift(1)
        events_df['inter_event_seconds'] = (
            events_df['timestamp'] - events_df['prev_timestamp']
        ).dt.total_seconds()

        # Response time (time from user message to agent response)
        events_df['prev_author'] = events_df.groupby('session_id')['author'].shift(1)
        events_df['is_agent_response'] = (
            (events_df['author'] == 'receipt_agent') &
            (events_df['prev_author'] == 'user')
        )
        events_df['agent_response_time_seconds'] = events_df.apply(
            lambda row: row['inter_event_seconds'] if row['is_agent_response'] else np.nan,
            axis=1
        )

    return sessions_df, events_df


def clean_text(text: str) -> str:
    """Clean and preprocess text.

    Args:
        text: Raw text string

    Returns:
        Cleaned text
    """
    if pd.isna(text) or text == '':
        return ''

    # Convert to lowercase
    text = text.lower()

    # Remove URLs
    text = re.sub(r'http\S+|www\S+', '', text)

    # Remove special characters but keep spaces
    text = re.sub(r'[^a-z0-9\s]', ' ', text)

    # Remove extra whitespace
    text = ' '.join(text.split())

    return text


# ============================================================================
# ANALYSIS FUNCTIONS
# ============================================================================

def analyze_sessions(sessions_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute session-level statistics.

    Args:
        sessions_df: Session-level DataFrame

    Returns:
        Dictionary of session metrics
    """
    print("Analyzing sessions...")

    stats = {
        'total_sessions': len(sessions_df),
        'sessions_with_events': sessions_df['has_events'].sum(),
        'sessions_without_events': (~sessions_df['has_events']).sum(),
        'slack_sessions': (sessions_df['category'] == 'slack').sum(),
        'date_range_start': sessions_df['created_time'].min(),
        'date_range_end': sessions_df['created_time'].max(),
        'date_range_days': (sessions_df['created_time'].max() - sessions_df['created_time'].min()).days,
    }

    if 'session_duration_seconds' in sessions_df.columns:
        durations = sessions_df[sessions_df['has_events']]['session_duration_seconds']
        stats.update({
            'avg_session_duration_seconds': durations.mean(),
            'median_session_duration_seconds': durations.median(),
            'std_session_duration_seconds': durations.std(),
            'min_session_duration_seconds': durations.min(),
            'max_session_duration_seconds': durations.max(),
            'p25_session_duration_seconds': durations.quantile(0.25),
            'p75_session_duration_seconds': durations.quantile(0.75),
            'p90_session_duration_seconds': durations.quantile(0.90),
            'p95_session_duration_seconds': durations.quantile(0.95),
        })

    # Event count statistics
    event_counts = sessions_df[sessions_df['has_events']]['event_count']
    stats.update({
        'avg_events_per_session': event_counts.mean(),
        'median_events_per_session': event_counts.median(),
        'min_events_per_session': event_counts.min(),
        'max_events_per_session': event_counts.max(),
        'std_events_per_session': event_counts.std(),
    })

    # User and organization statistics
    if 'slack_user_id' in sessions_df.columns:
        stats['unique_users'] = sessions_df['slack_user_id'].nunique()
        stats['unique_organisations'] = sessions_df['organisation_id'].nunique()

    return stats


def analyze_events(events_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute event-level statistics.

    Args:
        events_df: Event-level DataFrame

    Returns:
        Dictionary of event metrics
    """
    print("Analyzing events...")

    stats = {
        'total_events': len(events_df),
        'user_events': (events_df['author'] == 'user').sum(),
        'agent_events': (events_df['author'] == 'receipt_agent').sum(),
        'events_with_function_calls': events_df['has_function_calls'].sum(),
        'total_function_calls': events_df['function_call_count'].sum(),
    }

    # User vs agent ratio
    if stats['user_events'] > 0:
        stats['agent_to_user_ratio'] = stats['agent_events'] / stats['user_events']

    # Text length statistics
    events_df['text_length'] = events_df['text'].str.len()
    events_df['word_count'] = events_df['text'].apply(lambda x: len(str(x).split()))

    user_events = events_df[events_df['author'] == 'user']
    agent_events = events_df[events_df['author'] == 'receipt_agent']

    if len(user_events) > 0:
        stats.update({
            'avg_user_text_length': user_events['text_length'].mean(),
            'avg_user_word_count': user_events['word_count'].mean(),
            'median_user_word_count': user_events['word_count'].median(),
        })

    if len(agent_events) > 0:
        stats.update({
            'avg_agent_text_length': agent_events['text_length'].mean(),
            'avg_agent_word_count': agent_events['word_count'].mean(),
            'median_agent_word_count': agent_events['word_count'].median(),
        })

    # Response time statistics
    if 'agent_response_time_seconds' in events_df.columns:
        response_times = events_df['agent_response_time_seconds'].dropna()
        if len(response_times) > 0:
            stats.update({
                'avg_agent_response_time_seconds': response_times.mean(),
                'median_agent_response_time_seconds': response_times.median(),
                'min_agent_response_time_seconds': response_times.min(),
                'max_agent_response_time_seconds': response_times.max(),
                'p90_agent_response_time_seconds': response_times.quantile(0.90),
                'p95_agent_response_time_seconds': response_times.quantile(0.95),
            })

    # Conversation turn statistics
    stats['unique_invocations'] = events_df['invocation_id'].nunique()
    stats['avg_events_per_invocation'] = len(events_df) / stats['unique_invocations']

    return stats


def analyze_temporal_patterns(events_df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze time-based patterns in events.

    Args:
        events_df: Event-level DataFrame

    Returns:
        Dictionary of temporal metrics
    """
    print("Analyzing temporal patterns...")

    stats = {}

    if 'hour' in events_df.columns:
        hourly_counts = events_df['hour'].value_counts().sort_index()
        stats['peak_hour'] = hourly_counts.idxmax()
        stats['peak_hour_count'] = hourly_counts.max()
        stats['hourly_distribution'] = hourly_counts.to_dict()

    if 'day_of_week' in events_df.columns:
        daily_counts = events_df['day_name'].value_counts()
        stats['peak_day'] = daily_counts.idxmax()
        stats['peak_day_count'] = daily_counts.max()
        stats['weekend_events'] = events_df['is_weekend'].sum()
        stats['weekday_events'] = (~events_df['is_weekend']).sum()

    if 'date' in events_df.columns:
        daily_events = events_df.groupby('date').size()
        stats['avg_events_per_day'] = daily_events.mean()
        stats['max_events_per_day'] = daily_events.max()
        stats['busiest_date'] = daily_events.idxmax()

    return stats


def analyze_function_calls(events_df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze tool/function call patterns.

    Args:
        events_df: Event-level DataFrame

    Returns:
        Dictionary of function call metrics
    """
    print("Analyzing function calls...")

    stats = {}

    # Extract all function names
    all_functions = []
    for func_list in events_df['function_names']:
        all_functions.extend(func_list)

    if all_functions:
        function_counts = Counter(all_functions)
        stats['unique_functions'] = len(function_counts)
        stats['most_common_function'] = function_counts.most_common(1)[0][0]
        stats['most_common_function_count'] = function_counts.most_common(1)[0][1]
        stats['function_distribution'] = dict(function_counts.most_common(10))

    # Function calls per session
    session_func_calls = events_df.groupby('session_id')['function_call_count'].sum()
    stats['avg_function_calls_per_session'] = session_func_calls.mean()
    stats['sessions_with_function_calls'] = (session_func_calls > 0).sum()
    stats['sessions_without_function_calls'] = (session_func_calls == 0).sum()

    return stats


def analyze_text_nlp(events_df: pd.DataFrame) -> Dict[str, Any]:
    """Perform NLP analysis on event text.

    Args:
        events_df: Event-level DataFrame

    Returns:
        Dictionary of NLP metrics and results
    """
    print("Analyzing text with NLP...")

    stats = {}

    # Separate user and agent messages
    user_texts = events_df[events_df['author'] == 'user']['text'].dropna()
    agent_texts = events_df[events_df['author'] == 'receipt_agent']['text'].dropna()

    # Clean texts
    user_texts_clean = user_texts.apply(clean_text)
    agent_texts_clean = agent_texts.apply(clean_text)

    # Remove empty strings
    user_texts_clean = user_texts_clean[user_texts_clean != '']
    agent_texts_clean = agent_texts_clean[agent_texts_clean != '']

    # TF-IDF analysis for user queries
    if len(user_texts_clean) > 0:
        try:
            tfidf = TfidfVectorizer(
                max_features=20,
                stop_words='english',
                ngram_range=(1, 1),
                min_df=2
            )
            tfidf_matrix = tfidf.fit_transform(user_texts_clean)
            feature_names = tfidf.get_feature_names_out()

            # Get average TF-IDF scores
            avg_tfidf = tfidf_matrix.mean(axis=0).A1
            top_keywords = sorted(zip(feature_names, avg_tfidf), key=lambda x: x[1], reverse=True)
            stats['top_user_keywords_tfidf'] = dict(top_keywords[:10])
        except Exception as e:
            print(f"  TF-IDF analysis failed: {e}")
            stats['top_user_keywords_tfidf'] = {}

    # Bigram analysis
    if len(user_texts_clean) > 5:
        try:
            bigram_vectorizer = CountVectorizer(
                ngram_range=(2, 2),
                stop_words='english',
                max_features=20,
                min_df=2
            )
            bigram_matrix = bigram_vectorizer.fit_transform(user_texts_clean)
            bigram_counts = bigram_matrix.sum(axis=0).A1
            bigram_names = bigram_vectorizer.get_feature_names_out()
            top_bigrams = sorted(zip(bigram_names, bigram_counts), key=lambda x: x[1], reverse=True)
            stats['top_user_bigrams'] = dict(top_bigrams[:10])
        except Exception as e:
            print(f"  Bigram analysis failed: {e}")
            stats['top_user_bigrams'] = {}

    # Topic modeling (LDA)
    if len(user_texts_clean) > 10:
        try:
            n_topics = min(5, len(user_texts_clean) // 3)
            vectorizer = CountVectorizer(
                max_features=100,
                stop_words='english',
                min_df=2
            )
            doc_term_matrix = vectorizer.fit_transform(user_texts_clean)

            lda = LatentDirichletAllocation(
                n_components=n_topics,
                random_state=RANDOM_SEED,
                max_iter=20
            )
            lda.fit(doc_term_matrix)

            feature_names = vectorizer.get_feature_names_out()
            topics = {}
            for topic_idx, topic in enumerate(lda.components_):
                top_words_idx = topic.argsort()[-5:][::-1]
                top_words = [feature_names[i] for i in top_words_idx]
                topics[f'topic_{topic_idx + 1}'] = top_words

            stats['lda_topics'] = topics
            stats['n_topics'] = n_topics
        except Exception as e:
            print(f"  Topic modeling failed: {e}")
            stats['lda_topics'] = {}

    return stats


def analyze_telemetry(sessions_df: pd.DataFrame, events_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute detailed telemetry metrics.

    Args:
        sessions_df: Session-level DataFrame
        events_df: Event-level DataFrame

    Returns:
        Dictionary of telemetry metrics
    """
    print("Analyzing telemetry metrics...")

    stats = {}

    # Message telemetry
    if 'text_length' in events_df.columns:
        stats['avg_message_length'] = events_df['text_length'].mean()
        stats['median_message_length'] = events_df['text_length'].median()

    # Duration telemetry
    if 'inter_event_seconds' in events_df.columns:
        inter_event_times = events_df['inter_event_seconds'].dropna()
        if len(inter_event_times) > 0:
            stats['avg_inter_event_seconds'] = inter_event_times.mean()
            stats['median_inter_event_seconds'] = inter_event_times.median()
            stats['p90_inter_event_seconds'] = inter_event_times.quantile(0.90)

    # Engagement scoring
    if 'session_duration_seconds' in sessions_df.columns and 'event_count' in sessions_df.columns:
        active_sessions = sessions_df[sessions_df['has_events']].copy()

        # Normalize metrics for engagement score
        active_sessions['duration_norm'] = (
            (active_sessions['session_duration_seconds'] - active_sessions['session_duration_seconds'].min()) /
            (active_sessions['session_duration_seconds'].max() - active_sessions['session_duration_seconds'].min() + 1e-10)
        )
        active_sessions['events_norm'] = (
            (active_sessions['event_count'] - active_sessions['event_count'].min()) /
            (active_sessions['event_count'].max() - active_sessions['event_count'].min() + 1e-10)
        )

        # Engagement score (weighted average)
        active_sessions['engagement_score'] = (
            0.4 * active_sessions['events_norm'] +
            0.3 * active_sessions['duration_norm'] +
            0.3 * (active_sessions['event_count'] > 2).astype(float)
        )

        stats['avg_engagement_score'] = active_sessions['engagement_score'].mean()
        stats['median_engagement_score'] = active_sessions['engagement_score'].median()

    return stats


# ============================================================================
# VISUALIZATION FUNCTIONS
# ============================================================================

def plot_session_distributions(sessions_df: pd.DataFrame, output_dir: Path):
    """Generate session distribution visualizations.

    Args:
        sessions_df: Session-level DataFrame
        output_dir: Directory to save figures
    """
    print("Generating session distribution plots...")

    # 1. Sessions over time
    fig, ax = plt.subplots(figsize=(14, 6))
    sessions_df['created_date'] = sessions_df['created_time'].dt.date
    daily_sessions = sessions_df.groupby('created_date').size()
    ax.plot(daily_sessions.index, daily_sessions.values, marker='o', linewidth=2)
    ax.set_xlabel('Date')
    ax.set_ylabel('Number of Sessions')
    ax.set_title('Session Creation Over Time')
    ax.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_dir / 'sessions_over_time.png')
    plt.close()

    # 2. Events per session distribution
    active_sessions = sessions_df[sessions_df['has_events']]
    if len(active_sessions) > 0:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.hist(active_sessions['event_count'], bins=30, edgecolor='black', alpha=0.7)
        ax.axvline(active_sessions['event_count'].mean(), color='red', linestyle='--',
                   label=f'Mean: {active_sessions["event_count"].mean():.1f}')
        ax.axvline(active_sessions['event_count'].median(), color='green', linestyle='--',
                   label=f'Median: {active_sessions["event_count"].median():.1f}')
        ax.set_xlabel('Events per Session')
        ax.set_ylabel('Frequency')
        ax.set_title('Distribution of Events per Session')
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_dir / 'events_per_session_dist.png')
        plt.close()

    # 3. Session duration distribution
    if 'session_duration_minutes' in sessions_df.columns:
        active_sessions = sessions_df[sessions_df['has_events']]
        if len(active_sessions) > 0:
            fig, ax = plt.subplots(figsize=(12, 6))
            durations = active_sessions['session_duration_minutes']
            ax.hist(durations, bins=50, edgecolor='black', alpha=0.7)
            ax.axvline(durations.mean(), color='red', linestyle='--',
                       label=f'Mean: {durations.mean():.1f} min')
            ax.axvline(durations.median(), color='green', linestyle='--',
                       label=f'Median: {durations.median():.1f} min')
            ax.axvline(durations.quantile(0.95), color='orange', linestyle='--',
                       label=f'95th %ile: {durations.quantile(0.95):.1f} min')
            ax.set_xlabel('Session Duration (minutes)')
            ax.set_ylabel('Frequency')
            ax.set_title('Distribution of Session Duration')
            ax.legend()
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(output_dir / 'session_duration_dist.png')
            plt.close()

    # 4. Top users by session count
    if 'slack_user_id' in sessions_df.columns:
        user_sessions = sessions_df['slack_user_id'].value_counts().head(10)
        if len(user_sessions) > 0:
            fig, ax = plt.subplots(figsize=(12, 6))
            user_sessions.plot(kind='barh', ax=ax, color='steelblue')
            ax.set_xlabel('Number of Sessions')
            ax.set_ylabel('User ID')
            ax.set_title('Top 10 Users by Session Count')
            ax.grid(True, alpha=0.3, axis='x')
            plt.tight_layout()
            plt.savefig(output_dir / 'user_activity_top10.png')
            plt.close()

    # 5. Top organizations by session count
    if 'organisation_id' in sessions_df.columns:
        org_sessions = sessions_df['organisation_id'].value_counts().head(10)
        if len(org_sessions) > 0:
            fig, ax = plt.subplots(figsize=(12, 6))
            org_sessions.plot(kind='barh', ax=ax, color='coral')
            ax.set_xlabel('Number of Sessions')
            ax.set_ylabel('Organization ID')
            ax.set_title('Top 10 Organizations by Session Count')
            ax.grid(True, alpha=0.3, axis='x')
            plt.tight_layout()
            plt.savefig(output_dir / 'org_activity_top10.png')
            plt.close()


def plot_event_distributions(events_df: pd.DataFrame, output_dir: Path):
    """Generate event distribution visualizations.

    Args:
        events_df: Event-level DataFrame
        output_dir: Directory to save figures
    """
    print("Generating event distribution plots...")

    # 6. Event author distribution
    author_counts = events_df['author'].value_counts()
    fig, ax = plt.subplots(figsize=(8, 8))
    colors = ['#ff9999', '#66b3ff']
    ax.pie(author_counts.values, labels=author_counts.index, autopct='%1.1f%%',
           colors=colors, startangle=90)
    ax.set_title('Event Distribution by Author')
    plt.tight_layout()
    plt.savefig(output_dir / 'event_author_distribution.png')
    plt.close()

    # Conversation length distribution
    conversation_lengths = events_df.groupby('session_id').size()
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.hist(conversation_lengths, bins=30, edgecolor='black', alpha=0.7, color='purple')
    ax.axvline(conversation_lengths.mean(), color='red', linestyle='--',
               label=f'Mean: {conversation_lengths.mean():.1f}')
    ax.axvline(conversation_lengths.median(), color='green', linestyle='--',
               label=f'Median: {conversation_lengths.median():.1f}')
    ax.set_xlabel('Number of Events')
    ax.set_ylabel('Frequency')
    ax.set_title('Conversation Length Distribution (Events per Session)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_dir / 'conversation_length_dist.png')
    plt.close()

    # Message length comparison
    if 'word_count' in events_df.columns:
        fig, ax = plt.subplots(figsize=(10, 6))
        user_words = events_df[events_df['author'] == 'user']['word_count']
        agent_words = events_df[events_df['author'] == 'receipt_agent']['word_count']

        data_to_plot = [user_words.dropna(), agent_words.dropna()]
        ax.boxplot(data_to_plot, labels=['User', 'Agent'])
        ax.set_ylabel('Word Count')
        ax.set_title('Message Length Comparison: User vs Agent')
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        plt.savefig(output_dir / 'message_length_comparison.png')
        plt.close()


def plot_temporal_patterns(events_df: pd.DataFrame, output_dir: Path):
    """Generate temporal pattern visualizations.

    Args:
        events_df: Event-level DataFrame
        output_dir: Directory to save figures
    """
    print("Generating temporal pattern plots...")

    # 7. Hourly activity heatmap
    if 'hour' in events_df.columns and 'day_of_week' in events_df.columns:
        pivot_table = events_df.pivot_table(
            values='event_id',
            index='hour',
            columns='day_of_week',
            aggfunc='count',
            fill_value=0
        )

        # Rename columns to day names
        day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        pivot_table.columns = [day_names[int(col)] for col in pivot_table.columns]

        fig, ax = plt.subplots(figsize=(12, 8))
        sns.heatmap(pivot_table, annot=True, fmt='g', cmap='YlOrRd', ax=ax, cbar_kws={'label': 'Event Count'})
        ax.set_xlabel('Day of Week')
        ax.set_ylabel('Hour of Day')
        ax.set_title('Event Activity Heatmap (Hour × Day of Week)')
        plt.tight_layout()
        plt.savefig(output_dir / 'hourly_activity_heatmap.png')
        plt.close()

    # 8. Weekly activity pattern
    if 'date' in events_df.columns:
        daily_events = events_df.groupby('date').size()
        fig, ax = plt.subplots(figsize=(14, 6))
        ax.plot(daily_events.index, daily_events.values, marker='o', linewidth=2, markersize=4)
        ax.set_xlabel('Date')
        ax.set_ylabel('Number of Events')
        ax.set_title('Daily Event Activity Over Time')
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_dir / 'weekly_activity_pattern.png')
        plt.close()

    # 9. Response time over time
    if 'agent_response_time_seconds' in events_df.columns:
        response_data = events_df[events_df['is_agent_response']].copy()
        if len(response_data) > 0:
            response_data['date'] = response_data['timestamp'].dt.date
            daily_response = response_data.groupby('date')['agent_response_time_seconds'].mean()

            fig, ax = plt.subplots(figsize=(14, 6))
            ax.plot(daily_response.index, daily_response.values, marker='o', linewidth=2, color='green')
            ax.set_xlabel('Date')
            ax.set_ylabel('Average Response Time (seconds)')
            ax.set_title('Agent Response Time Trend Over Time')
            ax.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(output_dir / 'response_time_over_time.png')
            plt.close()


def plot_function_calls(events_df: pd.DataFrame, output_dir: Path):
    """Generate function call visualizations.

    Args:
        events_df: Event-level DataFrame
        output_dir: Directory to save figures
    """
    print("Generating function call plots...")

    # Extract all function names
    all_functions = []
    for func_list in events_df['function_names']:
        all_functions.extend(func_list)

    if not all_functions:
        print("  No function calls found, skipping function call plots")
        return

    function_counts = Counter(all_functions)

    # 13. Function call frequency
    top_functions = dict(function_counts.most_common(15))
    if top_functions:
        fig, ax = plt.subplots(figsize=(12, 8))
        functions = list(top_functions.keys())
        counts = list(top_functions.values())
        ax.barh(functions, counts, color='teal')
        ax.set_xlabel('Call Count')
        ax.set_ylabel('Function Name')
        ax.set_title('Top 15 Most Frequently Called Functions')
        ax.grid(True, alpha=0.3, axis='x')
        plt.tight_layout()
        plt.savefig(output_dir / 'function_call_frequency.png')
        plt.close()

    # 14. Function calls per session
    session_func_calls = events_df.groupby('session_id')['function_call_count'].sum()
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.hist(session_func_calls[session_func_calls > 0], bins=30, edgecolor='black', alpha=0.7, color='orange')
    ax.axvline(session_func_calls.mean(), color='red', linestyle='--',
               label=f'Mean: {session_func_calls.mean():.1f}')
    ax.set_xlabel('Function Calls per Session')
    ax.set_ylabel('Frequency')
    ax.set_title('Distribution of Function Calls per Session')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_dir / 'function_calls_per_session.png')
    plt.close()

    # 16. Tools over time
    events_df_with_funcs = events_df[events_df['has_function_calls']].copy()
    if len(events_df_with_funcs) > 0 and 'date' in events_df_with_funcs.columns:
        events_df_with_funcs['date'] = events_df_with_funcs['timestamp'].dt.date
        daily_func_calls = events_df_with_funcs.groupby('date')['function_call_count'].sum()

        fig, ax = plt.subplots(figsize=(14, 6))
        ax.plot(daily_func_calls.index, daily_func_calls.values, marker='o', linewidth=2, color='purple')
        ax.set_xlabel('Date')
        ax.set_ylabel('Total Function Calls')
        ax.set_title('Function Call Activity Over Time')
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_dir / 'tools_over_time.png')
        plt.close()


def plot_text_analysis(events_df: pd.DataFrame, nlp_stats: Dict[str, Any], output_dir: Path):
    """Generate text and NLP visualizations.

    Args:
        events_df: Event-level DataFrame
        nlp_stats: NLP analysis results
        output_dir: Directory to save figures
    """
    print("Generating text analysis plots...")

    # 17. User query word cloud
    user_texts = events_df[events_df['author'] == 'user']['text'].dropna()
    user_texts_clean = ' '.join(user_texts.apply(clean_text))

    if user_texts_clean:
        wordcloud = WordCloud(
            width=1200,
            height=600,
            background_color='white',
            colormap='viridis',
            max_words=100,
            relative_scaling=0.5
        ).generate(user_texts_clean)

        fig, ax = plt.subplots(figsize=(14, 7))
        ax.imshow(wordcloud, interpolation='bilinear')
        ax.axis('off')
        ax.set_title('User Query Word Cloud', fontsize=16)
        plt.tight_layout()
        plt.savefig(output_dir / 'user_query_wordcloud.png')
        plt.close()

    # 18. Agent response word cloud
    agent_texts = events_df[events_df['author'] == 'receipt_agent']['text'].dropna()
    agent_texts_clean = ' '.join(agent_texts.apply(clean_text))

    if agent_texts_clean:
        wordcloud = WordCloud(
            width=1200,
            height=600,
            background_color='white',
            colormap='plasma',
            max_words=100,
            relative_scaling=0.5
        ).generate(agent_texts_clean)

        fig, ax = plt.subplots(figsize=(14, 7))
        ax.imshow(wordcloud, interpolation='bilinear')
        ax.axis('off')
        ax.set_title('Agent Response Word Cloud', fontsize=16)
        plt.tight_layout()
        plt.savefig(output_dir / 'agent_response_wordcloud.png')
        plt.close()

    # 20. Top keywords (TF-IDF)
    if 'top_user_keywords_tfidf' in nlp_stats and nlp_stats['top_user_keywords_tfidf']:
        keywords = nlp_stats['top_user_keywords_tfidf']
        fig, ax = plt.subplots(figsize=(12, 6))
        words = list(keywords.keys())
        scores = list(keywords.values())
        ax.barh(words, scores, color='darkgreen')
        ax.set_xlabel('TF-IDF Score')
        ax.set_ylabel('Keyword')
        ax.set_title('Top Keywords in User Queries (TF-IDF)')
        ax.grid(True, alpha=0.3, axis='x')
        plt.tight_layout()
        plt.savefig(output_dir / 'top_keywords_tfidf.png')
        plt.close()

    # 21. Top bigrams
    if 'top_user_bigrams' in nlp_stats and nlp_stats['top_user_bigrams']:
        bigrams = nlp_stats['top_user_bigrams']
        fig, ax = plt.subplots(figsize=(12, 6))
        phrases = list(bigrams.keys())
        counts = list(bigrams.values())
        ax.barh(phrases, counts, color='darkblue')
        ax.set_xlabel('Frequency')
        ax.set_ylabel('Bigram')
        ax.set_title('Top Bigrams in User Queries')
        ax.grid(True, alpha=0.3, axis='x')
        plt.tight_layout()
        plt.savefig(output_dir / 'bigrams_frequency.png')
        plt.close()


def plot_telemetry_metrics(sessions_df: pd.DataFrame, events_df: pd.DataFrame, output_dir: Path):
    """Generate telemetry metric visualizations.

    Args:
        sessions_df: Session-level DataFrame
        events_df: Event-level DataFrame
        output_dir: Directory to save figures
    """
    print("Generating telemetry metric plots...")

    # 23. Duration breakdown
    if 'inter_event_seconds' in events_df.columns and 'agent_response_time_seconds' in events_df.columns:
        fig, ax = plt.subplots(figsize=(12, 8))

        data_to_plot = []
        labels = []

        inter_event = events_df['inter_event_seconds'].dropna()
        if len(inter_event) > 0:
            data_to_plot.append(inter_event)
            labels.append('Inter-Event Time')

        response_time = events_df['agent_response_time_seconds'].dropna()
        if len(response_time) > 0:
            data_to_plot.append(response_time)
            labels.append('Agent Response Time')

        if data_to_plot:
            parts = ax.violinplot(data_to_plot, showmeans=True, showmedians=True)
            ax.set_xticks(range(1, len(labels) + 1))
            ax.set_xticklabels(labels)
            ax.set_ylabel('Time (seconds)')
            ax.set_title('Duration Metrics Breakdown (Violin Plot)')
            ax.grid(True, alpha=0.3, axis='y')
            plt.tight_layout()
            plt.savefig(output_dir / 'duration_breakdown.png')
            plt.close()

    # 24. Inter-event time distribution
    if 'inter_event_seconds' in events_df.columns:
        inter_event_times = events_df['inter_event_seconds'].dropna()
        if len(inter_event_times) > 0:
            # Remove outliers for better visualization
            q1 = inter_event_times.quantile(0.25)
            q3 = inter_event_times.quantile(0.75)
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            filtered_times = inter_event_times[(inter_event_times >= lower_bound) &
                                               (inter_event_times <= upper_bound)]

            fig, ax = plt.subplots(figsize=(12, 6))
            ax.hist(filtered_times, bins=50, edgecolor='black', alpha=0.7, color='brown')
            ax.axvline(filtered_times.mean(), color='red', linestyle='--',
                       label=f'Mean: {filtered_times.mean():.1f}s')
            ax.axvline(filtered_times.median(), color='green', linestyle='--',
                       label=f'Median: {filtered_times.median():.1f}s')
            ax.set_xlabel('Time Between Events (seconds)')
            ax.set_ylabel('Frequency')
            ax.set_title('Inter-Event Time Distribution (Outliers Removed)')
            ax.legend()
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(output_dir / 'inter_event_time_dist.png')
            plt.close()

    # 26. Response time distribution
    if 'agent_response_time_seconds' in events_df.columns:
        response_times = events_df['agent_response_time_seconds'].dropna()
        if len(response_times) > 0:
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.hist(response_times, bins=50, edgecolor='black', alpha=0.7, color='navy')
            ax.axvline(response_times.mean(), color='red', linestyle='--',
                       label=f'Mean: {response_times.mean():.2f}s')
            ax.axvline(response_times.median(), color='green', linestyle='--',
                       label=f'Median: {response_times.median():.2f}s')
            ax.axvline(response_times.quantile(0.90), color='orange', linestyle='--',
                       label=f'90th %ile: {response_times.quantile(0.90):.2f}s')
            ax.axvline(response_times.quantile(0.95), color='purple', linestyle='--',
                       label=f'95th %ile: {response_times.quantile(0.95):.2f}s')
            ax.set_xlabel('Response Time (seconds)')
            ax.set_ylabel('Frequency')
            ax.set_title('Agent Response Time Distribution')
            ax.legend()
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(output_dir / 'response_time_distribution.png')
            plt.close()


# ============================================================================
# REPORT GENERATION
# ============================================================================

def generate_markdown_report(
    sessions_df: pd.DataFrame,
    events_df: pd.DataFrame,
    session_stats: Dict[str, Any],
    event_stats: Dict[str, Any],
    temporal_stats: Dict[str, Any],
    function_stats: Dict[str, Any],
    nlp_stats: Dict[str, Any],
    telemetry_stats: Dict[str, Any],
    output_path: Path
):
    """Generate comprehensive markdown report.

    Args:
        sessions_df: Session-level DataFrame
        events_df: Event-level DataFrame
        session_stats: Session analysis results
        event_stats: Event analysis results
        temporal_stats: Temporal analysis results
        function_stats: Function call analysis results
        nlp_stats: NLP analysis results
        telemetry_stats: Telemetry analysis results
        output_path: Path to save report
    """
    print("Generating markdown report...")

    report = []

    # Header
    report.append("# Slack Sessions - Exploratory Data Analysis Report")
    report.append("")
    report.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"**Data Source:** slack_sessions.json")
    report.append("")
    report.append("---")
    report.append("")

    # 1. Executive Summary
    report.append("## 1. Executive Summary")
    report.append("")
    report.append("### Key Findings")
    report.append("")
    report.append(f"- **Total Sessions Analyzed:** {session_stats['total_sessions']:,}")
    report.append(f"- **Active Sessions (with events):** {session_stats['sessions_with_events']:,}")
    report.append(f"- **Total Events:** {event_stats['total_events']:,}")
    report.append(f"- **Total Function Calls:** {event_stats['total_function_calls']:,}")
    report.append(f"- **Unique Users:** {session_stats.get('unique_users', 'N/A')}")
    report.append(f"- **Unique Organizations:** {session_stats.get('unique_organisations', 'N/A')}")
    report.append(f"- **Date Range:** {session_stats['date_range_start'].strftime('%Y-%m-%d')} to {session_stats['date_range_end'].strftime('%Y-%m-%d')} ({session_stats['date_range_days']} days)")
    report.append("")

    report.append("### Critical Metrics Snapshot")
    report.append("")
    report.append(f"- **Average Events per Session:** {session_stats['avg_events_per_session']:.1f}")
    report.append(f"- **Average Session Duration:** {session_stats.get('avg_session_duration_seconds', 0) / 60:.1f} minutes")
    report.append(f"- **Average Agent Response Time:** {event_stats.get('avg_agent_response_time_seconds', 0):.2f} seconds")
    report.append(f"- **User to Agent Event Ratio:** 1:{event_stats.get('agent_to_user_ratio', 0):.2f}")
    report.append(f"- **Most Common Function:** {function_stats.get('most_common_function', 'N/A')} ({function_stats.get('most_common_function_count', 0):,} calls)")
    report.append("")

    # 2. Session Analysis
    report.append("## 2. Session Analysis")
    report.append("")
    report.append("### Session Overview")
    report.append("")
    report.append(f"- Total sessions: {session_stats['total_sessions']:,}")
    report.append(f"- Sessions with events: {session_stats['sessions_with_events']:,} ({session_stats['sessions_with_events']/session_stats['total_sessions']*100:.1f}%)")
    report.append(f"- Sessions without events: {session_stats['sessions_without_events']:,} ({session_stats['sessions_without_events']/session_stats['total_sessions']*100:.1f}%)")
    report.append(f"- Slack-category sessions: {session_stats['slack_sessions']:,}")
    report.append("")

    report.append("### Session Duration Statistics")
    report.append("")
    if 'avg_session_duration_seconds' in session_stats:
        report.append(f"- Mean: {session_stats['avg_session_duration_seconds'] / 60:.2f} minutes")
        report.append(f"- Median: {session_stats['median_session_duration_seconds'] / 60:.2f} minutes")
        report.append(f"- Std Dev: {session_stats['std_session_duration_seconds'] / 60:.2f} minutes")
        report.append(f"- Min: {session_stats['min_session_duration_seconds'] / 60:.2f} minutes")
        report.append(f"- Max: {session_stats['max_session_duration_seconds'] / 60:.2f} minutes")
        report.append(f"- 95th percentile: {session_stats['p95_session_duration_seconds'] / 60:.2f} minutes")
    report.append("")

    report.append("### Events per Session Distribution")
    report.append("")
    report.append(f"- Mean: {session_stats['avg_events_per_session']:.1f}")
    report.append(f"- Median: {session_stats['median_events_per_session']:.1f}")
    report.append(f"- Min: {session_stats['min_events_per_session']:.0f}")
    report.append(f"- Max: {session_stats['max_events_per_session']:.0f}")
    report.append(f"- Std Dev: {session_stats['std_events_per_session']:.1f}")
    report.append("")

    report.append("![Sessions Over Time](figures/slack_sessions/sessions_over_time.png)")
    report.append("")
    report.append("![Events per Session Distribution](figures/slack_sessions/events_per_session_dist.png)")
    report.append("")
    report.append("![Session Duration Distribution](figures/slack_sessions/session_duration_dist.png)")
    report.append("")

    # 3. Event Analysis
    report.append("## 3. Event Analysis")
    report.append("")
    report.append("### Event Overview")
    report.append("")
    report.append(f"- Total events: {event_stats['total_events']:,}")
    report.append(f"- User events: {event_stats['user_events']:,} ({event_stats['user_events']/event_stats['total_events']*100:.1f}%)")
    report.append(f"- Agent events: {event_stats['agent_events']:,} ({event_stats['agent_events']/event_stats['total_events']*100:.1f}%)")
    report.append(f"- Events with function calls: {event_stats['events_with_function_calls']:,}")
    report.append(f"- Unique invocations: {event_stats['unique_invocations']:,}")
    report.append(f"- Average events per invocation: {event_stats['avg_events_per_invocation']:.1f}")
    report.append("")

    report.append("### Message Statistics")
    report.append("")
    if 'avg_user_word_count' in event_stats:
        report.append(f"**User Messages:**")
        report.append(f"- Average word count: {event_stats['avg_user_word_count']:.1f}")
        report.append(f"- Median word count: {event_stats['median_user_word_count']:.1f}")
        report.append(f"- Average character length: {event_stats['avg_user_text_length']:.1f}")
        report.append("")

    if 'avg_agent_word_count' in event_stats:
        report.append(f"**Agent Messages:**")
        report.append(f"- Average word count: {event_stats['avg_agent_word_count']:.1f}")
        report.append(f"- Median word count: {event_stats['median_agent_word_count']:.1f}")
        report.append(f"- Average character length: {event_stats['avg_agent_text_length']:.1f}")
        report.append("")

    report.append("![Event Author Distribution](figures/slack_sessions/event_author_distribution.png)")
    report.append("")
    report.append("![Conversation Length Distribution](figures/slack_sessions/conversation_length_dist.png)")
    report.append("")
    report.append("![Message Length Comparison](figures/slack_sessions/message_length_comparison.png)")
    report.append("")

    # 4. User Behavior Analysis
    report.append("## 4. User Behavior Analysis")
    report.append("")

    if 'slack_user_id' in sessions_df.columns:
        user_activity = sessions_df['slack_user_id'].value_counts()
        report.append(f"### User Activity")
        report.append("")
        report.append(f"- Total unique users: {session_stats.get('unique_users', 0)}")
        report.append(f"- Most active user: {user_activity.index[0]} ({user_activity.values[0]} sessions)")
        report.append(f"- Average sessions per user: {user_activity.mean():.1f}")
        report.append(f"- Median sessions per user: {user_activity.median():.1f}")
        report.append("")
        report.append("![Top 10 Users by Activity](figures/slack_sessions/user_activity_top10.png)")
        report.append("")

    if 'organisation_id' in sessions_df.columns:
        org_activity = sessions_df['organisation_id'].value_counts()
        report.append(f"### Organization Activity")
        report.append("")
        report.append(f"- Total unique organizations: {session_stats.get('unique_organisations', 0)}")
        report.append(f"- Most active organization: {org_activity.index[0][:20]}... ({org_activity.values[0]} sessions)")
        report.append(f"- Average sessions per organization: {org_activity.mean():.1f}")
        report.append("")
        report.append("![Top 10 Organizations by Activity](figures/slack_sessions/org_activity_top10.png)")
        report.append("")

    # 5. Agent Performance
    report.append("## 5. Agent Performance")
    report.append("")

    if 'avg_agent_response_time_seconds' in event_stats:
        report.append("### Response Time Metrics")
        report.append("")
        report.append(f"- Average response time: {event_stats['avg_agent_response_time_seconds']:.2f} seconds")
        report.append(f"- Median response time: {event_stats['median_agent_response_time_seconds']:.2f} seconds")
        report.append(f"- Min response time: {event_stats['min_agent_response_time_seconds']:.2f} seconds")
        report.append(f"- Max response time: {event_stats['max_agent_response_time_seconds']:.2f} seconds")
        report.append(f"- 90th percentile: {event_stats['p90_agent_response_time_seconds']:.2f} seconds")
        report.append(f"- 95th percentile: {event_stats['p95_agent_response_time_seconds']:.2f} seconds")
        report.append("")
        report.append("![Response Time Distribution](figures/slack_sessions/response_time_distribution.png)")
        report.append("")
        report.append("![Response Time Over Time](figures/slack_sessions/response_time_over_time.png)")
        report.append("")

    # 6. Temporal Patterns
    report.append("## 6. Temporal Patterns")
    report.append("")

    if 'peak_hour' in temporal_stats:
        report.append("### Time-Based Activity")
        report.append("")
        report.append(f"- Peak hour: {temporal_stats['peak_hour']}:00 ({temporal_stats['peak_hour_count']} events)")
        report.append(f"- Peak day: {temporal_stats['peak_day']} ({temporal_stats['peak_day_count']} events)")
        report.append(f"- Weekday events: {temporal_stats['weekday_events']:,}")
        report.append(f"- Weekend events: {temporal_stats['weekend_events']:,}")
        report.append(f"- Average events per day: {temporal_stats['avg_events_per_day']:.1f}")
        report.append(f"- Busiest date: {temporal_stats['busiest_date']} ({temporal_stats['max_events_per_day']} events)")
        report.append("")

    report.append("![Hourly Activity Heatmap](figures/slack_sessions/hourly_activity_heatmap.png)")
    report.append("")
    report.append("![Weekly Activity Pattern](figures/slack_sessions/weekly_activity_pattern.png)")
    report.append("")

    # 7. Tool/Function Call Analysis
    report.append("## 7. Tool/Function Call Analysis")
    report.append("")

    report.append("### Function Call Overview")
    report.append("")
    report.append(f"- Total function calls: {event_stats['total_function_calls']:,}")
    report.append(f"- Unique functions: {function_stats.get('unique_functions', 0)}")
    report.append(f"- Sessions with function calls: {function_stats.get('sessions_with_function_calls', 0)}")
    report.append(f"- Sessions without function calls: {function_stats.get('sessions_without_function_calls', 0)}")
    report.append(f"- Average function calls per session: {function_stats.get('avg_function_calls_per_session', 0):.1f}")
    report.append("")

    if 'function_distribution' in function_stats:
        report.append("### Top Functions")
        report.append("")
        for func, count in list(function_stats['function_distribution'].items())[:10]:
            report.append(f"- `{func}`: {count:,} calls")
        report.append("")

    report.append("![Function Call Frequency](figures/slack_sessions/function_call_frequency.png)")
    report.append("")
    report.append("![Function Calls per Session](figures/slack_sessions/function_calls_per_session.png)")
    report.append("")
    report.append("![Tool Usage Over Time](figures/slack_sessions/tools_over_time.png)")
    report.append("")

    # 8. Text & NLP Insights
    report.append("## 8. Text & NLP Insights")
    report.append("")

    if 'top_user_keywords_tfidf' in nlp_stats and nlp_stats['top_user_keywords_tfidf']:
        report.append("### Top Keywords (TF-IDF)")
        report.append("")
        for keyword, score in list(nlp_stats['top_user_keywords_tfidf'].items())[:10]:
            report.append(f"- **{keyword}**: {score:.4f}")
        report.append("")

    if 'top_user_bigrams' in nlp_stats and nlp_stats['top_user_bigrams']:
        report.append("### Top Bigrams")
        report.append("")
        for bigram, count in list(nlp_stats['top_user_bigrams'].items())[:10]:
            report.append(f"- \"{bigram}\": {count} occurrences")
        report.append("")

    if 'lda_topics' in nlp_stats and nlp_stats['lda_topics']:
        report.append("### Discovered Topics (LDA)")
        report.append("")
        report.append(f"Number of topics identified: {nlp_stats.get('n_topics', 0)}")
        report.append("")
        for topic_name, words in nlp_stats['lda_topics'].items():
            report.append(f"**{topic_name.replace('_', ' ').title()}:** {', '.join(words)}")
        report.append("")

    report.append("![User Query Word Cloud](figures/slack_sessions/user_query_wordcloud.png)")
    report.append("")
    report.append("![Agent Response Word Cloud](figures/slack_sessions/agent_response_wordcloud.png)")
    report.append("")
    report.append("![Top Keywords TF-IDF](figures/slack_sessions/top_keywords_tfidf.png)")
    report.append("")
    report.append("![Top Bigrams](figures/slack_sessions/bigrams_frequency.png)")
    report.append("")

    # 9. Telemetry Deep Dive
    report.append("## 9. Telemetry Deep Dive")
    report.append("")

    if 'avg_inter_event_seconds' in telemetry_stats:
        report.append("### Timing Metrics")
        report.append("")
        report.append(f"- Average inter-event time: {telemetry_stats['avg_inter_event_seconds']:.2f} seconds")
        report.append(f"- Median inter-event time: {telemetry_stats['median_inter_event_seconds']:.2f} seconds")
        report.append(f"- 90th percentile inter-event time: {telemetry_stats['p90_inter_event_seconds']:.2f} seconds")
        report.append("")

    if 'avg_engagement_score' in telemetry_stats:
        report.append("### Engagement Metrics")
        report.append("")
        report.append(f"- Average engagement score: {telemetry_stats['avg_engagement_score']:.3f}")
        report.append(f"- Median engagement score: {telemetry_stats['median_engagement_score']:.3f}")
        report.append("")
        report.append("*Engagement score is a composite metric (0-1) based on session duration, event count, and multi-turn conversation.*")
        report.append("")

    report.append("![Duration Breakdown](figures/slack_sessions/duration_breakdown.png)")
    report.append("")
    report.append("![Inter-Event Time Distribution](figures/slack_sessions/inter_event_time_dist.png)")
    report.append("")

    # 10. Data Quality Assessment
    report.append("## 10. Data Quality Assessment")
    report.append("")

    report.append("### Completeness")
    report.append("")

    # Session data quality
    report.append(f"**Session-level fields:**")
    report.append(f"- `session_id`: {sessions_df['session_id'].notna().sum()}/{len(sessions_df)} ({sessions_df['session_id'].notna().sum()/len(sessions_df)*100:.1f}%)")
    report.append(f"- `created_time`: {sessions_df['created_time'].notna().sum()}/{len(sessions_df)} ({sessions_df['created_time'].notna().sum()/len(sessions_df)*100:.1f}%)")
    report.append(f"- `organisation_id`: {sessions_df['organisation_id'].notna().sum()}/{len(sessions_df)} ({sessions_df['organisation_id'].notna().sum()/len(sessions_df)*100:.1f}%)")
    report.append(f"- `slack_user_id`: {sessions_df['slack_user_id'].notna().sum()}/{len(sessions_df)} ({sessions_df['slack_user_id'].notna().sum()/len(sessions_df)*100:.1f}%)")
    report.append("")

    # Event data quality
    report.append(f"**Event-level fields:**")
    report.append(f"- `event_id`: {events_df['event_id'].notna().sum()}/{len(events_df)} ({events_df['event_id'].notna().sum()/len(events_df)*100:.1f}%)")
    report.append(f"- `timestamp`: {events_df['timestamp'].notna().sum()}/{len(events_df)} ({events_df['timestamp'].notna().sum()/len(events_df)*100:.1f}%)")
    report.append(f"- `author`: {events_df['author'].notna().sum()}/{len(events_df)} ({events_df['author'].notna().sum()/len(events_df)*100:.1f}%)")
    report.append(f"- `text`: {events_df['text'].notna().sum()}/{len(events_df)} ({events_df['text'].notna().sum()/len(events_df)*100:.1f}%)")
    report.append("")

    # Anomalies
    report.append("### Anomalies")
    report.append("")
    empty_text_events = (events_df['text'] == '').sum()
    report.append(f"- Events with empty text: {empty_text_events} ({empty_text_events/len(events_df)*100:.1f}%)")

    if 'session_duration_seconds' in sessions_df.columns:
        zero_duration = (sessions_df['session_duration_seconds'] == 0).sum()
        report.append(f"- Sessions with zero duration: {zero_duration} ({zero_duration/len(sessions_df)*100:.1f}%)")

    report.append(f"- Sessions without events: {session_stats['sessions_without_events']} ({session_stats['sessions_without_events']/session_stats['total_sessions']*100:.1f}%)")
    report.append("")

    # 11. Recommendations
    report.append("## 11. Recommendations")
    report.append("")

    report.append("### Based on Findings")
    report.append("")

    # Response time recommendations
    if 'avg_agent_response_time_seconds' in event_stats:
        if event_stats['avg_agent_response_time_seconds'] > 1.0:
            report.append("- **Agent Response Time**: Average response time is above 1 second. Consider optimizing function call latency or model inference time.")
        else:
            report.append("- **Agent Response Time**: Response times are excellent (sub-second average). Maintain current performance.")

    # Function call recommendations
    if function_stats.get('sessions_without_function_calls', 0) > 0:
        pct_no_funcs = function_stats['sessions_without_function_calls'] / session_stats['total_sessions'] * 100
        report.append(f"- **Tool Usage**: {pct_no_funcs:.1f}% of sessions have no function calls. Investigate if users are getting value without tool usage or if prompts need improvement.")

    # User engagement recommendations
    if 'avg_events_per_session' in session_stats:
        if session_stats['avg_events_per_session'] < 3:
            report.append("- **User Engagement**: Average conversation length is low. Consider improving onboarding or providing clearer value propositions.")

    # Data quality recommendations
    if sessions_df['organisation_id'].notna().sum() / len(sessions_df) < 0.9:
        report.append("- **Data Quality**: Some sessions are missing `organisation_id`. Ensure session state is properly initialized.")

    report.append("")

    report.append("### Areas for Improvement")
    report.append("")
    report.append("- **Peak Load Handling**: Ensure system can handle traffic during peak hours (see hourly heatmap)")
    report.append("- **Function Call Diversity**: Analyze if top functions dominate usage; promote underutilized but valuable tools")
    report.append("- **User Retention**: Track repeat users and session frequency to measure stickiness")
    report.append("- **Error Tracking**: Implement explicit error tracking in events for better failure analysis")
    report.append("")

    report.append("### Data Collection Improvements")
    report.append("")
    report.append("- Capture token usage per event for cost analysis")
    report.append("- Add explicit success/failure flags for function calls")
    report.append("- Track user satisfaction metrics (thumbs up/down on responses)")
    report.append("- Record model latency separately from total response time")
    report.append("- Include session metadata tags (e.g., user intent, conversation outcome)")
    report.append("")

    # Footer
    report.append("---")
    report.append("")
    report.append("**End of Report**")
    report.append("")

    # Write report
    with open(output_path, 'w') as f:
        f.write('\n'.join(report))

    print(f"Report saved to {output_path}")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function."""
    print("=" * 80)
    print("EXPLORATORY DATA ANALYSIS: Slack Sessions")
    print("=" * 80)
    print()

    # Load data
    slack_sessions_data = load_json_data(DATA_DIR / 'slack_sessions.json')

    # Parse data
    sessions_df = parse_sessions(slack_sessions_data)
    events_df = parse_events(slack_sessions_data)

    # Preprocess
    sessions_df = parse_timestamps(sessions_df)
    events_df = parse_timestamps(events_df)
    events_df = extract_time_features(events_df, 'timestamp')
    sessions_df, events_df = compute_durations(sessions_df, events_df)

    # Analysis
    session_stats = analyze_sessions(sessions_df)
    event_stats = analyze_events(events_df)
    temporal_stats = analyze_temporal_patterns(events_df)
    function_stats = analyze_function_calls(events_df)
    nlp_stats = analyze_text_nlp(events_df)
    telemetry_stats = analyze_telemetry(sessions_df, events_df)

    # Visualizations
    plot_session_distributions(sessions_df, FIGURES_DIR)
    plot_event_distributions(events_df, FIGURES_DIR)
    plot_temporal_patterns(events_df, FIGURES_DIR)
    plot_function_calls(events_df, FIGURES_DIR)
    plot_text_analysis(events_df, nlp_stats, FIGURES_DIR)
    plot_telemetry_metrics(sessions_df, events_df, FIGURES_DIR)

    # Generate report
    report_path = DOCS_DIR / 'slack_sessions_eda_report.md'
    generate_markdown_report(
        sessions_df,
        events_df,
        session_stats,
        event_stats,
        temporal_stats,
        function_stats,
        nlp_stats,
        telemetry_stats,
        report_path
    )

    # Save metrics as JSON
    metrics_path = DOCS_DIR / 'slack_sessions_metrics.json'
    all_metrics = {
        'session_stats': {k: str(v) if isinstance(v, (datetime, pd.Timestamp)) else v
                          for k, v in session_stats.items()},
        'event_stats': event_stats,
        'temporal_stats': {k: str(v) if isinstance(v, (datetime, pd.Timestamp, pd._libs.tslibs.timestamps.Timestamp, np.datetime64))
                          or (hasattr(v, 'date') and callable(getattr(v, 'date'))) else v
                          for k, v in temporal_stats.items()},
        'function_stats': function_stats,
        'nlp_stats': nlp_stats,
        'telemetry_stats': telemetry_stats,
    }

    with open(metrics_path, 'w') as f:
        json.dump(all_metrics, f, indent=2, default=str)

    print()
    print("=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print()
    print(f"📊 Report: {report_path}")
    print(f"📈 Figures: {FIGURES_DIR}/")
    print(f"📋 Metrics: {metrics_path}")
    print()
    print(f"Total sessions analyzed: {session_stats['total_sessions']:,}")
    print(f"Total events analyzed: {event_stats['total_events']:,}")
    print(f"Total function calls: {event_stats['total_function_calls']:,}")
    print()


if __name__ == '__main__':
    main()
