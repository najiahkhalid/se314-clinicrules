"""Syntax: AST shapes, operator precedence, syntax errors and the error listener."""
from __future__ import annotations

import random

import pytest

from clinic_dsl.ast_nodes.nodes import (
    ActionKind, And, CompOp, Comparison, Event, FieldPath, KnownCheck, ListLit, Not, Or, Quantity, Severity, StringLit,
)
from clinic_dsl.errors import ClinicRulesSyntaxError
from clinic_dsl.parsing import parse_rules


def cond(text: str):
    return parse_rules(f"rule r priority 5 on CASE_START when {text} then log \"x\"; end").rules[0].condition


def test_full_rule_structure():
    p = parse_rules('''
    # comment
    rule a priority 50 once on DOCTOR_TURN // another comment
      when vitals.heart_rate > 100 bpm
    then
      flag "fast" severity high;
      require_test "ECG" because "protocol";
      /* block comment */
      deny_test "no";
    end''')
    r = p.rules[0]
    assert (r.name, r.priority, r.once, r.event) == ("a", 50, True, Event.DOCTOR_TURN)
    assert r.condition == Comparison(FieldPath(("vitals", "heart_rate")), CompOp.GT, Quantity(100, "bpm"))
    assert [a.kind for a in r.actions] == [ActionKind.FLAG, ActionKind.REQUIRE_TEST, ActionKind.DENY_TEST]
    assert r.actions[0].severity is Severity.HIGH
    assert (r.actions[1].test, r.actions[1].message) == ("ECG", "protocol")


def test_when_clause_is_optional_and_empty_program_is_valid():
    assert parse_rules("rule a priority 1 on CASE_START then log \"x\"; end").rules[0].condition is None
    assert parse_rules("   # nothing\n").rules == ()


def test_precedence_not_binds_tighter_than_and_than_or():
    a, b, c = "x.a > 1", "x.b > 2", "x.c > 3"
    tree = cond(f"not {a} and {b} or {c}")
    assert isinstance(tree, Or) and isinstance(tree.left, And) and isinstance(tree.left.left, Not)


def test_and_or_are_left_associative_and_parens_override():
    t = cond("x.a > 1 or x.b > 1 or x.c > 1")
    assert isinstance(t, Or) and isinstance(t.left, Or)
    t = cond("x.a > 1 and (x.b > 1 or x.c > 1)")
    assert isinstance(t, And) and isinstance(t.right, Or)


def test_operands_lists_percent_negative_known_and_escapes():
    assert cond("vitals.spo2 < 92%").right == Quantity(92, "%")
    assert cond("vitals.temperature < -1.5 degC").right == Quantity(-1.5, "degC")
    assert cond('command.kind in ["question", "diagnosis"]').right == ListLit((StringLit("question"), StringLit("diagnosis")))
    assert cond("vitals.spo2 is unknown") == KnownCheck(FieldPath(("vitals", "spo2")), False)
    r = parse_rules(r'rule a priority 1 on CASE_START then log "say \"hi\"\n"; end').rules[0]
    assert r.actions[0].message == 'say "hi"\n'


def test_positions_are_recorded_for_diagnostics():
    p = parse_rules("\n\n  rule a priority 1 on CASE_START when x.y > 1 then log \"x\"; end")
    assert (p.rules[0].line, p.rules[0].column) == (3, 3)


SYNTAX_ERRORS = [
    ('rule a priorty 5 on CASE_START then log "x"; end', 1, 8, "did you mean 'priority'"),
    ('rule a priority 5 on CASE_START then log "x" end', 1, 46, "every action must end with ';'"),
    ('rule a priority 5 on START then log "x"; end', 1, 22, "events are CASE_START"),
    ('rule a priority 5 on CASE_START whne x.y > 1 then log "x"; end', 1, 33, "did you mean 'when'"),
    ("rule a priority 5 on CASE_START then log 'x'; end", 1, 42, "double quotes"),
    ('rule a priority 5 on CASE_START then flag "x" severity urgent; end', 1, 56, "severity must be one of"),
    ('rule a priority 5 on CASE_START then log "x";', 1, 46, "must finish with 'end'"),
    ('rule a priority 5 on CASE_START when x.y > then log "x"; end', 1, 44, "value on both sides"),
    ('rule a priority 5 on CASE_START then end', 1, 38, ""),
    ('rule a priority 5 on CASE_START\n  when x.y > 1 bpm and\nthen log "x"; end', 3, 1, ""),
]


@pytest.mark.parametrize("src,line,col,hint", SYNTAX_ERRORS)
def test_syntax_errors_report_line_column_and_hint(src, line, col, hint):
    with pytest.raises(ClinicRulesSyntaxError) as info:
        parse_rules(src, "t.crl")
    d = info.value.diagnostics[0]
    assert (d.line, d.column) == (line, col)
    assert hint in d.hint
    assert info.value.report().startswith(f"t.crl:{line}:{col}: syntax error")


def test_lexer_error_for_unknown_character_is_collected():
    with pytest.raises(ClinicRulesSyntaxError) as info:
        parse_rules('rule a priority 5 on CASE_START when x.y > 1 @ then log "x"; end')
    assert any("@" in d.message for d in info.value.diagnostics)


def test_multiple_errors_are_all_reported():
    src = 'rule a priorty 5 on CASE_START then log "x"; end\nrule b priority 5 on START then log "x"; end'
    with pytest.raises(ClinicRulesSyntaxError) as info:
        parse_rules(src)
    assert {d.line for d in info.value.diagnostics} == {1, 2}


def test_random_garbage_never_crashes_with_another_exception():
    rng = random.Random(1234)
    alphabet = 'rule priority on when then end and or not "x" 1 > < == ( ) [ ] ; , . % @ # CASE_START flag a.b \n'.split(" ")
    for _ in range(300):
        text = " ".join(rng.choice(alphabet) for _ in range(rng.randint(1, 25)))
        try:
            parse_rules(text)
        except ClinicRulesSyntaxError:
            pass
