"""
Summary Service
================

Generates heuristic extractive summaries at two levels:

1. **Per-file summary** (`generate_file_summary`): picks three representative
   sentences from a single file — the first, one near the middle, and the last.
   This gives a quick snapshot of what the file talks about.

2. **Global summary** (`generate_global_summary`): builds an overview of all
   processed files by listing the first sentence of each one. This lets the
   reader see at a glance what topics the collection covers.

Neither function uses LLMs, external APIs, or heavy NLP libraries. The
algorithm is intentionally simple and fully explainable: a reviewer can trace
exactly which sentences were selected and why.
"""

import logging

from app.utils.text_utils import split_sentences

logger = logging.getLogger("app.services.summary")


def generate_file_summary(text: str) -> str:
    """Produce a brief extractive summary of a single file's content.

    Strategy:
    - First sentence  → opening context.
    - Middle sentence → core content (the sentence closest to the center).
    - Last sentence   → closing context.

    If the text has 3 or fewer sentences, all of them are returned as-is
    (there's nothing to trim). Duplicate sentences are removed while
    preserving order.
    """
    if not text.strip():
        return ""

    sentences = split_sentences(text)

    if not sentences:
        return ""

    # With very few sentences there's nothing to summarize — return them all.
    if len(sentences) <= 3:
        return " ".join(sentences)

    first = sentences[0]
    last = sentences[-1]

    # Pick the sentence closest to the geometric center of the list.
    mid_idx = len(sentences) // 2
    middle = sentences[mid_idx]

    # Deduplicate while preserving order (first → middle → last).
    parts: list[str] = []
    seen: set[str] = set()
    for s in [first, middle, last]:
        if s not in seen:
            parts.append(s)
            seen.add(s)

    summary = " ".join(parts)
    logger.debug(
        "File summary: selected %d sentences from %d total.",
        len(parts),
        len(sentences),
    )
    return summary


def generate_global_summary(
    file_summaries: list[dict[str, str]],
) -> str:
    """Build a global overview from the first sentence of each processed file.

    Receives a list of dicts with keys ``filename`` and ``first_sentence``.
    Returns a formatted string like:

        First sentence of each file:
        - sample_1.txt: The Python programming language was created by ...
        - sample_2.txt: Software architecture refers to the high-level ...

    If no files were processed, returns an empty string.
    """
    if not file_summaries:
        return "No text found"

    lines = ["First sentence of each file:"]
    for entry in file_summaries:
        filename = entry["filename"]
        first_sentence = entry["first_sentence"]
        lines.append(f"- {filename}: {first_sentence}")

    summary = "\n".join(lines)
    logger.info(
        "Global summary: included %d file(s).", len(file_summaries)
    )
    return summary
