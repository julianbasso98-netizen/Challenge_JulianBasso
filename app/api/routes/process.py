"""
Process API Routes
===================

Defines the REST endpoints for the document-processing system. Each route
handler is intentionally thin: it parses the HTTP request, delegates to the
process service for business logic, and formats the response.

All five endpoints share the `/process` prefix:
- POST /process/start       – create and launch a new processing task
- POST /process/stop/{id}   – request cooperative stop
- GET  /process/status/{id} – poll current status and progress
- GET  /process/list        – list all processes
- GET  /process/results/{id}– retrieve computed results

Error handling follows FastAPI conventions: business-logic errors raised by
the service layer are caught here and translated into appropriate HTTP status
codes.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.core.db import get_session
from app.schemas.process import (
    StartProcessRequest,
    StartProcessResponse,
    StopProcessResponse,
    ProcessStatusResponse,
    ProcessListResponse,
    ProcessResultsResponse,
)
from app.services import process_service

logger = logging.getLogger("app.api.routes.process")

router = APIRouter(prefix="/process", tags=["Process"])


# ---------------------------------------------------------------------------
# POST /process/start
# ---------------------------------------------------------------------------

@router.post("/start", response_model=StartProcessResponse, status_code=202)
async def start_process(
    request: StartProcessRequest,
) -> StartProcessResponse:
    """Create a new document-processing process and start it in the background.

    This handler is async so that `asyncio.create_task` (called by
    `launch_process_task`) has access to the running event loop. The DB
    session is managed manually rather than via Depends so we can close it
    before the background task starts its own session.

    Returns 202 Accepted because processing happens asynchronously.
    """
    try:
        session = next(get_session())
        try:
            response = process_service.start_process(
                session=session,
                input_dir=request.input_dir,
                batch_size=request.batch_size,
            )
        finally:
            session.close()

        process_service.launch_process_task(response.process_id)
        return response
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# POST /process/stop/{process_id}
# ---------------------------------------------------------------------------

@router.post("/stop/{process_id}", response_model=StopProcessResponse)
def stop_process(
    process_id: str,
    session: Session = Depends(get_session),
) -> StopProcessResponse:
    """Request a cooperative stop for a process.

    The worker will finish its current batch and then stop gracefully.
    """
    try:
        return process_service.stop_process(session, process_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# GET /process/status/{process_id}
# ---------------------------------------------------------------------------

@router.get("/status/{process_id}", response_model=ProcessStatusResponse)
def get_status(
    process_id: str,
    session: Session = Depends(get_session),
) -> ProcessStatusResponse:
    """Return the current status and progress of a process."""
    try:
        return process_service.get_process_status(session, process_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ---------------------------------------------------------------------------
# GET /process/list
# ---------------------------------------------------------------------------

@router.get("/list", response_model=ProcessListResponse)
def list_processes(
    session: Session = Depends(get_session),
) -> ProcessListResponse:
    """Return all processes with their key metadata."""
    return process_service.list_processes(session)


# ---------------------------------------------------------------------------
# GET /process/results/{process_id}
# ---------------------------------------------------------------------------

@router.get("/results/{process_id}", response_model=ProcessResultsResponse)
def get_results(
    process_id: str,
    session: Session = Depends(get_session),
) -> ProcessResultsResponse:
    """Return the computed results for a finished process.

    Available for COMPLETED and STOPPED processes (partial results). Also
    attempts to return results for FAILED processes if they were saved before
    the failure.
    """
    try:
        return process_service.get_process_results(session, process_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
