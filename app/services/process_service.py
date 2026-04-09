"""
Process Service (Orchestration Layer)
=======================================

High-level service that the API route handlers call. This module contains the
business logic for starting, stopping, and querying processes. It coordinates
between:
- the database (via repositories),
- the runtime registry (for active asyncio tasks),
- the processor service (background worker),
- the domain state machine (for validating transitions).

Route handlers stay thin – they parse HTTP input, call this service, and format
the response. All validation, orchestration, and side-effect management lives
here.
"""

import asyncio
import json
import logging
from typing import Optional

from sqlmodel import Session

from app.core.config import settings
from app.domain.enums import ProcessStatus
from app.domain.state_machine import InvalidTransitionError, is_terminal
from app.models.process import Process
from app.repositories import process_repository, result_repository
from app.runtime.process_registry import registry
from app.schemas.process import (
    ProcessListItem,
    ProcessListResponse,
    ProcessResultsResponse,
    ProcessStatusResponse,
    StartProcessResponse,
    StopProcessResponse,
)
from app.services.processor_service import run_processing
from app.utils.file_utils import directory_exists, list_txt_files

logger = logging.getLogger("app.services.process")


# ---------------------------------------------------------------------------
# Start
# ---------------------------------------------------------------------------

def start_process(
    session: Session,
    input_dir: Optional[str],
    batch_size: int,
) -> StartProcessResponse:
    """Validate inputs, create a process record, and prepare for task launch.

    This is the synchronous part: validation and DB insert. The caller (an
    async route handler) must call `launch_process_task` afterwards to actually
    schedule the asyncio background task — `asyncio.create_task` requires a
    running event loop which only exists on the async handler's thread.

    Raises ValueError if the input directory doesn't exist or contains no .txt
    files.
    """
    # Resolve the input directory, falling back to the configured default.
    resolved_dir = input_dir if input_dir else settings.default_input_dir

    # Validate the directory exists.
    if not directory_exists(resolved_dir):
        raise ValueError(f"Input directory does not exist: {resolved_dir}")

    # Validate that there are .txt files to process.
    txt_files = list_txt_files(resolved_dir)
    if not txt_files:
        raise ValueError(f"No .txt files found in: {resolved_dir}")

    # Create the process record in PENDING state.
    process = Process(
        input_dir=resolved_dir,
        batch_size=batch_size,
        total_files=len(txt_files),
    )
    process = process_repository.create_process(session, process)

    logger.info("Created process %s (dir=%s, batch=%d).", process.id, resolved_dir, batch_size)

    return StartProcessResponse(
        process_id=process.id,
        status=process.status,
        message="Process created and started.",
    )


def launch_process_task(process_id: str) -> None:
    """Create a cooperative stop event and schedule the asyncio background task.

    Must be called from an async context (i.e. the event loop thread) so that
    `asyncio.create_task` can find the running loop.
    """
    stop_event = asyncio.Event()
    task = asyncio.create_task(run_processing(process_id, stop_event))
    registry.register(process_id, task, stop_event)
    logger.info("Launched background task for process %s.", process_id)


# ---------------------------------------------------------------------------
# Stop
# ---------------------------------------------------------------------------

def stop_process(session: Session, process_id: str) -> StopProcessResponse:
    """Request a cooperative stop for a running or pending process.

    The actual transition to STOPPED happens inside the worker task, not here.
    This endpoint only **signals** the stop request.

    Raises ValueError if the process is not found or not in a stoppable state.
    """
    process = process_repository.get_process_by_id(session, process_id)
    if process is None:
        raise ValueError(f"Process not found: {process_id}")

    current_status = ProcessStatus(process.status)

    # Only allow stop from states that have a STOPPED transition.
    if current_status not in (ProcessStatus.PENDING, ProcessStatus.RUNNING):
        raise ValueError(
            f"Cannot stop process in {current_status.value} state."
        )

    # Signal the worker via the registry.
    signalled = registry.request_stop(process_id)

    # If the task already exited (e.g. completed between the DB check and now),
    # handle it if the process is still PENDING (task might not have started yet).
    if not signalled and current_status == ProcessStatus.PENDING:
        process.status = ProcessStatus.STOPPED.value
        process_repository.update_process(session, process)
        logger.info("Process %s stopped directly (was PENDING, not in registry).", process_id)

    return StopProcessResponse(
        process_id=process_id,
        status=process.status,
        message="Stop request sent. The process will stop after the current batch.",
    )


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------

def get_process_status(session: Session, process_id: str) -> ProcessStatusResponse:
    """Return the current status and metadata for a process.

    Raises ValueError if the process is not found.
    """
    process = process_repository.get_process_by_id(session, process_id)
    if process is None:
        raise ValueError(f"Process not found: {process_id}")

    return ProcessStatusResponse(
        process_id=process.id,
        status=process.status,
        input_dir=process.input_dir,
        batch_size=process.batch_size,
        total_files=process.total_files,
        processed_files=process.processed_files,
        created_at=process.created_at,
        started_at=process.started_at,
        finished_at=process.finished_at,
        error_message=process.error_message,
    )


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------

def list_processes(session: Session) -> ProcessListResponse:
    """Return all processes with key metadata."""
    processes = process_repository.get_all_processes(session)
    items = [
        ProcessListItem(
            process_id=p.id,
            status=p.status,
            input_dir=p.input_dir,
            total_files=p.total_files,
            processed_files=p.processed_files,
            created_at=p.created_at,
            finished_at=p.finished_at,
        )
        for p in processes
    ]
    return ProcessListResponse(processes=items, total=len(items))


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

def get_process_results(session: Session, process_id: str) -> ProcessResultsResponse:
    """Return persisted results for a process.

    Results are available for COMPLETED and STOPPED processes (and optionally
    FAILED if partial results were saved). Raises ValueError if the process is
    not found or results are not yet available.
    """
    process = process_repository.get_process_by_id(session, process_id)
    if process is None:
        raise ValueError(f"Process not found: {process_id}")

    # Allow retrieval for terminal states where results might exist.
    allowed_for_results = {
        ProcessStatus.COMPLETED.value,
        ProcessStatus.STOPPED.value,
        ProcessStatus.FAILED.value,
    }
    if process.status not in allowed_for_results:
        raise ValueError(
            f"Results not available yet. Process is {process.status}."
        )

    result = result_repository.get_result_by_process_id(session, process_id)
    if result is None:
        raise ValueError(f"No results found for process {process_id}.")

    return ProcessResultsResponse(
        process_id=process_id,
        status=process.status,
        total_words=result.total_words,
        total_lines=result.total_lines,
        total_characters=result.total_characters,
        top_words=json.loads(result.top_words_json),
        summary_text=result.summary_text,
        per_file_results=json.loads(result.per_file_results_json),
    )
