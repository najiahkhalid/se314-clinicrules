"""Phase 1 -- recursive condition routing (6.102 reading 11, Recursive Data Types).

Testing strategy:
    node kind:       Comparison | KnownCheck (base cases) | Not | And | Or (recursive cases)
    depth:           1 (leaf) | 2 | many
    truth values:    all 9 pairs of {True, False, UNKNOWN} for And / Or, 3 for Not
    agreement:       explain(...).truth == RuleEngine.eval_condition(...) for every rule of clinic.crl
"""
from __future__ import annotations

import itertools

import pytest

from clinic_dsl.ast_nodes.nodes import Event
from clinic_dsl.engine.routing import (
    ConditionTrace, blame, condition_height, explain_condition, kleene_and, kleene_not, kleene_or,
)
from clinic_dsl.facts import CommandInfo
from clinic_dsl.parsing import parse_rules
from clinic_dsl.tests.conftest import make_facts, osce_case

T, F, U = True, False, None
VALUES = (T, F, U)


@pytest.mark.parametrize("a,b", list(itertools.product(VALUES, VALUES)))
def test_kleene_and_or_match_the_truth_tables(a, b):
    expected_and = F if (a is F or b is F) else (T if (a is T and b is T) else U)
    expected_or = T if (a is T or b is T) else (F if (a is F and b is F) else U)
    assert kleene_and(a, b) is expected_and
    assert kleene_or(a, b) is expected_or


@pytest.mark.parametrize("a,expected", [(T, F), (F, T), (U, U)])
def test_kleene_not(a, expected):
    assert kleene_not(a) is expected


def _cond(text):
    program = parse_rules(f'rule r priority 5 on DOCTOR_TURN when {text} then log "x"; end')
    return program.rules[0].condition


LEAF = "patient.age > 10 years"


def test_height_base_case_is_one():
    assert condition_height(_cond(LEAF)) == 1
    assert condition_height(_cond("vitals.spo2 is known")) == 1


def test_height_recursive_cases():
    assert condition_height(_cond(f"not {LEAF}")) == 2
    assert condition_height(_cond(f"{LEAF} and {LEAF}")) == 2
    assert condition_height(_cond(f"{LEAF} and ({LEAF} or not {LEAF})")) == 4


def test_explain_matches_engine_on_every_rule(engine):
    cases = [osce_case(vitals={"Heart_Rate": "130 bpm", "Oxygen_Saturation": "85%", "Temperature": "39.5°C"}),
             osce_case(vitals={}), osce_case(demographics="2-month-old girl", vitals={"Heart_Rate": "150 bpm"})]
    for case in cases:
        for event in Event:
            facts = make_facts(case, command=CommandInfo("question", "How are you?"))
            for rule in engine.ordered_rules(event):
                if rule.condition is not None:
                    assert explain_condition(engine, rule.condition, facts).truth == engine.eval_condition(rule.condition, facts)


def test_explain_tree_shape_follows_the_ast(engine):
    cond = _cond(f"{LEAF} and not vitals.spo2 < 90 %")
    trace = explain_condition(engine, cond, make_facts(osce_case(vitals={"Oxygen_Saturation": "85%"})))
    assert isinstance(trace, ConditionTrace)
    assert len(trace.children) == 2 and trace.children[1].children and not trace.children[0].children


def test_blame_picks_the_false_leaf_of_a_false_and(engine):
    cond = _cond("patient.age > 10 years and vitals.spo2 < 90 %")
    facts = make_facts(osce_case(demographics="45-year-old male", vitals={"Oxygen_Saturation": "97%"}))
    trace = explain_condition(engine, cond, facts)
    assert trace.truth is False
    assert [leaf.text for leaf in blame(trace)] == ["vitals.spo2 < 90%"]


def test_blame_of_an_unknown_names_the_unknown_leaf(engine):
    cond = _cond("patient.age > 10 years and vitals.spo2 < 90 %")
    trace = explain_condition(engine, cond, make_facts(osce_case(vitals={})))
    assert trace.truth is None
    assert [leaf.text for leaf in blame(trace)] == ["vitals.spo2 < 90%"]


def test_blame_of_a_true_or_names_only_the_true_branches(engine):
    cond = _cond("patient.age > 10 years or vitals.spo2 < 90 %")
    trace = explain_condition(engine, cond, make_facts(osce_case(vitals={"Oxygen_Saturation": "97%"})))
    assert trace.truth is True
    assert [leaf.text for leaf in blame(trace)] == ["patient.age > 10 years"]
