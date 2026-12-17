"""ADT tests -- ``SystemGrid`` (behaviour, atomicity, checkRep wiring, checkRep sensitivity).

Testing strategy (partitions):
    constructor:   None | empty mapping | several zones | bad name | bad capacity
    add/remove:    new | duplicate | unknown | remove empty | remove occupied
    admit:         ok | unknown zone | zone full | already admitted | bad id
    discharge:     admitted | unknown patient | last patient of a CRITICAL zone
    transfer:      ok | unknown patient | unknown zone | same zone | destination full (atomic: no change on failure)
    set_alert:     ok | unknown zone | unknown level | empty zone
    checkRep:      wired first/last in every public method (AST) | detects each RI clause when rep is corrupted
    random:        600 seeded operations vs a model; cross-zone uniqueness of patients is re-checked every step
"""
from __future__ import annotations

import random

import pytest

from clinic_dsl.adt import ALERT_LEVELS, SystemGrid, ZoneSnapshot, ZoneState
from clinic_dsl.adt import system_grid as system_grid_module
from clinic_dsl.tests.test_adt_zone_state import _public_methods, assert_check_rep_at_start_and_end


@pytest.fixture
def grid() -> SystemGrid:
    g = SystemGrid({"ICU": 2, "ED": 3, "Ward": 4})
    g.admit(1, "ICU")
    g.admit(2, "ICU")
    g.admit(3, "ED")
    return g


# ------------------------------------------------------------------ constructor / zones
@pytest.mark.parametrize("arg", [None, {}])
def test_empty_grid(arg):
    g = SystemGrid(arg)
    assert len(g) == 0 and g.patient_count == 0 and g.zone_names() == () and g.snapshot() == ()


def test_constructor_builds_empty_normal_zones():
    g = SystemGrid({"B": 1, "A": 2})
    assert g.zone_names() == ("A", "B")
    assert g.zone("A") == ZoneSnapshot("A", 2, "NORMAL", frozenset())


@pytest.mark.parametrize("bad", [{"": 1}, {" A": 1}, {"A": 0}, {"A": True}, {5: 1}])
def test_constructor_rejects_bad_zones(bad):
    with pytest.raises(ValueError):
        SystemGrid(bad)


def test_add_and_remove_zone(grid):
    grid.add_zone("Lab", 1)
    assert grid.has_zone("Lab") and len(grid) == 4
    grid.remove_zone("Lab")
    assert not grid.has_zone("Lab")


def test_add_zone_duplicate_and_remove_failures(grid):
    with pytest.raises(ValueError):
        grid.add_zone("ICU", 5)
    with pytest.raises(ValueError):
        grid.add_zone("", 5)
    with pytest.raises(KeyError):
        grid.remove_zone("Nope")
    before = grid.snapshot()
    with pytest.raises(ValueError):
        grid.remove_zone("ICU")                       # occupied
    assert grid.snapshot() == before


# ------------------------------------------------------------------ admit / discharge
def test_admit_updates_zone_and_index(grid):
    grid.admit(9, "Ward")
    assert grid.zone_of(9) == "Ward" and grid.zone("Ward").occupants == frozenset({9}) and grid.patient_count == 4


@pytest.mark.parametrize("pid,zone,exc", [
    (9, "Nope", KeyError), (9, "ICU", ValueError),     # ICU is full (2/2)
    (1, "Ward", ValueError),                           # already admitted elsewhere
    (-1, "Ward", ValueError), ("x", "Ward", ValueError), (True, "Ward", ValueError),
])
def test_admit_failures_leave_state_unchanged(grid, pid, zone, exc):
    before = grid.snapshot()
    with pytest.raises(exc):
        grid.admit(pid, zone)
    assert grid.snapshot() == before and grid.patient_count == 3


def test_discharge_returns_zone_and_clears_index(grid):
    assert grid.discharge(3) == "ED"
    assert grid.zone_of(3) is None and grid.zone("ED").occupants == frozenset()


def test_discharge_unknown_patient(grid):
    with pytest.raises(ValueError):
        grid.discharge(77)


def test_discharging_last_patient_resets_alert(grid):
    grid.set_alert("ED", "CRITICAL")
    grid.discharge(3)
    assert grid.zone("ED").level == "NORMAL"


@pytest.mark.parametrize("pid", [77, "x", None, True, -1, 1.0])
def test_zone_of_unknown_or_invalid_is_none(grid, pid):
    assert grid.zone_of(pid) is None


# ------------------------------------------------------------------ transfer
def test_transfer_moves_patient_atomically(grid):
    grid.transfer(1, "Ward")
    assert grid.zone_of(1) == "Ward"
    assert grid.zone("ICU").occupants == frozenset({2})
    assert grid.zone("Ward").occupants == frozenset({1})
    assert grid.patient_count == 3


@pytest.mark.parametrize("pid,dest,exc", [
    (99, "Ward", ValueError),     # not admitted
    (1, "Nope", KeyError),        # unknown destination
    (1, "ICU", ValueError),       # same zone
])
def test_transfer_failures_change_nothing(grid, pid, dest, exc):
    before = grid.snapshot()
    with pytest.raises(exc):
        grid.transfer(pid, dest)
    assert grid.snapshot() == before


def test_transfer_to_full_zone_changes_nothing(grid):
    before = grid.snapshot()
    with pytest.raises(ValueError):
        grid.transfer(3, "ICU")           # ICU holds 2/2
    assert grid.snapshot() == before and grid.zone_of(3) == "ED"


