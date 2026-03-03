#!/usr/bin/env python3
"""
Topic Deep Dive Analysis

Analyzes the 5 LDA topics identified in the Slack sessions data to understand:
- What each topic represents
- Example conversations for each topic
- Topic distribution across users and time
- Topic transitions within sessions
- User preferences and patterns

Author: Generated for agent-observability-experiments
Date: 2026-02-25
"""

import json
import re
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict
from typing import Dict, List, Any, Tuple

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation

# Configuration
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# File paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR
DOCS_DIR = BASE_DIR / "docs"
FIGURES_DIR = DOCS_DIR / "figures" / "topic_analysis"

# Create output directories
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Matplotlib style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['savefig.bbox'] = 'tight'
plt.rcParams['font.size'] = 10


def clean_text(text: str) -> str:
    """Clean and preprocess text."""
    if pd.isna(text) or text == '':
        return ''
    text = text.lower()
    text = re.sub(r'http\S+|www\S+', '', text)
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    text = ' '.join(text.split())
    return text


def load_and_prepare_data():
    """Load Slack sessions data and prepare for analysis."""
    print("Loading data...")

    with open(DATA_DIR / 'slack_sessions.json', 'r') as f:
        data = json.load(f)

    # Extract events with metadata
    events = []
    for session in data:
        session_id = session.get('session_short_id')
        session_state = session.get('raw_session', {}).get('sessionState', {})
        created_time = session.get('created_time')

        for event in session.get('events', []):
            if event.get('author') == 'user':  # Only analyze user messages
                events.append({
                    'session_id': session_id,
                    'event_id': event.get('event_id'),
                    'timestamp': event.get('timestamp'),
                    'text': event.get('text', ''),
                    'organisation_id': session_state.get('organisation_id'),
                    'slack_user_id': session_state.get('slack_user_id'),
                    'session_created': created_time,
                })

    df = pd.DataFrame(events)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['session_created'] = pd.to_datetime(df['session_created'])
    df['text_clean'] = df['text'].apply(clean_text)
    df['date'] = df['timestamp'].dt.date
    df['hour'] = df['timestamp'].dt.hour

    # Remove empty texts
    df = df[df['text_clean'] != '']

    print(f"Loaded {len(df)} user messages")
    return df


def perform_topic_modeling(texts: pd.Series, n_topics: int = 5) -> Tuple[LatentDirichletAllocation, CountVectorizer, np.ndarray]:
    """Perform LDA topic modeling on texts."""
    print(f"Performing topic modeling with {n_topics} topics...")

    vectorizer = CountVectorizer(
        max_features=100,
        stop_words='english',
        min_df=2
    )
    doc_term_matrix = vectorizer.fit_transform(texts)

    lda = LatentDirichletAllocation(
        n_components=n_topics,
        random_state=RANDOM_SEED,
        max_iter=50
    )
    doc_topics = lda.fit_transform(doc_term_matrix)

    return lda, vectorizer, doc_topics


def extract_topic_labels(lda: LatentDirichletAllocation, vectorizer: CountVectorizer, n_words: int = 10) -> Dict[int, Dict[str, Any]]:
    """Extract interpretable labels and keywords for each topic."""
    print("Extracting topic labels...")

    feature_names = vectorizer.get_feature_names_out()
    topics = {}

    # Manually assign human-readable labels based on the discovered topics
    topic_labels = {
        0: "Receipt Tracking & Details",
        1: "Reminder Scheduling",
        2: "File Upload & Status",
        3: "Expense Management",
        4: "Greetings & Casual Queries"
    }

    for topic_idx, topic in enumerate(lda.components_):
        top_words_idx = topic.argsort()[-n_words:][::-1]
        top_words = [feature_names[i] for i in top_words_idx]
        top_scores = [topic[i] for i in top_words_idx]

        topics[topic_idx] = {
            'label': topic_labels.get(topic_idx, f"Topic {topic_idx + 1}"),
            'top_words': top_words,
            'top_scores': top_scores,
            'word_weights': dict(zip(top_words, top_scores))
        }

    return topics


