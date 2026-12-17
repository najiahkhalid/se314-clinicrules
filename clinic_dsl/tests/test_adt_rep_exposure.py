"""Rep-exposure audit of ``ZoneState`` and ``SystemGrid`` (whitebox: the tests look at the private rep).

Goal: show that *no client can modify the internal state from outside the ADT boundary*.  A client can only
touch the rep through four channels, and each one is attacked below:

    channel 1  constructor / mutator ARGUMENTS   -> client keeps a handle on what it passed in
    channel 2  RETURN VALUES of public methods   -> client mutates what it got back
    channel 3  PUBLIC ATTRIBUTES / properties    -> client assigns to them
    channel 4  copying (copy.copy / deepcopy)    -> two objects silently share one rep

Testing strategy (partitions):
    ADT:       ZoneState | SystemGrid
    channel:   argument | return value | attribute | copy
    attack:    mutate the handle, then compare the abstract value and the private rep with a reference
    audit:     identity check (``is``) of every reachable returned object against every mutable rep object,
               plus a type check that everything returned is immutable
    meta:      the audit itself is validated on a deliberately leaky subclass (it must fail there), and the audit
               table must cover every public member (so a new method cannot escape the audit)
"""
from __future__ import annotations

import copy
import dataclasses

import pytest

from clinic_dsl.adt import SystemGrid, ZoneSnapshot, ZoneState

IMMUTABLE_LEAVES = (str, int, bool, type(None), tuple, frozenset, ZoneSnapshot)


# ---------------------------------------------------------------- whitebox helpers
def mutable_rep_objects(adt) -> list:
    """Every *mutable* object that makes up the private representation (whitebox knowledge)."""
    if isinstance(adt, ZoneState):
        return [adt._occupants]
    found = [adt._zones, adt._location]
    for zone in adt._zones.values():
        found += [zone, *mutable_rep_objects(zone)]
    return found


def reachable(value):
    """Yield ``value`` and every object reachable from it through tuples, sets, dicts and dataclass fields."""
    stack = [value]
    while stack:
        obj = stack.pop()
        yield obj
        if isinstance(obj, (tuple, list, set, frozenset)):
            stack.extend(obj)
        elif isinstance(obj, dict):
            stack.extend(obj.keys()); stack.extend(obj.values())
        elif dataclasses.is_dataclass(obj) and not isinstance(obj, type):
            stack.extend(getattr(obj, f.name) for f in dataclasses.fields(obj))


def leaks(adt, returned) -> list[str]:
    """Reasons why ``returned`` exposes the rep of ``adt`` (empty list = safe)."""
    rep_ids = {id(o) for o in mutable_rep_objects(adt)}
    problems = []
    for obj in reachable(returned):
        if id(obj) in rep_ids:
            problems.append(f"returns a live rep object of type {type(obj).__name__}")
        elif not isinstance(obj, IMMUTABLE_LEAVES):
            problems.append(f"returns a value of mutable/unknown type {type(obj).__name__}")
    return problems


def public_members(cls) -> set[str]:
    return {n for n in dir(cls) if not n.startswith("_")}


# ---------------------------------------------------------------- fixtures
@pytest.fixture
def zone() -> ZoneState:
    return ZoneState("ICU", 4, [1, 2, 3], "WARNING")


@pytest.fixture
def grid() -> SystemGrid:
    g = SystemGrid({"ICU": 3, "ED": 3, "Ward": 4})
    for pid, z in [(1, "ICU"), (2, "ICU"), (3, "ED")]:
        g.admit(pid, z)
    g.set_alert("ICU", "CRITICAL")
    return g


#: Every public member of each ADT -> how the audit calls it.  (Mutators that return values are included.)
ZONE_CALLS = {
    "name": lambda z: z.name, "capacity": lambda z: z.capacity, "level": lambda z: z.level,
    "occupancy": lambda z: z.occupancy, "occupants": lambda z: z.occupants(),
    "has_patient": lambda z: z.has_patient(1), "is_full": lambda z: z.is_full(),
    "is_empty": lambda z: z.is_empty(), "snapshot": lambda z: z.snapshot(),
    "admit": lambda z: z.admit(4), "discharge": lambda z: z.discharge(1),
    "set_level": lambda z: z.set_level("CRITICAL"),
}
GRID_CALLS = {
    "patient_count": lambda g: g.patient_count, "has_zone": lambda g: g.has_zone("ICU"),
    "zone_names": lambda g: g.zone_names(), "zone": lambda g: g.zone("ICU"), "snapshot": lambda g: g.snapshot(),
    "zone_of": lambda g: g.zone_of(1), "zones_at_level": lambda g: g.zones_at_level("CRITICAL"),
    "add_zone": lambda g: g.add_zone("Lab", 2), "remove_zone": lambda g: g.remove_zone("Ward"),
    "admit": lambda g: g.admit(9, "Ward"), "discharge": lambda g: g.discharge(1),
    "transfer": lambda g: g.transfer(1, "Ward"), "set_alert": lambda g: g.set_alert("ED", "WARNING"),
}


