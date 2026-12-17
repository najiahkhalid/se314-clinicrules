"""``ZoneState``: the mutable state of one hospital zone, and ``ZoneSnapshot``, its immutable copy.

6.102 mapping: reading 08 (Abstract Data Types: abstraction function, representation invariant, rep
exposure), reading 13 (assertions / defensive programming: ``checkRep``).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from ._rep import require_rep

#: Alert levels of a zone, from calm to worst.
ALERT_LEVELS: tuple[str, ...] = ("NORMAL", "WARNING", "CRITICAL")


def _is_patient_id(value: object) -> bool:
    """True for a valid patient id: a non-negative ``int`` (``bool`` is rejected on purpose)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _check_name(name: object) -> None:
    if not isinstance(name, str) or not name or name != name.strip():
        raise ValueError(f"zone name must be a non-empty string without surrounding spaces, got {name!r}")


def _check_capacity(capacity: object) -> None:
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1:
        raise ValueError(f"capacity must be an int >= 1, got {capacity!r}")


def _check_level(level: object) -> None:
    if level not in ALERT_LEVELS:
        raise ValueError(f"alert level must be one of {ALERT_LEVELS}, got {level!r}")


def _check_patient(patient_id: object) -> None:
    if not _is_patient_id(patient_id):
        raise ValueError(f"patient id must be an int >= 0, got {patient_id!r}")


@dataclass(frozen=True)
class ZoneSnapshot:
    """Immutable, point-in-time copy of a :class:`ZoneState` (a *value*, not a live view).

    Abstraction function:
        ``AF(name, capacity, level, occupants)`` = "zone ``name``, which holds at most ``capacity`` patients,
        was at alert level ``level`` and contained exactly the patients ``occupants`` at the moment the
        snapshot was taken".
    Representation invariant:
        ``name`` is a non-empty, trimmed ``str``; ``capacity`` is an ``int >= 1``; ``level`` is in
        :data:`ALERT_LEVELS`; ``occupants`` is a ``frozenset`` of ids ``>= 0`` with ``len <= capacity``;
        an empty zone has level ``"NORMAL"``.
    Rep exposure:
        none possible: every field is an immutable value (``frozenset`` is copied on construction).
        Being immutable it validates the RI once, in ``__post_init__``, instead of via ``checkRep``.
    """

    name: str
    capacity: int
    level: str
    occupants: frozenset[int]

    def __post_init__(self) -> None:
        """Copy ``occupants`` into a ``frozenset`` and validate the invariant.

        Requires: nothing.
        Ensures: the representation invariant above holds, and ``occupants`` is owned by this object.
        Raises:
            ValueError: if any clause of the invariant does not hold.
        """
        _check_name(self.name)
        _check_capacity(self.capacity)
        _check_level(self.level)
        occupants = frozenset(self.occupants)
        if not all(_is_patient_id(p) for p in occupants):
            raise ValueError("occupants must be ints >= 0")
        if len(occupants) > self.capacity:
            raise ValueError("more occupants than capacity")
        if not occupants and self.level != "NORMAL":
            raise ValueError("an empty zone must be NORMAL")
        object.__setattr__(self, "occupants", occupants)

    @property
    def occupancy(self) -> int:
        """Number of patients in the zone.

        Requires: nothing.
        Ensures: ``result == len(occupants)``.
        """
        return len(self.occupants)

    @property
    def is_full(self) -> bool:
        """Whether no further patient fits.

        Requires: nothing.
        Ensures: ``result == (occupancy == capacity)``.
        """
        return len(self.occupants) == self.capacity


