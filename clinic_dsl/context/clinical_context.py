"""Immutable, normalised view of one AgentClinic case.

``ClinicalContext.from_case`` is the single place that knows the quirks of
the JSONL files (synonymous keys, vitals stored as strings with units, age
hidden in free text).  Rules only ever see clean, typed values.

6.102 mapping: reading 06 (immutable ADT: creators ``from_case`` / constructor,
observers ``vital`` / ``has_test`` / ``presentation``, no mutators), reading 04
(specs), reading 05 (the constructor *copies* what it is given, so aliasing a
caller's list cannot break the invariant).
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from .normalize import (
    Measurement, normalize_test_name, parse_age, parse_blood_pressure, parse_rate,
    parse_sex, parse_spo2, parse_temperature, split_negated,
)

#: canonical vital name -> JSON keys that mean the same thing, in preference order.
VITAL_SYNONYMS: Mapping[str, tuple[str, ...]] = MappingProxyType({   # read-only: no module can edit it
    "heart_rate": ("Heart_Rate", "Pulse", "HR", "Pulse_Rate"),
    "respiratory_rate": ("Respiratory_Rate", "Respirations", "RR", "Respiration_Rate"),
    "temperature": ("Temperature", "Temp", "Body_Temperature"),
    "blood_pressure": ("Blood_Pressure", "BP", "Blood_Pressure_Right_Upper_Extremity"),
    "spo2": ("Oxygen_Saturation", "SO2", "SpO2", "Pulse_Oximetry", "O2_Saturation"),
})

#: datasets whose lines follow the OSCE schema (vs the NEJM question schema).
OSCE_DATASETS = ("MedQA", "MedQA_Ext", "MIMICIV")

#: every dataset name a context may carry.
KNOWN_DATASETS: tuple[str, ...] = OSCE_DATASETS + ("NEJM", "NEJM_Ext")

#: the six canonical vitals, in the order ``ClinicalContext.vitals`` stores them.
VITAL_NAMES: tuple[str, ...] = ("heart_rate", "respiratory_rate", "temperature", "systolic_bp", "diastolic_bp", "spo2")


def _find_key(d: Mapping[str, Any], names: tuple[str, ...]) -> str | None:
    """Return the first key of ``d`` matching one of ``names`` case-insensitively."""
    lowered = {k.lower(): k for k in d}
    for n in names:
        if n.lower() in lowered:
            return lowered[n.lower()]
    return None


@dataclass(frozen=True)
class ClinicalContext:
    """Normalised facts about one case.

    All attributes are immutable (numbers, strings, tuples).  ``raw_case()``
    returns a deep copy, so callers can never mutate the stored case.

    Attributes:
        case_id: index of the case in its dataset file.
        dataset: ``MedQA``, ``MedQA_Ext``, ``NEJM``, ``NEJM_Ext`` or ``MIMICIV``.
        age: patient age (``years``), possibly unknown.
        sex: ``"female"``, ``"male"`` or ``None``.
        vitals: ``(name, Measurement)`` pairs for heart_rate, respiratory_rate,
            temperature, systolic_bp, diastolic_bp, spo2 (always all six).
        primary_symptom: text ("" if absent).
        symptoms: present symptoms (primary first).
        negated_symptoms: symptoms written as negations ("No vomiting").
        objective: the doctor's objective / NEJM question.
        history: the history text ("" if absent).
        available_tests: Test_Results keys (OSCE) or imaging types (NEJM-Ext).
    """

    case_id: int
    dataset: str
    age: Measurement
    sex: str | None
    vitals: tuple[tuple[str, Measurement], ...]
    primary_symptom: str = ""
    symptoms: tuple[str, ...] = ()
    negated_symptoms: tuple[str, ...] = ()
    objective: str = ""
    history: str = ""
    available_tests: tuple[str, ...] = ()
    _raw_json: str = field(default="{}", repr=False, compare=False)

    def __post_init__(self) -> None:
        """Copy every collection argument into a tuple and check the invariant.

        Requires: arguments are of the declared types (collections may be lists).
        Ensures: no attribute aliases an object the caller still owns; the invariant holds.
        Raises:
            ValueError: unknown dataset, negative ``case_id``, unknown ``sex``, or ``vitals`` that
                are not exactly the six canonical vitals in canonical order.
        """
        for name in ("symptoms", "negated_symptoms", "available_tests"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        object.__setattr__(self, "vitals", tuple((str(n), m) for n, m in self.vitals))
        if self.dataset not in KNOWN_DATASETS:
            raise ValueError(f"unknown dataset {self.dataset!r}")
        if self.case_id < 0:
            raise ValueError("case_id must be >= 0")
        if self.sex not in ("female", "male", None):
            raise ValueError(f"sex must be 'female', 'male' or None, got {self.sex!r}")
        if tuple(n for n, _ in self.vitals) != VITAL_NAMES:
            raise ValueError(f"vitals must be exactly {VITAL_NAMES} in that order")

    # ------------------------------------------------------------ factories

    @classmethod
    def from_case(cls, case: Mapping[str, Any], dataset: str, case_id: int = 0) -> "ClinicalContext":
        """Build a context from one parsed JSONL line.

        Args:
            case: the dict from ``json.loads(line)`` (not modified; deep-copied).
            dataset: dataset name; decides which schema is expected.
            case_id: index for reporting.
        Returns:
            A fully populated, immutable context.
        Raises:
            ValueError: if ``dataset`` is unknown.

        Requires: ``case`` is a JSON object parsed from one dataset line.
        Ensures: ``case`` is unchanged and not aliased by the result; ``ctx.vital(name)`` exists for
            all six canonical vitals.
        """
        snapshot = copy.deepcopy(dict(case))  # defensive copy: later mutation of `case` cannot leak in
        if dataset in OSCE_DATASETS:
            return cls._from_osce(snapshot, dataset, case_id)
        if dataset in ("NEJM", "NEJM_Ext"):
            return cls._from_nejm(snapshot, dataset, case_id)
        raise ValueError(f"unknown dataset {dataset!r}")

    @classmethod
    def _from_osce(cls, case: dict, dataset: str, case_id: int) -> "ClinicalContext":
        osce = case.get("OSCE_Examination", {}) or {}
        actor = osce.get("Patient_Actor", {}) or {}
        exam = osce.get("Physical_Examination_Findings", {}) or {}
        vitals_raw = exam.get("Vital_Signs", {}) if isinstance(exam.get("Vital_Signs"), dict) else {}

        def raw(name: str) -> tuple[Any, str | None]:
            key = _find_key(vitals_raw, VITAL_SYNONYMS[name])
            return (vitals_raw.get(key) if key else None), key

        hr, hr_key = raw("heart_rate")
        rr, rr_key = raw("respiratory_rate")
        t, t_key = raw("temperature")
        bp, bp_key = raw("blood_pressure")
        o2, o2_key = raw("spo2")
        systolic, diastolic = parse_blood_pressure(bp, bp_key)
        vitals = (
            ("heart_rate", parse_rate(hr, "bpm", hr_key)),
            ("respiratory_rate", parse_rate(rr, "per_min", rr_key)),
            ("temperature", parse_temperature(t, t_key)),
            ("systolic_bp", systolic),
            ("diastolic_bp", diastolic),
            ("spo2", parse_spo2(o2, o2_key)),
        )
        sym = actor.get("Symptoms", {}) or {}
        primary = sym.get("Primary_Symptom") or "" if isinstance(sym, dict) else ""
        secondary = (sym.get("Secondary_Symptoms") or []) if isinstance(sym, dict) else []
        all_symptoms = [s for s in ([primary] + list(secondary)) if isinstance(s, str) and s.strip()]
        present, negated = split_negated(all_symptoms)
        tests = osce.get("Test_Results", {}) or {}
        return cls(
            case_id=case_id,
            dataset=dataset,
            age=parse_age(actor.get("Demographics")),
            sex=parse_sex(actor.get("Demographics")),
            vitals=vitals,
            primary_symptom=primary,
            symptoms=present,
            negated_symptoms=negated,
            objective=str(osce.get("Objective_for_Doctor") or ""),
            history=str(actor.get("History") or ""),
            available_tests=tuple(tests.keys()) if isinstance(tests, dict) else (),
            _raw_json=json.dumps(case),
        )

    @classmethod
    def _from_nejm(cls, case: dict, dataset: str, case_id: int) -> "ClinicalContext":
        question = str(case.get("question") or "")
        info = str(case.get("patient_info") or "")
        unknown = lambda unit: Measurement(None, unit)  # noqa: E731 -- NEJM has no structured vitals
        vitals = (
            ("heart_rate", unknown("bpm")), ("respiratory_rate", unknown("per_min")),
            ("temperature", unknown("degC")), ("systolic_bp", unknown("mmHg")),
            ("diastolic_bp", unknown("mmHg")), ("spo2", unknown("%")),
        )
        age = parse_age(question)
        if not age.known:
            age = parse_age(info)
        return cls(
            case_id=case_id,
            dataset=dataset,
            age=age,
            sex=parse_sex(question) or parse_sex(info),
            vitals=vitals,
            primary_symptom="",
            symptoms=(),
            negated_symptoms=(),
            objective=question,
            history=info,
            available_tests=tuple(case.get("type") or ()),
            _raw_json=json.dumps(case),
        )

    # -------------------------------------------------------------- queries

    def vital(self, name: str) -> Measurement:
        """Return the canonical vital ``name`` (e.g. ``"heart_rate"``).

        Args:
            name: one of :data:`VITAL_NAMES`.
        Returns:
            The (immutable) measurement; it may be *unknown*.
        Raises:
            KeyError: if ``name`` is not one of the six canonical vitals.

        Requires: nothing.
        Ensures: pure observer -- the context is unchanged.
        """
        for key, m in self.vitals:
            if key == name:
                return m
        raise KeyError(name)

    @property
    def presentation(self) -> str:
        """Objective plus present symptoms, the text rules search with ``contains``.

        Negated symptoms ("No chest pain") are deliberately excluded.

        Requires: nothing.
        Ensures: contains every present symptom, and no negated symptom.
        """
        return " ; ".join([self.objective, *self.symptoms]).strip(" ;")

    def has_test(self, name: str) -> bool:
        """True if ``name`` matches an available test (separator/case-insensitive).

        Args:
            name: a test name in any spelling.
        Returns:
            Whether some available test normalises to the same name.

        Requires: ``name`` is a string.
        Ensures: pure observer.
        """
        target = normalize_test_name(name)
        return any(normalize_test_name(t) == target for t in self.available_tests)

    def raw_case(self) -> dict:
        """Return a deep copy of the original case dict (callers may mutate it freely).

        Returns:
            A new dict equal to the case the context was built from.

        Requires: nothing.
        Ensures: mutating the result never changes this context (defensive copy on the way out).
        """
        return json.loads(self._raw_json)
