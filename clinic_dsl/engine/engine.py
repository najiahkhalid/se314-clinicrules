"""The ClinicRules interpreter.

Evaluation model
----------------
* **Event-driven.**  ``evaluate(event, facts)`` considers only rules declared
  ``on <event>``.
* **Strings** compare case-insensitively with ``_``, ``-`` and spaces treated
  alike.  ``text contains "s"`` is a substring test; ``list contains "s"``
  is true when some element contains ``s`` as whole words; ``x in [...]`` is
  exact (normalised) membership.
* **Ordering.**  Rules are evaluated by descending ``priority``; ties keep
  source order (a stable sort), so evaluation is fully deterministic.
* **Three-valued logic.**  Missing data (an unknown vital) makes a
  comparison UNKNOWN, combined with Kleene's rules (``F and U = F``,
  ``T or U = T``, ``not U = U``).  A rule fires only when its condition is
  TRUE -- the engine never guesses a missing heart rate.
* **All matching rules fire** (no "first match wins"), so every applicable
  flag is recorded.  Exception: once a ``stop_consultation`` action has
  fired, lower-priority rules for that event are skipped (``skipped_stop``).
* **``once`` rules** fire at most once per consultation.
* **Conflict resolution** of the combined effect (``Decision``):
  ``stop_consultation`` > ``block_diagnosis`` / ``deny_test`` (vetoes) > allow.
  A single ``block_diagnosis`` overrides the doctor's diagnosis attempt.
* **Pure.**  ``evaluate`` does not mutate anything; it returns records and
  a *new* ``SessionState``.

6.102 mapping: reading 04/05 (every public method states ``Requires`` / ``Ensures``;
the spec is declarative -- *what* a decision is, not how the loop builds it),
reading 11 (``eval_condition`` is structural recursion over the recursive
``Condition`` type; see ``routing.py`` for the termination argument), reading 10
(``evaluate`` is a pure function of its arguments).
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from ..ast_nodes.nodes import (
    ActionKind, And, CompOp, Comparison, Condition, Event, FieldPath, KnownCheck, ListLit,
    Not, Operand, Or, Program, Quantity, Rule, StringLit,
)
from ..context.normalize import normalize_test_name
from ..facts import Facts
from ..semantics.fields import FIELDS
from ..semantics.units import lookup_unit
from .records import ActionRecord, Decision, EngineResult, RuleTrace
from .routing import Truth, condition_height, kleene_and, kleene_not, kleene_or


def _norm(value: Any) -> Any:
    """Normalise strings for comparison: case-insensitive, ``_``/``-``/space alike."""
    if isinstance(value, str):
        return normalize_test_name(value)
    if isinstance(value, tuple):
        return tuple(_norm(v) for v in value)
    return value


def words_contain(haystack: Any, needle: str) -> bool:
    """True if the normalised word sequence ``needle`` occurs in ``haystack``.

    ``words_contain("12 lead ecg", "ecg")`` is True but
    ``words_contain("electrocardiogram", "ct")`` is False (whole words only).

    Args:
        haystack: normalised text (anything else counts as "no match").
        needle: normalised word sequence to look for.
    Returns:
        Whether ``needle`` occurs in ``haystack`` delimited by spaces.

    Requires: nothing.
    Ensures: ``False`` whenever ``haystack`` is not a string.
    """
    return isinstance(haystack, str) and f" {needle} " in f" {haystack} "


class RuleEngine:
    """Interprets a semantically checked :class:`Program`.

    Args:
        program: the AST.  Precondition: it passed ``check_program`` (the engine
            assumes fields exist and types/units are consistent).
    """

    def __init__(self, program: Program) -> None:
        self._program = program
        indexed = list(enumerate(program.rules))
        self._by_event: dict[Event, tuple[Rule, ...]] = {
            ev: tuple(r for _, r in sorted(((i, r) for i, r in indexed if r.event is ev),
                                           key=lambda ir: (-ir[1].priority, ir[0])))
            for ev in Event
        }

    @property
    def program(self) -> Program:
        """The (immutable) program being interpreted.

        Requires: nothing.
        Ensures: the same program the engine was built with.
        """
        return self._program

    def ordered_rules(self, event: Event) -> tuple[Rule, ...]:
        """Rules for ``event`` in evaluation order (priority desc, then source order).

        Args:
            event: the event of interest.
        Returns:
            A tuple (possibly empty) of the rules declared ``on event``.

        Requires: nothing.
        Ensures: priorities are non-increasing along the result; equal priorities keep source order.
        """
        return self._by_event[event]

    # --------------------------------------------------------------- events

    def evaluate(self, event: Event, facts: Facts) -> EngineResult:
        """Evaluate every rule for ``event`` against ``facts``.

        Args:
            event: the event that happened.
            facts: case context, dialogue state and event payload.
        Returns:
            Records of executed actions, a per-rule trace, the resolved
            decision and the successor session state.

        Requires: the program passed ``check_program`` and ``facts`` matches ``event``
            (e.g. ``facts.command`` is set for DOCTOR_TURN).
        Ensures: ``facts`` is unchanged; records are in firing order; ``result.state.fired_once``
            contains every ``once`` rule that fired; once a ``stop_consultation`` fired, every later
            rule is traced ``skipped_stop``; ``required_tests`` has no two names that normalise alike.
        """
        state = facts.state
        records: list[ActionRecord] = []
        trace: list[RuleTrace] = []
        fired_once = set(state.fired_once)
        required = list(state.required_tests)
        required_seen = {normalize_test_name(t) for t in required}      # compare by normalised name (BUG-2)
        stopped = False
        for rule in self._by_event[event]:
            prio = int(rule.priority)
            if stopped:
                trace.append(RuleTrace(rule.name, prio, "skipped_stop"))
                continue
            if rule.once and rule.name in fired_once:
                trace.append(RuleTrace(rule.name, prio, "skipped_once"))
                continue
            truth = True if rule.condition is None else self.eval_condition(rule.condition, facts)
            if truth is not True:
                trace.append(RuleTrace(rule.name, prio, "unknown" if truth is None else "false"))
                continue
            trace.append(RuleTrace(rule.name, prio, "fired"))
            if rule.once:
                fired_once.add(rule.name)
            for action in rule.actions:
                records.append(ActionRecord(
                    case_id=facts.context.case_id, dataset=facts.context.dataset, event=event,
                    turn=state.turn, rule=rule.name, priority=prio, kind=action.kind,
                    message=action.message, severity=action.severity, test=action.test,
                ))
                if (action.kind is ActionKind.REQUIRE_TEST and action.test
                        and normalize_test_name(action.test) not in required_seen):
                    required_seen.add(normalize_test_name(action.test))
                    required.append(action.test)
                if action.kind is ActionKind.STOP_CONSULTATION:
                    stopped = True
        new_state = replace(state, fired_once=frozenset(fired_once), required_tests=tuple(required))
        return EngineResult(event, tuple(records), tuple(trace), self.resolve(records), new_state)

    @staticmethod
    def resolve(records: list[ActionRecord] | tuple[ActionRecord, ...]) -> Decision:
        """Combine executed actions into one :class:`Decision` (conflict resolution).

        Args:
            records: actions in firing order.
        Returns:
            The decision; vetoes and stop are OR-ed, texts kept in order without duplicates.

        Requires: every record has ``kind`` set; ``require_test`` records have a ``test``.
        Ensures: ``stop``, ``diagnosis_blocked`` and ``test_denied`` are true exactly when a record of
            that kind exists (so the result does not depend on record order); ``required_tests`` has
            no two names that normalise alike.
        """
        kinds = {r.kind for r in records}
        prompts: list[str] = []
        reasons: list[str] = []
        required: list[str] = []
        required_seen: set[str] = set()
        for r in records:
            if r.kind is ActionKind.INJECT_PROMPT and r.message not in prompts:
                prompts.append(r.message)
            elif r.kind in (ActionKind.BLOCK_DIAGNOSIS, ActionKind.DENY_TEST, ActionKind.STOP_CONSULTATION) and r.message not in reasons:
                reasons.append(r.message)
            elif r.kind is ActionKind.REQUIRE_TEST:
                text = f"Please request {r.test}" + (f": {r.message}" if r.message else ".")
                is_new_test = bool(r.test) and normalize_test_name(r.test) not in required_seen
                if is_new_test or not r.test:
                    if text not in prompts:
                        prompts.append(text)
                if is_new_test:
                    required_seen.add(normalize_test_name(r.test))
                    required.append(r.test)
        stop = ActionKind.STOP_CONSULTATION in kinds
        return Decision(
            stop=stop,
            diagnosis_blocked=ActionKind.BLOCK_DIAGNOSIS in kinds,
            test_denied=ActionKind.DENY_TEST in kinds,
            prompts=tuple(prompts),
            reasons=tuple(reasons),
            required_tests=tuple(required),
        )

    # ----------------------------------------------------------- expressions

    def eval_condition(self, cond: Condition, facts: Facts) -> Truth:
        """Evaluate a condition with Kleene three-valued logic.

        Structural recursion over the ``Condition`` type (6.102 reading 11): leaves are the
        base cases, ``Not`` / ``And`` / ``Or`` recurse on direct children.  Terminates because
        each call is on a strictly smaller tree (see ``routing.condition_height``).

        Args:
            cond: the condition to evaluate.
            facts: case context, dialogue state and event payload.
        Returns:
            ``True``, ``False`` or ``None`` (UNKNOWN).
        Raises:
            TypeError: if ``cond`` is not a condition node.

        Requires: ``cond`` passed the semantic checker (fields exist, types and units agree).
        Ensures: pure -- ``facts`` is unchanged; ``And`` / ``Or`` short-circuit on ``False`` / ``True``
            but never change the Kleene value.
        """
        return self._eval(cond, facts, condition_height(cond))

    def _eval(self, cond: Condition, facts: Facts, fuel: int) -> Truth:
        assert fuel >= 1, "variant exhausted: the condition tree is not finite"
        if isinstance(cond, And):
            left = self._eval(cond.left, facts, fuel - 1)
            if left is False:
                return False  # short-circuit
            return kleene_and(left, self._eval(cond.right, facts, fuel - 1))
        if isinstance(cond, Or):
            left = self._eval(cond.left, facts, fuel - 1)
            if left is True:
                return True
            return kleene_or(left, self._eval(cond.right, facts, fuel - 1))
        if isinstance(cond, Not):
            return kleene_not(self._eval(cond.operand, facts, fuel - 1))
        if isinstance(cond, KnownCheck):
            known = self.eval_operand(cond.operand, facts) is not None
            return known if cond.known else not known
        if isinstance(cond, Comparison):
            return self._compare(cond, facts)
        raise TypeError(f"not a condition: {cond!r}")

    def eval_operand(self, op: Operand, facts: Facts) -> Any:
        """Return the runtime value of an operand (``None`` = unknown).

        Quantities are converted to the canonical unit of their dimension.

        Args:
            op: the operand.
            facts: where field values are read from.
        Returns:
            A float, string, tuple (lists) or ``None`` when a field value is unknown.
        Raises:
            TypeError: if ``op`` is not an operand node.

        Requires: a ``FieldPath`` names a field of the registry (guaranteed by the checker).
        Ensures: pure; a ``Quantity`` is returned in its dimension's canonical unit.
        """
        if isinstance(op, Quantity):
            if op.unit is None:
                return float(op.value)
            unit = lookup_unit(op.unit)
            return unit.to_canonical(op.value) if unit else float(op.value)
        if isinstance(op, StringLit):
            return op.value
        if isinstance(op, FieldPath):
            value = FIELDS[op.dotted].getter(facts)
            return round(value, 6) if isinstance(value, float) else value
        if isinstance(op, ListLit):
            return tuple(self.eval_operand(i, facts) for i in op.items)
        raise TypeError(f"not an operand: {op!r}")

    def _compare(self, cmp: Comparison, facts: Facts) -> Truth:
        left = self.eval_operand(cmp.left, facts)
        right = self.eval_operand(cmp.right, facts)
        if left is None or right is None:
            return None
        left, right = _norm(left), _norm(right)
        op = cmp.op
        if op is CompOp.EQ:
            return left == right
        if op is CompOp.NEQ:
            return left != right
        if op is CompOp.LT:
            return left < right
        if op is CompOp.LE:
            return left <= right
        if op is CompOp.GT:
            return left > right
        if op is CompOp.GE:
            return left >= right
        if op is CompOp.IN:
            return left in right if isinstance(right, tuple) else (isinstance(right, str) and left in right)
        if op is CompOp.CONTAINS:
            if isinstance(left, tuple):  # list: some element contains the words of `right`
                return isinstance(right, str) and any(words_contain(item, right) for item in left)
            return isinstance(left, str) and isinstance(right, str) and right in left
        raise ValueError(f"unknown operator {op}")
