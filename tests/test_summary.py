"""
Tests for the heuristic summary service.

Verifies basic summary-generation behaviour:
- Very short texts are returned as-is.
- Longer texts produce a shorter summary.
- The first and last sentences of the input appear in the summary.
"""

import pytest

from app.services.summary_service import generate_summary


class TestGenerateSummary:

    def test_short_text_returned_verbatim(self) -> None:
        """Texts with 4 or fewer sentences should be returned in full."""
        text = "First sentence. Second sentence. Third sentence."
        result = generate_summary(text)
        assert "First sentence." in result
        assert "Third sentence." in result

    def test_long_text_produces_shorter_summary(self) -> None:
        """A text with many sentences should produce a shorter summary."""
        sentences = [f"Sentence number {i} about programming." for i in range(20)]
        text = " ".join(sentences)
        summary = generate_summary(text)
        # The summary should be shorter than the original text.
        assert len(summary) < len(text)

    def test_first_and_last_sentence_included(self) -> None:
        """The first and last sentences should always appear in the summary."""
        sentences = [
            "The project began in early January.",
            "Many features were added during February.",
            "Testing was done in March by the QA team.",
            "Performance improved significantly over time.",
            "New requirements arrived from the client regularly.",
            "Documentation was updated every sprint cycle.",
            "Security audits were performed twice quarterly.",
            "The final release was delivered on schedule.",
        ]
        text = " ".join(sentences)
        summary = generate_summary(text)
        assert summary.startswith("The project began in early January.")
        assert summary.endswith("The final release was delivered on schedule.")

    def test_empty_text(self) -> None:
        """Empty input should produce an empty summary."""
        assert generate_summary("") == ""

    def test_single_sentence(self) -> None:
        """A single sentence should be returned as-is."""
        text = "Only one sentence here."
        assert generate_summary(text) == text
