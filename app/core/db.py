"""
Database Engine and Session Factory
====================================

Sets up the SQLModel / SQLAlchemy synchronous engine for SQLite and provides a
`get_session` dependency that FastAPI route handlers use to obtain a database
session scoped to a single request.

Background tasks (the processor worker) must NOT reuse request sessions. They
call `get_session()` themselves or create sessions via `Session(engine)` to get
their own connection, avoiding thread-safety and lifecycle issues.

Why synchronous SQLite?
- SQLite is an in-process database; there is no network I/O to await.
- Using a sync engine keeps the code straightforward and avoids the complexity
  of async drivers (aiosqlite) for negligible performance gain in this context.
"""

from typing import Generator

from sqlmodel import Session, create_engine

from app.core.config import settings

# `check_same_thread=False` is required because FastAPI serves requests from
# multiple threads, but the SQLite driver by default only allows access from
# the thread that created the connection. This is safe as long as we scope
# sessions properly (one per request / one per background task).
engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False},
)


def get_session() -> Generator[Session, None, None]:
    """Yield a SQLModel session and guarantee it is closed after use.

    Used as a FastAPI dependency for request-scoped DB access and also called
    directly by background tasks that need their own session.
    """
    with Session(engine) as session:
        yield session
