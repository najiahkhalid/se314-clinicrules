"""The DSL rules and the hand-written Python baseline agree (so the line count compares equal logic)."""
from __future__ import annotations

import json
import sys

import pytest

from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.tests.conftest import REPO, CommandInfo, Event, SessionState, TestInfo, make_facts, osce_case

sys.path.insert(0, str(REPO))
from comparison import plain_python_rules as plain  # noqa: E402


def dsl_actions(result):
    return [(r.rule, r.kind.value, r.message if r.kind.value != "require_test" else r.message, r.severity.value if r.severity else None)
            for r in result.records]


@pytest.mark.parametrize("fname,dataset", [
    ("agentclinic_medqa_extended.jsonl", "MedQA_Ext"), ("agentclinic_nejm_extended.jsonl", "NEJM_Ext"),
])
@pytest.mark.parametrize("bias", ["none", "recency"])
def test_case_start_equivalent_on_every_case(engine, fname, dataset, bias):
    for i, line in enumerate((REPO / fname).read_text(encoding="utf-8").splitlines()):
        ctx = ClinicalContext.from_case(json.loads(line), dataset, i)
        from clinic_dsl.facts import Facts
        facts = Facts(ctx, SessionState(max_turns=20, doctor_bias=bias))
        assert dsl_actions(engine.evaluate(Event.CASE_START, facts)) == plain.case_start_rules(facts), i


@pytest.mark.parametrize("kind,test,state", [
    ("request_test", "ECG", dict(tests_performed=("ECG",), turn=4)),
    ("request_test", "ECG", dict(tests_performed=("A", "B", "C", "D", "E"), turn=9)),
    ("request_test", "MRI", dict(test_requests=8, turn=9)),
    ("question", None, dict(turn=17)),
    ("diagnosis", None, dict(turn=18)),
    ("question", None, dict(turn=2)),
])
def test_doctor_turn_equivalent(engine, kind, test, state):
    facts = make_facts(state=SessionState(max_turns=20, **state), command=CommandInfo(kind, "...", test))
    r = engine.evaluate(Event.DOCTOR_TURN, facts)
    actions, stop, denied = plain.doctor_turn_rules(facts, set())
    assert dsl_actions(r) == actions and r.decision.stop == stop and r.decision.test_denied == denied


@pytest.mark.parametrize("primary,state", [
    ("Chest pain", dict(turn=5)), ("Chest pain", dict(turn=5, tests_performed=("ECG",))),
    ("Cough", dict(turn=1)), ("Chest pain", dict(turn=20)), ("Cough", dict(turn=6)),
])
def test_diagnosis_equivalent(engine, primary, state):
    facts = make_facts(osce_case(primary=primary), SessionState(max_turns=20, **state), CommandInfo("diagnosis", "x", diagnosis="x"))
    r = engine.evaluate(Event.DIAGNOSIS, facts)
    actions, blocked = plain.diagnosis_rules(facts)
    assert dsl_actions(r) == actions and r.decision.diagnosis_blocked == blocked


@pytest.mark.parametrize("result", ["ST-segment elevation", "st elevation", "normal"])
def test_test_result_equivalent(engine, result):
    facts = make_facts(test=TestInfo("ECG", result))
    assert dsl_actions(engine.evaluate(Event.TEST_RESULT, facts)) == plain.test_result_rules(facts)
