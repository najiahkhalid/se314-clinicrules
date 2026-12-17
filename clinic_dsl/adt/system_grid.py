"""``SystemGrid``: every zone of the hospital and the location of every patient."""
from __future__ import annotations

from typing import Mapping

from ._rep import require_rep
from .zone_state import ALERT_LEVELS, ZoneSnapshot, ZoneState, _check_level, _check_name, _check_patient, _is_patient_id


class SystemGrid:
    """The monitoring grid: a set of named zones, each holding patients, with a patient -> zone index.

    Abstraction function:
        ``AF(_zones, _location)`` = "a hospital whose zones are ``{z.name for z in _zones.values()}``; zone
        ``n`` has the capacity, alert level and occupants of ``_zones[n]``; every patient ``p`` is in the single
        zone ``_location[p]``, and a patient absent from ``_location`` is not admitted anywhere".

    Representation invariant (every clause is verified by :meth:`_check_rep`):
        1. ``_zones`` is a ``dict`` ``str -> ZoneState`` and ``_location`` a ``dict`` ``int -> str``.
        2. Key/name agreement: ``_zones[k].name == k`` for every key ``k``.
        3. No aliasing: no two keys map to the *same* ``ZoneState`` object.
        4. Every zone satisfies its own RI (``zone._check_rep()``).
        5. ``_location`` is exactly the inverse of the occupants: ``_location[p] == n`` iff ``p`` is in
           ``_zones[n]``'s occupants. Together with the dict type this means **a patient is in at most one zone**.

    Safety from rep exposure:
        * ``_zones`` holds *mutable* ``ZoneState`` objects. They are created inside this class (``add_zone``
          builds them; the constructor argument is only a ``name -> capacity`` mapping that is read, not stored)
          and **never** returned: :meth:`zone` and :meth:`snapshot` hand out :class:`ZoneSnapshot` values.
        * ``_location`` maps immutable keys to immutable values and is never returned; :meth:`zone_of`
          returns a single ``str`` / ``None``.
        * Collections that leave the ADT (:meth:`zone_names`, :meth:`zones_at_level`, :meth:`snapshot`) are new
          ``tuple`` objects of immutable elements.
        * ``copy.copy`` / ``copy.deepcopy`` are overridden so a copy never shares ``_zones`` / ``_location``.
        * Zone mutation is only reachable through grid methods, so clause 5 cannot be broken from outside:
          clients never hold a ``ZoneState`` that they could ``admit`` into behind the grid's back.

    Not thread-safe (see :class:`ZoneState`). ``checkRep`` costs O(zones + patients).
    """

    def __init__(self, capacities: Mapping[str, int] | None = None) -> None:
        """Create a grid.

        Requires: every key of ``capacities`` is a valid zone name, every value an ``int >= 1``.
        Ensures: one empty ``NORMAL`` zone per entry; the mapping is read, not retained.
        Args:
            capacities: zone name -> capacity (``None`` = no zones).
        Raises:
            ValueError: if a name or capacity is invalid.
        """
        self._zones: dict[str, ZoneState] = {}
        self._location: dict[int, str] = {}
        for name, capacity in dict(capacities or {}).items():   # dict(...) = defensive copy before iterating
            _check_name(name)
            self._zones[name] = ZoneState(name, capacity)
        assert self._check_rep()

    # ---- observers ---------------------------------------------------------------------------------------

    @property
    def patient_count(self) -> int:
        """Number of admitted patients across all zones.

        Requires: nothing.
        Ensures: ``result`` equals the sum of the zones' occupancies.
        """
        assert self._check_rep()
        result = len(self._location)
        assert self._check_rep()
        return result

    def has_zone(self, name: str) -> bool:
        """Whether a zone exists.

        Requires: nothing.
        Ensures: ``result`` is ``True`` iff a zone called ``name`` is in the grid.
        Args:
            name: zone name.
        Returns:
            membership as a ``bool``.
        """
        assert self._check_rep()
        result = isinstance(name, str) and name in self._zones
        assert self._check_rep()
        return result

    def zone_names(self) -> tuple[str, ...]:
        """Names of all zones.

        Requires: nothing.
        Ensures: sorted, a fresh tuple.
        Returns:
            the zone names.
        """
        assert self._check_rep()
        result = tuple(sorted(self._zones))
        assert self._check_rep()
        return result

    def zone(self, name: str) -> ZoneSnapshot:
        """Immutable copy of one zone's current state.

        Requires: the zone exists.
        Ensures: the result is a value; later grid changes do not alter it.
        Args:
            name: zone name.
        Returns:
            a :class:`ZoneSnapshot`.
        Raises:
            KeyError: if there is no such zone.
        """
        assert self._check_rep()
        if not self.has_zone(name):
            raise KeyError(f"unknown zone {name!r}")
        result = self._zones[name].snapshot()
        assert self._check_rep()
        return result

    def snapshot(self) -> tuple[ZoneSnapshot, ...]:
        """Immutable copy of the whole grid, ordered by zone name.

        Requires: nothing.
        Ensures: a fresh tuple of snapshots.
        Returns:
            one :class:`ZoneSnapshot` per zone.
        """
        assert self._check_rep()
        result = tuple(self._zones[n].snapshot() for n in sorted(self._zones))
        assert self._check_rep()
        return result

    def zone_of(self, patient_id: int) -> str | None:
        """Zone in which a patient currently is.

        Requires: nothing.
        Ensures: the zone name, or ``None`` if the patient is not admitted (also for invalid ids).
        Args:
            patient_id: patient id.
        Returns:
            the zone name or ``None``.
        """
        assert self._check_rep()
        result = self._location.get(patient_id) if _is_patient_id(patient_id) else None
        assert self._check_rep()
        return result

    def zones_at_level(self, level: str) -> tuple[str, ...]:
        """Names of the zones currently at an alert level.

        Requires: ``level`` in :data:`ALERT_LEVELS`.
        Ensures: sorted, a fresh tuple.
        Args:
            level: alert level to look for.
        Returns:
            matching zone names.
        Raises:
            ValueError: if ``level`` is unknown.
        """
        assert self._check_rep()
        _check_level(level)
        result = tuple(sorted(n for n, z in self._zones.items() if z._level == level))
        assert self._check_rep()
        return result

    # ---- mutators ----------------------------------------------------------------------------------------

    def add_zone(self, name: str, capacity: int) -> None:
        """Add an empty zone.

        Requires: ``name`` valid and not yet used; ``capacity >= 1``.
        Ensures: the grid has the new empty ``NORMAL`` zone; other zones unchanged.
        Args:
            name: new zone name.
            capacity: its capacity.
        Raises:
            ValueError: if the name/capacity is invalid or the zone exists (state unchanged).
        """
        assert self._check_rep()
        _check_name(name)
        if name in self._zones:
            raise ValueError(f"zone {name!r} already exists")
        self._zones[name] = ZoneState(name, capacity)
        assert self._check_rep()

    def remove_zone(self, name: str) -> None:
        """Remove an empty zone.

        Requires: the zone exists and has no patients.
        Ensures: the zone is gone.
        Args:
            name: zone to remove.
        Raises:
            KeyError: if there is no such zone.
            ValueError: if the zone still holds patients (state unchanged).
        """
        assert self._check_rep()
        if not self.has_zone(name):
            raise KeyError(f"unknown zone {name!r}")
        if not self._zones[name].is_empty():
            raise ValueError(f"zone {name!r} still has patients")
        del self._zones[name]
        assert self._check_rep()

    def admit(self, patient_id: int, zone: str) -> None:
        """Admit a patient who is not yet in the grid to a zone.

        Requires: valid id; patient not already admitted; zone exists and is not full.
        Ensures: ``zone_of(patient_id) == zone``; ``patient_count`` grew by one.
        Args:
            patient_id: patient id.
            zone: destination zone name.
        Raises:
            KeyError: if there is no such zone.
            ValueError: if the id is invalid, the patient is already admitted, or the zone is full (state unchanged).
        """
        assert self._check_rep()
        _check_patient(patient_id)
        if not self.has_zone(zone):
            raise KeyError(f"unknown zone {zone!r}")
        if patient_id in self._location:
            raise ValueError(f"patient {patient_id} is already in zone {self._location[patient_id]!r}; use transfer")
        self._zones[zone].admit(patient_id)       # may raise (full): nothing else has been touched yet
        self._location[patient_id] = zone
        assert self._check_rep()

    def discharge(self, patient_id: int) -> str:
        """Remove a patient from the grid.

        Requires: the patient is admitted.
        Ensures: ``zone_of(patient_id) is None``; the zone becomes ``NORMAL`` if it is now empty.
        Args:
            patient_id: patient id.
        Returns:
            the name of the zone the patient left.
        Raises:
            ValueError: if the patient is not admitted (state unchanged).
        """
        assert self._check_rep()
        zone = self.zone_of(patient_id)
        if zone is None:
            raise ValueError(f"patient {patient_id!r} is not admitted")
        self._zones[zone].discharge(patient_id)
        del self._location[patient_id]
        assert self._check_rep()
        return zone

    def transfer(self, patient_id: int, to_zone: str) -> None:
        """Move an admitted patient to another zone, all-or-nothing.

        Requires: the patient is admitted; ``to_zone`` exists, differs from the current zone, and is not full.
        Ensures: ``zone_of(patient_id) == to_zone``; ``patient_count`` unchanged. On failure nothing changed.
        Args:
            patient_id: patient id.
            to_zone: destination zone name.
        Raises:
            KeyError: if ``to_zone`` does not exist.
            ValueError: if the patient is not admitted, is already in ``to_zone``, or ``to_zone`` is full.
        """
        assert self._check_rep()
        source = self.zone_of(patient_id)
        if source is None:
            raise ValueError(f"patient {patient_id!r} is not admitted")
        if not self.has_zone(to_zone):
            raise KeyError(f"unknown zone {to_zone!r}")
        if source == to_zone:
            raise ValueError(f"patient {patient_id} is already in zone {to_zone!r}")
        if self._zones[to_zone].is_full():
            raise ValueError(f"zone {to_zone!r} is full")
        # every check passed: the two steps below cannot fail, so the transfer is atomic
        self._zones[source].discharge(patient_id)
        self._zones[to_zone].admit(patient_id)
        self._location[patient_id] = to_zone
        assert self._check_rep()

    def set_alert(self, zone: str, level: str) -> None:
        """Set a zone's alert level.

        Requires: the zone exists; ``level`` in :data:`ALERT_LEVELS`; non-NORMAL only for a non-empty zone.
        Ensures: ``self.zone(zone).level == level``.
        Args:
            zone: zone name.
            level: new alert level.
        Raises:
            KeyError: if there is no such zone.
            ValueError: if the level is unknown or the zone is empty and ``level`` is not NORMAL (state unchanged).
        """
        assert self._check_rep()
        if not self.has_zone(zone):
            raise KeyError(f"unknown zone {zone!r}")
        self._zones[zone].set_level(level)
        assert self._check_rep()

    # ---- value semantics ---------------------------------------------------------------------------------

    def __len__(self) -> int:
        """Number of zones.

        Requires: nothing.
        Ensures: ``result == len(zone_names())``.
        Returns:
            the zone count.
        """
        assert self._check_rep()
        result = len(self._zones)
        assert self._check_rep()
        return result

    def __eq__(self, other: object) -> bool:
        """Abstract equality: the same zones in the same states (patient index follows from the zones).

        Requires: nothing.
        Ensures: ``True`` iff ``other`` is a ``SystemGrid`` with equal zone snapshots.
        Returns:
            equality as a ``bool`` (``NotImplemented`` for other types).
        """
        assert self._check_rep()
        if not isinstance(other, SystemGrid):
            return NotImplemented
        result = self.snapshot() == other.snapshot()
        assert self._check_rep()
        return result

    __hash__ = None  # type: ignore[assignment]  # mutable => unhashable

    def __repr__(self) -> str:
        """Readable form listing the zones.

        Requires: nothing.
        Ensures: deterministic (zones sorted by name).
        Returns:
            the text.
        """
        assert self._check_rep()
        result = "SystemGrid(" + ", ".join(repr(self._zones[n]) for n in sorted(self._zones)) + ")"
        assert self._check_rep()
        return result

    def __copy__(self) -> "SystemGrid":
        """Independent copy (the default shallow copy would share ``_zones`` and ``_location``).

        Requires: nothing.
        Ensures: an equal grid that shares no mutable object with ``self``; every zone is copied too.
        Returns:
            the new grid.
        """
        assert self._check_rep()
        result = SystemGrid()
        result._zones = {name: zone.__copy__() for name, zone in self._zones.items()}
        result._location = dict(self._location)
        assert result._check_rep() and self._check_rep()
        return result

    def __deepcopy__(self, memo: dict) -> "SystemGrid":
        """Same as :meth:`__copy__`.

        Requires: nothing.
        Ensures: an equal grid that shares no mutable object with ``self``.
        Returns:
            the new grid.
        """
        return self.__copy__()

    # ---- checkRep ----------------------------------------------------------------------------------------

    def _check_rep(self) -> bool:
        """``checkRep()``: verify every clause of the representation invariant.

        Raises:
            AssertionError: naming the violated clause.
        """
        require_rep(type(self._zones) is dict and type(self._location) is dict, "RI-1 _zones/_location must be dicts")
        seen: set[int] = set()
        pairs = 0
        for key, zone in self._zones.items():
            require_rep(isinstance(zone, ZoneState), f"RI-1 zone {key!r} must be a ZoneState")
            require_rep(zone._name == key, f"RI-2 key {key!r} must equal zone name {zone._name!r}")
            require_rep(id(zone) not in seen, f"RI-3 zone {key!r} is aliased under two keys")
            seen.add(id(zone))
            zone._check_rep()                                                   # RI-4 (package-private friend)
            pairs += len(zone._occupants)
        for patient, zone_name in self._location.items():
            require_rep(zone_name in self._zones, f"RI-5 patient {patient} points to unknown zone {zone_name!r}")
            require_rep(patient in self._zones[zone_name]._occupants,
                        f"RI-5 patient {patient} is indexed in {zone_name!r} but not an occupant")
        require_rep(pairs == len(self._location), "RI-5 every occupant must be indexed exactly once")
        return True
