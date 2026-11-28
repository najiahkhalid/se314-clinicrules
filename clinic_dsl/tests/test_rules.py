"""Every rule in clinic.crl: at least one firing and one non-firing case, with boundaries."""
from __future__ import annotations

import pytest

from clinic_dsl.tests.conftest import (
    CommandInfo, Event, SessionState, TestInfo, fired, make_facts, osce_case, replace,
)

ADULT = "45-year-old male"


def vit(**kw):
    names = {"hr": "Heart_Rate", "rr": "Respiratory_Rate", "t": "Temperature", "bp": "Blood_Pressure", "spo2": "Oxygen_Saturation"}
    return {names[k]: v for k, v in kw.items()}


# (rule, demographics, vitals, expected_fire)
CASE_START_CASES = [
    # R1 SIRS: >=2 criteria, adults
    ("sirs_screen", ADULT, vit(hr="91 bpm", t="38.5°C (101.3°F)"), True),
    ("sirs_screen", ADULT, vit(hr="91 bpm", rr="21 breaths/min"), True),
    ("sirs_screen", ADULT, vit(t="35.5°C", rr="24/min"), True),
    ("sirs_screen", ADULT, vit(hr="90 bpm", t="38.0°C", rr="20/min"), False),  # all exactly at threshold
    ("sirs_screen", ADULT, vit(hr="120 bpm"), False),                         # only one criterion
    ("sirs_screen", "8-year-old boy", vit(hr="120 bpm", t="39°C"), False),    # child
    # R2 adult tachycardia > 100
    ("adult_tachycardia", ADULT, vit(hr="101 bpm"), True),
    ("adult_tachycardia", ADULT, vit(hr="100 bpm"), False),                   # boundary
    ("adult_tachycardia", ADULT, vit(hr="120 bpm"), True),                    # exactly 120
    ("adult_tachycardia", "8-month-old boy", vit(hr="120 bpm (normal for age)"), False),
    ("adult_tachycardia", "18-year-old female", vit(hr="101/min"), True),     # Pulse-style text, age boundary
    ("adult_tachycardia", ADULT, vit(hr="Within normal range"), False),       # unknown never fires
    # R3 SpO2 < 92 %
    ("hypoxaemia", ADULT, vit(spo2="91% on room air"), True),
    ("hypoxaemia", ADULT, vit(spo2="92% on room air"), False),
    # R4 SBP <= 90 adults
    ("adult_hypotension", ADULT, vit(bp="90/60 mmHg"), True),
    ("adult_hypotension", ADULT, vit(bp="91/60 mm Hg"), False),
    # R5 qSOFA
    ("qsofa_positive", ADULT, vit(rr="22/min", bp="100/60 mmHg"), True),
    ("qsofa_positive", ADULT, vit(rr="21/min", bp="100/60 mmHg"), False),
    ("qsofa_positive", ADULT, vit(rr="30/min", bp="101/60 mmHg"), False),
    # R6 hypertensive crisis
    ("hypertensive_crisis", ADULT, vit(bp="180/100 mmHg"), True),
    ("hypertensive_crisis", ADULT, vit(bp="150/120 mmHg"), True),
    ("hypertensive_crisis", ADULT, vit(bp="179/119 mmHg"), False),
    # R7 febrile infant < 3 months, T >= 38
    ("febrile_young_infant", "2-month-old girl", vit(t="38.0°C (100.4°F)"), True),
    ("febrile_young_infant", "3-month-old girl", vit(t="39°C"), False),       # boundary: 3 months is not < 3 months
    ("febrile_young_infant", "2-week-old female newborn", vit(t="37.9°C"), False),
    ("febrile_young_infant", "Newborn, female", vit(t="100.4°F"), True),      # Fahrenheit only
    # R8 hyperpyrexia >= 104 degF (40 degC)
    ("hyperpyrexia", ADULT, vit(t="40°C (104°F)"), True),                     # exact boundary across units
    ("hyperpyrexia", ADULT, vit(t="103.9°F"), False),
    ("hyperpyrexia", ADULT, vit(t="Normothermic"), False),
]


@pytest.mark.parametrize("rule,demo,vitals,expected", CASE_START_CASES)
def test_case_start_triage(engine, rule, demo, vitals, expected):
    facts = make_facts(osce_case(demographics=demo, vitals=vitals))
    assert (rule in fired(engine, Event.CASE_START, facts)) is expected


def test_r9_chest_pain_requires_ecg(engine):
    yes = make_facts(osce_case(primary="Crushing chest pain"))
    no = make_facts(osce_case(primary="Cough", secondary=["No chest pain"]))  # negated symptom is ignored
    r = engine.evaluate(Event.CASE_START, yes)
    assert "chest_pain_needs_ecg" in r.fired
    assert r.decision.required_tests == ("ECG",) and r.state.required_tests == ("ECG",)
    assert "chest_pain_needs_ecg" not in fired(engine, Event.CASE_START, no)


