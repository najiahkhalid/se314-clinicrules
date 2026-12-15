"""Phase 1 bug-fix sprint -- one regression test per bug in docs/phase1/BUG_FIX_LOG.md.

Each test was written (and seen to FAIL on the original code) before the fix,
following 6.102 reading 13 (Debugging): reproduce, localize, fix, keep the test.
"""
from __future__ import annotations

import pytest

from clinic_dsl.ast_nodes.nodes import Event
from clinic_dsl.ast_nodes.printer import format_number, print_program
from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.context.normalize import Measurement, parse_rate
from clinic_dsl.engine.engine import RuleEngine
from clinic_dsl.engine.records import Decision
from clinic_dsl.errors import ClinicRulesSyntaxError
from clinic_dsl.facts import SessionState
from clinic_dsl.parsing import parse_rules
from clinic_dsl.semantics.checker import check_program
from clinic_dsl.tests.conftest import make_facts


# BUG-1 -- printer emits "1e-05", which the grammar cannot read back (round-trip broken)
@pytest.mark.parametrize("value", [0.00001, 0.0000001, 1e-9, 0.5, 38.5, 90.0, 123456789.125])
def test_bug1_number_printing_round_trips(value):
    src = f'rule r priority 5 on CASE_START when patient.age > {format_number(value)} years then log "x"; end'
    program = parse_rules(src)
    assert parse_rules(print_program(program)) == program


def test_bug1_format_number_never_uses_exponent():
    assert "e" not in format_number(0.00001).lower()
    assert format_number(0.00001) == "0.00001"


# BUG-2 -- the same test required twice under different spellings
def test_bug2_required_tests_deduplicated_by_normalised_name():
    src = ('rule a priority 5 on CASE_START then require_test "ECG"; end\n'
           'rule b priority 4 on CASE_START then require_test "ecg"; end')
    result = RuleEngine(check_program(parse_rules(src))).evaluate(Event.CASE_START, make_facts())
    assert result.state.required_tests == ("ECG",)
    assert result.decision.required_tests == ("ECG",)
    assert len(result.decision.prompts) == 1


# BUG-3 -- a reference range in the text overrides the real reading
@pytest.mark.parametrize("text,expected", [
    ("72 bpm (normal 60-100)", 72.0),
    ("HR 90, range 60-100", 90.0),
    ("Irregularly irregular rate varying from 88 to 110 bpm", 110.0),
    ("100-120 bpm", 120.0),
])
def test_bug3_rate_uses_the_reading_not_the_reference_range(text, expected):
    assert parse_rate(text, "bpm").value == expected


# BUG-4 -- constructors kept caller-owned lists (representation exposure)
def test_bug4_context_copies_collections_it_is_given():
    symptoms = ["cough"]
    ctx = ClinicalContext(1, "MedQA", Measurement(40.0, "years"), None, _six_vitals(), symptoms=symptoms)
    symptoms.append("EVIL")
    assert ctx.symptoms == ("cough",)
    assert isinstance(ctx.symptoms, tuple)


def test_bug4_decision_copies_collections_it_is_given():
    prompts = ["p"]
    d = Decision(prompts=prompts)
    prompts.append("x")
    assert d.prompts == ("p",)


def test_bug4_module_registries_are_read_only():
    from clinic_dsl.semantics.fields import FIELDS
    from clinic_dsl.semantics.units import UNITS
    with pytest.raises(TypeError):
        FIELDS["vitals.spo2"] = None            # type: ignore[index]
    with pytest.raises(TypeError):
        UNITS["bpm"] = None                      # type: ignore[index]


# BUG-5 -- impossible session states were accepted silently
@pytest.mark.parametrize("kwargs", [{"turn": -1}, {"test_requests": -1}, {"max_turns": 0}])
def test_bug5_session_state_rejects_impossible_values(kwargs):
    base = {"max_turns": 5}
    base.update(kwargs)
    with pytest.raises(ValueError):
        SessionState(**base)


# BUG-6 -- a deeply nested rule crashed the host with RecursionError (no diagnostic)
@pytest.mark.parametrize("body", [" and ".join(["patient.age > 1 years"] * 3000), "not " * 3000 + "patient.age > 1 years"])
def test_bug6_deep_nesting_is_a_diagnostic_not_a_crash(body):
    src = f'rule r priority 5 on CASE_START when {body} then log "x"; end'
    with pytest.raises(ClinicRulesSyntaxError) as info:
        parse_rules(src)
    assert "nested too deeply" in info.value.report()


def _six_vitals():
    names = ("heart_rate", "respiratory_rate", "temperature", "systolic_bp", "diastolic_bp", "spo2")
    return tuple((n, Measurement(None, "bpm")) for n in names)
