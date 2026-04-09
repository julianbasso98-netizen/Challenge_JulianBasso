"""
Application Entry Point
========================

Creates and configures the FastAPI application instance. This is the module
that uvicorn loads (e.g. `uvicorn app.main:app`).

Responsibilities:
- Attach the lifespan context manager (startup / shutdown logic).
- Include the API router(s).

The application itself is intentionally minimal. Configuration, database setup,
and logging are handled in the `core` package. Business logic lives in
`services`. This module just wires them together.
"""

from fastapi import FastAPI

from app.api.routes.process import router as process_router
from app.core.lifespan import lifespan

app = FastAPI(
    title="Document Processing System",
    description="Asynchronous text-file processing with batch statistics and heuristic summaries.",
    version="1.0.0",
    lifespan=lifespan,
)

# Register route groups.
app.include_router(process_router)
