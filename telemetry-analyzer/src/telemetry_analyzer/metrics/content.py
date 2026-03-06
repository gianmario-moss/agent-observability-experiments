"""Content analysis metrics calculator."""

import re
from collections import Counter
from typing import Any, Dict, List

from .base import MetricCalculator
from ..models.session import Session
from ..utils.text import clean_text, extract_keywords


class ContentMetrics(MetricCalculator):
    """Calculate content analysis metrics from sessions."""

    def __init__(self, n_topics: int = 5, topic_min_df: int = 2):
        """Initialize content metrics calculator.

        Args:
            n_topics: Number of topics for topic modeling
            topic_min_df: Minimum document frequency for topic modeling
        """
        self.n_topics = n_topics
        self.topic_min_df = topic_min_df

    def name(self) -> str:
        return "content"

    def calculate(self, sessions: List[Session]) -> Dict[str, Any]:
        """Calculate content metrics.

        Args:
            sessions: List of sessions

        Returns:
            Content metrics dictionary
        """
        if not sessions:
            return self._empty_metrics()

        # Extract user messages
        user_messages = []
        for session in sessions:
            for event in session.get_user_messages():
                if not event.is_automated and event.text.strip():
                    user_messages.append(event.text)

        if not user_messages:
            return self._empty_metrics()

        # Message patterns
        message_lengths = [len(msg) for msg in user_messages]
        avg_message_length = sum(message_lengths) / len(message_lengths)

        # Pattern detection
        greeting_pattern = re.compile(r'\b(hi|hello|hey|good morning|good afternoon)\b', re.IGNORECASE)
        question_pattern = re.compile(r'\?')

        greeting_count = sum(1 for msg in user_messages if greeting_pattern.search(msg))
        question_count = sum(1 for msg in user_messages if question_pattern.search(msg))

        greeting_rate = greeting_count / len(user_messages)
        question_rate = question_count / len(user_messages)

        # Keyword extraction
        all_keywords = []
        for msg in user_messages:
            all_keywords.extend(extract_keywords(msg))

        keyword_counter = Counter(all_keywords)
        top_keywords = [
            {"keyword": word, "count": count}
            for word, count in keyword_counter.most_common(20)
        ]

        # Topic modeling (simplified without sklearn for now)
        # In production, use LDA from sklearn
        topics_result = self._simple_topic_extraction(user_messages)

        return {
            "messages": {
                "total_user_messages": len(user_messages),
                "avg_message_length": avg_message_length,
                "min_message_length": min(message_lengths),
                "max_message_length": max(message_lengths),
            },
            "patterns": {
                "greeting_count": greeting_count,
                "greeting_rate": greeting_rate,
                "question_count": question_count,
                "question_rate": question_rate,
            },
            "keywords": {
                "unique_keywords": len(keyword_counter),
                "top_keywords": top_keywords,
            },
            "topics": topics_result,
        }

    def _simple_topic_extraction(self, messages: List[str]) -> Dict[str, Any]:
        """Simple topic extraction based on keyword clustering.

        Args:
            messages: List of user messages

        Returns:
            Topic analysis dictionary
        """
        # Extract all keywords
        all_keywords = []
        for msg in messages:
            all_keywords.extend(extract_keywords(msg))

        keyword_counter = Counter(all_keywords)

        # Filter by minimum document frequency
        common_keywords = [
            word for word, count in keyword_counter.items()
            if count >= self.topic_min_df
        ]

        # Group into pseudo-topics (top keywords)
        topics = []
        for i, (word, count) in enumerate(keyword_counter.most_common(self.n_topics)):
            topics.append({
                "topic_id": i,
                "top_keyword": word,
                "frequency": count,
                "related_keywords": [
                    w for w, c in keyword_counter.most_common(20)
                    if w != word and len(w) > 3
                ][:5],
            })

        return {
            "n_topics": len(topics),
            "topics": topics,
            "total_keywords": len(keyword_counter),
            "note": "Simplified topic extraction. For advanced topic modeling, use LDA/NMF.",
        }

    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics structure."""
        return {
            "messages": {
                "total_user_messages": 0,
                "avg_message_length": 0,
                "min_message_length": 0,
                "max_message_length": 0,
            },
            "patterns": {
                "greeting_count": 0,
                "greeting_rate": 0,
                "question_count": 0,
                "question_rate": 0,
            },
            "keywords": {
                "unique_keywords": 0,
                "top_keywords": [],
            },
            "topics": {
                "n_topics": 0,
                "topics": [],
                "total_keywords": 0,
            },
        }
