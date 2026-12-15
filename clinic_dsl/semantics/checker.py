"""Static semantic checks for ClinicRules programs.

The parser only guarantees the text is *well formed*.  The checker decides
whether it *means* something, before any case is run:

==  =========================================================================
 1  duplicate rule names
 2  priority must be a whole number from 1 to 100
 3  unknown field paths (with "did you mean")
 4  field used in an event where it does not exist (``command.test`` at CASE_START)
 5  type errors (``<`` on text, a number compared with a string, ``contains`` on a number ...)
 6  units: unknown unit, missing unit on a physical quantity, unit of the wrong dimension
 7  unknown test names (validated against the test catalogue built from the datasets)
 8  unknown values of enumerated fields (``command.kind == "diagnosys"``)
 9  action not allowed for the event (``block_diagnosis`` outside DIAGNOSIS ...)
10  comparisons without any field, ``is known`` on a literal, empty messages
==  =========================================================================

All problems are collected; one :class:`ClinicRulesSemanticError` lists them all.
"""
from __future__ import annotations

import difflib
from types import MappingProxyType
from typing import Iterable, Mapping

from ..ast_nodes.nodes import (
    Action, ActionKind, And, CompOp, Comparison, Condition, Event, FieldPath, KnownCheck,
    ListLit, Not, Operand, Or, Program, Quantity, Rule, StringLit,
)
from ..context.normalize import normalize_test_name
from ..errors import ClinicRulesSemanticError, Diagnostic
from .catalogue import load_test_catalogue
from .fields import FIELDS, FieldSpec, FieldType
from .units import CANONICAL, COUNT_DIMENSIONS, UNITS, lookup_unit

PRIORITY_MIN, PRIORITY_MAX = 1, 100

#: actions that only make sense for one event.
ACTION_EVENTS: Mapping[ActionKind, frozenset[Event]] = MappingProxyType({
    ActionKind.BLOCK_DIAGNOSIS: frozenset({Event.DIAGNOSIS}),
    ActionKind.DENY_TEST: frozenset({Event.DOCTOR_TURN}),
})

_ORDER_OPS = {CompOp.LT, CompOp.LE, CompOp.GT, CompOp.GE}
_EQ_OPS = {CompOp.EQ, CompOp.NEQ}
_LIST_TYPES = {FieldType.TEXT_LIST, FieldType.TEST_LIST}


