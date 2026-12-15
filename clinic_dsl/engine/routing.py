"""Recursive condition routing: evaluation, explanation and blame over the condition tree.

A ``Condition`` is a *recursive data type* (6.102 reading 11): the base cases are the
leaves ``Comparison`` and ``KnownCheck``; the recursive cases are ``Not``, ``And`` and
``Or``.  Every function here is written by structural recursion over that type, so the
code has the same shape as the datatype definition.

Termination (checked at run time, proved here)
----------------------------------------------
``condition_height(c)`` is 1 for a leaf and ``1 + max(height(children))`` otherwise.
Each recursive call below is made on a *direct child*, whose height is strictly smaller
than its parent's, and every height is >= 1.  A strictly decreasing natural number is
the **variant function**: it cannot decrease forever, so every call terminates after at
most ``height(c)`` nested calls.  The functions carry that variant as an explicit
``fuel`` argument and ``assert fuel >= 1`` -- an invalid (cyclic or hand-built infinite)
tree would trip the assertion instead of overflowing the stack.

Stack safety is a separate concern: the parser maps a ``RecursionError`` on absurdly deep
input to a diagnostic (see ``parsing.parse_rules``).

6.102 mapping: reading 11 (Recursive Data Types: base cases, recursive cases, structural
recursion), reading 04 (specs with ``Requires`` / ``Ensures``), reading 13 (Debugging:
``assert`` documents and checks the variant).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..ast_nodes.nodes import And, Comparison, Condition, KnownCheck, Not, Or
from ..ast_nodes.printer import print_condition

Truth = bool | None  # None = UNKNOWN


def kleene_not(a: Truth) -> Truth:
    """Kleene negation.

    Args:
        a: ``True``, ``False`` or ``None`` (UNKNOWN).
    Returns:
        The negation; UNKNOWN stays UNKNOWN.

    Requires: ``a`` is ``True``, ``False`` or ``None``.
    Ensures: ``kleene_not(kleene_not(a)) is a``.
    """
    return None if a is None else not a


def kleene_and(a: Truth, b: Truth) -> Truth:
    """Kleene conjunction (``F and U = F``).

    Args:
        a: left truth value.
        b: right truth value.
    Returns:
        ``False`` if either side is ``False``; else ``True`` if both are ``True``; else UNKNOWN.

    Requires: both arguments are ``True``, ``False`` or ``None``.
    Ensures: commutative, and ``False`` is absorbing.
    """
    if a is False or b is False:
        return False
    return True if (a is True and b is True) else None


def kleene_or(a: Truth, b: Truth) -> Truth:
    """Kleene disjunction (``T or U = T``).

    Args:
        a: left truth value.
        b: right truth value.
    Returns:
        ``True`` if either side is ``True``; else ``False`` if both are ``False``; else UNKNOWN.

    Requires: both arguments are ``True``, ``False`` or ``None``.
    Ensures: commutative, and ``True`` is absorbing.
    """
    if a is True or b is True:
        return True
    return False if (a is False and b is False) else None


def condition_height(cond: Condition) -> int:
    """Height of a condition tree (the variant function of every recursion below).

    Args:
        cond: any condition.
    Returns:
        1 for a leaf (base case); ``1 + height(child)`` for ``Not``; ``1 + max(left, right)`` for ``And`` / ``Or``.

    Requires: ``cond`` is a finite tree built from the node types of ``ast_nodes.nodes``.
    Ensures: ``result >= 1``, and the height of every direct child is ``< result``.
    Raises:
        TypeError: if ``cond`` is not a condition node.
    """
    if isinstance(cond, (Comparison, KnownCheck)):
        return 1
    if isinstance(cond, Not):
        return 1 + condition_height(cond.operand)
    if isinstance(cond, (And, Or)):
        return 1 + max(condition_height(cond.left), condition_height(cond.right))
    raise TypeError(f"not a condition: {cond!r}")


@dataclass(frozen=True)
class ConditionTrace:
    """The evaluated condition tree: what every sub-condition came to (immutable recursive type).

    Attributes:
        op: ``"leaf"``, ``"not"``, ``"and"`` or ``"or"``.
        text: the sub-condition in canonical source form.
        truth: its value (``None`` = UNKNOWN).
        children: traces of the direct sub-conditions (empty for a leaf).
    """

    op: str
    text: str
    truth: Truth
    children: tuple["ConditionTrace", ...] = ()

    def __post_init__(self) -> None:
        """Copy ``children`` into a tuple.

        Requires: ``children`` may be a list.
        Ensures: ``op`` is a known node kind and a leaf has no children.
        Raises:
            ValueError: for an unknown ``op`` or a leaf with children.
        """
        object.__setattr__(self, "children", tuple(self.children))
        if self.op not in ("leaf", "not", "and", "or"):
            raise ValueError(f"unknown trace op {self.op!r}")
        if self.op == "leaf" and self.children:
            raise ValueError("a leaf trace has no children")


def explain_condition(engine: Any, cond: Condition, facts: Any) -> ConditionTrace:
    """Evaluate ``cond`` and keep the value of every sub-condition.

    Args:
        engine: a ``RuleEngine`` (only its leaf evaluation is used).
        cond: the condition to explain.
        facts: the facts to evaluate against.
    Returns:
        A trace tree isomorphic to ``cond``.

    Requires: ``cond`` passed the semantic checker for the event of ``facts``.
    Ensures: ``result.truth == engine.eval_condition(cond, facts)``; ``facts`` is unchanged;
        terminates after at most ``condition_height(cond)`` nested calls.
    """
    return _explain(engine, cond, facts, condition_height(cond))


def _explain(engine: Any, cond: Condition, facts: Any, fuel: int) -> ConditionTrace:
    assert fuel >= 1, "variant exhausted: the condition tree is not finite"
    text = print_condition(cond)
    if isinstance(cond, (Comparison, KnownCheck)):                       # base cases
        return ConditionTrace("leaf", text, engine.eval_condition(cond, facts))
    if isinstance(cond, Not):                                            # recursive cases
        child = _explain(engine, cond.operand, facts, fuel - 1)
        return ConditionTrace("not", text, kleene_not(child.truth), (child,))
    if isinstance(cond, (And, Or)):
        left = _explain(engine, cond.left, facts, fuel - 1)
        right = _explain(engine, cond.right, facts, fuel - 1)
        combine, op = (kleene_and, "and") if isinstance(cond, And) else (kleene_or, "or")
        return ConditionTrace(op, text, combine(left.truth, right.truth), (left, right))
    raise TypeError(f"not a condition: {cond!r}")


def blame(trace: ConditionTrace) -> tuple[ConditionTrace, ...]:
    """Find the leaf comparisons that decided ``trace.truth`` (recursive search).

    A false ``and`` is decided by its false children, a true ``or`` by its true children;
    otherwise every child took part.  UNKNOWN is blamed on the UNKNOWN children.

    Args:
        trace: a trace produced by :func:`explain_condition`.
    Returns:
        The decisive leaf traces, left to right (never empty).

    Requires: ``trace`` is finite.
    Ensures: every returned trace is a leaf of ``trace``, and each has the truth value
        ``trace.truth`` or (below a ``not``) its negation; terminates because each call
        is on a direct child.
    """
    return _blame(trace, _height(trace))


def _height(trace: ConditionTrace) -> int:
    return 1 if not trace.children else 1 + max(_height(c) for c in trace.children)


def _blame(trace: ConditionTrace, fuel: int) -> tuple[ConditionTrace, ...]:
    assert fuel >= 1, "variant exhausted: the trace is not finite"
    if trace.op == "leaf":                                               # base case
        return (trace,)
    if trace.op == "not":
        return _blame(trace.children[0], fuel - 1)
    deciding = trace.truth
    if trace.op == "and":
        decisive = [c for c in trace.children if c.truth is False] if deciding is False else \
                   [c for c in trace.children if c.truth is None] if deciding is None else list(trace.children)
    else:  # "or"
        decisive = [c for c in trace.children if c.truth is True] if deciding is True else \
                   [c for c in trace.children if c.truth is None] if deciding is None else list(trace.children)
    leaves: list[ConditionTrace] = []
    for child in decisive:
        leaves.extend(_blame(child, fuel - 1))
    return tuple(leaves)