def assign_dominant_topic(doc_topics: np.ndarray) -> pd.Series:
    """Assign each document to its dominant topic."""
    return pd.Series(doc_topics.argmax(axis=1))


def get_topic_examples(df: pd.DataFrame, n_examples: int = 5) -> Dict[int, List[Dict]]:
    """Get representative examples for each topic."""
    print("Extracting representative examples...")

    examples = {}

    for topic_id in df['topic'].unique():
        topic_docs = df[df['topic'] == topic_id].copy()

        # Get highest probability documents for this topic
        topic_docs = topic_docs.nlargest(n_examples, f'topic_{topic_id}_prob')

        examples[topic_id] = []
        for _, row in topic_docs.iterrows():
            examples[topic_id].append({
                'text': row['text'],
                'probability': row[f'topic_{topic_id}_prob'],
                'user': row['slack_user_id'],
                'timestamp': row['timestamp'],
                'session_id': row['session_id']
            })

    return examples


def analyze_topic_distribution(df: pd.DataFrame, topics_info: Dict) -> Dict[str, Any]:
    """Analyze how topics are distributed across various dimensions."""
    print("Analyzing topic distribution...")

    stats = {}

    # Overall topic distribution
    topic_counts = df['topic'].value_counts().sort_index()
    stats['topic_distribution'] = topic_counts.to_dict()
    stats['topic_percentages'] = (topic_counts / len(df) * 100).to_dict()

    # Topic distribution by user
    topic_by_user = df.groupby(['slack_user_id', 'topic']).size().unstack(fill_value=0)
    stats['topic_by_user'] = topic_by_user.to_dict()

    # Topic distribution over time
    topic_by_date = df.groupby(['date', 'topic']).size().unstack(fill_value=0)
    stats['topic_by_date'] = topic_by_date.to_dict()

    # Topic distribution by hour
    topic_by_hour = df.groupby(['hour', 'topic']).size().unstack(fill_value=0)
    stats['topic_by_hour'] = topic_by_hour.to_dict()

    # Topic diversity per session
    topic_diversity = df.groupby('session_id')['topic'].nunique()
    stats['avg_topics_per_session'] = topic_diversity.mean()
    stats['max_topics_per_session'] = topic_diversity.max()

    # Dominant topic per user
    user_dominant_topic = df.groupby('slack_user_id')['topic'].agg(lambda x: x.mode()[0])
    stats['user_dominant_topics'] = user_dominant_topic.to_dict()

    return stats


