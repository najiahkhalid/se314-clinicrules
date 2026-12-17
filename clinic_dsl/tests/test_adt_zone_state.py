"""ADT tests -- ``ZoneState`` / ``ZoneSnapshot`` (behaviour, checkRep wiring, checkRep sensitivity).

Testing strategy (partitions):
    constructor:  valid | bad name | bad capacity | bad occupant id | over capacity | bad level | empty+non-NORMAL
    admit:        new patient | duplicate | zone full | bad id
    discharge:    present | absent | last patient (level resets)
    set_level:    each level | unknown | non-NORMAL on empty zone
    checkRep:     (a) is wired as first and last statement of every public method (AST audit)
                  (b) really fires for each clause of the RI when the rep is corrupted (whitebox)
    random:       500 seeded operations compared with a trivial model (dict of sets)
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
import random
from pathlib import Path

import pytest

from clinic_dsl.adt import ALERT_LEVELS, ZoneSnapshot, ZoneState
from clinic_dsl.adt import zone_state as zone_state_module


def make(level="NORMAL", occupants=(1, 2)) -> ZoneState:
    return ZoneState("ICU", 3, occupants, level if occupants else "NORMAL")


# ------------------------------------------------------------------ constructor
def test_constructor_stores_abstract_value():
    z = ZoneState("ICU", 3, [1, 2], "WARNING")
    assert (z.name, z.capacity, z.level, z.occupancy) == ("ICU", 3, "WARNING", 2)
    assert z.occupants() == frozenset({1, 2})


def test_constructor_defaults_to_empty_normal_zone():
    z = ZoneState("ED", 5)
    assert z.is_empty() and z.level == "NORMAL" and not z.is_full()


@pytest.mark.parametrize("args", [
    ("", 3), ("  ICU", 3), ("ICU ", 3), (7, 3),                          # bad name
    ("ICU", 0), ("ICU", -1), ("ICU", True), ("ICU", 2.5),                # bad capacity
    ("ICU", 3, [-1]), ("ICU", 3, ["a"]), ("ICU", 3, [True]),             # bad occupant id
    ("ICU", 2, [1, 2, 3]),                                               # over capacity
    ("ICU", 3, [1], "RED"),                                              # bad level
    ("ICU", 3, [], "CRITICAL"),                                          # empty but not NORMAL
])
def test_constructor_rejects_invalid_input(args):
    with pytest.raises(ValueError):
        ZoneState(*args)


def test_constructor_duplicates_in_input_collapse():
    assert ZoneState("ICU", 2, [1, 1, 2]).occupancy == 2


# ------------------------------------------------------------------ mutators
def test_admit_and_discharge_round_trip():
    z = ZoneState("ICU", 2)
    z.admit(5)
    assert z.has_patient(5) and z.occupancy == 1
    z.discharge(5)
    assert not z.has_patient(5) and z.is_empty()


@pytest.mark.parametrize("bad", [-1, "x", None, 1.5, True])
def test_admit_rejects_bad_id(bad):
    with pytest.raises(ValueError):
        make().admit(bad)


def test_admit_rejects_duplicate_and_full_without_changing_state():
    z = ZoneState("ICU", 2, [1, 2], "WARNING")
    before = z.snapshot()
    for pid in (1, 3):                      # duplicate, then full
        with pytest.raises(ValueError):
            z.admit(pid)
    assert z.snapshot() == before


@pytest.mark.parametrize("pid", [99, "x", None, [1]])
def test_discharge_unknown_patient_rejected(pid):
    z = make()
    before = z.snapshot()
    with pytest.raises(ValueError):
        z.discharge(pid)
    assert z.snapshot() == before


def test_discharging_last_patient_resets_level_to_normal():
    z = ZoneState("ICU", 2, [1], "CRITICAL")
    z.discharge(1)
    assert z.level == "NORMAL"


def test_discharging_one_of_two_keeps_level():
    z = ZoneState("ICU", 2, [1, 2], "CRITICAL")
    z.discharge(1)
    assert z.level == "CRITICAL"


@pytest.mark.parametrize("level", ALERT_LEVELS)
def test_set_level_each_level(level):
    z = make()
    z.set_level(level)
    assert z.level == level


def test_set_level_rejects_unknown_and_empty_non_normal():
    z = make()
    with pytest.raises(ValueError):
        z.set_level("RED")
    empty = ZoneState("ED", 2)
    with pytest.raises(ValueError):
        empty.set_level("WARNING")
    assert empty.level == "NORMAL"
    empty.set_level("NORMAL")               # allowed


def test_is_full():
    assert ZoneState("ICU", 1, [4]).is_full()
    assert not ZoneState("ICU", 2, [4]).is_full()


# ------------------------------------------------------------------ value semantics
def test_equality_is_abstract_and_unhashable():
    a, b = ZoneState("ICU", 3, [1, 2]), ZoneState("ICU", 3, {2, 1})
    assert a == b and a is not b
    b.admit(3)
    assert a != b
    assert a != "ICU"
    with pytest.raises(TypeError):
        hash(a)


def test_repr_is_deterministic():
    assert repr(ZoneState("ICU", 3, [2, 1], "WARNING")) == "ZoneState('ICU', 3, occupants=[1, 2], level='WARNING')"


# ------------------------------------------------------------------ ZoneSnapshot
def test_snapshot_is_a_value_not_a_view():
    z = make()
    snap = z.snapshot()
    z.admit(3)
    assert snap.occupants == frozenset({1, 2}) and snap.occupancy == 2 and not snap.is_full
    assert z.snapshot().is_full


def test_snapshot_is_frozen_and_validates():
    snap = make().snapshot()
    with pytest.raises(dataclasses.FrozenInstanceError):
        snap.level = "CRITICAL"          # type: ignore[misc]
    with pytest.raises(ValueError):
        ZoneSnapshot("ICU", 1, "NORMAL", frozenset({1, 2}))
    with pytest.raises(ValueError):
        ZoneSnapshot("ICU", 1, "WARNING", frozenset())
    assert isinstance(ZoneSnapshot("ICU", 3, "NORMAL", {1}).occupants, frozenset)   # coerced


# ------------------------------------------------------------------ checkRep wiring (AST audit)
def _public_methods(cls_name: str, module) -> list[ast.FunctionDef]:
    tree = ast.parse(Path(inspect.getsourcefile(module)).read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls_name)
    return [m for m in cls.body if isinstance(m, ast.FunctionDef) and not m.name.startswith("_")]


def _is_check_rep_assert(stmt: ast.stmt) -> bool:
    return (isinstance(stmt, ast.Assert) and isinstance(stmt.test, ast.Call)
            and isinstance(stmt.test.func, ast.Attribute) and stmt.test.func.attr == "_check_rep"
            and isinstance(stmt.test.func.value, ast.Name) and stmt.test.func.value.id == "self")


def body_without_docstring(fn: ast.FunctionDef) -> list[ast.stmt]:
    body = list(fn.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
        body = body[1:]
    return body


def assert_check_rep_at_start_and_end(fn: ast.FunctionDef) -> None:
    body = body_without_docstring(fn)
    assert _is_check_rep_assert(body[0]), f"{fn.name}: first statement must be `assert self._check_rep()`"
    tail = body[:-1] if isinstance(body[-1], ast.Return) else body
    assert _is_check_rep_assert(tail[-1]), f"{fn.name}: `assert self._check_rep()` must precede the final return"


@pytest.mark.parametrize("fn", _public_methods("ZoneState", zone_state_module), ids=lambda f: f.name)
def test_every_public_method_asserts_check_rep_first_and_last(fn):
    assert_check_rep_at_start_and_end(fn)


def test_constructor_asserts_check_rep_last():
    src = ast.parse(Path(inspect.getsourcefile(zone_state_module)).read_text(encoding="utf-8"))
    cls = next(n for n in src.body if isinstance(n, ast.ClassDef) and n.name == "ZoneState")
    init = next(m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__")
    assert _is_check_rep_assert(init.body[-1])


def test_check_rep_is_private_and_not_public_api():
    assert not hasattr(ZoneState, "check_rep") and hasattr(ZoneState, "_check_rep")


# ------------------------------------------------------------------ checkRep sensitivity (whitebox)
CORRUPTIONS = {
    "RI-1 blank name":            lambda z: setattr(z, "_name", ""),
    "RI-1 untrimmed name":        lambda z: setattr(z, "_name", " ICU"),
    "RI-1 non-str name":          lambda z: setattr(z, "_name", 5),
    "RI-2 zero capacity":         lambda z: setattr(z, "_capacity", 0),
    "RI-2 bool capacity":         lambda z: setattr(z, "_capacity", True),
    "RI-3 occupants not a set":   lambda z: setattr(z, "_occupants", [1, 2]),
    "RI-3 frozenset occupants":   lambda z: setattr(z, "_occupants", frozenset({1})),
    "RI-3 negative occupant":     lambda z: z._occupants.add(-4),
    "RI-3 string occupant":       lambda z: z._occupants.add("7"),
    "RI-4 over capacity":         lambda z: z._occupants.update({10, 11, 12}),
    "RI-5 unknown level":         lambda z: setattr(z, "_level", "RED"),
    "RI-6 empty but critical":    lambda z: (z._occupants.clear(), setattr(z, "_level", "CRITICAL")),
}


@pytest.mark.parametrize("name", sorted(CORRUPTIONS))
def test_check_rep_detects_each_clause(name):
    z = make("WARNING")
    z._check_rep()                                   # healthy to begin with
    CORRUPTIONS[name](z)
    with pytest.raises(AssertionError, match="representation invariant"):
        z._check_rep()


@pytest.mark.parametrize("name", sorted(CORRUPTIONS))
def test_corrupted_rep_is_caught_by_the_next_public_call(name):
    """A leaked/mutated rep is detected at the very next call (fail early), not silently propagated."""
    z = make("WARNING")
    CORRUPTIONS[name](z)
    with pytest.raises(AssertionError):
        z.occupancy                                  # noqa: B018  (property access is the call under test)


# ------------------------------------------------------------------ randomized model check
def test_random_operations_agree_with_a_simple_model():
    rng = random.Random(314)
    z = ZoneState("ICU", 4)
    model: set[int] = set()
    level = "NORMAL"
    for _ in range(500):
        op = rng.choice(["admit", "discharge", "level"])
        pid = rng.randrange(0, 8)
        try:
            if op == "admit":
                z.admit(pid)
                assert pid not in model and len(model) < 4
                model.add(pid)
            elif op == "discharge":
                z.discharge(pid)
                assert pid in model
                model.remove(pid)
                if not model:
                    level = "NORMAL"
            else:
                new = rng.choice(ALERT_LEVELS)
                z.set_level(new)
                assert model or new == "NORMAL"
                level = new
        except ValueError:
            pass
        assert z.occupants() == frozenset(model) and z.level == level
        z._check_rep()
