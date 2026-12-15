"""Phase 1 -- every public callable carries a complete, declarative contract.

6.102 reading 04 (Specifications) / 05 (Designing Specifications): a spec is
the *only* thing a client may rely on, so it must state the precondition
(``Requires:``) and the postcondition (``Ensures:``).  The course project
asks for Javadoc-style ``@param/@return/@throws``; the Python equivalents are
``Args:``, ``Returns:`` and ``Raises:``.

Testing strategy (partitions over the *callable under audit*):
    kind:            function | method | property | classmethod/staticmethod
    has parameters:  none | some           -> ``Args:`` required iff some
    returns a value: no | yes              -> ``Returns:`` (or ``Ensures:`` for properties)
    raises:          no | yes              -> ``Raises:`` required iff the body has ``raise``
Every public callable must always have ``Requires:`` and ``Ensures:``.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1]
# "live" is the Phase 3 concurrency package (owned by other teammates): it is deliberately mutable and
# lock-guarded, so Phase 1's contract lint does not cover it.  Remove "live" here once it has contracts.
EXEMPT_DIRS = {"tests", "demo", "generated", "__pycache__", "rules", "live"}
EXEMPT_NAMES = {"syntaxError"}          # ANTLR callback names (documented once on the class)


def _modules():
    for path in sorted(PKG.rglob("*.py")):
        if EXEMPT_DIRS & set(path.relative_to(PKG).parts) or path.name == "__init__.py":
            continue
        yield path


def _is_public(name: str) -> bool:
    return not name.startswith("_") and not name.startswith("visit") and name not in EXEMPT_NAMES


def _has_stmt(fn: ast.AST, kind) -> bool:
    """True if ``fn`` itself (not a nested def) contains a ``kind`` statement."""
    stack = list(ast.iter_child_nodes(fn))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, kind) and not (isinstance(node, ast.Return) and node.value is None):
            return True
        stack.extend(ast.iter_child_nodes(node))
    return False


def _callables():
    for path in _modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(PKG).as_posix()
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and _is_public(node.name):
                yield rel, node.name, node, False, False
            elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and _is_public(item.name):
                        is_prop = any(isinstance(d, ast.Name) and d.id == "property" for d in item.decorator_list)
                        yield rel, f"{node.name}.{item.name}", item, True, is_prop


CASES = list(_callables())


@pytest.mark.parametrize("rel,name,fn,is_method,is_prop", CASES, ids=[f"{c[0]}:{c[1]}" for c in CASES])
def test_public_callable_has_complete_contract(rel, name, fn, is_method, is_prop):
    doc = ast.get_docstring(fn) or ""
    assert doc, f"{rel}:{name} has no docstring"
    missing = []
    if "Requires:" not in doc:
        missing.append("Requires:")
    if "Ensures:" not in doc:
        missing.append("Ensures:")
    params = [a.arg for a in fn.args.args + fn.args.kwonlyargs if a.arg not in ("self", "cls")]
    if params and not is_prop and "Args:" not in doc:
        missing.append("Args:")
    if _has_stmt(fn, ast.Return) and not is_prop and "Returns:" not in doc:
        missing.append("Returns:")
    if _has_stmt(fn, ast.Raise) and "Raises:" not in doc:
        missing.append("Raises:")
    assert not missing, f"{rel}:{name} is missing {', '.join(missing)}"


def test_every_public_class_is_documented():
    undocumented = []
    for path in _modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_") and not ast.get_docstring(node):
                undocumented.append(f"{path.relative_to(PKG).as_posix()}:{node.name}")
    assert not undocumented, undocumented
