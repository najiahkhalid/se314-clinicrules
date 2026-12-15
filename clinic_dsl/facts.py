"""Immutable facts the engine evaluates rules against.

``Facts`` = static case data (``ClinicalContext``) + dynamic dialogue state
(``SessionState``) + the event payload (doctor command or test result).
Every class is a frozen dataclass; "changing" state means creating a new
object with :func:`dataclasses.replace`.

6.102 mapping: reading 06 (immutable types have no mutators; ``replace`` is a
*producer*), reading 05 (constructors reject impossible values instead of
storing them -- fail early, 6.102 reading 13 "Debugging").
"""
from __future__ import annotations

from dataclasses import dataclass

from .context.clinical_context import ClinicalContext

#: The values ``command.kind`` can take.
COMMAND_KINDS: tuple[str, ...] = ("question", "request_test", "request_images", "diagnosis", "invalid")


@dataclass(frozen=True)
class CommandInfo:
    """What the doctor did in one turn.

    Attributes:
        kind: one of :data:`COMMAND_KINDS`.
        text: the full doctor utterance.
        test: requested test name (``request_test`` only).
        diagnosis: diagnosis text (``diagnosis`` only).
    """

    kind: str
    text: str
    test: str | None = None
    diagnosis: str | None = None

    def __post_init__(self) -> None:
        """Check the command kind.

        Requires: nothing.
        Ensures: ``kind`` is one of :data:`COMMAND_KINDS`.
        Raises:
            ValueError: if ``kind`` is not a known command kind.
        """
        if self.kind not in COMMAND_KINDS:
            raise ValueError(f"unknown command kind {self.kind!r}")


@dataclass(frozen=True)
class TestInfo:
    """A test result returned by the measurement agent."""

    __test__ = False  # not a pytest test class

    name: str
    result: str


@dataclass(frozen=True)
class SessionState:
    """Dialogue state for one consultation.

    Attributes:
        max_turns: ``total_inferences`` (N in the paper).
        turn: current doctor turn, 1-based (0 at CASE_START).
        tests_performed: names of tests actually sent to the measurement agent.
        test_requests: number of test requests so far, including denied ones.
        doctor_bias / patient_bias: the CLI bias names, ``"none"`` when absent.
        fired_once: names of ``once`` rules that have already fired.
        required_tests: tests demanded by ``require_test`` actions so far.
    """

    max_turns: int
    turn: int = 0
    tests_performed: tuple[str, ...] = ()
    test_requests: int = 0
    doctor_bias: str = "none"
    patient_bias: str = "none"
    fired_once: frozenset[str] = frozenset()
    required_tests: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Copy collections into immutable ones and reject impossible counters.

        Requires: collections may be lists/sets (they are copied, never aliased).
        Ensures: ``max_turns >= 1``, ``turn >= 0``, ``test_requests >= 0``; every collection attribute is
            a tuple/frozenset owned by this object.
        Raises:
            ValueError: if a counter violates the bounds above.
        """
        if self.max_turns < 1:
            raise ValueError("max_turns must be >= 1")
        if self.turn < 0:
            raise ValueError("turn must be >= 0")
        if self.test_requests < 0:
            raise ValueError("test_requests must be >= 0")
        object.__setattr__(self, "tests_performed", tuple(self.tests_performed))
        object.__setattr__(self, "fired_once", frozenset(self.fired_once))
        object.__setattr__(self, "required_tests", tuple(self.required_tests))

    @property
    def turns_left(self) -> int:
        """Doctor turns remaining after the current one (never negative).

        Requires: nothing.
        Ensures: ``result == max(max_turns - turn, 0)``.
        """
        return max(self.max_turns - self.turn, 0)


@dataclass(frozen=True)
class Facts:
    """Everything one rule evaluation may read."""

    context: ClinicalContext
    state: SessionState
    command: CommandInfo | None = None
    test: TestInfo | None = None