# ---------------------------------------------------------------- meta: the audit covers every public member
def test_audit_tables_cover_every_public_member():
    assert set(ZONE_CALLS) == public_members(ZoneState)
    assert set(GRID_CALLS) == public_members(SystemGrid)


def test_audit_detects_a_deliberately_leaky_adt():
    """Mutation test of the audit: if the rep leaked, ``leaks`` must say so and checkRep must catch the damage."""
    class LeakyZone(ZoneState):
        def occupants(self):                      # BUG on purpose: returns the live set
            return self._occupants

    z = LeakyZone("ICU", 2, [1])
    assert leaks(z, z.occupants()) and "live rep object" in leaks(z, z.occupants())[0]
    z.occupants().update({7, 8, 9})               # the client reaches in and overfills the zone...
    with pytest.raises(AssertionError, match="RI-4"):
        z.occupancy                               # noqa: B018   ...and checkRep catches it at the next call


# ---------------------------------------------------------------- channel 2: return values
@pytest.mark.parametrize("member", sorted(ZONE_CALLS))
def test_zone_state_return_values_never_expose_the_rep(zone, member):
    assert leaks(zone, ZONE_CALLS[member](zone)) == []


@pytest.mark.parametrize("member", sorted(GRID_CALLS))
def test_system_grid_return_values_never_expose_the_rep(grid, member):
    assert leaks(grid, GRID_CALLS[member](grid)) == []


def test_grid_never_hands_out_a_zone_state(grid):
    handed_out = [grid.zone("ICU"), *grid.snapshot()]
    assert not any(isinstance(h, ZoneState) for h in handed_out)
    assert all(isinstance(h, ZoneSnapshot) for h in handed_out)


def test_mutating_returned_collections_is_impossible_or_harmless(zone, grid):
    before_z, before_g = zone.snapshot(), grid.snapshot()
    with pytest.raises(AttributeError):
        zone.occupants().add(99)                          # frozenset has no add
    with pytest.raises(AttributeError):
        zone.snapshot().occupants.add(99)
    with pytest.raises(TypeError):
        grid.zone_names()[0] = "Hacked"                   # tuple item assignment
    with pytest.raises(TypeError):
        grid.snapshot()[0] = None
    with pytest.raises(dataclasses.FrozenInstanceError):
        grid.zone("ICU").level = "NORMAL"
    with pytest.raises(dataclasses.FrozenInstanceError):
        grid.zone("ICU").occupants = frozenset()
    # a *copy* made from the result is the client's own object: changing it must not reach the ADT
    mine = set(zone.occupants()); mine.add(99); mine.clear()
    assert zone.snapshot() == before_z and grid.snapshot() == before_g
    zone._check_rep(); grid._check_rep()


def test_snapshots_are_values_not_live_views(zone, grid):
    zs, gs = zone.snapshot(), grid.zone("ICU")
    zone.admit(4)
    zone.set_level("NORMAL")
    grid.transfer(1, "Ward")
    grid.set_alert("ICU", "NORMAL")
    assert zs.occupants == frozenset({1, 2, 3}) and zs.level == "WARNING"
    assert gs.occupants == frozenset({1, 2}) and gs.level == "CRITICAL"


def test_repeated_calls_return_independent_objects(zone, grid):
    assert zone.occupants() is not zone._occupants and zone.snapshot() is not zone.snapshot()
    assert grid.snapshot() is not grid.snapshot() and grid.zone("ICU") is not grid.zone("ICU")
    assert leaks(zone, zone.occupants()) == []


# ---------------------------------------------------------------- channel 1: arguments
@pytest.mark.parametrize("make_input", [list, set, tuple, lambda xs: (x for x in xs), frozenset],
                         ids=["list", "set", "tuple", "generator", "frozenset"])
def test_zone_constructor_does_not_alias_its_argument(make_input):
    source = [1, 2]
    arg = make_input(source)
    z = ZoneState("ICU", 5, arg)
    if isinstance(arg, list):                           # the client keeps mutating "its" collection
        arg.append(99); arg.clear()
    elif isinstance(arg, set):
        arg.add(99); arg.clear()
    assert z.occupants() == frozenset({1, 2})
    assert z._occupants is not arg
    z._check_rep()