class ZoneState:
    """Mutable state of one hospital zone.

    Abstraction function:
        ``AF(_name, _capacity, _occupants, _level)`` = "the hospital zone called ``_name``, which can hold at
        most ``_capacity`` patients, currently contains exactly the patients whose ids are in ``_occupants``
        and is at alert level ``_level``".

    Representation invariant (every clause is verified by :meth:`_check_rep`):
        1. ``_name`` is a ``str``, non-empty and equal to its own ``.strip()``.
        2. ``_capacity`` is an ``int`` (not ``bool``) and ``>= 1``.
        3. ``_occupants`` is a ``set`` whose elements are all ``int`` (not ``bool``) and ``>= 0``.
        4. ``len(_occupants) <= _capacity``.
        5. ``_level`` is one of :data:`ALERT_LEVELS`.
        6. an empty zone is ``"NORMAL"`` (there is nobody to raise an alert about).

    Safety from rep exposure:
        * ``_name``, ``_capacity``, ``_level`` are immutable (``str`` / ``int``); returning them is safe.
        * ``_occupants`` is the only mutable part: it is built as a *copy* of the constructor argument
          (``set(occupants)``), never returned (``occupants()`` returns a ``frozenset`` copy), and never stored
          in a snapshot (``snapshot()`` builds a new ``frozenset``).
        * All attributes are underscore-private and exposed read-only through properties.
        * ``copy.copy`` / ``copy.deepcopy`` are overridden (``__copy__`` / ``__deepcopy__``) so a copy never
          shares ``_occupants`` with the original.
        * The class is mutable, so ``__hash__`` is ``None`` (instances cannot be dict keys / set members).

    Not thread-safe: confine an instance to one thread or guard it with an external lock.
    ``checkRep`` costs O(occupants); like all ``assert`` statements it is removed under ``python -O``.
    """

    def __init__(self, name: str, capacity: int, occupants: Iterable[int] = (), level: str = "NORMAL") -> None:
        """Create a zone.

        Requires: ``name`` non-empty and trimmed; ``capacity >= 1``; ``occupants`` an iterable of distinct-or-repeated
            ids ``>= 0`` with at most ``capacity`` distinct values; ``level`` in :data:`ALERT_LEVELS`, and
            ``"NORMAL"`` if ``occupants`` is empty.
        Ensures: the zone has exactly those occupants (the argument is copied, never aliased).
        Args:
            name: zone name, e.g. ``"ICU"``.
            capacity: maximum number of patients.
            occupants: ids of the patients initially present.
            level: initial alert level.
        Raises:
            ValueError: if the requirement is not met.
        """
        _check_name(name)
        _check_capacity(capacity)
        _check_level(level)
        members = set(occupants)                 # defensive copy: the caller keeps no handle on our rep
        if not all(_is_patient_id(p) for p in members):
            raise ValueError("occupants must be ints >= 0")
        if len(members) > capacity:
            raise ValueError(f"{len(members)} occupants exceed capacity {capacity}")
        if not members and level != "NORMAL":
            raise ValueError("an empty zone must be NORMAL")
        self._name = name
        self._capacity = capacity
        self._occupants = members
        self._level = level
        assert self._check_rep()

    # ---- observers ---------------------------------------------------------------------------------------

    @property
    def name(self) -> str:
        """Zone name.

        Requires: nothing.
        Ensures: returns the name given at construction (never changes).
        """
        assert self._check_rep()
        result = self._name
        assert self._check_rep()
        return result

    @property
    def capacity(self) -> int:
        """Maximum number of patients.

        Requires: nothing.
        Ensures: returns the capacity given at construction (never changes).
        """
        assert self._check_rep()
        result = self._capacity
        assert self._check_rep()
        return result

    @property
    def level(self) -> str:
        """Current alert level.

        Requires: nothing.
        Ensures: ``result`` is in :data:`ALERT_LEVELS`.
        """
        assert self._check_rep()
        result = self._level
        assert self._check_rep()
        return result

    @property
    def occupancy(self) -> int:
        """Number of patients currently in the zone.

        Requires: nothing.
        Ensures: ``0 <= result <= capacity``.
        """
        assert self._check_rep()
        result = len(self._occupants)
        assert self._check_rep()
        return result

    def occupants(self) -> frozenset[int]:
        """Ids of the patients currently in the zone.

        Requires: nothing.
        Ensures: the result is an immutable *copy*; later changes to the zone do not affect it.
        Returns:
            a ``frozenset`` of patient ids.
        """
        assert self._check_rep()
        result = frozenset(self._occupants)
        assert self._check_rep()
        return result

    def has_patient(self, patient_id: int) -> bool:
        """Whether a patient is in the zone.

        Requires: nothing.
        Ensures: ``result`` is ``True`` iff ``patient_id`` is one of the occupants (any non-id value gives ``False``).
        Args:
            patient_id: id to look for.
        Returns:
            membership as a ``bool``.
        """
        assert self._check_rep()
        result = _is_patient_id(patient_id) and patient_id in self._occupants
        assert self._check_rep()
        return result

    def is_full(self) -> bool:
        """Whether the zone is at capacity.

        Requires: nothing.
        Ensures: ``result == (occupancy == capacity)``.
        Returns:
            ``True`` if no further patient can be admitted.
        """
        assert self._check_rep()
        result = len(self._occupants) == self._capacity
        assert self._check_rep()
        return result

    def is_empty(self) -> bool:
        """Whether the zone has no patients.

        Requires: nothing.
        Ensures: ``result == (occupancy == 0)``.
        Returns:
            ``True`` if nobody is in the zone.
        """
        assert self._check_rep()
        result = not self._occupants
        assert self._check_rep()
        return result

    def snapshot(self) -> ZoneSnapshot:
        """Take an immutable point-in-time copy of the zone.

        Requires: nothing.
        Ensures: the snapshot equals the current abstract value and shares no mutable object with the zone.
        Returns:
            a :class:`ZoneSnapshot`.
        """
        assert self._check_rep()
        result = ZoneSnapshot(self._name, self._capacity, self._level, frozenset(self._occupants))
        assert self._check_rep()
        return result

    # ---- mutators ----------------------------------------------------------------------------------------

    def admit(self, patient_id: int) -> None:
        """Admit a patient.

        Requires: ``patient_id`` is an ``int >= 0``, not already present, and the zone is not full.
        Ensures: ``patient_id`` is an occupant; occupancy grew by one; the alert level is unchanged.
        Args:
            patient_id: id of the patient to admit.
        Raises:
            ValueError: if the id is invalid, the patient is already here, or the zone is full (state unchanged).
        """
        assert self._check_rep()
        _check_patient(patient_id)
        if patient_id in self._occupants:
            raise ValueError(f"patient {patient_id} is already in zone {self._name}")
        if len(self._occupants) >= self._capacity:
            raise ValueError(f"zone {self._name} is full ({self._capacity})")
        self._occupants.add(patient_id)
        assert self._check_rep()

    def discharge(self, patient_id: int) -> None:
        """Remove a patient from the zone.

        Requires: ``patient_id`` is currently an occupant.
        Ensures: ``patient_id`` is no longer an occupant; if the zone became empty its level is ``"NORMAL"``.
        Args:
            patient_id: id of the patient to remove.
        Raises:
            ValueError: if the patient is not in the zone (state unchanged).
        """
        assert self._check_rep()
        if not _is_patient_id(patient_id) or patient_id not in self._occupants:
            raise ValueError(f"patient {patient_id!r} is not in zone {self._name}")
        self._occupants.remove(patient_id)
        if not self._occupants:
            self._level = "NORMAL"
        assert self._check_rep()

    def set_level(self, level: str) -> None:
        """Change the alert level.

        Requires: ``level`` in :data:`ALERT_LEVELS`; ``level == "NORMAL"`` or the zone is not empty.
        Ensures: ``self.level == level``; occupants unchanged.
        Args:
            level: the new alert level.
        Raises:
            ValueError: if ``level`` is unknown or an empty zone is given a non-NORMAL level (state unchanged).
        """
        assert self._check_rep()
        _check_level(level)
        if level != "NORMAL" and not self._occupants:
            raise ValueError(f"empty zone {self._name} cannot be {level}")
        self._level = level
        assert self._check_rep()

    # ---- value semantics ---------------------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Abstract equality: same name, capacity, level and occupants.

        Requires: nothing.
        Ensures: ``result`` is ``True`` iff ``other`` is a ``ZoneState`` with the same abstract value.
        Returns:
            equality as a ``bool`` (``NotImplemented`` for other types).
        """
        assert self._check_rep()
        if not isinstance(other, ZoneState):
            return NotImplemented
        result = (self._name, self._capacity, self._level, self._occupants) == \
                 (other._name, other._capacity, other._level, other._occupants)
        assert self._check_rep()
        return result

    __hash__ = None  # type: ignore[assignment]  # mutable => unhashable

    def __repr__(self) -> str:
        """Readable form, e.g. ``ZoneState('ICU', 4, occupants=[1, 2], level='WARNING')``.

        Requires: nothing.
        Ensures: occupants are listed in sorted order (deterministic).
        Returns:
            the text.
        """
        assert self._check_rep()
        result = (f"ZoneState({self._name!r}, {self._capacity}, occupants={sorted(self._occupants)}, "
                  f"level={self._level!r})")
        assert self._check_rep()
        return result

    def __copy__(self) -> "ZoneState":
        """Independent copy (the default shallow copy would *share* ``_occupants`` between two objects).

        Requires: nothing.
        Ensures: an equal zone that shares no mutable object with ``self``.
        Returns:
            the new zone.
        """
        assert self._check_rep()
        result = ZoneState(self._name, self._capacity, self._occupants, self._level)
        assert self._check_rep()
        return result

    def __deepcopy__(self, memo: dict) -> "ZoneState":
        """Same as :meth:`__copy__` (the rep holds only immutable leaves besides the set).

        Requires: nothing.
        Ensures: an equal zone that shares no mutable object with ``self``.
        Returns:
            the new zone.
        """
        return self.__copy__()

    # ---- checkRep ----------------------------------------------------------------------------------------

    def _check_rep(self) -> bool:
        """``checkRep()``: verify every clause of the representation invariant.

        Raises:
            AssertionError: naming the violated clause.
        """
        require_rep(isinstance(self._name, str) and self._name != "" and self._name == self._name.strip(),
                    "RI-1 name must be a non-empty trimmed str")
        require_rep(isinstance(self._capacity, int) and not isinstance(self._capacity, bool) and self._capacity >= 1,
                    "RI-2 capacity must be an int >= 1")
        require_rep(type(self._occupants) is set, "RI-3 occupants must be a set")
        require_rep(all(_is_patient_id(p) for p in self._occupants), "RI-3 occupants must be ints >= 0")
        require_rep(len(self._occupants) <= self._capacity, "RI-4 occupants must not exceed capacity")
        require_rep(self._level in ALERT_LEVELS, "RI-5 level must be a known alert level")
        require_rep(bool(self._occupants) or self._level == "NORMAL", "RI-6 an empty zone must be NORMAL")
        return True
