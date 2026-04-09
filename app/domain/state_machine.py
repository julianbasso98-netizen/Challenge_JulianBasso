"""
Process State Machine
======================

Centralizes **all** state-transition logic in one place. No other module should
decide whether a transition is valid – they call `transition()` and handle the
result. This prevents inconsistent transition rules from creeping into service
or repository code.

The allowed transitions are defined declaratively in `ALLOWED_TRANSITIONS`.
Terminal states (COMPLETED, FAILED, STOPPED) have no outgoing edges.

Usage:
    from app.domain.state_machine import transition
    new_status = transition(current_status, desired_status)
    # Raises InvalidTransitionError if the move is not allowed.
"""

import logging
from app.domain.enums import ProcessStatus

logger = logging.getLogger("app.domain.state_machine")

# Declarative map: source status -> set of reachable target statuses.
ALLOWED_TRANSITIONS: dict[ProcessStatus, set[ProcessStatus]] = {
    ProcessStatus.PENDING: {
        ProcessStatus.RUNNING,
        ProcessStatus.STOPPED,
        ProcessStatus.FAILED,
    },
    ProcessStatus.RUNNING: {
        ProcessStatus.PAUSED,
        ProcessStatus.COMPLETED,
        ProcessStatus.FAILED,
        ProcessStatus.STOPPED,
    },
    ProcessStatus.PAUSED: {
        ProcessStatus.RUNNING,
        ProcessStatus.STOPPED,
        ProcessStatus.FAILED,
    },
    # Terminal states – no outgoing transitions.
    ProcessStatus.COMPLETED: set(),
    ProcessStatus.FAILED: set(),
    ProcessStatus.STOPPED: set(),
}


class InvalidTransitionError(Exception):
    """Raised when a requested state transition is not allowed."""

    def __init__(self, current: ProcessStatus, target: ProcessStatus) -> None:
        self.current = current
        self.target = target
        super().__init__(
            f"Cannot transition from {current.value} to {target.value}"
        )


def transition(current: ProcessStatus, target: ProcessStatus) -> ProcessStatus:
    """Validate and return the target status if the transition is allowed.

    Raises InvalidTransitionError if the transition is not in the allowed set.
    """
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed:
        logger.warning(
            "Rejected transition: %s -> %s", current.value, target.value
        )
        raise InvalidTransitionError(current, target)

    logger.info("Transition: %s -> %s", current.value, target.value)
    return target


def is_terminal(status: ProcessStatus) -> bool:
    """Return True if the status is a terminal (final) state."""
    return status in {
        ProcessStatus.COMPLETED,
        ProcessStatus.FAILED,
        ProcessStatus.STOPPED,
    }