def test_grid_constructor_does_not_alias_its_mapping():
    caps = {"ICU": 2}
    g = SystemGrid(caps)
    caps["ED"] = 9
    caps["ICU"] = 100
    caps.clear()
    assert g.zone_names() == ("ICU",) and g.zone("ICU").capacity == 2
    assert all(zone._capacity == 2 for zone in g._zones.values())
    g._check_rep()


def test_mutator_arguments_are_not_retained(zone):
    pid = 4
    zone.admit(pid)
    pid += 1                                           # ints are immutable: rebinding cannot change the rep
    assert zone.occupants() == frozenset({1, 2, 3, 4})


def test_grid_does_not_keep_the_zone_names_it_was_given(grid):
    name = "Lab"
    grid.add_zone(name, 1)
    name = "Changed"
    assert grid.has_zone("Lab") and not grid.has_zone("Changed")


# ---------------------------------------------------------------- channel 3: attributes
@pytest.mark.parametrize("attr", ["name", "capacity", "level", "occupancy"])
def test_zone_properties_are_read_only(zone, attr):
    with pytest.raises(AttributeError):
        setattr(zone, attr, 1)


def test_grid_properties_are_read_only(grid):
    with pytest.raises(AttributeError):
        grid.patient_count = 0


def test_rep_fields_are_not_public_attributes(zone, grid):
    assert not [n for n in vars(zone) if not n.startswith("_")]
    assert not [n for n in vars(grid) if not n.startswith("_")]


def test_unhashable_so_a_mutable_adt_cannot_be_a_dict_key_or_set_member(zone, grid):
    for adt in (zone, grid):
        with pytest.raises(TypeError):
            {adt: 1}                                   # noqa: B018


# ---------------------------------------------------------------- channel 4: copying
def test_copies_share_no_mutable_state_with_the_original(zone, grid):
    for original in (zone, grid):
        for clone in (copy.copy(original), copy.deepcopy(original)):
            assert clone == original and clone is not original
            original_ids = {id(o) for o in mutable_rep_objects(original)}
            assert not original_ids & {id(o) for o in mutable_rep_objects(clone)}
            clone._check_rep()


def test_mutating_a_copy_does_not_touch_the_original(zone, grid):
    zc, gc = copy.copy(zone), copy.copy(grid)
    zc.admit(4); zc.set_level("CRITICAL")
    gc.admit(8, "Ward"); gc.transfer(1, "Ward"); gc.set_alert("ED", "WARNING")
    assert zone.occupants() == frozenset({1, 2, 3}) and zone.level == "WARNING"
    assert grid.zone_of(1) == "ICU" and grid.zone_of(8) is None and grid.zone("ED").level == "NORMAL"
    for adt in (zone, grid, zc, gc):
        adt._check_rep()


def test_two_objects_built_from_the_same_input_have_separate_reps():
    shared = {1, 2}
    a, b = ZoneState("ICU", 5, shared), ZoneState("ICU", 5, shared)
    assert a._occupants is not b._occupants and a._occupants is not shared
    a.admit(3)
    assert b.occupants() == frozenset({1, 2})
    caps = {"ICU": 2}
    g1, g2 = SystemGrid(caps), SystemGrid(caps)
    assert g1._zones["ICU"] is not g2._zones["ICU"]
    g1.admit(1, "ICU")
    assert g2.patient_count == 0


# ---------------------------------------------------------------- end-to-end: nothing outside can break the RI
def test_attack_script_cannot_break_the_invariant_through_the_public_api(grid):
    """Everything a client can legally obtain is attacked; afterwards checkRep must still hold."""
    loot = [grid.zone("ICU"), grid.snapshot(), grid.zone_names(), grid.zone_of(1), grid.zones_at_level("CRITICAL")]
    for item in loot:
        for obj in reachable(item):
            for attack in (lambda o: o.add(1), lambda o: o.append(1), lambda o: o.clear(),
                           lambda o: o.update({1}), lambda o: o.pop(), lambda o: setattr(o, "level", "NORMAL"),
                           lambda o: setattr(o, "_occupants", set())):
                try:
                    attack(obj)
                except (AttributeError, TypeError, KeyError, dataclasses.FrozenInstanceError):
                    pass
    grid._check_rep()
    assert grid.patient_count == 3 and grid.zone("ICU").level == "CRITICAL"
