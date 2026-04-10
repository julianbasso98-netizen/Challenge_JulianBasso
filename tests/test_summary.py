"""
Tests for the summary service.

Verifies both levels of summary generation:
- Per-file summary: picks first, middle, and last sentences from a single text.
- Global summary: lists the first sentence of each processed file.
"""

import pytest

from app.services.summary_service import generate_file_summary, generate_global_summary


# -------------------------------------------------------------------
# Per-file summary
# -------------------------------------------------------------------

class TestGenerateFileSummary:

    def test_short_text_returned_verbatim(self) -> None:
        """Texts with 3 or fewer sentences should be returned in full."""
        text = "First sentence. Second sentence. Third sentence."
        result = generate_file_summary(text)
        assert "First sentence." in result
        assert "Third sentence." in result

    def test_long_text_picks_three_sentences(self) -> None:
        """A text with many sentences should produce a summary with ~3 sentences."""
        sentences = [f"Sentence number {i} about programming." for i in range(20)]
        text = " ".join(sentences)
        summary = generate_file_summary(text)
        assert len(summary) < len(text)
        # Should contain the first and last sentences.
        assert "Sentence number 0 about programming." in summary
        assert "Sentence number 19 about programming." in summary

    def test_first_and_last_sentence_included(self) -> None:
        """The first and last sentences should always appear."""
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
        summary = generate_file_summary(text)
        assert summary.startswith("The project began in early January.")
        assert summary.endswith("The final release was delivered on schedule.")

    def test_middle_sentence_included(self) -> None:
        """A sentence near the center should appear in the summary."""
        sentences = [
            "Alpha is the beginning.",
            "Beta follows alpha.",
            "Gamma is in the middle.",
            "Delta comes after gamma.",
            "Epsilon is the end.",
        ]
        text = " ".join(sentences)
        summary = generate_file_summary(text)
        # Middle index is 5 // 2 = 2, so "Gamma is in the middle."
        assert "Gamma is in the middle." in summary

    def test_empty_text(self) -> None:
        """Empty input should produce an empty summary."""
        assert generate_file_summary("") == ""

    def test_single_sentence(self) -> None:
        """A single sentence should be returned as-is."""
        text = "Only one sentence here."
        assert generate_file_summary(text) == text


# -------------------------------------------------------------------
# Global summary
# -------------------------------------------------------------------

class TestGenerateGlobalSummary:

    def test_lists_first_sentences(self) -> None:
        """Global summary should list the first sentence of each file."""
        entries = [
            {"filename": "a.txt", "first_sentence": "Alpha starts here."},
            {"filename": "b.txt", "first_sentence": "Beta begins now."},
        ]
        result = generate_global_summary(entries)
        assert "First sentence of each file:" in result
        assert "- a.txt: Alpha starts here." in result
        assert "- b.txt: Beta begins now." in result

    def test_empty_list(self) -> None:
        """No files should produce an empty string."""
        assert generate_global_summary([]) == ""

    def test_single_file(self) -> None:
        """A single file should still produce a valid summary."""
        entries = [
            {"filename": "only.txt", "first_sentence": "The only file."},
        ]
        result = generate_global_summary(entries)
        assert "- only.txt: The only file." in result
