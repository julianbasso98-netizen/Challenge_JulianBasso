"""
In-Memory Process Registry
============================

Manages the lifecycle of running asyncio tasks and their cooperative stop
signals. This is the **only** place that holds references to active tasks and
their stop events.

Why in-memory?
- asyncio tasks exist only within the current event loop; they cannot be
  persisted. A registry provides a clean lookup mechanism.
- Each process gets an `asyncio.Event` that acts as a cooperative stop signal.
  The worker checks this event between batches and shuts down gracefully when
  it's set, rather than being abruptly cancelled.

Thread-safety note:
- All access happens on the main asyncio thread (FastAPI handlers and asyncio
  tasks share one event loop), so no locking is needed.
"""

import asyncio
import logging
from dataclasses import dataclass, field

logger = logging.getLogger("app.runtime.registry")


@dataclass
class ProcessEntry:
    """Tracks one active process: its asyncio task and stop event."""

    task: asyncio.Task  # type: ignore[type-arg]
    stop_event: asyncio.Event


class ProcessRegistry:
    """Singleton registry of in-flight processing tasks."""

    def __init__(self) -> None:
        self._entries: dict[str, ProcessEntry] = {}

    def register(
        self,
        process_id: str,
        task: asyncio.Task,  # type: ignore[type-arg]
        stop_event: asyncio.Event,
    ) -> None:
        """Register a newly created processing task."""
        self._entries[process_id] = ProcessEntry(task=task, stop_event=stop_event)
        logger.info("Registered process %s in runtime registry.", process_id)

    def request_stop(self, process_id: str) -> bool:
        """Signal a process to stop cooperatively.

        Returns True if the signal was sent, False if the process isn't
        registered (already finished or never started).
        """
        entry = self._entries.get(process_id)
        if entry is None:
            logger.warning(
                "Stop requested for %s but it is not in the registry.", process_id
            )
            return False

        entry.stop_event.set()
        logger.info("Stop event set for process %s.", process_id)
        return True

    def unregister(self, process_id: str) -> None:
        """Remove a process from the registry (called when the worker exits)."""
        self._entries.pop(process_id, None)
        logger.info("Unregistered process %s from runtime registry.", process_id)

    def is_registered(self, process_id: str) -> bool:
        """Check whether a process is currently tracked."""
        return process_id in self._entries

    async def stop_all(self) -> None:
        """Signal every active process to stop. Used during application shutdown."""
        for process_id, entry in self._entries.items():
            entry.stop_event.set()
            logger.info("Shutdown: stop event set for process %s.", process_id)

        # Give workers a moment to react and exit cleanly.
        tasks = [entry.task for entry in self._entries.values()]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        self._entries.clear()


# Module-level singleton used by the rest of the application.
registry = ProcessRegistry()