def test_transfer_out_of_last_patient_resets_source_level(grid):
    grid.set_alert("ED", "WARNING")
    grid.transfer(3, "Ward")
    assert grid.zone("ED").level == "NORMAL"


# ------------------------------------------------------------------ alerts
def test_set_alert_and_zones_at_level(grid):
    grid.set_alert("ICU", "CRITICAL")
    grid.set_alert("ED", "WARNING")
    assert grid.zones_at_level("CRITICAL") == ("ICU",)
    assert grid.zones_at_level("WARNING") == ("ED",)
    assert grid.zones_at_level("NORMAL") == ("Ward",)


def test_set_alert_failures(grid):
    with pytest.raises(KeyError):
        grid.set_alert("Nope", "WARNING")
    with pytest.raises(ValueError):
        grid.set_alert("ICU", "RED")
    with pytest.raises(ValueError):
        grid.set_alert("Ward", "WARNING")            # empty zone
    with pytest.raises(ValueError):
        grid.zones_at_level("RED")
    assert grid.zone("ICU").level == "NORMAL"


def test_unknown_zone_lookup_raises_key_error(grid):
    with pytest.raises(KeyError):
        grid.zone("Nope")
    assert not grid.has_zone("Nope") and not grid.has_zone(["ICU"])


# ------------------------------------------------------------------ value semantics
def test_equality_is_abstract_and_unhashable(grid):
    other = SystemGrid({"ICU": 2, "ED": 3, "Ward": 4})
    assert grid != other
    other.admit(1, "ICU"); other.admit(2, "ICU"); other.admit(3, "ED")
    assert grid == other and grid is not other and grid != 5
    with pytest.raises(TypeError):
        hash(grid)


def test_repr_lists_zones_sorted(grid):
    text = repr(grid)
    assert text.startswith("SystemGrid(") and text.index("'ED'") < text.index("'ICU'") < text.index("'Ward'")


# ------------------------------------------------------------------ checkRep wiring (AST audit)
@pytest.mark.parametrize("fn", _public_methods("SystemGrid", system_grid_module), ids=lambda f: f.name)
def test_every_public_method_asserts_check_rep_first_and_last(fn):
    assert_check_rep_at_start_and_end(fn)


# ------------------------------------------------------------------ checkRep sensitivity (whitebox)
def _alias_zone(g):                 # same ZoneState object under two keys
    g._zones["Twin"] = g._zones["ED"]


CORRUPTIONS = {
    "RI-1 zones not a dict":            lambda g: setattr(g, "_zones", list(g._zones.items())),
    "RI-1 location not a dict":         lambda g: setattr(g, "_location", []),
    "RI-1 raw object as zone":          lambda g: g._zones.__setitem__("X", object()),
    "RI-2 key differs from zone name":  lambda g: g._zones.__setitem__("Renamed", g._zones.pop("ED")),
    "RI-3 aliased zone object":         _alias_zone,
    "RI-4 a zone breaks its own RI":    lambda g: g._zones["ICU"]._occupants.update({50, 51, 52}),
    "RI-5 index points to unknown zone":lambda g: g._location.__setitem__(1, "Ghost"),
    "RI-5 index says wrong zone":       lambda g: g._location.__setitem__(1, "ED"),
    "RI-5 occupant missing from index": lambda g: g._location.pop(1),
    "RI-5 stale index entry":           lambda g: g._location.__setitem__(40, "Ward"),
    "RI-5 patient in two zones":        lambda g: g._zones["ED"]._occupants.add(1),
}


@pytest.mark.parametrize("name", sorted(CORRUPTIONS))
def test_check_rep_detects_each_clause(grid, name):
    grid._check_rep()
    CORRUPTIONS[name](grid)
    with pytest.raises(AssertionError, match="representation invariant"):
        grid._check_rep()


@pytest.mark.parametrize("name", sorted(CORRUPTIONS))
def test_corrupted_rep_is_caught_by_the_next_public_call(grid, name):
    CORRUPTIONS[name](grid)
    with pytest.raises(AssertionError):
        grid.patient_count                           # noqa: B018


# ------------------------------------------------------------------ randomized model check
def test_random_operations_agree_with_a_simple_model():
    rng = random.Random(2026)
    names = ["ICU", "ED", "Ward"]
    caps = {"ICU": 2, "ED": 3, "Ward": 4}
    g = SystemGrid(caps)
    where: dict[int, str] = {}
    level = {n: "NORMAL" for n in names}
    for _ in range(600):
        op = rng.choice(["admit", "discharge", "transfer", "alert"])
        pid, zone = rng.randrange(0, 10), rng.choice(names)
        try:
            if op == "admit":
                g.admit(pid, zone)
                where[pid] = zone
            elif op == "discharge":
                z = g.discharge(pid)
                assert where.pop(pid) == z
                if not any(v == z for v in where.values()):
                    level[z] = "NORMAL"
            elif op == "transfer":
                src = where.get(pid)
                g.transfer(pid, zone)
                where[pid] = zone
                if src and not any(v == src for v in where.values()):
                    level[src] = "NORMAL"
            else:
                lv = rng.choice(ALERT_LEVELS)
                g.set_alert(zone, lv)
                level[zone] = lv
        except (ValueError, KeyError):
            pass
        assert {p: g.zone_of(p) for p in where} == where
        assert g.patient_count == len(where)
        for n in names:
            snap = g.zone(n)
            assert snap.occupants == frozenset(p for p, z in where.items() if z == n)
            assert snap.level == level[n] and snap.occupancy <= caps[n]
