"""Immutable outputs of the rules engine.

Actions never print or call the LLM.  They produce :class:`ActionRecord`
values; the host (``agentclinic.py`` hook, demo, tests) decides what to do
with them.  This keeps the engine pure and testable.

6.102 mapping: reading 06 (immutable result types), reading 05 (``Decision`` is
the *resolved* result of conflicting actions: vetoes win, so the spec is
deterministic and does not depend on rule order for vetoes).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..ast_nodes.nodes import ActionKind, Event, Severity
from ..facts import SessionState

#: the only values ``RuleTrace.outcome`` may take.
TRACE_OUTCOMES: frozenset[str] = frozenset({"fired", "false", "unknown", "skipped_once", "skipped_stop"})


@dataclass(frozen=True)
class ActionRecord:
    """One executed action ("rule R did X on event E at turn T").

    Attributes:
        case_id / dataset: which case.
        event: triggering event.
        turn: doctor turn (0 at CASE_START).
        rule / priority: the rule that fired.
        kind: action kind.
        message: action text.
        severity: for ``flag``.
        test: for ``require_test``.
    """

    case_id: int
    dataset: str
    event: Event
    turn: int
    rule: str
    priority: int
    kind: ActionKind
    message: str
    severity: Severity | None = None
    test: str | None = None

    def as_dict(self) -> dict:
        """JSON-friendly view (a new dict each call).

        Returns:
            A dict with the record's fields; enum members are replaced by their values.

        Requires: nothing.
        Ensures: mutating the result never changes the record.
        """
        return {
            "case_id": self.case_id, "dataset": self.dataset, "event": self.event.value, "turn": self.turn,
            "rule": self.rule, "priority": self.priority, "action": self.kind.value, "message": self.message,
            "severity": self.severity.value if self.severity else None, "test": self.test,
        }


@dataclass(frozen=True)
class RuleTrace:
    """Why a rule did or did not fire: ``fired``, ``false``, ``unknown``,
    ``skipped_once`` (already fired) or ``skipped_stop`` (a stop fired first)."""

    rule: str
    priority: int
    outcome: str

    def __post_init__(self) -> None:
        """Check ``outcome``.

        Requires: nothing.
        Ensures: ``outcome`` is a member of :data:`TRACE_OUTCOMES`.
        Raises:
            ValueError: for an unknown outcome word.
        """
        if self.outcome not in TRACE_OUTCOMES:
            raise ValueError(f"unknown trace outcome {self.outcome!r}")


@dataclass(frozen=True)
class Decision:
    """The resolved effect of all fired rules for one event.

    Conflict resolution (see engine docs):
      * ``stop`` dominates everything;
      * ``diagnosis_blocked`` / ``test_denied`` are vetoes -- one rule suffices,
        whatever the priority of rules that did not object;
      * prompts are concatenated in firing order without duplicates.
    """

    stop: bool = False
    diagnosis_blocked: bool = False
    test_denied: bool = False
    prompts: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()
    required_tests: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Copy the three text collections into tuples.

        Requires: arguments may be lists.
        Ensures: no attribute aliases a caller-owned list.
        """
        for name in ("prompts", "reasons", "required_tests"):
            object.__setattr__(self, name, tuple(getattr(self, name)))

    def feedback(self) -> str:
        """Text to show the doctor agent (empty when nothing to say).

        Returns:
            ``"[Clinic rules] ..."`` pieces joined by spaces, reasons before prompts.

        Requires: nothing.
        Ensures: ``""`` exactly when there are neither reasons nor prompts.
        """
        parts = list(self.reasons) + list(self.prompts)
        return " ".join(f"[Clinic rules] {p}" for p in parts)


@dataclass(frozen=True)
class EngineResult:
    """Result of evaluating one event.

    Attributes:
        event: the event.
        records: executed actions in firing order.
        trace: one entry per candidate rule, in evaluation order.
        decision: resolved effect.
        state: the new session state (``fired_once`` / ``required_tests`` updated).
    """

    event: Event
    records: tuple[ActionRecord, ...]
    trace: tuple[RuleTrace, ...]
    decision: Decision
    state: SessionState

    def __post_init__(self) -> None:
        """Copy ``records`` and ``trace`` into tuples.

        Requires: arguments may be lists.
        Ensures: no attribute aliases a caller-owned list.
        """
        object.__setattr__(self, "records", tuple(self.records))
        object.__setattr__(self, "trace", tuple(self.trace))

    @property
    def fired(self) -> tuple[str, ...]:
        """Names of the rules that fired, in order.

        Requires: nothing.
        Ensures: one name per trace entry whose outcome is ``"fired"``, in trace order.
        """
        return tuple(t.rule for t in self.trace if t.outcome == "fired")
