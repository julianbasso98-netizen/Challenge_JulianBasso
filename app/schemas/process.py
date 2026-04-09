"""
API Request / Response Schemas
================================

Pydantic models that define the shape of HTTP request bodies and response
payloads for the /process endpoints. These are deliberately separate from the
SQLModel database models so that internal persistence details don't leak into
the public API contract.

Keeping schemas in their own module makes it easy to:
- validate and document the API independently of the DB layer,
- evolve the API surface without touching database models,
- add computed or formatted fields for client convenience.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class StartProcessRequest(BaseModel):
    """Body for POST /process/start."""

    input_dir: Optional[str] = Field(
        default=None,
        description="Path to the directory containing .txt files. "
                    "Falls back to the configured default if omitted.",
    )
    batch_size: int = Field(
        default=5,
        gt=0,
        description="Number of files to process per batch (must be > 0).",
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class StartProcessResponse(BaseModel):
    """Response for POST /process/start."""

    process_id: str
    status: str
    message: str


class StopProcessResponse(BaseModel):
    """Response for POST /process/stop/{process_id}."""

    process_id: str
    status: str
    message: str


class ProcessStatusResponse(BaseModel):
    """Response for GET /process/status/{process_id}."""

    process_id: str
    status: str
    input_dir: str
    batch_size: int
    total_files: int
    processed_files: int
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error_message: Optional[str] = None


class ProcessListItem(BaseModel):
    """One item in the GET /process/list response."""

    process_id: str
    status: str
    input_dir: str
    total_files: int
    processed_files: int
    created_at: datetime
    finished_at: Optional[datetime] = None


class ProcessListResponse(BaseModel):
    """Response for GET /process/list."""

    processes: list[ProcessListItem]
    total: int


class ProcessResultsResponse(BaseModel):
    """Response for GET /process/results/{process_id}."""

    process_id: str
    status: str
    total_words: int
    total_lines: int
    total_characters: int
    top_words: list[dict[str, Any]]
    summary_text: Optional[str] = None
    per_file_results: list[dict[str, Any]]
