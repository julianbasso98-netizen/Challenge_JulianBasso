"""
Process Repository
===================

Thin data-access wrapper around the Process table. Encapsulates all SQL
queries related to processes so that service code doesn't build queries or
handle sessions directly.

Every method receives an explicit `Session` – the caller (either a route
handler via the FastAPI dependency or a background task) is responsible for
session lifecycle. This avoids hidden coupling and makes testing easy.
"""

import logging
from typing import Optional

from sqlmodel import Session, select

from app.models.process import Process

logger = logging.getLogger("app.repositories.process")


def create_process(session: Session, process: Process) -> Process:
    """Insert a new process record and return it with generated defaults."""
    session.add(process)
    session.commit()
    session.refresh(process)
    logger.info("Created process %s", process.id)
    return process


def get_process_by_id(session: Session, process_id: str) -> Optional[Process]:
    """Fetch a single process by its primary key, or None if not found."""
    return session.get(Process, process_id)


def get_all_processes(session: Session) -> list[Process]:
    """Return every process record, newest first."""
    statement = select(Process).order_by(Process.created_at.desc())  # type: ignore[attr-defined]
    return list(session.exec(statement).all())


def update_process(session: Session, process: Process) -> Process:
    """Persist changes to an already-tracked process instance."""
    session.add(process)
    session.commit()
    session.refresh(process)
    return process
