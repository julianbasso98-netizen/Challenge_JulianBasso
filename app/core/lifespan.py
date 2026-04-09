"""
Application Lifespan (Startup / Shutdown)
==========================================

FastAPI's lifespan context manager runs code **before** the first request is
served (startup) and **after** the last response is sent (shutdown).

Startup responsibilities:
1. Configure logging.
2. Create database tables if they don't exist yet.
3. **Recovery**: mark any processes stuck in PENDING or RUNNING (leftovers from
   a previous crash or ungraceful shutdown) as FAILED so clients get a clear
   signal instead of hanging forever.

Shutdown responsibilities:
1. Signal all running tasks to stop cooperatively via the process registry.

This keeps infrastructure concerns out of `main.py` and out of route handlers.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from sqlmodel import SQLModel, Session, select

from app.core.config import settings
from app.core.db import engine
from app.core.logging_config import setup_logging
from app.domain.enums import ProcessStatus
from app.models.process import Process
from app.runtime.process_registry import registry

logger = logging.getLogger("app.lifespan")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup logic runs before yield, shutdown after."""

    # -- Startup --
    setup_logging()
    logger.info("Application starting up.")

    # Create all SQLModel tables (idempotent).
    SQLModel.metadata.create_all(engine)
    logger.info("Database tables ensured.")

    # Recovery: fail any processes that were left in non-terminal states by a
    # previous interrupted run. This prevents "zombie" processes from appearing
    # as still active.
    _recover_interrupted_processes()

    yield  # Application is running and serving requests.

    # -- Shutdown --
    logger.info("Application shutting down – signalling active tasks to stop.")
    await registry.stop_all()
    logger.info("Shutdown complete.")


def _recover_interrupted_processes() -> None:
    """Mark PENDING / RUNNING processes from a prior run as FAILED.

    When the server restarts, any process that was mid-flight is no longer
    being executed (the asyncio task is gone). We mark them FAILED with an
    explanatory error message so the API returns an honest status.
    """
    recoverable_statuses = [ProcessStatus.PENDING, ProcessStatus.RUNNING]

    with Session(engine) as session:
        statement = select(Process).where(
            Process.status.in_(recoverable_statuses)  # type: ignore[attr-defined]
        )
        stale_processes = session.exec(statement).all()

        for process in stale_processes:
            logger.warning(
                "Recovering stale process %s (was %s) – marking FAILED.",
                process.id,
                process.status,
            )
            process.status = ProcessStatus.FAILED
            process.error_message = "Process interrupted by application restart"
            session.add(process)

        if stale_processes:
            session.commit()
            logger.info("Recovered %d interrupted process(es).", len(stale_processes))
