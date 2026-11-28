"""Round-trip (parse -> print -> parse) and every class of semantic error."""
from __future__ import annotations

import pytest

from clinic_dsl.ast_nodes.printer import print_program
from clinic_dsl.errors import ClinicRulesSemanticError
from clinic_dsl.parsing import parse_rules
from clinic_dsl.semantics.catalogue import load_test_catalogue
from clinic_dsl.semantics.checker import check_program
from clinic_dsl.tests.conftest import RULES


# ------------------------------------------------------------------ round trip

def test_round_trip_of_the_real_rule_file(program):
    printed = print_program(program)
    again = parse_rules(printed)
    assert again == program
    assert print_program(again) == printed  # printing is idempotent


@pytest.mark.parametrize("condition", [
    "not (x.a > 1 and x.b > 1)",
    "not not x.a > 1",
    "x.a > 1 and (x.b > 1 and x.c > 1)",
    "(x.a > 1 or x.b > 1) and x.c > 1",
    "x.a > 1 or (x.b > 1 or x.c > 1)",
    'x.a in ["p", "q"] or x.b is known',
    "x.t >= 38.5 degC and x.s < 92% and x.n == -3",
])
def test_round_trip_preserves_tree_shape(condition):
    p = parse_rules(f'rule r priority 7 once on DIAGNOSIS when {condition} then block_diagnosis "b \\"q\\""; end')
    assert parse_rules(print_program(p)) == p


# ------------------------------------------------------------------- semantics

def check(text):
    return check_program(parse_rules(text))


def semantic_errors(text):
    with pytest.raises(ClinicRulesSemanticError) as info:
        check(text)
    return info.value.diagnostics


def rule(cond="", actions='flag "x" severity low;', event="CASE_START", name="r", prio="10"):
    when = f" when {cond}" if cond else ""
    return f"rule {name} priority {prio} on {event}{when} then {actions} end"


def test_real_rule_file_is_semantically_valid(program):
    assert len(program.rules) == 17
    assert len({r.name for r in program.rules}) == 17


@pytest.mark.parametrize("src,fragment", [
    (rule(name="a") + "\n" + rule(name="a"), "duplicate rule name 'a'"),
    (rule(prio="0"), "invalid priority 0"),
    (rule(prio="101"), "invalid priority 101"),
    (rule(prio="-5"), "invalid priority -5"),
    (rule(prio="7.5"), "invalid priority 7.5"),
    (rule("vitals.heart_rat > 100 bpm"), "unknown field 'vitals.heart_rat'"),
    (rule("vitals.heart_rate > 100 degC"), "unit mismatch: vitals.heart_rate is a frequency but 'degC'"),
    (rule("vitals.temperature > 38 mmHg"), "unit mismatch"),
    (rule("vitals.heart_rate > 100"), "missing unit"),
    (rule("vitals.heart_rate > 100 bmp"), "unknown unit 'bmp'"),
    (rule('vitals.heart_rate == "fast"'), "type error"),
    (rule("patient.sex > 3 years"), "type error"),
    (rule('patient.sex == "femal"'), "'femal' is not a valid value of patient.sex"),
    (rule('command.kind == "diagnosys"', event="DOCTOR_TURN"), "'diagnosys' is not a valid value of command.kind"),
    (rule('command.test == "ECG"'), "field 'command.test' is not available on CASE_START"),
    (rule('dialogue.tests contains "Electrocardiagram"'), "unknown test name 'Electrocardiagram'"),
    (rule(actions='require_test "Xray_of_soul";'), "unknown test name 'Xray_of_soul'"),
    (rule('command.test in ["ECG", "Blood_Magic"]', event="DOCTOR_TURN"), "unknown test name 'Blood_Magic'"),
    (rule(actions='block_diagnosis "no";'), "'block_diagnosis' cannot be used on CASE_START"),
    (rule(actions='deny_test "no";', event="DIAGNOSIS"), "'deny_test' cannot be used on DIAGNOSIS"),
    (rule(actions='log "  ";'), "empty message"),
    (rule("vitals.heart_rate > vitals.temperature"), "unit mismatch: vitals.heart_rate (frequency) vs vitals.temperature"),
    (rule('dialogue.turn > 3 tests'), "unit mismatch"),
])
def test_semantic_errors(src, fragment):
    assert any(fragment in d.message for d in semantic_errors(src)), semantic_errors(src)


def test_unknown_field_gets_a_suggestion():
    d = semantic_errors(rule("vitals.heartrate > 100 bpm"))[0]
    assert d.hint == "did you mean 'vitals.heart_rate'?" and d.phase == "semantic" and d.line == 1


def test_all_semantic_errors_are_reported_together():
    src = rule("vitals.heart_rate > 100 degC", prio="0") + "\n" + rule(name="r", actions='require_test "Nope";')
    assert len(semantic_errors(src)) == 4  # priority, unit, duplicate, test name


def test_valid_alternatives_are_accepted():
    check(rule("vitals.temperature >= 100.4 degF and patient.age < 6 months"))
    check(rule('dialogue.turn >= 3 and dialogue.turns_left > 0 turns', event="DIAGNOSIS"))
    check(rule('"ECG" in dialogue.tests', event="DIAGNOSIS"))
    check(rule('command.test in dialogue.tests', event="DOCTOR_TURN"))
    check(rule("vitals.systolic_bp > 24 kPa"))


def test_test_catalogue_comes_from_the_datasets():
    cat = load_test_catalogue()
    for name in ("ecg", "electrocardiogram", "complete blood count", "wbc", "chest x ray", "ct scan"):
        assert name in cat
    assert len(cat) > 300


def test_rule_file_on_disk_is_used(program):
    assert RULES.exists() and program.rules[0].name == "sirs_screen"
