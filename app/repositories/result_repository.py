"""
Result Repository
==================

Data-access wrapper for the ProcessResult table. Mirrors the pattern of
process_repository.py – pure DB operations, no business logic, explicit
session parameter.

Because the relationship between Process and ProcessResult is one-to-one, the
main query method looks up results by `process_id` rather than by the result's
own primary key.
"""

import logging
from typing import Optional

from sqlmodel import Session, select

from app.models.process_result import ProcessResult

logger = logging.getLogger("app.repositories.result")


def create_result(session: Session, result: ProcessResult) -> ProcessResult:
    """Insert a new result record."""
    session.add(result)
    session.commit()
    session.refresh(result)
    logger.info("Saved results for process %s", result.process_id)
    return result


def get_result_by_process_id(
    session: Session, process_id: str
) -> Optional[ProcessResult]:
    """Fetch the result linked to a specific process, or None."""
    statement = select(ProcessResult).where(
        ProcessResult.process_id == process_id
    )
    return session.exec(statement).first()
