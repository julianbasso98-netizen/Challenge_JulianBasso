"""
Tests for the domain state machine.

Verifies that:
- All expected transitions are accepted.
- All disallowed transitions raise InvalidTransitionError.
- Terminal states have no outgoing edges.
- The is_terminal() helper works correctly.
"""

import pytest

from app.domain.enums import ProcessStatus
from app.domain.state_machine import (
    ALLOWED_TRANSITIONS,
    InvalidTransitionError,
    is_terminal,
    transition,
)


# -------------------------------------------------------------------
# Valid transitions – each (source, target) pair should succeed.
# -------------------------------------------------------------------

VALID_CASES: list[tuple[ProcessStatus, ProcessStatus]] = [
    # From PENDING
    (ProcessStatus.PENDING, ProcessStatus.RUNNING),
    (ProcessStatus.PENDING, ProcessStatus.STOPPED),
    (ProcessStatus.PENDING, ProcessStatus.FAILED),
    # From RUNNING
    (ProcessStatus.RUNNING, ProcessStatus.PAUSED),
    (ProcessStatus.RUNNING, ProcessStatus.COMPLETED),
    (ProcessStatus.RUNNING, ProcessStatus.FAILED),
    (ProcessStatus.RUNNING, ProcessStatus.STOPPED),
    # From PAUSED
    (ProcessStatus.PAUSED, ProcessStatus.RUNNING),
    (ProcessStatus.PAUSED, ProcessStatus.STOPPED),
    (ProcessStatus.PAUSED, ProcessStatus.FAILED),
]


@pytest.mark.parametrize("current,target", VALID_CASES)
def test_valid_transitions(current: ProcessStatus, target: ProcessStatus) -> None:
    """Allowed transitions should return the target status without error."""
    result = transition(current, target)
    assert result == target


# -------------------------------------------------------------------
# Invalid transitions – should raise InvalidTransitionError.
# -------------------------------------------------------------------

INVALID_CASES: list[tuple[ProcessStatus, ProcessStatus]] = [
    # Terminal states cannot transition anywhere.
    (ProcessStatus.COMPLETED, ProcessStatus.RUNNING),
    (ProcessStatus.FAILED, ProcessStatus.RUNNING),
    (ProcessStatus.STOPPED, ProcessStatus.RUNNING),
    # Cannot skip from PENDING to COMPLETED or PAUSED.
    (ProcessStatus.PENDING, ProcessStatus.COMPLETED),
    (ProcessStatus.PENDING, ProcessStatus.PAUSED),
    # Cannot go backwards from RUNNING to PENDING.
    (ProcessStatus.RUNNING, ProcessStatus.PENDING),
    # Cannot go from PAUSED to COMPLETED directly.
    (ProcessStatus.PAUSED, ProcessStatus.COMPLETED),
]


@pytest.mark.parametrize("current,target", INVALID_CASES)
def test_invalid_transitions(current: ProcessStatus, target: ProcessStatus) -> None:
    """Disallowed transitions should raise InvalidTransitionError."""
    with pytest.raises(InvalidTransitionError):
        transition(current, target)


# -------------------------------------------------------------------
# Terminal state detection.
# -------------------------------------------------------------------

def test_terminal_states() -> None:
    """COMPLETED, FAILED, and STOPPED are terminal."""
    assert is_terminal(ProcessStatus.COMPLETED) is True
    assert is_terminal(ProcessStatus.FAILED) is True
    assert is_terminal(ProcessStatus.STOPPED) is True


def test_non_terminal_states() -> None:
    """PENDING, RUNNING, and PAUSED are not terminal."""
    assert is_terminal(ProcessStatus.PENDING) is False
    assert is_terminal(ProcessStatus.RUNNING) is False
    assert is_terminal(ProcessStatus.PAUSED) is False


# -------------------------------------------------------------------
# Completeness check: every status appears as a key in the map.
# -------------------------------------------------------------------

def test_all_statuses_have_transition_rules() -> None:
    """Every ProcessStatus value must be a key in ALLOWED_TRANSITIONS."""
    for status in ProcessStatus:
        assert status in ALLOWED_TRANSITIONS, (
            f"{status.value} missing from ALLOWED_TRANSITIONS"
        )
