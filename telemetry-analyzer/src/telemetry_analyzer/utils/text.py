"""Text processing utility functions."""

import re
from typing import List


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace and special characters.

    Args:
        text: Input text

    Returns:
        Cleaned text
    """
    # Remove extra whitespace
    text = " ".join(text.split())

    # Remove control characters
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)

    return text.strip()


def extract_keywords(text: str, min_length: int = 3) -> List[str]:
    """Extract keywords from text.

    Args:
        text: Input text
        min_length: Minimum keyword length

    Returns:
        List of keywords
    """
    # Convert to lowercase
    text = text.lower()

    # Extract words
    words = re.findall(r'\b[a-z]+\b', text)

    # Filter by length
    keywords = [w for w in words if len(w) >= min_length]

    return keywords
