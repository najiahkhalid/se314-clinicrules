"""AST node types for ClinicRules programs.

Every node is a *frozen* dataclass: once the visitor has built a tree it can
never be mutated, so it can be shared between the semantic checker, the
pretty-printer and the engine without defensive copies.  Collections are
stored as tuples (immutable); constructors that receive lists convert them.

6.102 mapping: reading 11 (``Condition`` is a recursive data type: leaves ``Comparison`` /
``KnownCheck``, recursive cases ``Not`` / ``And`` / ``Or``), reading 06 (frozen dataclasses
= immutable ADT values with no mutators), reading 09 (``==`` is structural; ``line`` /
``column`` are excluded so equality means *same program*).

Structural equality (``==``) compares only the program meaning -- the
``line`` field is excluded from comparison (``compare=False``) so that a
re-parsed, pretty-printed program equals the original (round-trip test).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Union


class Event(str, Enum):
    """The four points of an AgentClinic consultation where rules can fire."""

    CASE_START = "CASE_START"
    DOCTOR_TURN = "DOCTOR_TURN"
    TEST_RESULT = "TEST_RESULT"
    DIAGNOSIS = "DIAGNOSIS"


class Severity(str, Enum):
    """Severity of a ``flag`` action (ordered low -> critical)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CompOp(str, Enum):
    """Comparison operators, spelled exactly as in the source language."""

    EQ = "=="
    NEQ = "!="
    LT = "<"
    LE = "<="
    GT = ">"
    GE = ">="
    IN = "in"
    CONTAINS = "contains"


class ActionKind(str, Enum):
    """The seven actions a rule can perform."""

    FLAG = "flag"
    INJECT_PROMPT = "inject_prompt"
    REQUIRE_TEST = "require_test"
    DENY_TEST = "deny_test"
    BLOCK_DIAGNOSIS = "block_diagnosis"
    STOP_CONSULTATION = "stop_consultation"
    LOG = "log"


# ----------------------------------------------------------------- operands


@dataclass(frozen=True)
class Quantity:
    """A numeric literal with an optional unit, e.g. ``90 bpm`` or ``3``.

    Attributes:
        value: the number as written.
        unit: unit identifier as written (``"bpm"``, ``"degC"``, ``"%"``) or ``None``.
    """

    value: float
    unit: str | None = None


@dataclass(frozen=True)
class StringLit:
    """A double-quoted string literal (already un-escaped)."""

    value: str


@dataclass(frozen=True)
class FieldPath:
    """A dotted reference into the evaluation context, e.g. ``vitals.heart_rate``.

    Attributes:
        parts: the dotted components; at least two.
        line: source line (diagnostics only; not part of equality).
        column: source column (diagnostics only; not part of equality).
    """

    parts: tuple[str, ...]
    line: int = field(default=0, compare=False)
    column: int = field(default=0, compare=False)

    def __post_init__(self) -> None:
        """Copy ``parts`` into a tuple and check the invariant.

        Requires: ``parts`` may be a list.
        Ensures: ``len(parts) >= 2``.
        Raises:
            ValueError: if fewer than two parts are given.
        """
        object.__setattr__(self, "parts", tuple(self.parts))
        if len(self.parts) < 2:
            raise ValueError("a field path needs at least two parts, e.g. vitals.heart_rate")

    @property
    def dotted(self) -> str:
        """Return the path as written: ``"vitals.heart_rate"``.

        Requires: nothing.
        Ensures: the parts joined by ``"."``.
        """
        return ".".join(self.parts)


Literal = Union[Quantity, StringLit]


@dataclass(frozen=True)
class ListLit:
    """A list literal ``["ECG", "Electrocardiogram"]`` (items are literals only)."""

    items: tuple[Literal, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "items", tuple(self.items))


Operand = Union[Quantity, StringLit, FieldPath, ListLit]


# --------------------------------------------------------------- conditions


@dataclass(frozen=True)
class Comparison:
    """``left op right``, e.g. ``vitals.heart_rate > 100 bpm``."""

    left: Operand
    op: CompOp
    right: Operand
    line: int = field(default=0, compare=False)
    column: int = field(default=0, compare=False)


@dataclass(frozen=True)
class KnownCheck:
    """``path is known`` / ``path is unknown`` (tests for missing case data)."""

    operand: Operand
    known: bool
    line: int = field(default=0, compare=False)
    column: int = field(default=0, compare=False)


@dataclass(frozen=True)
class Not:
    """Logical negation (Kleene three-valued: not UNKNOWN = UNKNOWN)."""

    operand: "Condition"


@dataclass(frozen=True)
class And:
    """Logical conjunction (left-associative)."""

    left: "Condition"
    right: "Condition"


@dataclass(frozen=True)
class Or:
    """Logical disjunction (left-associative)."""

    left: "Condition"
    right: "Condition"


Condition = Union[Comparison, KnownCheck, Not, And, Or]


# ------------------------------------------------------------------ actions


@dataclass(frozen=True)
class Action:
    """One action in a rule's ``then`` block.

    Attributes:
        kind: which action.
        message: the user-facing text (for ``require_test``: the optional reason, may be "").
        severity: only for ``flag``.
        test: only for ``require_test`` -- the test name.
    """

    kind: ActionKind
    message: str
    severity: Severity | None = None
    test: str | None = None
    line: int = field(default=0, compare=False)
    column: int = field(default=0, compare=False)


# --------------------------------------------------------------------- rules


@dataclass(frozen=True)
class Rule:
    """A complete rule declaration.

    Attributes:
        name: unique rule identifier.
        priority: 1..100, higher fires first (validated by the semantic checker).
        once: if true the rule fires at most once per consultation.
        event: the event that triggers evaluation.
        condition: ``None`` means "always" (no ``when`` clause).
        actions: one or more actions, in source order.
    """

    name: str
    priority: float
    once: bool
    event: Event
    condition: Condition | None
    actions: tuple[Action, ...]
    line: int = field(default=0, compare=False)
    column: int = field(default=0, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "actions", tuple(self.actions))


@dataclass(frozen=True)
class Program:
    """A parsed rule file: an ordered, immutable tuple of rules."""

    rules: tuple[Rule, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "rules", tuple(self.rules))

    def by_event(self, event: Event) -> tuple[Rule, ...]:
        """Return the rules triggered by ``event`` in source order.

        Args:
            event: the event of interest.
        Returns:
            A tuple (possibly empty); the program itself is not modified.

        Requires: nothing.
        Ensures: a new tuple holding exactly the rules with ``rule.event is event``, in source order.
        """
        return tuple(r for r in self.rules if r.event is event)
