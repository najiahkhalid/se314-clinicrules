"""Units of measure known to ClinicRules.

Each unit belongs to a *dimension* and converts to that dimension's
canonical unit with ``canonical = value * factor + offset``.  Comparing a
field with a quantity of another dimension (heart rate vs ``degC``) is a
semantic error; a quantity in a compatible unit (``100.4 degF``) is
converted before comparison.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class Unit:
    """One unit: ``dimension``, and the affine map to the canonical unit."""

    name: str
    dimension: str
    factor: float = 1.0
    offset: float = 0.0

    def to_canonical(self, value: float) -> float:
        """Convert ``value`` to the canonical unit, rounded to 6 decimals.

        Rounding removes binary floating-point noise so that boundaries are
        exact, e.g. ``100.4 degF`` == ``38 degC``.
        """
        return round(value * self.factor + self.offset, 6)


#: dimension -> canonical unit name (for messages).
CANONICAL: Mapping[str, str] = MappingProxyType({
    "frequency": "per_min", "temperature": "degC", "pressure": "mmHg",
    "fraction": "%", "age": "years", "turns": "turns", "tests": "tests",
})

#: dimensions where a bare number (no unit) is allowed because it is a count.
COUNT_DIMENSIONS = frozenset({"turns", "tests"})

_UNITS = (
    Unit("bpm", "frequency"), Unit("per_min", "frequency"),
    Unit("degC", "temperature"), Unit("degF", "temperature", 5 / 9, -160 / 9),
    Unit("mmHg", "pressure"), Unit("kPa", "pressure", 7.50062),
    Unit("%", "fraction"), Unit("pct", "fraction"),
    Unit("years", "age"), Unit("year", "age"),
    Unit("months", "age", 1 / 12), Unit("month", "age", 1 / 12),
    Unit("weeks", "age", 7 / 365.25), Unit("days", "age", 1 / 365.25),
    Unit("turns", "turns"), Unit("turn", "turns"),
    Unit("tests", "tests"), Unit("test", "tests"),
)

UNITS: Mapping[str, Unit] = MappingProxyType({u.name: u for u in _UNITS})


def lookup_unit(name: str) -> Unit | None:
    """Return the :class:`Unit` called ``name`` (case-sensitive), or ``None``."""
    return UNITS.get(name)
