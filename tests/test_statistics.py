"""
Tests for the statistics service.

Verifies word counting, line counting, character counting, and top-word
extraction against known inputs. These are pure-function tests with no
database or filesystem dependencies.
"""

import pytest

from app.services.statistics_service import (
    count_characters,
    count_lines,
    count_words,
    compute_file_statistics,
    top_words,
)


# -------------------------------------------------------------------
# Word counting
# -------------------------------------------------------------------

class TestCountWords:
    def test_simple_sentence(self) -> None:
        assert count_words("hello world") == 2

    def test_with_punctuation(self) -> None:
        assert count_words("Hello, world! How are you?") == 5

    def test_empty_string(self) -> None:
        assert count_words("") == 0

    def test_only_punctuation(self) -> None:
        assert count_words("... --- !!!") == 0

    def test_multiline(self) -> None:
        assert count_words("one\ntwo\nthree") == 3


# -------------------------------------------------------------------
# Line counting
# -------------------------------------------------------------------

class TestCountLines:
    def test_single_line(self) -> None:
        assert count_lines("hello") == 1

    def test_multiple_lines(self) -> None:
        assert count_lines("a\nb\nc") == 3

    def test_empty_string(self) -> None:
        assert count_lines("") == 0

    def test_trailing_newline(self) -> None:
        assert count_lines("a\nb\n") == 3


# -------------------------------------------------------------------
# Character counting
# -------------------------------------------------------------------

class TestCountCharacters:
    def test_simple(self) -> None:
        assert count_characters("abc") == 3

    def test_includes_spaces_and_newlines(self) -> None:
        assert count_characters("a b\nc") == 5

    def test_empty(self) -> None:
        assert count_characters("") == 0


# -------------------------------------------------------------------
# Top words extraction
# -------------------------------------------------------------------

class TestTopWords:
    def test_basic_frequency(self) -> None:
        text = "python python python java java ruby"
        result = top_words(text, n=2)
        assert len(result) == 2
        assert result[0]["word"] == "python"
        assert result[0]["count"] == 3
        assert result[1]["word"] == "java"
        assert result[1]["count"] == 2

    def test_stopwords_filtered(self) -> None:
        text = "the the the and and code"
        result = top_words(text, n=5)
        # "the" and "and" are stopwords, only "code" should remain.
        assert len(result) == 1
        assert result[0]["word"] == "code"

    def test_empty_text(self) -> None:
        assert top_words("", n=5) == []


# -------------------------------------------------------------------
# Full file statistics
# -------------------------------------------------------------------

class TestComputeFileStatistics:
    def test_complete_stats(self) -> None:
        text = "Hello world.\nPython is great."
        stats = compute_file_statistics("test.txt", text)
        assert stats["filename"] == "test.txt"
        assert stats["words"] == 5
        assert stats["lines"] == 2
        assert stats["characters"] == len(text)
        assert isinstance(stats["top_words"], list)

    def test_includes_summary(self) -> None:
        text = (
            "First sentence of the file. "
            "Middle content goes here. "
            "Some filler text appears. "
            "More filler text follows. "
            "Last sentence wraps it up."
        )
        stats = compute_file_statistics("doc.txt", text)
        assert "summary" in stats
        assert "First sentence of the file." in stats["summary"]
        assert "Last sentence wraps it up." in stats["summary"]
