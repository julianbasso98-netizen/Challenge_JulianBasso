"""
ProcessResult Database Model
==============================

SQLModel table that stores the computed results for a completed (or partially
completed) process. There is a **one-to-one** relationship between a Process
and its ProcessResult, enforced by a unique constraint on `process_id`.

Per-file details and top-word lists are stored as JSON-serialized strings in
TEXT columns rather than in separate normalized tables. This keeps the schema
intentionally simple – for a challenge project the trade-off of denormalization
is well worth the reduction in join complexity and migration burden.
"""

import uuid
from typing import Optional

from sqlmodel import SQLModel, Field


class ProcessResult(SQLModel, table=True):
    """Aggregated and per-file results for one processing run."""

    __tablename__ = "process_results"

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    # One-to-one link back to the parent process.
    process_id: str = Field(foreign_key="processes.id", unique=True, index=True)

    # Aggregate statistics across all processed files.
    total_words: int = Field(default=0)
    total_lines: int = Field(default=0)
    total_characters: int = Field(default=0)

    # JSON string: list of {"word": str, "count": int} dicts.
    top_words_json: str = Field(default="[]")

    # Heuristic summary text built from the combined content.
    summary_text: Optional[str] = Field(default=None)

    # JSON string: list of per-file result dicts, each containing file name,
    # word/line/char counts, and top words for that file.
    per_file_results_json: str = Field(default="[]")
