"""
Statistics Service
===================

Pure computation module that calculates text statistics. Given raw text, it
produces word counts, line counts, character counts, and top-N frequent words.

This service has **no side effects** – it doesn't touch the database, the
filesystem, or the network. It receives text strings and returns data
structures, making it trivially testable.

Used by the processor service to compute per-file and aggregate statistics.
"""

from collections import Counter
from typing import Any

from app.utils.text_utils import tokenize_words, filter_stopwords
from app.services.summary_service import generate_file_summary


def count_words(text: str) -> int:
    """Return the number of words in `text`."""
    return len(tokenize_words(text))


def count_lines(text: str) -> int:
    """Return the number of lines in `text`.

    An empty string has zero lines; any non-empty string has at least one.
    """
    if not text:
        return 0
    return text.count("\n") + 1


def count_characters(text: str) -> int:
    """Return the total character count (including whitespace)."""
    return len(text)


def top_words(text: str, n: int = 10) -> list[dict[str, Any]]:
    """Return the `n` most frequent non-stopword words as dicts.

    Each dict has the shape {"word": str, "count": int}, ordered from most to
    least frequent.
    """
    words = tokenize_words(text)
    meaningful = filter_stopwords(words)
    counter = Counter(meaningful)
    return [
        {"word": word, "count": count}
        for word, count in counter.most_common(n)
    ]


def compute_file_statistics(
    filename: str, text: str, top_n: int = 10
) -> dict[str, Any]:
    """Compute a full statistics dict for a single file.

    Returns a dict suitable for JSON serialization into `per_file_results_json`.
    Includes a brief extractive summary (first, middle, and last sentence).
    """
    return {
        "filename": filename,
        "words": count_words(text),
        "lines": count_lines(text),
        "characters": count_characters(text),
        "top_words": top_words(text, n=top_n),
        "summary": generate_file_summary(text),
    }
