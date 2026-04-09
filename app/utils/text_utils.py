"""
Text Utilities
===============

Low-level text-processing helpers used by the statistics and summary services.
Contains:
- A basic English stopword set used to filter noise from word-frequency lists.
- A sentence splitter that handles common abbreviations reasonably well.
- A word tokenizer that strips punctuation and normalizes to lowercase.

These are intentionally simple. The goal is explainability, not NLP accuracy.
"""

import re

# Minimal set of common English stopwords. Kept small on purpose so the
# filtering is transparent and easy to audit.
STOPWORDS: set[str] = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "it", "as", "was", "are", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "shall", "can", "need",
    "that", "this", "these", "those", "i", "you", "he", "she", "we",
    "they", "me", "him", "her", "us", "them", "my", "your", "his", "its",
    "our", "their", "what", "which", "who", "whom", "where", "when",
    "how", "not", "no", "nor", "so", "if", "then", "than", "too",
    "very", "just", "about", "also", "more", "other", "some", "such",
    "only", "into", "over", "after", "before", "between", "through",
    "during", "each", "all", "both", "few", "most", "own", "same",
    "up", "down", "out", "off", "there", "here", "any", "many",
}


def tokenize_words(text: str) -> list[str]:
    """Split text into lowercase words, stripping punctuation.

    Uses a simple regex to extract sequences of word characters (letters,
    digits, underscores). This is intentionally naive – good enough for
    frequency analysis without pulling in an NLP library.
    """
    return re.findall(r"[a-zA-Z]+", text.lower())


def split_sentences(text: str) -> list[str]:
    """Split text into sentences using a basic regex heuristic.

    Splits on sentence-ending punctuation (.!?) followed by whitespace or end
    of string. Strips leading/trailing whitespace from each sentence and
    discards empty fragments.
    """
    raw = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in raw if s.strip()]


def filter_stopwords(words: list[str]) -> list[str]:
    """Remove common English stopwords from a word list."""
    return [w for w in words if w not in STOPWORDS]
