"""Pure functions that turn AgentClinic's free-text case data into numbers.

Each parser takes the raw value exactly as stored in the JSONL file and
returns a :class:`Measurement`.  A value that cannot be read as a number
(``"Within normal range"``, ``"Normothermic"``, ``None``) yields
``value=None`` -- the rules engine treats that as *unknown* rather than
guessing a number.  Qualitative words are kept in ``qualifier``.

6.102 mapping: reading 04/05 (every function below states ``Requires`` /
``Ensures``), reading 06 (``Measurement`` is an immutable value type; the
parsers are *creators*), reading 02 (the partitions each parser is tested on
are listed in ``tests/test_p1_partitions_normalize.py``).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

_NUM = r"(\d+(?:\.\d+)?)"


@dataclass(frozen=True)
class Measurement:
    """A normalised measurement (immutable value type).

    Attributes:
        value: number in the canonical unit, or ``None`` when unknown.
        unit: canonical unit (``bpm``, ``degC``, ``mmHg``, ``per_min``, ``%``, ``years``).
        raw: original text (``str(raw_value)``), or ``None`` if the key was absent.
        source_key: JSON key the value came from (e.g. ``"Pulse"``), or ``None``.
        qualifier: lower-case qualitative description when no number was found.

    Invariant: ``unit`` is non-empty and ``value`` is ``None`` or a finite number.
    """

    value: float | None
    unit: str
    raw: str | None = None
    source_key: str | None = None
    qualifier: str | None = None

    def __post_init__(self) -> None:
        if not self.unit:
            raise ValueError("a measurement needs a unit")
        if self.value is not None and not math.isfinite(self.value):
            raise ValueError(f"measurement value must be finite, got {self.value!r}")

    @property
    def known(self) -> bool:
        """Whether a numeric value was extracted.

        Requires: nothing.
        Ensures: result is ``True`` exactly when ``value is not None``.
        """
        return self.value is not None


def _qualifier(text: str) -> str | None:
    """Return the first recognised qualitative phrase in ``text`` (lower-case), else the text itself or ``None``."""
    t = text.lower()
    for word in ("normothermic", "within normal", "normal", "elevated", "low", "not provided", "not specified", "not applicable"):
        if word in t:
            return word
    return t.strip() or None


def repair_mojibake(text: str) -> str:
    """Undo UTF-8 text that was decoded as cp1252 (``"38.7Â°C"`` -> ``"38.7°C"``).

    Upstream ``agentclinic.py`` opens the JSONL files with ``open(path, "r")``,
    i.e. the platform encoding; on Windows that is cp1252, which turns ``°``
    into ``Â°`` and ``℃`` into ``â„ƒ``.

    Args:
        text: any string.
    Returns:
        The repaired string.

    Requires: nothing.
    Ensures: text that contains no mojibake marker, or cannot be repaired, is returned unchanged.
    """
    if not any(ch in text for ch in "ÂÃâ"):
        return text
    try:
        return text.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def _flatten(raw: Any) -> str | None:
    """Return a string view of a raw vital, picking the first value of a nested dict.

    ``{"Sitting": "130/80 mmHg", "Standing": "110/65 mmHg"}`` -> ``"130/80 mmHg"``
    (the first-listed position is used; documented limitation).
    """
    if raw is None:
        return None
    if isinstance(raw, dict):
        for v in raw.values():
            return _flatten(v)
        return None
    if isinstance(raw, bool):
        return None
    return repair_mojibake(str(raw))


_RANGE_TAIL = re.compile(r"\s*(?:to|-|–)\s*" + _NUM)


def parse_rate(raw: Any, unit: str, source_key: str | None = None) -> Measurement:
    """Parse heart or respiratory rate, e.g. ``"72 bpm"``, ``"90/min"``, ``"16 breaths/min"``.

    The reading is the **first** number in the text.  Only when that number is
    directly followed by ``to`` / ``-`` and a second number is the text a range
    (``"varying from 88 to 110 bpm"``) and the **upper** bound is returned
    (conservative for triage).  A reference range elsewhere in the text
    (``"72 bpm (normal 60-100)"``) is *not* the patient's reading and is ignored.

    Args:
        raw: the stored value (any JSON value).
        unit: canonical unit to report (``"bpm"`` or ``"per_min"``).
        source_key: JSON key, for provenance.
    Returns:
        The measurement; ``value`` is ``None`` when the text contains no number.

    Requires: ``unit`` is non-empty.
    Ensures: ``result.unit == unit``; a known value equals a number that occurs in the text.
    """
    text = _flatten(raw)
    if text is None:
        return Measurement(None, unit, None, source_key)
    first = re.search(_NUM, text)
    if first is None:
        return Measurement(None, unit, text, source_key, _qualifier(text))
    value = float(first.group(1))
    tail = _RANGE_TAIL.match(text, first.end())
    if tail is not None:
        value = max(value, float(tail.group(1)))
    return Measurement(value, unit, text, source_key)


_TEMP = re.compile(_NUM + r"\s*(?:°\s*([CF])\b|([℃℉]))")


def parse_temperature(raw: Any, source_key: str | None = None) -> Measurement:
    """Parse a temperature into degrees Celsius.

    Handles ``"36.6°C (97.9°F)"``, ``"98.5°F (36.9°C)"``, ``"37.2 °C"``, ``"36.8℃ (98.2℉)"``.
    A Celsius reading is preferred when both scales are given; a Fahrenheit-only
    reading is converted with C = (F - 32) * 5/9, rounded to 0.1.

    Args:
        raw: the stored value (any JSON value).
        source_key: JSON key, for provenance.
    Returns:
        Measurement in ``degC`` (unknown when no scale-marked number is present).

    Requires: nothing.
    Ensures: ``result.unit == "degC"``; ``"100.4°F"`` yields ``38.0``.
    """
    text = _flatten(raw)
    if text is None:
        return Measurement(None, "degC", None, source_key)
    readings: list[tuple[float, str]] = []
    for m in _TEMP.finditer(text):
        scale = m.group(2) or ("C" if m.group(3) == "℃" else "F")
        readings.append((float(m.group(1)), scale))
    for value, scale in readings:
        if scale == "C":
            return Measurement(value, "degC", text, source_key)
    if readings:
        f = readings[0][0]
        return Measurement(round((f - 32.0) * 5.0 / 9.0, 1), "degC", text, source_key)
    return Measurement(None, "degC", text, source_key, _qualifier(text))


def parse_blood_pressure(raw: Any, source_key: str | None = None) -> tuple[Measurement, Measurement]:
    """Parse ``"135/80 mmHg"`` or ``"132/79 mm Hg"`` into (systolic, diastolic) in mmHg.

    Args:
        raw: the stored value (any JSON value).
        source_key: JSON key, for provenance.
    Returns:
        Two measurements; both unknown when no ``a/b`` pattern exists.

    Requires: nothing.
    Ensures: both results have unit ``mmHg``; a ``a/b`` pattern gives ``(a, b)`` in that order.
    """
    text = _flatten(raw)
    if text is None:
        return Measurement(None, "mmHg", None, source_key), Measurement(None, "mmHg", None, source_key)
    m = re.search(r"(\d+)\s*/\s*(\d+)", text)
    if m:
        return (Measurement(float(m.group(1)), "mmHg", text, source_key),
                Measurement(float(m.group(2)), "mmHg", text, source_key))
    only_systolic = re.search(r"systolic\D*?(\d+)", text, re.IGNORECASE)  # "Palpable systolic BP at 60 mm Hg"
    if only_systolic:
        return (Measurement(float(only_systolic.group(1)), "mmHg", text, source_key),
                Measurement(None, "mmHg", text, source_key, "not measured"))
    q = _qualifier(text)
    return Measurement(None, "mmHg", text, source_key, q), Measurement(None, "mmHg", text, source_key, q)


def parse_spo2(raw: Any, source_key: str | None = None) -> Measurement:
    """Parse oxygen saturation, e.g. ``"98% on room air"`` or ``"80%"``.

    Args:
        raw: the stored value (any JSON value).
        source_key: JSON key, for provenance.
    Returns:
        Measurement in ``%`` (the first percentage, i.e. the room-air reading).

    Requires: nothing.
    Ensures: ``result.unit == "%"``; a number without ``%`` is *unknown*, never guessed.
    """
    text = _flatten(raw)
    if text is None:
        return Measurement(None, "%", None, source_key)
    m = re.search(_NUM + r"\s*%", text)
    if m:
        return Measurement(float(m.group(1)), "%", text, source_key)
    return Measurement(None, "%", text, source_key, _qualifier(text))


_AGE = re.compile(_NUM + r"\s*-?\s*(year|yr|month|week|day|hour)s?\s*-?\s*old", re.IGNORECASE)
_AGE_FACTORS = {"year": 1.0, "yr": 1.0, "month": 1 / 12, "week": 7 / 365.25, "day": 1 / 365.25, "hour": 1 / 8766}


def parse_age(text: Any) -> Measurement:
    """Extract an age in years from free text such as ``"8-month-old boy"``.

    ``"Newborn"`` / ``"neonate"`` without a number gives 0 years.  The result is
    rounded to 4 decimals so that e.g. 3 months == 0.25 years exactly.

    Args:
        text: free text (any JSON value).
    Returns:
        Measurement in ``years`` (unknown when no age is stated).

    Requires: nothing.
    Ensures: ``result.unit == "years"``; a known age is ``>= 0``.
    """
    s = _flatten(text)
    if s is None:
        return Measurement(None, "years", None, "Demographics")
    m = _AGE.search(s)
    if m:
        years = float(m.group(1)) * _AGE_FACTORS[m.group(2).lower()]
        return Measurement(round(years, 4), "years", s, "Demographics")
    if re.search(r"\b(newborn|neonate)\b", s, re.IGNORECASE):
        return Measurement(0.0, "years", s, "Demographics")
    return Measurement(None, "years", s, "Demographics")


_FEMALE = re.compile(r"\b(female|woman|women|girl|gravida|primigravida|primigravid|nulliparous|she|her)\b", re.IGNORECASE)
_MALE = re.compile(r"\b(male|man|men|boy|he|his)\b", re.IGNORECASE)


def parse_sex(text: Any) -> str | None:
    """Return ``"female"``, ``"male"`` or ``None`` from demographics text.

    Female words are checked first because "female" contains "male" (word
    boundaries also prevent "woman" matching "man").

    Args:
        text: demographics text (any JSON value).
    Returns:
        ``"female"``, ``"male"`` or ``None`` when no sex word is present.

    Requires: nothing.
    Ensures: the result is one of ``"female"``, ``"male"``, ``None``.
    """
    s = _flatten(text)
    if not s:
        return None
    f = _FEMALE.search(s)
    m = _MALE.search(s)
    if f and (not m or f.start() <= m.start()):
        return "female"
    if m:
        return "male"
    return None


_NEGATION = re.compile(r"^\s*(no|denies|denied|absence of|absent|without|not|negative for)\b", re.IGNORECASE)


def split_negated(symptoms: list[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Split symptom strings into (present, negated) by a leading negation word.

    ``["Nausea", "No vomiting"]`` -> ``(("Nausea",), ("No vomiting",))``.
    This is a heuristic (NegEx-style prefix check); it is documented as a limitation.

    Args:
        symptoms: symptom strings (not modified).
    Returns:
        ``(present, negated)``; order inside each tuple follows the input.

    Requires: every element is a string.
    Ensures: ``present + negated`` is a permutation of ``symptoms`` (nothing lost, nothing added).
    """
    present: list[str] = []
    negated: list[str] = []
    for s in symptoms:
        (negated if _NEGATION.search(s) else present).append(s)
    assert len(present) + len(negated) == len(symptoms)
    return tuple(present), tuple(negated)


def normalize_test_name(name: str) -> str:
    """Canonical form used to compare test names.

    ``"Chest_X-Ray"``, ``"chest x-ray"`` and ``"CHEST X RAY"`` all become ``"chest x ray"``.

    Args:
        name: a test name.
    Returns:
        Lower-case name with runs of whitespace, ``_`` and ``-`` collapsed to one space.

    Requires: ``name`` is a string.
    Ensures: idempotent -- ``normalize_test_name(normalize_test_name(x)) == normalize_test_name(x)``.
    """
    return re.sub(r"[\s_\-]+", " ", name).strip().lower()