class SemanticChecker:
    """Checks a :class:`Program`; stateless apart from the diagnostics of one run.

    Args:
        test_catalogue: normalised valid test names; defaults to the datasets' catalogue.
    """

    def __init__(self, test_catalogue: Iterable[str] | None = None) -> None:
        self._tests = frozenset(test_catalogue) if test_catalogue is not None else load_test_catalogue()
        self._diags: list[Diagnostic] = []

    # ----------------------------------------------------------- public API

    def check(self, program: Program, source_name: str = "<rules>") -> Program:
        """Validate ``program``.

        Args:
            program: AST from ``parse_rules``.
            source_name: file name for messages.
        Returns:
            The same program, unchanged (so calls can be chained).
        Raises:
            ClinicRulesSemanticError: listing every problem found.

        Requires: ``program`` came from ``parse_rules``.
        Ensures: if no exception is raised, the engine can evaluate every rule without type, unit or
            lookup failures; ``program`` is unchanged.
        """
        self._diags = []
        seen: dict[str, Rule] = {}
        for rule in program.rules:
            if rule.name in seen:
                first = seen[rule.name]
                self._error(rule.line, rule.column, f"duplicate rule name '{rule.name}'",
                            f"first defined at line {first.line}; rule names must be unique")
            else:
                seen[rule.name] = rule
            self._check_rule(rule)
        if self._diags:
            raise ClinicRulesSemanticError(self._diags, source_name)
        return program

    # ---------------------------------------------------------------- rules

    def _check_rule(self, rule: Rule) -> None:
        p = rule.priority
        if not float(p).is_integer() or not PRIORITY_MIN <= p <= PRIORITY_MAX:
            self._error(rule.line, rule.column, f"invalid priority {p:g} in rule '{rule.name}'",
                        f"priority must be a whole number from {PRIORITY_MIN} to {PRIORITY_MAX} (higher fires first)")
        if rule.condition is not None:
            self._check_condition(rule.condition, rule)
        for action in rule.actions:
            self._check_action(action, rule)

    def _check_action(self, action: Action, rule: Rule) -> None:
        allowed = ACTION_EVENTS.get(action.kind)
        if allowed is not None and rule.event not in allowed:
            only = ", ".join(sorted(e.value for e in allowed))
            self._error(action.line, action.column, f"'{action.kind.value}' cannot be used on {rule.event.value}",
                        f"'{action.kind.value}' is only meaningful on {only}")
        if action.kind is ActionKind.REQUIRE_TEST:
            self._check_test_name(action.test or "", action.line, action.column)
        elif not action.message.strip():
            self._error(action.line, action.column, f"empty message in '{action.kind.value}'", "write what the doctor or log should see")

    # ----------------------------------------------------------- conditions

    def _check_condition(self, cond: Condition, rule: Rule) -> None:
        if isinstance(cond, (And, Or)):
            self._check_condition(cond.left, rule)
            self._check_condition(cond.right, rule)
        elif isinstance(cond, Not):
            self._check_condition(cond.operand, rule)
        elif isinstance(cond, KnownCheck):
            if not isinstance(cond.operand, FieldPath):
                self._error(cond.line, cond.column, "'is known' / 'is unknown' needs a field, not a literal")
            else:
                self._resolve(cond.operand, rule)
        elif isinstance(cond, Comparison):
            self._check_comparison(cond, rule)

    def _resolve(self, path: FieldPath, rule: Rule) -> FieldSpec | None:
        spec = FIELDS.get(path.dotted)
        if spec is None:
            close = difflib.get_close_matches(path.dotted, list(FIELDS), n=1, cutoff=0.6)
            hint = f"did you mean '{close[0]}'?" if close else "see the field table in the report (section 7)"
            self._error(path.line, path.column, f"unknown field '{path.dotted}'", hint)
            return None
        if rule.event not in spec.events:
            ok = ", ".join(sorted(e.value for e in spec.events))
            self._error(path.line, path.column, f"field '{path.dotted}' is not available on {rule.event.value}",
                        f"it exists only on {ok}")
            return None
        return spec

    def _check_comparison(self, cmp: Comparison, rule: Rule) -> None:
        left, right, op = cmp.left, cmp.right, cmp.op
        if not isinstance(left, FieldPath) and not isinstance(right, FieldPath):
            self._error(cmp.line, cmp.column, "comparison between two constants", "one side must be a field such as vitals.heart_rate")
            return
        lspec = self._resolve(left, rule) if isinstance(left, FieldPath) else None
        rspec = self._resolve(right, rule) if isinstance(right, FieldPath) else None
        if (isinstance(left, FieldPath) and lspec is None) or (isinstance(right, FieldPath) and rspec is None):
            return  # already reported
        # orient: put a field on the left when possible ("5 < x" -> treat like "x > 5")
        if lspec is None:
            if op in (CompOp.IN,):
                self._check_membership(left, rspec, cmp)  # "ECG" in dialogue.tests
                return
            if op is CompOp.CONTAINS:
                self._error(cmp.line, cmp.column, "'contains' needs the field on its left", f"write {right.dotted} contains ...")
                return
            lspec, left, right = rspec, right, left
            rspec = None
        assert lspec is not None
        if rspec is not None:
            self._check_field_vs_field(lspec, rspec, op, cmp)
        else:
            self._check_field_vs_literal(lspec, op, right, cmp)

    # ------------------------------------------------- comparison sub-cases

    def _check_field_vs_field(self, a: FieldSpec, b: FieldSpec, op: CompOp, cmp: Comparison) -> None:
        if a.type is FieldType.NUMBER and b.type is FieldType.NUMBER:
            if op not in _ORDER_OPS | _EQ_OPS:
                self._error(cmp.line, cmp.column, f"'{op.value}' cannot compare two numbers")
            elif a.dimension != b.dimension:
                self._error(cmp.line, cmp.column, f"unit mismatch: {a.path} ({a.dimension}) vs {b.path} ({b.dimension})")
            return
        if op is CompOp.CONTAINS and a.type in _LIST_TYPES and b.type in (FieldType.TEST, FieldType.TEXT):
            return  # dialogue.tests contains command.test
        if op is CompOp.IN and b.type in _LIST_TYPES and a.type in (FieldType.TEST, FieldType.TEXT):
            return  # command.test in dialogue.tests
        if op in _EQ_OPS and a.type in (FieldType.TEXT, FieldType.TEST) and b.type in (FieldType.TEXT, FieldType.TEST):
            return
        self._error(cmp.line, cmp.column, f"cannot use '{op.value}' between {a.path} ({a.type.value}) and {b.path} ({b.type.value})")

    def _check_field_vs_literal(self, spec: FieldSpec, op: CompOp, lit: Operand, cmp: Comparison) -> None:
        t = spec.type
        if t is FieldType.NUMBER:
            if op in _ORDER_OPS | _EQ_OPS and isinstance(lit, Quantity):
                self._check_unit(spec, lit, cmp)
            elif op is CompOp.IN and isinstance(lit, ListLit) and lit.items and all(isinstance(i, Quantity) for i in lit.items):
                for item in lit.items:
                    self._check_unit(spec, item, cmp)  # type: ignore[arg-type]
            else:
                self._type_error(spec, op, lit, cmp, "compare it with a quantity, e.g. > 100 bpm")
            return
        if t in (FieldType.TEXT, FieldType.TEST):
            if op in _EQ_OPS and isinstance(lit, StringLit):
                self._check_text_value(spec, lit.value, cmp)
            elif op is CompOp.IN and isinstance(lit, ListLit) and lit.items and all(isinstance(i, StringLit) for i in lit.items):
                for item in lit.items:
                    self._check_text_value(spec, item.value, cmp)  # type: ignore[union-attr]
            elif op is CompOp.CONTAINS and t is FieldType.TEXT and isinstance(lit, StringLit):
                if not lit.value.strip():
                    self._error(cmp.line, cmp.column, "'contains' with an empty string is always true")
            else:
                self._type_error(spec, op, lit, cmp, "text supports ==, !=, in [...] and contains \"...\"")
            return
        if t in _LIST_TYPES:
            if op is CompOp.CONTAINS and isinstance(lit, StringLit):
                if t is FieldType.TEST_LIST:
                    self._check_test_name(lit.value, cmp.line, cmp.column)
            else:
                self._type_error(spec, op, lit, cmp, f"use: {spec.path} contains \"...\"")

    def _check_membership(self, lit: Operand, spec: FieldSpec | None, cmp: Comparison) -> None:
        """``"ECG" in dialogue.tests``."""
        if spec is None:
            return
        if spec.type in _LIST_TYPES and isinstance(lit, StringLit):
            if spec.type is FieldType.TEST_LIST:
                self._check_test_name(lit.value, cmp.line, cmp.column)
        else:
            self._error(cmp.line, cmp.column, f"'in' needs a list on its right; {spec.path} is {spec.type.value}")

    def _check_unit(self, spec: FieldSpec, q: Quantity, cmp: Comparison) -> None:
        dim = spec.dimension
        if q.unit is None:
            if dim not in COUNT_DIMENSIONS:
                self._error(cmp.line, cmp.column, f"missing unit: {spec.path} is a {dim} measured in {CANONICAL[dim or '']}",
                            f"write the unit explicitly, e.g. {q.value:g} {CANONICAL[dim or '']}")
            return
        unit = lookup_unit(q.unit)
        if unit is None:
            close = difflib.get_close_matches(q.unit, list(UNITS), n=1, cutoff=0.6)
            self._error(cmp.line, cmp.column, f"unknown unit '{q.unit}'", f"did you mean '{close[0]}'?" if close else f"known units: {', '.join(UNITS)}")
            return
        if unit.dimension != dim:
            valid = ", ".join(u.name for u in UNITS.values() if u.dimension == dim)
            self._error(cmp.line, cmp.column,
                        f"unit mismatch: {spec.path} is a {dim} but '{q.unit}' is a {unit.dimension} unit",
                        f"use one of: {valid}")

    def _check_text_value(self, spec: FieldSpec, value: str, cmp: Comparison) -> None:
        if spec.type is FieldType.TEST:
            self._check_test_name(value, cmp.line, cmp.column)
        elif spec.choices and value.lower() not in spec.choices:
            close = difflib.get_close_matches(value.lower(), list(spec.choices), n=1, cutoff=0.6)
            hint = f"did you mean '{close[0]}'?" if close else f"allowed: {', '.join(spec.choices)}"
            self._error(cmp.line, cmp.column, f"'{value}' is not a valid value of {spec.path}", hint)

    def _check_test_name(self, name: str, line: int, column: int) -> None:
        norm = normalize_test_name(name)
        if norm in self._tests:
            return
        close = difflib.get_close_matches(norm, list(self._tests), n=1, cutoff=0.7)
        hint = f"did you mean '{close[0]}'?" if close else "test names must exist in the datasets' Test_Results"
        self._error(line, column, f"unknown test name '{name}'", hint)

    def _type_error(self, spec: FieldSpec, op: CompOp, lit: Operand, cmp: Comparison, hint: str) -> None:
        kind = type(lit).__name__.replace("Lit", "").lower().replace("quantity", "number")
        self._error(cmp.line, cmp.column, f"type error: cannot use '{op.value}' between {spec.path} ({spec.type.value}) and a {kind}", hint)

    def _error(self, line: int, column: int, message: str, hint: str = "") -> None:
        self._diags.append(Diagnostic("semantic", line, column, message, hint))


def check_program(program: Program, source_name: str = "<rules>", test_catalogue: Iterable[str] | None = None) -> Program:
    """Convenience wrapper: ``SemanticChecker(test_catalogue).check(program)``.

    Args:
        program: AST from ``parse_rules``.
        source_name: file name for messages.
        test_catalogue: normalised valid test names; defaults to the datasets' catalogue.
    Returns:
        ``program``, unchanged.
    Raises:
        ClinicRulesSemanticError: if any check fails.

    Requires: ``program`` came from ``parse_rules``.
    Ensures: same as :meth:`SemanticChecker.check`.
    """
    return SemanticChecker(test_catalogue).check(program, source_name)
