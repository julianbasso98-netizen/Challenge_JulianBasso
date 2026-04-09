"""
Summary Service
================

Generates a heuristic extractive summary from combined text content. The
algorithm is intentionally simple and does **not** use LLMs, external APIs, or
heavy NLP libraries.

Algorithm overview:
1. Split the combined text into sentences.
2. Identify the N most frequent non-stopword words ("relevant words").
3. Score each sentence by how many of those relevant words it contains.
4. Build the summary from:
   a. The first sentence (provides opening context).
   b. The top-scoring middle sentences (core information).
   c. The last sentence (provides closing context).
5. Deduplicate while preserving the original order of appearance.

The result is a readable, explainable summary that captures the most
information-dense sentences. "Explainable" is the key design goal – a reviewer
can trace exactly why each sentence was selected.
"""

import logging
from collections import Counter

from app.core.config import settings
from app.utils.text_utils import tokenize_words, filter_stopwords, split_sentences

logger = logging.getLogger("app.services.summary")


def generate_summary(text: str) -> str:
    """Produce a heuristic extractive summary of `text`.

    Returns an empty string if the text is too short to summarize meaningfully.
    """
    sentences = split_sentences(text)

    # If there are very few sentences, just return them all – no need to
    # summarize a handful of lines.
    if len(sentences) <= 4:
        return " ".join(sentences)

    # Step 1: Identify the most relevant words in the entire text.
    all_words = tokenize_words(text)
    meaningful_words = filter_stopwords(all_words)
    word_freq = Counter(meaningful_words)
    top_n = settings.summary_middle_sentences + 5
    relevant_words = {word for word, _ in word_freq.most_common(top_n)}

    # Step 2: Score each sentence by how many relevant words it contains.
    scored: list[tuple[int, float]] = []
    for idx, sentence in enumerate(sentences):
        words_in_sentence = set(tokenize_words(sentence))
        score = len(words_in_sentence & relevant_words)
        scored.append((idx, score))

    # Step 3: Pick the first sentence, the best middle sentences, and the last.
    first_idx = 0
    last_idx = len(sentences) - 1

    # Exclude the first and last sentence from the "middle" candidates so they
    # aren't duplicated.
    middle_candidates = [
        (idx, score) for idx, score in scored if idx != first_idx and idx != last_idx
    ]
    middle_candidates.sort(key=lambda x: x[1], reverse=True)
    top_middle_indices = sorted(
        idx for idx, _ in middle_candidates[: settings.summary_middle_sentences]
    )

    # Step 4: Assemble in document order and deduplicate.
    selected_indices: list[int] = []
    seen: set[int] = set()
    for idx in [first_idx] + top_middle_indices + [last_idx]:
        if idx not in seen:
            selected_indices.append(idx)
            seen.add(idx)

    summary = " ".join(sentences[i] for i in selected_indices)
    logger.info(
        "Generated summary: %d sentences selected from %d total.",
        len(selected_indices),
        len(sentences),
    )
    return summary
