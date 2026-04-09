"""
Process Database Model
=======================

SQLModel table representing a document-processing process. Each row tracks the
lifecycle of one processing run: what directory it reads from, how many files it
found, how far it got, when it started/finished, and what state it's in.

This is one of the two database tables in the system (the other is
ProcessResult). Together they capture the full persistent state.

Design choices:
- UUID primary key (generated in Python, not by the DB) so IDs are globally
  unique and clients can log them unambiguously.
- `status` is stored as a string that mirrors the ProcessStatus enum values.
- Timestamps use `datetime` with no timezone (UTC assumed for simplicity).
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field

from app.domain.enums import ProcessStatus


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Process(SQLModel, table=True):
    """Persistent record of a document-processing process."""

    __tablename__ = "processes"

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    status: str = Field(default=ProcessStatus.PENDING.value, index=True)
    input_dir: str = Field(...)
    batch_size: int = Field(default=5)
    total_files: int = Field(default=0)
    processed_files: int = Field(default=0)
    created_at: datetime = Field(default_factory=_utcnow)
    started_at: Optional[datetime] = Field(default=None)
    finished_at: Optional[datetime] = Field(default=None)
    error_message: Optional[str] = Field(default=None)
