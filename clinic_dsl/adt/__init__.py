"""Core domain abstractions (abstract data types) of the clinic monitoring grid.

* :class:`ZoneState`   -- one hospital zone (ICU, ED, Ward ...): capacity, occupants, alert level. **Mutable ADT.**
* :class:`SystemGrid`  -- the set of all zones and where every patient is. **Mutable ADT.**
* :class:`ZoneSnapshot`-- immutable, point-in-time copy of a zone; the only way zone data leaves the ADT boundary.

Every mutable ADT documents its *abstraction function* (AF), *representation invariant* (RI) and
*rep-exposure safety argument*, and validates the RI in a private ``_check_rep()`` (``checkRep``) that is
invoked as ``assert self._check_rep()`` at the start and end of every public method.
See ``docs/ADT_DESIGN.md``.
"""
from .system_grid import SystemGrid
from .zone_state import ALERT_LEVELS, ZoneSnapshot, ZoneState

__all__ = ["ALERT_LEVELS", "SystemGrid", "ZoneSnapshot", "ZoneState"]
