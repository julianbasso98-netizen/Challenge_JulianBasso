"""
Processor Service (Background Worker)
=======================================

Contains the async function that performs the actual document processing. This
is the function that gets wrapped in an `asyncio.create_task(...)` call and
runs **independently** from the HTTP request that created it.

Responsibilities:
1. Transition the process from PENDING -> RUNNING.
2. Load .txt file paths from the input directory.
3. Process files in batches of configurable size.
4. Between batches, check the cooperative stop event and yield control.
5. Accumulate per-file results and aggregate statistics.
6. Build a heuristic summary from the combined text.
7. Persist the results to the database.
8. Transition to COMPLETED, STOPPED, or FAILED depending on outcome.
9. Unregister itself from the runtime registry on exit.

Key design decisions:
- The worker opens its **own** DB session. It does NOT share the request's
  session because the request has long since returned by the time processing
  finishes.
- Stop is cooperative: the worker checks `stop_event.is_set()` between
  batches. If set, the worker saves partial results, marks the process STOPPED,
  and exits.
- `await asyncio.sleep(0)` is used to yield control to the event loop between
  batches so other coroutines (including HTTP handlers) aren't starved.
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timezone

from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine
from app.domain.enums import ProcessStatus
from app.domain.state_machine import transition
from app.models.process_result import ProcessResult
from app.repositories import process_repository, result_repository
from app.runtime.process_registry import registry
from app.services import statistics_service
from app.services.summary_service import generate_global_summary
from app.utils.file_utils import list_txt_files, read_file
from app.utils.text_utils import split_sentences

logger = logging.getLogger("app.services.processor")


async def run_processing(process_id: str, stop_event: asyncio.Event) -> None:
    """Main processing coroutine executed as an asyncio background task.

    This function manages its own database session and handles all state
    transitions internally. On exit (success, stop, or failure) it always
    unregisters itself from the runtime registry.
    """
    try:
        await _process_files(process_id, stop_event)
    except Exception as exc:
        # Catch-all: if anything unexpected happens, mark the process FAILED
        # so it doesn't stay in a misleading state.
        logger.exception("Unhandled error in processor for %s", process_id)
        _mark_failed(process_id, str(exc))
    finally:
        # Always clean up the registry entry so the process doesn't appear as
        # "active" after the task has exited.
        registry.unregister(process_id)


async def _process_files(process_id: str, stop_event: asyncio.Event) -> None:
    """Core batch-processing loop."""

    # Open a dedicated session for this background task.
    with Session(engine) as session:

        process = process_repository.get_process_by_id(session, process_id)
        if process is None:
            logger.error("Process %s not found in DB – aborting.", process_id)
            return

        # Transition PENDING -> RUNNING.
        new_status = transition(ProcessStatus(process.status), ProcessStatus.RUNNING)
        process.status = new_status.value
        process.started_at = datetime.now(timezone.utc)
        process_repository.update_process(session, process)

        # Discover input files.
        txt_files = list_txt_files(process.input_dir)
        process.total_files = len(txt_files)
        process_repository.update_process(session, process)

        if not txt_files:
            logger.warning("No .txt files found for process %s.", process_id)
            process.status = transition(
                ProcessStatus(process.status), ProcessStatus.COMPLETED
            ).value
            process.finished_at = datetime.now(timezone.utc)
            process_repository.update_process(session, process)
            # Save empty results.
            _save_results(session, process_id, [], [])
            return

        # Batch processing loop.
        per_file_results: list[dict] = []
        combined_text_parts: list[str] = []
        batch_size = process.batch_size

        for batch_start in range(0, len(txt_files), batch_size):

            # Cooperative stop check: if the stop event is set, save partial
            # results and exit gracefully.
            if stop_event.is_set():
                logger.info("Stop signal received for process %s.", process_id)
                _finalize_stopped(session, process, per_file_results, combined_text_parts)
                return

            batch = txt_files[batch_start : batch_start + batch_size]
            logger.info(
                "Process %s: processing batch [%d..%d] of %d files.",
                process_id,
                batch_start,
                batch_start + len(batch) - 1,
                len(txt_files),
            )

            for filepath in batch:
                filename = os.path.basename(filepath)
                content = read_file(filepath)
                combined_text_parts.append(content)

                file_stats = statistics_service.compute_file_statistics(
                    filename, content, top_n=settings.top_words_limit
                )
                per_file_results.append(file_stats)

            # Update progress in the database after each batch.
            process.processed_files = len(per_file_results)
            process_repository.update_process(session, process)

            # Yield control to the event loop so HTTP handlers and other tasks
            # aren't starved.
            await asyncio.sleep(0)

        # All files processed successfully – finalize.
        _finalize_completed(session, process, per_file_results, combined_text_parts)


def _finalize_completed(
    session: Session,
    process,
    per_file_results: list[dict],
    combined_text_parts: list[str],
) -> None:
    """Mark the process COMPLETED and save full results."""
    new_status = transition(ProcessStatus(process.status), ProcessStatus.COMPLETED)
    process.status = new_status.value
    process.finished_at = datetime.now(timezone.utc)
    process_repository.update_process(session, process)

    _save_results(session, process.id, per_file_results, combined_text_parts)
    logger.info("Process %s completed successfully.", process.id)


def _finalize_stopped(
    session: Session,
    process,
    per_file_results: list[dict],
    combined_text_parts: list[str],
) -> None:
    """Mark the process STOPPED and save partial results."""
    new_status = transition(ProcessStatus(process.status), ProcessStatus.STOPPED)
    process.status = new_status.value
    process.finished_at = datetime.now(timezone.utc)
    process_repository.update_process(session, process)

    _save_results(session, process.id, per_file_results, combined_text_parts)
    logger.info("Process %s stopped by user request.", process.id)


def _save_results(
    session: Session,
    process_id: str,
    per_file_results: list[dict],
    combined_text_parts: list[str],
) -> None:
    """Compute aggregate stats and persist a ProcessResult row."""
    total_words = sum(f.get("words", 0) for f in per_file_results)
    total_lines = sum(f.get("lines", 0) for f in per_file_results)
    total_chars = sum(f.get("characters", 0) for f in per_file_results)

    # Global top words from the combined text of all files.
    combined_text = "\n".join(combined_text_parts)
    global_top_words = statistics_service.top_words(
        combined_text, n=settings.top_words_limit
    )

    # Global summary: list the first sentence of each processed file.
    file_first_sentences: list[dict[str, str]] = []
    for file_result, file_content in zip(per_file_results, combined_text_parts):
        sentences = split_sentences(file_content)
        first_sentence = sentences[0] if sentences else ""
        file_first_sentences.append({
            "filename": file_result["filename"],
            "first_sentence": first_sentence,
        })
    summary_text = generate_global_summary(file_first_sentences)

    result = ProcessResult(
        process_id=process_id,
        total_words=total_words,
        total_lines=total_lines,
        total_characters=total_chars,
        top_words_json=json.dumps(global_top_words),
        summary_text=summary_text,
        per_file_results_json=json.dumps(per_file_results),
    )
    result_repository.create_result(session, result)


def _mark_failed(process_id: str, error_message: str) -> None:
    """Open a fresh session and mark the process as FAILED.

    Used by the top-level exception handler in `run_processing` when an
    unexpected error escapes the main processing logic.
    """
    try:
        with Session(engine) as session:
            process = process_repository.get_process_by_id(session, process_id)
            if process and process.status not in (
                ProcessStatus.COMPLETED.value,
                ProcessStatus.STOPPED.value,
                ProcessStatus.FAILED.value,
            ):
                process.status = ProcessStatus.FAILED.value
                process.error_message = error_message
                process.finished_at = datetime.now(timezone.utc)
                process_repository.update_process(session, process)
                logger.info("Marked process %s as FAILED.", process_id)
    except Exception:
        logger.exception("Failed to mark process %s as FAILED in DB.", process_id)
