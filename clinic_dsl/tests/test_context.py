"""ClinicalContext normalisation of the messy dataset values."""
from __future__ import annotations

import dataclasses
import json

import pytest

from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.context.normalize import (
    normalize_test_name, parse_age, parse_blood_pressure, parse_rate, parse_sex, parse_spo2, parse_temperature,
)
from clinic_dsl.tests.conftest import REPO, osce_case


@pytest.mark.parametrize("raw,value", [
    ("72 bpm", 72), ("90/min", 90), ("120 bpm (normal for age)", 120), ("96/min and regular", 96),
    ("Irregularly irregular rate varying from 88 to 110 bpm", 110), ("Within normal range", None), (None, None),
])
def test_rates(raw, value):
    assert parse_rate(raw, "bpm").value == value


@pytest.mark.parametrize("raw,celsius", [
    ("36.6°C (97.9°F)", 36.6), ("98.5°F (36.9°C)", 36.9), ("102°F (38.9°C)", 38.9), ("37.2 °C (99.0 °F)", 37.2),
    ("36.8℃ (98.2℉)", 36.8), ("100.4°F", 38.0), ("Normothermic", None),
])
def test_temperatures(raw, celsius):
    assert parse_temperature(raw).value == celsius


def test_qualitative_values_keep_a_qualifier():
    assert parse_temperature("Normothermic").qualifier == "normothermic"
    assert parse_rate("Within normal limits", "bpm").qualifier == "within normal"


@pytest.mark.parametrize("raw,sys_,dia", [
    ("135/80 mmHg", 135, 80), ("132/79 mm Hg", 132, 79), ({"Sitting": "130/80 mmHg", "Standing": "110/65 mmHg"}, 130, 80),
    ("Palpable systolic BP at 60 mm Hg, later drops to 50 mm Hg", 60, None), ("Normal for age", None, None),
])
def test_blood_pressure(raw, sys_, dia):
    s, d = parse_blood_pressure(raw)
    assert (s.value, d.value) == (sys_, dia)


def test_spo2():
    assert parse_spo2("88% on room air, improving with oxygen").value == 88
    assert parse_spo2("80%").value == 80


@pytest.mark.parametrize("text,years", [
    ("35-year-old female", 35), ("8-month-old boy", round(8 / 12, 4)), ("3-month-old boy", 0.25),
    ("2-day-old male infant", round(2 / 365.25, 4)), ("Newborn, female", 0.0),
    ("1100-g (2-lb 7-oz) newborn, 31 weeks' gestation", 0.0), ("Patient with cough", None),
])
def test_age(text, years):
    assert parse_age(text).value == years


@pytest.mark.parametrize("text,sex", [
    ("35-year-old female", "female"), ("62-year-old woman", "female"), ("55-year-old male", "male"),
    ("8-month-old boy", "male"), ("23-year-old college student", None), ("A 70-year-old man accompanied by his wife", "male"),
])
def test_sex(text, sex):
    assert parse_sex(text) == sex


def test_synonymous_keys_are_unified():
    ctx = ClinicalContext.from_case(osce_case(vitals={"Pulse": "110/min", "SO2": "80%", "Respirations": "18/min"}), "MedQA")
    assert ctx.vital("heart_rate").value == 110 and ctx.vital("heart_rate").source_key == "Pulse"
    assert ctx.vital("spo2").value == 80 and ctx.vital("respiratory_rate").value == 18


def test_negated_symptoms_are_separated():
    ctx = ClinicalContext.from_case(osce_case(primary="Chest pain", secondary=["Nausea", "No vomiting", "Denies fever"]), "MedQA")
    assert ctx.symptoms == ("Chest pain", "Nausea") and ctx.negated_symptoms == ("No vomiting", "Denies fever")
    assert "vomiting" not in ctx.presentation.lower()


def test_context_is_immutable_and_defensively_copied():
    case = osce_case(vitals={"Heart_Rate": "100 bpm"})
    ctx = ClinicalContext.from_case(case, "MedQA")
    case["OSCE_Examination"]["Physical_Examination_Findings"]["Vital_Signs"]["Heart_Rate"] = "200 bpm"
    assert ctx.vital("heart_rate").value == 100                      # input mutation does not leak in
    copy = ctx.raw_case(); copy["OSCE_Examination"] = None
    assert ctx.raw_case()["OSCE_Examination"] is not None            # output mutation does not leak out
    with pytest.raises(dataclasses.FrozenInstanceError):
        ctx.dataset = "NEJM"  # type: ignore[misc]


def test_nejm_cases_have_demographics_but_unknown_vitals():
    line = (REPO / "agentclinic_nejm.jsonl").read_text(encoding="utf-8").splitlines()[0]
    ctx = ClinicalContext.from_case(json.loads(line), "NEJM")
    assert ctx.age.value == 55 and ctx.sex == "female" and not ctx.vital("heart_rate").known


@pytest.mark.parametrize("fname,dataset,count", [
    ("agentclinic_medqa.jsonl", "MedQA", 107), ("agentclinic_medqa_extended.jsonl", "MedQA_Ext", 215),
    ("agentclinic_nejm.jsonl", "NEJM", 15), ("agentclinic_nejm_extended.jsonl", "NEJM_Ext", 120),
])
def test_every_case_in_every_dataset_normalises(fname, dataset, count):
    lines = [l for l in (REPO / fname).read_text(encoding="utf-8").splitlines() if l.strip()]
    ctxs = [ClinicalContext.from_case(json.loads(l), dataset, i) for i, l in enumerate(lines)]
    assert len(ctxs) == count
    assert sum(c.age.known for c in ctxs) == count  # every case has a parseable age


def test_unknown_dataset_is_rejected():
    with pytest.raises(ValueError):
        ClinicalContext.from_case({}, "Nope")


def test_test_name_normalisation():
    assert normalize_test_name("Chest_X-Ray") == normalize_test_name("chest x-ray") == "chest x ray"


def test_windows_mojibake_from_upstream_loader_is_repaired():
    # upstream reads the JSONL with the locale encoding: on Windows "°" arrives as "Â°"
    broken = "38.7°C (101.7°F)".encode("utf-8").decode("cp1252")
    assert broken.startswith("38.7Â°C")
    assert parse_temperature(broken).value == 38.7
