"""Pretty-printer: AST -> canonical ClinicRules source text.

Postcondition (tested): ``parse_rules(print_program(p)) == p`` for every
program ``p`` produced by the parser (the round-trip property).

Parentheses are inserted only where precedence or left-associativity
requires them, using the precedence table of the grammar:
``or`` (1) < ``and`` (2) < ``not`` (3) < comparison (4).

6.102 mapping: reading 04 (declarative postcondition: *the printed text parses back
to the same tree*), reading 11 (structural recursion over the condition tree),
reading 13 (the round-trip property is what exposed BUG-1, see docs/phase1/BUG_FIX_LOG.md).
"""
from __future__ import annotations

import re
from decimal import Decimal

from .nodes import (
    Action, ActionKind, And, Comparison, Condition, FieldPath, KnownCheck,
    ListLit, Not, Operand, Or, Program, Quantity, Rule, StringLit,
)

_PREC_OR, _PREC_AND, _PREC_NOT, _PREC_ATOM = 1, 2, 3, 4


#: what the lexer accepts as a number (``NUMBER`` in ClinicRules.g4); no sign, no exponent.
_NUMBER_TOKEN = re.compile(r"\d+(\.\d+)?")


def format_number(value: float) -> str:
    """Return ``90`` for 90.0 and ``38.5`` for 38.5 (no trailing ``.0``, never an exponent).

    Args:
        value: a finite number.
    Returns:
        Source text that the ``NUMBER`` / ``signedNumber`` rules read back as ``value``.

    Requires: ``value`` is finite.
    Ensures: the digits match ``NUMBER`` (``0.00001``, not ``1e-05``); ``float(result) == value``.
    """
    number = float(value)
    text = str(int(number)) if number.is_integer() else format(Decimal(repr(number)), "f")
    assert _NUMBER_TOKEN.fullmatch(text.lstrip("-")), f"not a ClinicRules number: {text!r}"
    return text


def quote(text: str) -> str:
    """Return ``text`` as a STRING token (inverse of ``builder.unquote``).

    Args:
        text: the literal value.
    Returns:
        ``text`` in double quotes with ``\\``, ``"``, newline and tab escaped.

    Requires: nothing.
    Ensures: ``unquote(quote(text)) == text``.
    """
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return f'"{escaped}"'


def print_operand(op: Operand) -> str:
    """Render one operand.

    Args:
        op: a quantity, string, field path or list literal.
    Returns:
        Its source text.
    Raises:
        TypeError: if ``op`` is not an operand node.

    Requires: nothing.
    Ensures: the text parses back to an equal operand.
    """
    if isinstance(op, Quantity):
        number = format_number(op.value)
        if op.unit is None:
            return number
        return f"{number}{op.unit}" if op.unit == "%" else f"{number} {op.unit}"
    if isinstance(op, StringLit):
        return quote(op.value)
    if isinstance(op, FieldPath):
        return op.dotted
    if isinstance(op, ListLit):
        return "[" + ", ".join(print_operand(i) for i in op.items) + "]"
    raise TypeError(f"not an operand: {op!r}")


def _prec(cond: Condition) -> int:
    if isinstance(cond, Or):
        return _PREC_OR
    if isinstance(cond, And):
        return _PREC_AND
    if isinstance(cond, Not):
        return _PREC_NOT
    return _PREC_ATOM


def print_condition(cond: Condition, parent_prec: int = 0, right_side: bool = False) -> str:
    """Render a condition, parenthesising only when required.

    Args:
        cond: the condition.
        parent_prec: precedence of the enclosing operator (0 = top level).
        right_side: true when ``cond`` is the right operand of a left-assoc operator.
    Returns:
        Source text.
    Raises:
        TypeError: if ``cond`` is not a condition node.

    Requires: ``0 <= parent_prec <= 4``.
    Ensures: parentheses appear only where precedence or left-associativity needs them.
    """
    if isinstance(cond, Comparison):
        text = f"{print_operand(cond.left)} {cond.op.value} {print_operand(cond.right)}"
    elif isinstance(cond, KnownCheck):
        text = f"{print_operand(cond.operand)} is {'known' if cond.known else 'unknown'}"
    elif isinstance(cond, Not):
        text = "not " + print_condition(cond.operand, _PREC_NOT)
    elif isinstance(cond, (And, Or)):
        prec = _prec(cond)
        word = "and" if isinstance(cond, And) else "or"
        text = f"{print_condition(cond.left, prec)} {word} {print_condition(cond.right, prec, right_side=True)}"
    else:
        raise TypeError(f"not a condition: {cond!r}")
    mine = _prec(cond)
    needs_parens = mine < parent_prec or (right_side and mine == parent_prec and mine in (_PREC_AND, _PREC_OR))
    return f"({text})" if needs_parens else text


def print_action(action: Action) -> str:
    """Render one action including its terminating ``;``.

    Args:
        action: the action.
    Returns:
        Source text ending in ``;``.

    Requires: a ``flag`` action has a severity.
    Ensures: the text parses back to an equal action.
    """
    if action.kind is ActionKind.FLAG:
        assert action.severity is not None
        return f"flag {quote(action.message)} severity {action.severity.value};"
    if action.kind is ActionKind.REQUIRE_TEST:
        reason = f" because {quote(action.message)}" if action.message else ""
        return f"require_test {quote(action.test or '')}{reason};"
    return f"{action.kind.value} {quote(action.message)};"


def print_rule(rule: Rule) -> str:
    """Render one rule in canonical layout.

    Args:
        rule: the rule.
    Returns:
        Multi-line source text from ``rule`` to ``end``.

    Requires: nothing.
    Ensures: ``parse_rules(print_rule(rule))`` yields a program whose only rule equals ``rule``.
    """
    head = f"rule {rule.name} priority {format_number(rule.priority)}{' once' if rule.once else ''} on {rule.event.value}"
    lines = [head]
    if rule.condition is not None:
        lines.append(f"  when {print_condition(rule.condition)}")
    lines.append("then")
    lines.extend(f"  {print_action(a)}" for a in rule.actions)
    lines.append("end")
    return "\n".join(lines)


def print_program(program: Program) -> str:
    """Render a whole program; rules separated by a blank line.

    Args:
        program: the program.
    Returns:
        Source text; ``""`` for an empty program.

    Requires: nothing.
    Ensures: round trip -- ``parse_rules(print_program(p)) == p`` for every parsed program ``p``.
    """
    return "\n\n".join(print_rule(r) for r in program.rules) + ("\n" if program.rules else "")
