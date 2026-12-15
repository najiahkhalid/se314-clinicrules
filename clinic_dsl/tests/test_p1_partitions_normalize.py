"""Phase 1 -- black-box partition + boundary tests for the normalising parsers and session state.

6.102 reading 02 (Testing): partition the input space, cover each subdomain, test boundaries.

Testing strategy
    parse_rate(raw):        None | no number | one number | range "a to b" / "a-b" | reading + reference range
    parse_temperature(raw): None | no scale | Celsius only | Fahrenheit only | both | ℃ sign
                            boundary: 100.4 F -> 38.0 C
    parse_blood_pressure:   None | "a/b" | "systolic only" | qualitative
    parse_spo2:             None | "n%" | number without % | qualitative
    parse_age:              None | years | months | newborn | no age   (boundary 3 months = 0.25 y)
    parse_sex:              none | female | male | both (first wins)
    split_negated:          empty | all present | all negated | mixed  (nothing lost)
    normalize_test_name:    separators _ - space | case | already normal (idempotent)
    SessionState:           turn 0 | 1 | == max | > max (turns_left clamps at 0)
"""
from __future__ import annotations

import pytest

from clinic_dsl.context.normalize import (
    normalize_test_name, parse_age, parse_blood_pressure, parse_rate, parse_sex, parse_spo2,
    parse_temperature, split_negated,
)
from clinic_dsl.facts import SessionState


@pytest.mark.parametrize("raw,value", [(None, None), ("Within normal limits", None), ("72 bpm", 72.0), ("16 breaths/min", 16.0),
                                       ("88 to 110 bpm", 110.0), ("88-110", 110.0), ("72 bpm (normal 60-100)", 72.0), ({"Sitting": "80 bpm"}, 80.0)])
def test_parse_rate_partitions(raw, value):
    m = parse_rate(raw, "bpm")
    assert (m.value, m.unit) == (value, "bpm")


@pytest.mark.parametrize("raw,value", [(None, None), ("Normothermic", None), ("37.2 °C", 37.2), ("98.6°F", 37.0), ("98.5°F (36.9°C)", 36.9),
                                       ("36.8℃ (98.2℉)", 36.8), ("100.4°F", 38.0)])
def test_parse_temperature_partitions_and_boundary(raw, value):
    assert parse_temperature(raw).value == value


@pytest.mark.parametrize("raw,sbp,dbp", [(None, None, None), ("135/80 mmHg", 135.0, 80.0), ("132 / 79 mm Hg", 132.0, 79.0),
                                         ("Palpable systolic BP at 60 mm Hg", 60.0, None), ("Normal for age", None, None)])
def test_parse_blood_pressure_partitions(raw, sbp, dbp):
    s, d = parse_blood_pressure(raw)
    assert (s.value, d.value) == (sbp, dbp) and s.unit == d.unit == "mmHg"


@pytest.mark.parametrize("raw,value", [(None, None), ("98% on room air", 98.0), ("80%", 80.0), ("98 on room air", None), ("Normal", None)])
def test_parse_spo2_partitions(raw, value):
    assert parse_spo2(raw).value == value


@pytest.mark.parametrize("raw,value", [(None, None), ("45-year-old male", 45.0), ("3-month-old girl", 0.25), ("Newborn boy", 0.0), ("A man", None)])
def test_parse_age_partitions_and_boundary(raw, value):
    assert parse_age(raw).value == value


@pytest.mark.parametrize("raw,sex", [(None, None), ("45-year-old", None), ("30-year-old woman", "female"), ("45-year-old Male", "male"),
                                     ("6-year-old boy brought by her mother", "male")])
def test_parse_sex_partitions(raw, sex):
    assert parse_sex(raw) == sex


@pytest.mark.parametrize("symptoms", [[], ["Cough"], ["No fever", "Denies pain"], ["Cough", "No fever", "Nausea"]])
def test_split_negated_loses_nothing(symptoms):
    present, negated = split_negated(symptoms)
    assert sorted(present + negated) == sorted(symptoms)


@pytest.mark.parametrize("name", ["Chest_X-Ray", "chest x-ray", "CHEST X RAY", "ecg"])
def test_normalize_test_name_is_idempotent(name):
    once = normalize_test_name(name)
    assert normalize_test_name(once) == once


@pytest.mark.parametrize("turn,left", [(0, 5), (1, 4), (5, 0), (7, 0)])
def test_turns_left_boundaries(turn, left):
    assert SessionState(max_turns=5, turn=turn).turns_left == left
