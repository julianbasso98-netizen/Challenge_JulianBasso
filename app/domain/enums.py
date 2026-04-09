"""
Domain Enumerations
====================

Defines the set of valid process statuses used throughout the system. This is
the single source of truth for what states a document-processing process can be
in. Every layer – models, services, API schemas – references these enums rather
than using raw strings, which prevents typos and makes refactoring safe.

State semantics:
- PENDING   – process record created, async task not yet running.
- RUNNING   – actively processing files.
- PAUSED    – temporarily halted (domain-supported; no API endpoint exposes
              pause/resume in this version).
- COMPLETED – all files processed successfully.
- FAILED    – an unrecoverable error occurred or the process was marked failed
              during startup recovery.
- STOPPED   – the user requested a cooperative stop and the worker honored it.
"""

from enum import Enum


class ProcessStatus(str, Enum):
    """All possible states for a document-processing process."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    STOPPED = "STOPPED"
