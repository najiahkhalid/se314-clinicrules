# ADT construction and rep-exposure audit

Package `clinic_dsl/adt/` (tests: `clinic_dsl/tests/test_adt_*.py`).

| Type | Kind | Purpose |
|---|---|---|
| `ZoneState` | mutable ADT | one hospital zone (ICU, ED, Ward): capacity, occupants, alert level |
| `SystemGrid` | mutable ADT | all zones + which zone every patient is in |
| `ZoneSnapshot` | immutable value | point-in-time copy of a zone; the only way zone data leaves the ADT boundary |

`checkRep()` is spelled `_check_rep()` in Python (private, snake_case, like the rest of this repo). It returns `True`
or raises `AssertionError("representation invariant violated: RI-n ...")`, and every public method calls it as
`assert self._check_rep()` first and last. Like every `assert`, it is removed by `python -O`.

## ZoneState

**Abstraction function.** `AF(_name, _capacity, _occupants, _level)` = the hospital zone called `_name`, which can
hold at most `_capacity` patients, currently contains exactly the patients whose ids are in `_occupants`, and is at
alert level `_level`.

**Representation invariant.**
1. `_name` is a non-empty `str` equal to its own `.strip()`
2. `_capacity` is an `int` (not `bool`), `>= 1`
3. `_occupants` is a `set` of `int` ids (not `bool`), each `>= 0`
4. `len(_occupants) <= _capacity`
5. `_level in ("NORMAL", "WARNING", "CRITICAL")`
6. an empty zone is `"NORMAL"`

**Rep-exposure safety.** `_occupants` is the only mutable part. It is copied on the way in (`set(occupants)`), never
returned (`occupants()` returns a `frozenset` copy, `snapshot()` an immutable `ZoneSnapshot`), `copy.copy`/`deepcopy`
are overridden, attributes are private and exposed through read-only properties, `__hash__ = None`.

## SystemGrid

**Abstraction function.** `AF(_zones, _location)` = a hospital whose zones are the keys of `_zones`; zone `n` has the
capacity, level and occupants of `_zones[n]`; patient `p` is in the single zone `_location[p]`; a patient missing from
`_location` is not admitted anywhere.

**Representation invariant.**
1. `_zones: dict[str, ZoneState]`, `_location: dict[int, str]`
2. `_zones[k].name == k` for every key
3. no `ZoneState` object appears under two keys (no aliasing)
4. every zone satisfies its own RI (`zone._check_rep()`)
5. `_location` is exactly the inverse of the occupants (so a patient is in at most one zone)

**Rep-exposure safety.** The mutable `ZoneState` objects are created inside the grid and never returned (`zone()` and
`snapshot()` give `ZoneSnapshot` values; the others give `str`/`int`/`tuple` of immutables). The constructor reads a
`name -> capacity` mapping but does not keep it. Copies are overridden. Because clients can never hold a `ZoneState`,
they cannot admit/discharge behind the grid's back and break clause 5.

## Rep-exposure audit (whitebox tests, `test_adt_rep_exposure.py`)

| Channel | Attack | Test |
|---|---|---|
| constructor / mutator **arguments** | keep a handle on the list/set/dict passed in, mutate it later | `test_zone_constructor_does_not_alias_its_argument`, `test_grid_constructor_does_not_alias_its_mapping` |
| **return values** | identity check of everything reachable from every public method's result against every mutable rep object, plus "only immutable types returned" | `test_*_return_values_never_expose_the_rep` (parametrised over *every* public member) |
| **attributes** | assign to properties / public fields | `test_zone_properties_are_read_only`, `test_rep_fields_are_not_public_attributes` |
| **copying** | `copy.copy` shares the inner set/dict | `test_copies_share_no_mutable_state_with_the_original` |
| **meta** | is the audit itself able to fail? | `test_audit_detects_a_deliberately_leaky_adt` (a leaky subclass must be flagged *and* caught by `checkRep`); `test_audit_tables_cover_every_public_member` (a new method cannot escape the audit) |

Other evidence in `test_adt_zone_state.py` / `test_adt_system_grid.py`:
* AST audit: every public method's first statement and last statement before `return` is `assert self._check_rep()`.
* `checkRep` sensitivity: every RI clause is broken on purpose (whitebox) and must be reported.
* failed operations leave the abstract value unchanged (atomic `transfer`, `admit`, ...).
* 500/600-step seeded random sequences compared with a trivial model.

## Honest limitations
* Python has no real encapsulation: `zone._occupants` is reachable by anyone who ignores the underscore convention.
  The audit proves that the **public API** cannot be used to modify the rep, and `checkRep` detects the damage if the
  convention is broken.
* The ADTs are not thread-safe (they are not wired into `live/`). Confine to one thread or add an external lock.
* `checkRep` is O(size) per call; fine for tests and the demo, disable with `python -O` in production.