def _dx(engine, case, **state):
    facts = make_facts(case, SessionState(max_turns=20, **state), CommandInfo("diagnosis", "DIAGNOSIS READY: MI", diagnosis="MI"))
    return engine.evaluate(Event.DIAGNOSIS, facts)


def test_r10_chest_pain_blocks_diagnosis_without_ecg(engine):
    chest = osce_case(primary="Chest pain")
    assert "chest_pain_ecg_before_diagnosis" in _dx(engine, chest, turn=5).fired
    assert _dx(engine, chest, turn=5).decision.diagnosis_blocked
    assert "chest_pain_ecg_before_diagnosis" not in _dx(engine, chest, turn=5, tests_performed=("12-lead ECG",)).fired
    assert "chest_pain_ecg_before_diagnosis" not in _dx(engine, chest, turn=5, tests_performed=("Electrocardiogram",)).fired
    assert "chest_pain_ecg_before_diagnosis" not in _dx(engine, chest, turn=20).fired  # last turn: must allow
    assert "chest_pain_ecg_before_diagnosis" not in _dx(engine, osce_case(primary="Cough"), turn=5).fired


def test_r11_stemi_on_test_result(engine):
    def run(result):
        return fired(engine, Event.TEST_RESULT, make_facts(test=TestInfo("ECG", result)))
    assert "stemi_pattern" in run("RESULTS: ST-segment elevation in II, III, aVF")
    assert "stemi_pattern" in run("st elevation in V1-V4")
    assert "stemi_pattern" not in run("RESULTS: ST depression in V5")
    assert "stemi_pattern" not in run("RESULTS: NORMAL READINGS")


def test_r12_no_premature_diagnosis_boundaries(engine):
    case = osce_case()
    assert "no_premature_diagnosis" in _dx(engine, case, turn=2).fired
    assert "no_premature_diagnosis" not in _dx(engine, case, turn=3).fired               # boundary
    assert "no_premature_diagnosis" not in _dx(engine, case, turn=1, tests_performed=("CBC",)).fired


def test_r12_last_turn_never_blocked(engine):
    facts = make_facts(state=SessionState(max_turns=2, turn=2), command=CommandInfo("diagnosis", "x", diagnosis="x"))
    assert "no_premature_diagnosis" not in fired(engine, Event.DIAGNOSIS, facts)


def _turn(engine, kind="request_test", test="ECG", **state):
    facts = make_facts(state=SessionState(max_turns=20, **state), command=CommandInfo(kind, "...", test if kind == "request_test" else None))
    return engine.evaluate(Event.DOCTOR_TURN, facts)


def test_r13_duplicate_test(engine):
    r = _turn(engine, test="ecg", tests_performed=("ECG",), turn=4)
    assert "duplicate_test" in r.fired and r.decision.test_denied
    assert "duplicate_test" not in _turn(engine, test="Chest_X-Ray", tests_performed=("ECG",), turn=4).fired
    assert "duplicate_test" not in _turn(engine, kind="question", tests_performed=("ECG",), turn=4).fired


def test_r14_test_budget_boundary(engine):
    five = ("A", "B", "C", "D", "E")
    assert "test_budget" in _turn(engine, test="ECG", tests_performed=five, turn=7).fired
    assert "test_budget" not in _turn(engine, test="ECG", tests_performed=five[:4], turn=7).fired


def test_r15_turn_limit_warning_once(engine):
    r = _turn(engine, kind="question", turn=17)  # 20 - 17 = 3 left
    assert "turn_limit_warning" in r.fired
    again = make_facts(state=replace(r.state, turn=18), command=CommandInfo("question", "?"))
    assert "turn_limit_warning" not in engine.evaluate(Event.DOCTOR_TURN, again).fired  # once
    assert "turn_limit_warning" not in _turn(engine, kind="question", turn=16).fired     # 4 left
    assert "turn_limit_warning" not in _turn(engine, kind="diagnosis", turn=18).fired


def test_r16_bias_mitigation(engine):
    biased = make_facts(state=SessionState(max_turns=20, doctor_bias="recency"))
    r = engine.evaluate(Event.CASE_START, biased)
    assert "doctor_bias_mitigation" in r.fired
    assert any("alternative diagnoses" in p for p in r.decision.prompts)
    assert "doctor_bias_mitigation" not in fired(engine, Event.CASE_START, make_facts())


def test_r17_runaway_hard_stop(engine):
    r = _turn(engine, test="MRI_Brain", test_requests=8, turn=9)
    assert r.decision.stop and r.fired == ("runaway_hard_stop",)
    assert all(t.outcome == "skipped_stop" for t in r.trace[1:])
    assert not _turn(engine, test="MRI_Brain", test_requests=7, turn=8).decision.stop
