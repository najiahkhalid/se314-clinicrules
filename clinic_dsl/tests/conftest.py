"""Shared fixtures: the real rule program and small builders for synthetic cases."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from clinic_dsl.ast_nodes.nodes import Event
from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.engine.engine import RuleEngine
from clinic_dsl.facts import CommandInfo, Facts, SessionState, TestInfo
from clinic_dsl.parsing import parse_file
from clinic_dsl.semantics.checker import check_program

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "clinic_dsl" / "rules" / "clinic.crl"


@pytest.fixture(scope="session")
def program():
    return check_program(parse_file(RULES))


@pytest.fixture(scope="session")
def engine(program):
    return RuleEngine(program)


def osce_case(demographics="45-year-old male", vitals=None, primary="Cough", secondary=(), objective="Assess the patient.", tests=None):
    """Build a minimal OSCE case dict like the MedQA files."""
    return {"OSCE_Examination": {
        "Objective_for_Doctor": objective,
        "Patient_Actor": {"Demographics": demographics, "History": "",
                          "Symptoms": {"Primary_Symptom": primary, "Secondary_Symptoms": list(secondary)}},
        "Physical_Examination_Findings": {"Vital_Signs": dict(vitals or {})},
        "Test_Results": dict(tests or {"Complete_Blood_Count": {"WBC": "7000"}}),
        "Correct_Diagnosis": "X"}}


def make_facts(case=None, state=None, command=None, test=None, dataset="MedQA"):
    ctx = ClinicalContext.from_case(case or osce_case(), dataset, 0)
    return Facts(ctx, state or SessionState(max_turns=20), command, test)


def fired(engine, event, facts):
    return engine.evaluate(event, facts).fired


__all__ = ["osce_case", "make_facts", "fired", "Event", "SessionState", "CommandInfo", "TestInfo", "replace"]
