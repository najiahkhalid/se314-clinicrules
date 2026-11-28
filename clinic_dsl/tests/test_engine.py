"""Engine semantics: priority order, ties, conflicts, once, stop, Kleene logic, purity."""
from __future__ import annotations

import dataclasses

import pytest

from clinic_dsl.ast_nodes.nodes import ActionKind
from clinic_dsl.engine.engine import RuleEngine
from clinic_dsl.parsing import parse_rules
from clinic_dsl.semantics.checker import check_program
from clinic_dsl.tests.conftest import CommandInfo, Event, SessionState, make_facts, osce_case


def engine_for(src):
    return RuleEngine(check_program(parse_rules(src)))


DX = CommandInfo("diagnosis", "DIAGNOSIS READY: x", diagnosis="x")


def test_rules_fire_in_priority_order_with_source_order_ties():
    e = engine_for('''
    rule low_rule priority 10 on CASE_START then log "low"; end
    rule tie_first priority 50 on CASE_START then log "t1"; end
    rule high_rule priority 90 on CASE_START then log "high"; end
    rule tie_second priority 50 on CASE_START then log "t2"; end''')
    r = e.evaluate(Event.CASE_START, make_facts())
    assert r.fired == ("high_rule", "tie_first", "tie_second", "low_rule")
    assert [x.message for x in r.records] == ["high", "t1", "t2", "low"]


def test_block_diagnosis_overrides_whatever_the_priority():
    e = engine_for('''
    rule allow_hint priority 100 on DIAGNOSIS then inject_prompt "fine"; end
    rule veto priority 1 on DIAGNOSIS then block_diagnosis "no"; end''')
    d = e.evaluate(Event.DIAGNOSIS, make_facts(command=DX)).decision
    assert d.diagnosis_blocked and d.prompts == ("fine",) and d.reasons == ("no",)


def test_stop_skips_lower_priority_rules_and_dominates():
    e = engine_for('''
    rule stop priority 90 on DIAGNOSIS then stop_consultation "halt"; end
    rule veto priority 50 on DIAGNOSIS then block_diagnosis "no"; end''')
    r = e.evaluate(Event.DIAGNOSIS, make_facts(command=DX))
    assert r.decision.stop and not r.decision.diagnosis_blocked
    assert [t.outcome for t in r.trace] == ["fired", "skipped_stop"]


def test_once_rules_fire_once_per_session_and_state_is_new():
    e = engine_for('rule w priority 5 once on DOCTOR_TURN then inject_prompt "w"; end')
    f1 = make_facts(command=CommandInfo("question", "?"))
    r1 = e.evaluate(Event.DOCTOR_TURN, f1)
    r2 = e.evaluate(Event.DOCTOR_TURN, dataclasses.replace(f1, state=r1.state))
    assert r1.fired == ("w",) and r2.fired == () and r2.trace[0].outcome == "skipped_once"
    assert f1.state.fired_once == frozenset()  # input state untouched


def test_duplicate_prompts_are_merged():
    e = engine_for('''
    rule a priority 9 on CASE_START then inject_prompt "same"; end
    rule b priority 8 on CASE_START then inject_prompt "same"; end''')
    assert e.evaluate(Event.CASE_START, make_facts()).decision.prompts == ("same",)


@pytest.mark.parametrize("cond,expected", [
    ("vitals.heart_rate > 100 bpm", "unknown"),
    ("not vitals.heart_rate > 100 bpm", "unknown"),
    ("vitals.heart_rate > 100 bpm and patient.age > 200 years", "false"),   # F and U = F
    ("vitals.heart_rate > 100 bpm or patient.age > 1 years", "fired"),      # U or T = T
    ("vitals.heart_rate > 100 bpm or patient.age > 200 years", "unknown"),  # U or F = U
    ("vitals.heart_rate is unknown", "fired"),
    ("vitals.heart_rate is known", "false"),
])
def test_three_valued_logic_for_missing_vitals(cond, expected):
    e = engine_for(f'rule r priority 5 on CASE_START when {cond} then log "x"; end')
    facts = make_facts(osce_case(vitals={"Heart_Rate": "Within normal range"}))
    assert e.evaluate(Event.CASE_START, facts).trace[0].outcome == expected


def test_unit_conversion_at_exact_boundaries():
    e = engine_for('''
    rule f priority 5 on CASE_START when vitals.temperature >= 100.4 degF then log "f"; end
    rule m priority 5 on CASE_START when patient.age >= 6 months then log "m"; end
    rule k priority 5 on CASE_START when vitals.systolic_bp >= 16 kPa then log "k"; end''')
    facts = make_facts(osce_case("6-month-old girl", {"Temperature": "38.0°C", "Blood_Pressure": "121/80 mmHg"}))
    assert e.evaluate(Event.CASE_START, facts).fired == ("f", "m", "k")


def test_string_matching_rules():
    e = engine_for('''
    rule a priority 5 on DOCTOR_TURN when command.test == "chest x-ray" then log "eq"; end
    rule b priority 5 on DOCTOR_TURN when command.test in ["ECG", "Chest_X-Ray"] then log "in"; end
    rule c priority 5 on DOCTOR_TURN when command.text contains "X-RAY" then log "sub"; end''')
    facts = make_facts(command=CommandInfo("request_test", "REQUEST TEST: Chest_X-Ray", test="Chest_X-Ray"))
    assert e.evaluate(Event.DOCTOR_TURN, facts).fired == ("a", "b", "c")


def test_list_contains_uses_whole_words():
    e = engine_for('rule r priority 5 on DIAGNOSIS when dialogue.tests contains "CT scan" then log "ct"; end')
    def run(tests):
        return e.evaluate(Event.DIAGNOSIS, make_facts(state=SessionState(20, turn=5, tests_performed=tests), command=DX)).fired
    assert run(("Abdominal CT scan",)) == ("r",)
    assert run(("Electrocardiogram",)) == ()  # "ct" inside a word does not count


def test_evaluate_is_pure_and_records_are_immutable(engine):
    facts = make_facts(osce_case(vitals={"Oxygen_Saturation": "85%"}))
    r1 = engine.evaluate(Event.CASE_START, facts)
    r2 = engine.evaluate(Event.CASE_START, facts)
    assert r1 == r2
    rec = r1.records[0]
    assert rec.kind is ActionKind.FLAG and rec.rule == "hypoxaemia"
    with pytest.raises(dataclasses.FrozenInstanceError):
        rec.message = "changed"  # type: ignore[misc]
    assert rec.as_dict()["severity"] == "critical"


def test_engine_only_considers_rules_of_the_event(engine):
    names = {r.name for r in engine.ordered_rules(Event.TEST_RESULT)}
    assert names == {"stemi_pattern"}
    assert [r.priority for r in engine.ordered_rules(Event.CASE_START)] == sorted(
        (r.priority for r in engine.ordered_rules(Event.CASE_START)), reverse=True)