def analyze_topic_transitions(df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze how topics transition within sessions."""
    print("Analyzing topic transitions...")

    # Sort by session and timestamp
    df_sorted = df.sort_values(['session_id', 'timestamp'])

    # Get next topic in same session
    df_sorted['next_topic'] = df_sorted.groupby('session_id')['topic'].shift(-1)

    # Count transitions
    transitions = df_sorted[df_sorted['next_topic'].notna()].groupby(['topic', 'next_topic']).size()

    # Create transition matrix
    n_topics = df['topic'].nunique()
    transition_matrix = np.zeros((n_topics, n_topics))

    for (from_topic, to_topic), count in transitions.items():
        transition_matrix[int(from_topic), int(to_topic)] = count

    # Normalize rows to get probabilities
    row_sums = transition_matrix.sum(axis=1, keepdims=True)
    transition_probs = np.divide(transition_matrix, row_sums, where=row_sums != 0)

    return {
        'transition_counts': transition_matrix,
        'transition_probabilities': transition_probs,
        'most_common_transitions': transitions.nlargest(10).to_dict()
    }


def visualize_topics(topics_info: Dict, output_dir: Path):
    """Generate visualizations for topic analysis."""
    print("Generating topic visualizations...")

    # 1. Topic word importance
    fig, axes = plt.subplots(3, 2, figsize=(16, 12))
    axes = axes.flatten()

    for topic_id, topic_data in topics_info.items():
        ax = axes[topic_id]
        words = topic_data['top_words'][:10]
        scores = topic_data['top_scores'][:10]

        ax.barh(words, scores, color=f'C{topic_id}')
        ax.set_xlabel('Importance Score')
        ax.set_title(f"{topic_data['label']}", fontsize=12, fontweight='bold')
        ax.invert_yaxis()
        ax.grid(True, alpha=0.3, axis='x')

    # Hide the last subplot if odd number of topics
    if len(topics_info) < len(axes):
        axes[-1].axis('off')

    plt.tight_layout()
    plt.savefig(output_dir / 'topic_word_importance.png')
    plt.close()


def visualize_topic_distribution(df: pd.DataFrame, topics_info: Dict, stats: Dict, output_dir: Path):
    """Visualize topic distribution across dimensions."""
    print("Generating distribution visualizations...")

    # 2. Overall topic distribution
    fig, ax = plt.subplots(figsize=(12, 6))
    topic_labels = [topics_info[i]['label'] for i in range(len(topics_info))]
    topic_counts = [stats['topic_distribution'].get(i, 0) for i in range(len(topics_info))]
    topic_pcts = [stats['topic_percentages'].get(i, 0) for i in range(len(topics_info))]

    bars = ax.bar(topic_labels, topic_counts, color=[f'C{i}' for i in range(len(topics_info))])
    ax.set_ylabel('Number of Messages')
    ax.set_title('Topic Distribution Across All Messages')
    ax.grid(True, alpha=0.3, axis='y')

    # Add percentage labels on bars
    for bar, pct in zip(bars, topic_pcts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{pct:.1f}%', ha='center', va='bottom', fontweight='bold')

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(output_dir / 'topic_distribution_overall.png')
    plt.close()

    # 3. Topic distribution by user
    topic_by_user = df.groupby(['slack_user_id', 'topic']).size().unstack(fill_value=0)

    fig, ax = plt.subplots(figsize=(14, 8))
    topic_by_user.plot(kind='barh', stacked=True, ax=ax,
                       color=[f'C{i}' for i in range(len(topics_info))],
                       legend=True)
    ax.set_xlabel('Number of Messages')
    ax.set_ylabel('User ID')
    ax.set_title('Topic Distribution by User (Stacked)')
    ax.legend([topics_info[i]['label'] for i in range(len(topics_info))],
              title='Topics', bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3, axis='x')
    plt.tight_layout()
    plt.savefig(output_dir / 'topic_distribution_by_user.png')
    plt.close()

    # 4. Topic distribution over time
    topic_by_date = df.groupby(['date', 'topic']).size().unstack(fill_value=0)

    fig, ax = plt.subplots(figsize=(14, 6))
    for i in range(len(topics_info)):
        if i in topic_by_date.columns:
            ax.plot(topic_by_date.index, topic_by_date[i],
                   marker='o', label=topics_info[i]['label'], linewidth=2)

    ax.set_xlabel('Date')
    ax.set_ylabel('Number of Messages')
    ax.set_title('Topic Distribution Over Time')
    ax.legend(title='Topics')
    ax.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_dir / 'topic_distribution_over_time.png')
    plt.close()

    # 5. Topic distribution by hour of day
    topic_by_hour = df.groupby(['hour', 'topic']).size().unstack(fill_value=0)

    fig, ax = plt.subplots(figsize=(12, 6))
    topic_by_hour.plot(kind='bar', stacked=False, ax=ax,
                       color=[f'C{i}' for i in range(len(topics_info))])
    ax.set_xlabel('Hour of Day')
    ax.set_ylabel('Number of Messages')
    ax.set_title('Topic Distribution by Hour of Day')
    ax.legend([topics_info[i]['label'] for i in range(len(topics_info))],
              title='Topics')
    ax.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(output_dir / 'topic_distribution_by_hour.png')
    plt.close()


def visualize_topic_transitions(transition_data: Dict, topics_info: Dict, output_dir: Path):
    """Visualize topic transition patterns."""
    print("Generating transition visualizations...")

    # 6. Transition probability heatmap
    fig, ax = plt.subplots(figsize=(10, 8))
    topic_labels = [topics_info[i]['label'] for i in range(len(topics_info))]

    sns.heatmap(transition_data['transition_probabilities'],
                annot=True, fmt='.2f', cmap='YlOrRd',
                xticklabels=topic_labels,
                yticklabels=topic_labels,
                ax=ax, cbar_kws={'label': 'Transition Probability'})

    ax.set_xlabel('To Topic')
    ax.set_ylabel('From Topic')
    ax.set_title('Topic Transition Probability Matrix\n(How likely a topic follows another)')
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(output_dir / 'topic_transition_heatmap.png')
    plt.close()

    # 7. Topic persistence (diagonal of transition matrix)
    persistence = np.diag(transition_data['transition_probabilities'])

    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(topic_labels, persistence, color=[f'C{i}' for i in range(len(topics_info))])
    ax.set_ylabel('Persistence Probability')
    ax.set_title('Topic Persistence: How Likely Users Stay on Same Topic')
    ax.grid(True, alpha=0.3, axis='y')
    ax.set_ylim([0, 1])

    # Add value labels
    for bar, val in zip(bars, persistence):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.2f}', ha='center', va='bottom', fontweight='bold')

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(output_dir / 'topic_persistence.png')
    plt.close()


def generate_report(df: pd.DataFrame, topics_info: Dict, examples: Dict,
                   stats: Dict, transition_data: Dict, output_path: Path):
    """Generate comprehensive topic analysis report."""
    print("Generating topic analysis report...")

    report = []

    # Header
    report.append("# Topic Deep Dive Analysis Report")
    report.append("")
    report.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"**Data Source:** slack_sessions.json")
    report.append(f"**User Messages Analyzed:** {len(df)}")
    report.append(f"**Number of Topics:** {len(topics_info)}")
    report.append("")
    report.append("---")
    report.append("")

    # Executive Summary
    report.append("## Executive Summary")
    report.append("")
    report.append("This report provides a deep dive into the 5 conversation topics discovered through LDA ")
    report.append("(Latent Dirichlet Allocation) topic modeling on user messages in Slack sessions.")
    report.append("")
    report.append("### Key Findings")
    report.append("")

    # Most common topic
    most_common_topic_id = max(stats['topic_distribution'].items(), key=lambda x: x[1])[0]
    most_common_topic = topics_info[most_common_topic_id]
    report.append(f"- **Most Common Topic:** {most_common_topic['label']} ({stats['topic_percentages'][most_common_topic_id]:.1f}% of messages)")

    # Average topics per session
    report.append(f"- **Average Topics per Session:** {stats['avg_topics_per_session']:.1f}")
    report.append(f"- **Maximum Topics in Single Session:** {stats['max_topics_per_session']}")

    # Most persistent topic
    persistence = np.diag(transition_data['transition_probabilities'])
    most_persistent_idx = persistence.argmax()
    report.append(f"- **Most Persistent Topic:** {topics_info[most_persistent_idx]['label']} ({persistence[most_persistent_idx]:.1%} stay on topic)")
    report.append("")

    # Topic Overview
    report.append("## Topic Overview")
    report.append("")
    report.append("The following 5 topics were identified from user messages:")
    report.append("")

    for topic_id in sorted(topics_info.keys()):
        topic = topics_info[topic_id]
        count = stats['topic_distribution'].get(topic_id, 0)
        pct = stats['topic_percentages'].get(topic_id, 0)

        report.append(f"### Topic {topic_id + 1}: {topic['label']}")
        report.append("")
        report.append(f"**Prevalence:** {count} messages ({pct:.1f}%)")
        report.append("")
        report.append(f"**Top Keywords:** {', '.join(topic['top_words'][:10])}")
        report.append("")

    report.append("![Topic Word Importance](figures/topic_analysis/topic_word_importance.png)")
    report.append("")
    report.append("![Topic Distribution Overall](figures/topic_analysis/topic_distribution_overall.png)")
    report.append("")

    # Detailed Topic Analysis
    report.append("## Detailed Topic Analysis")
    report.append("")

    for topic_id in sorted(topics_info.keys()):
        topic = topics_info[topic_id]
        count = stats['topic_distribution'].get(topic_id, 0)
        pct = stats['topic_percentages'].get(topic_id, 0)

        report.append(f"### {topic['label']}")
        report.append("")
        report.append(f"**Statistics:**")
        report.append(f"- Messages: {count} ({pct:.1f}%)")
        report.append(f"- Top 5 keywords: {', '.join(topic['top_words'][:5])}")
        report.append("")

        report.append(f"**Representative Examples:**")
        report.append("")

        if topic_id in examples:
            for i, example in enumerate(examples[topic_id][:5], 1):
                report.append(f"{i}. \"{example['text']}\"")
                report.append(f"   - *Confidence: {example['probability']:.1%}*")
                report.append(f"   - *User: {example['user']}, Time: {example['timestamp'].strftime('%Y-%m-%d %H:%M')}*")
                report.append("")

        report.append("")

    # User Preferences
    report.append("## User Topic Preferences")
    report.append("")
    report.append("Analysis of which topics different users prefer:")
    report.append("")

    # Create user preference table
    for user_id, dominant_topic_id in stats['user_dominant_topics'].items():
        dominant_topic = topics_info[dominant_topic_id]['label']
        report.append(f"- **{user_id}:** Primarily discusses *{dominant_topic}*")

    report.append("")
    report.append("![Topic Distribution by User](figures/topic_analysis/topic_distribution_by_user.png)")
    report.append("")

    # Temporal Patterns
    report.append("## Temporal Patterns")
    report.append("")
    report.append("### Topic Distribution Over Time")
    report.append("")
    report.append("How topic prevalence changes over the analysis period:")
    report.append("")
    report.append("![Topic Distribution Over Time](figures/topic_analysis/topic_distribution_over_time.png)")
    report.append("")

    report.append("### Topic Distribution by Hour")
    report.append("")
    report.append("Which topics are discussed at different times of day:")
    report.append("")
    report.append("![Topic Distribution by Hour](figures/topic_analysis/topic_distribution_by_hour.png)")
    report.append("")

    # Topic Transitions
    report.append("## Topic Transition Analysis")
    report.append("")
    report.append("How users move between topics within sessions:")
    report.append("")

    report.append("### Transition Patterns")
    report.append("")
    report.append("The transition matrix shows the probability of moving from one topic to another:")
    report.append("")
    report.append("![Topic Transition Heatmap](figures/topic_analysis/topic_transition_heatmap.png)")
    report.append("")

    report.append("### Topic Persistence")
    report.append("")
    report.append("How likely users are to stay on the same topic in consecutive messages:")
    report.append("")

    persistence = np.diag(transition_data['transition_probabilities'])
    for topic_id, persist_prob in enumerate(persistence):
        topic_label = topics_info[topic_id]['label']
        report.append(f"- **{topic_label}:** {persist_prob:.1%} persistence")

    report.append("")
    report.append("![Topic Persistence](figures/topic_analysis/topic_persistence.png)")
    report.append("")

    # Insights and Recommendations
    report.append("## Insights and Recommendations")
    report.append("")

    report.append("### Key Insights")
    report.append("")

    # Identify most and least common topics
    sorted_topics = sorted(stats['topic_percentages'].items(), key=lambda x: x[1], reverse=True)
    most_common_id, most_common_pct = sorted_topics[0]
    least_common_id, least_common_pct = sorted_topics[-1]

    report.append(f"1. **Dominant Topic:** Users spend {most_common_pct:.1f}% of their time on ")
    report.append(f"   *{topics_info[most_common_id]['label']}*, suggesting this is the primary use case.")
    report.append("")

    report.append(f"2. **Underutilized Topic:** Only {least_common_pct:.1f}% of messages are about ")
    report.append(f"   *{topics_info[least_common_id]['label']}*, indicating potential for growth or lack of awareness.")
    report.append("")

    # Topic diversity
    if stats['avg_topics_per_session'] < 2:
        report.append(f"3. **Focused Sessions:** Users typically focus on 1-2 topics per session ")
        report.append(f"   (avg: {stats['avg_topics_per_session']:.1f}), indicating clear intent.")
    else:
        report.append(f"3. **Diverse Sessions:** Users cover multiple topics per session ")
        report.append(f"   (avg: {stats['avg_topics_per_session']:.1f}), suggesting exploratory usage.")
    report.append("")

    # Persistence patterns
    high_persistence_topics = [i for i, p in enumerate(persistence) if p > 0.5]
    if high_persistence_topics:
        report.append(f"4. **Sticky Topics:** Topics like *{', '.join([topics_info[i]['label'] for i in high_persistence_topics])}* ")
        report.append(f"   have high persistence, meaning users stay engaged once they start.")
    report.append("")

    report.append("### Recommendations")
    report.append("")

    report.append(f"1. **Optimize for Dominant Topic:** Since {most_common_pct:.1f}% of messages are about ")
    report.append(f"   *{topics_info[most_common_id]['label']}*, ensure this workflow is seamless and well-documented.")
    report.append("")

    report.append(f"2. **Promote Underutilized Features:** Create tutorials or prompts for ")
    report.append(f"   *{topics_info[least_common_id]['label']}* to increase awareness and usage.")
    report.append("")

    report.append("3. **Improve Topic Transitions:** Analyze high-friction transitions (low probability) ")
    report.append("   to identify where users struggle to move between workflows.")
    report.append("")

    report.append("4. **Personalize by User:** Tailor agent responses based on each user's dominant topic preferences.")
    report.append("")

    report.append("5. **Time-Based Optimization:** Ensure topics popular during peak hours (10-11 AM) ")
    report.append("   have fast response times and high availability.")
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


def main():
    """Main execution function."""
    print("=" * 80)
    print("TOPIC DEEP DIVE ANALYSIS")
    print("=" * 80)
    print()

    # Load data
    df = load_and_prepare_data()

    # Perform topic modeling
    lda, vectorizer, doc_topics = perform_topic_modeling(df['text_clean'])

    # Extract topic information
    topics_info = extract_topic_labels(lda, vectorizer, n_words=10)

    # Assign topics to documents
    df['topic'] = assign_dominant_topic(doc_topics)

    # Add topic probabilities
    for i in range(doc_topics.shape[1]):
        df[f'topic_{i}_prob'] = doc_topics[:, i]

    # Get examples
    examples = get_topic_examples(df, n_examples=5)

    # Analyze distribution
    stats = analyze_topic_distribution(df, topics_info)

    # Analyze transitions
    transition_data = analyze_topic_transitions(df)

    # Generate visualizations
    visualize_topics(topics_info, FIGURES_DIR)
    visualize_topic_distribution(df, topics_info, stats, FIGURES_DIR)
    visualize_topic_transitions(transition_data, topics_info, FIGURES_DIR)

    # Generate report
    report_path = DOCS_DIR / 'topic_deep_dive_report.md'
    generate_report(df, topics_info, examples, stats, transition_data, report_path)

    # Save detailed results as JSON
    results = {
        'topics': {
            i: {
                'label': info['label'],
                'top_words': info['top_words'],
                'message_count': int(stats['topic_distribution'].get(i, 0)),
                'percentage': float(stats['topic_percentages'].get(i, 0))
            }
            for i, info in topics_info.items()
        },
        'statistics': {
            'avg_topics_per_session': float(stats['avg_topics_per_session']),
            'max_topics_per_session': int(stats['max_topics_per_session']),
            'topic_distribution': {int(k): int(v) for k, v in stats['topic_distribution'].items()},
            'topic_percentages': {int(k): float(v) for k, v in stats['topic_percentages'].items()}
        },
        'transitions': {
            'most_common_transitions': {
                f"{int(k[0])}->{int(k[1])}": int(v)
                for k, v in transition_data['most_common_transitions'].items()
            }
        }
    }

    results_path = DOCS_DIR / 'topic_analysis_results.json'
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2)

    print()
    print("=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print()
    print(f"📊 Report: {report_path}")
    print(f"📈 Figures: {FIGURES_DIR}/")
    print(f"📋 Results: {results_path}")
    print()

    # Print summary
    print("Topic Summary:")
    for i, info in topics_info.items():
        count = stats['topic_distribution'].get(i, 0)
        pct = stats['topic_percentages'].get(i, 0)
        print(f"  {i + 1}. {info['label']}: {count} messages ({pct:.1f}%)")
    print()


if __name__ == '__main__':
    main()
