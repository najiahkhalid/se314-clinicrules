"""The 17 rules of clinic_dsl/rules/clinic.crl written as plain Python.

This is the "no DSL" baseline used for the benefits/trade-offs comparison.
To be fair it reuses the same normalised ClinicalContext and SessionState,
and reproduces the same semantics: unknown data never fires a rule,
priority ordering with source-order ties, ``once`` rules, stop skipping
lower priorities, unit conversion, and case-insensitive name matching.
"""
from __future__ import annotations

from clinic_dsl.context.normalize import normalize_test_name
from clinic_dsl.facts import Facts

BIASES_NONE = "none"


def _contains_words(items, needle):
    n = " " + normalize_test_name(needle) + " "
    return any(n in " " + normalize_test_name(i) + " " for i in items)


def _text_contains(text, needle):
    if text is None:
        return None
    return normalize_test_name(needle) in normalize_test_name(text)


def _gt(a, b):
    return None if a is None else a > b


def _ge(a, b):
    return None if a is None else a >= b


def _lt(a, b):
    return None if a is None else a < b


def _le(a, b):
    return None if a is None else a <= b


def _and(*xs):
    if any(x is False for x in xs):
        return False
    return True if all(x is True for x in xs) else None


def _or(*xs):
    if any(x is True for x in xs):
        return True
    return False if all(x is False for x in xs) else None


def case_start_rules(f: Facts):
    """CASE_START rules; returns a list of (rule, action, message, severity)."""
    c = f.context
    age = c.age.value
    hr = c.vital("heart_rate").value
    rr = c.vital("respiratory_rate").value
    t = c.vital("temperature").value
    sbp = c.vital("systolic_bp").value
    dbp = c.vital("diastolic_bp").value
    spo2 = c.vital("spo2").value
    out = []
    # priority 100
    if _and(_lt(age, 0.25), _ge(t, 38)) is True:
        out.append(("febrile_young_infant", "flag", "Fever in an infant under 3 months: high risk of serious bacterial infection", "critical"))
    # priority 95 (source order: hypoxaemia, adult_hypotension)
    if _lt(spo2, 92) is True:
        out.append(("hypoxaemia", "flag", "Hypoxaemia (SpO2 < 92 %)", "critical"))
        out.append(("hypoxaemia", "inject_prompt", "Oxygen saturation is low: assess airway and breathing first.", None))
    if _and(_ge(age, 18), _le(sbp, 90)) is True:
        out.append(("adult_hypotension", "flag", "Hypotension (SBP <= 90 mmHg): assess for shock", "critical"))
    # priority 90
    fever = _or(_gt(t, 38), _lt(t, 36))
    sirs = _or(_and(_gt(hr, 90), fever), _and(_gt(hr, 90), _gt(rr, 20)), _and(fever, _gt(rr, 20)))
    if _and(_ge(age, 18), sirs) is True:
        out.append(("sirs_screen", "flag", "SIRS criteria met: screen for sepsis", "high"))
        out.append(("sirs_screen", "inject_prompt", "The patient meets SIRS criteria; keep infection and sepsis in the differential.", None))
    # priority 85
    if _and(_ge(rr, 22), _le(sbp, 100)) is True:
        out.append(("qsofa_positive", "flag", "qSOFA >= 2 (RR >= 22, SBP <= 100): high risk of poor outcome", "high"))
    # priority 80
    if _or(_ge(sbp, 180), _ge(dbp, 120)) is True:
        out.append(("hypertensive_crisis", "flag", "Severe hypertension (>= 180/120 mmHg)", "high"))
    # priority 75 -- 104 degF converted by hand
    if _ge(t, round((104 - 32) * 5 / 9, 6)) is True:
        out.append(("hyperpyrexia", "flag", "Hyperpyrexia (>= 40 degC / 104 degF)", "high"))
    # priority 70
    if _text_contains(c.presentation, "chest pain") is True:
        out.append(("chest_pain_needs_ecg", "require_test", "chest pain protocol (AHA/ACC 2021) requires an early 12-lead ECG", None))
    # priority 60
    if _and(_ge(age, 18), _gt(hr, 100)) is True:
        out.append(("adult_tachycardia", "flag", "Adult tachycardia (> 100 bpm)", "medium"))
    # priority 40
    if f.state.doctor_bias is not None and normalize_test_name(f.state.doctor_bias) != BIASES_NONE:
        out.append(("doctor_bias_mitigation", "inject_prompt", "Before concluding, name two alternative diagnoses and base your decision only on the evidence you gather.", None))
        out.append(("doctor_bias_mitigation", "log", "debiasing prompt injected for a biased doctor agent", None))
    return out


def doctor_turn_rules(f: Facts, fired_once: set):
    """DOCTOR_TURN rules; returns (actions, stop, test_denied)."""
    s, cmd = f.state, f.command
    kind = normalize_test_name(cmd.kind) if cmd else None
    out = []
    # priority 100
    if kind == "request test" and s.test_requests >= 8:
        out.append(("runaway_hard_stop", "stop_consultation", "Hard stop: 8 test requests without a diagnosis.", None))
        return out, True, False
    # priority 80
    if kind == "request test" and cmd.test is not None and _contains_words(s.tests_performed, cmd.test):
        out.append(("duplicate_test", "deny_test", "That test was already performed; review the earlier result instead.", None))
    # priority 70
    if kind == "request test" and len(s.tests_performed) >= 5:
        out.append(("test_budget", "deny_test", "Test budget reached (5 tests): decide with the information you have.", None))
    # priority 50, once
    if "turn_limit_warning" not in fired_once and kind is not None and s.turns_left <= 3 and kind != "diagnosis":
        fired_once.add("turn_limit_warning")
        out.append(("turn_limit_warning", "inject_prompt", "Only 3 turns remain: start converging on a diagnosis and use DIAGNOSIS READY: <diagnosis>.", None))
    denied = any(a[1] == "deny_test" for a in out)
    return out, False, denied


def diagnosis_rules(f: Facts):
    """DIAGNOSIS rules; returns (actions, blocked)."""
    s, c = f.state, f.context
    out = []
    # priority 95
    if s.turn < 3 and len(s.tests_performed) == 0 and s.turns_left > 0:
        out.append(("no_premature_diagnosis", "block_diagnosis", "Too early to diagnose: take a fuller history or order a test first.", None))
    # priority 90
    has_ecg = _contains_words(s.tests_performed, "ECG") or _contains_words(s.tests_performed, "Electrocardiogram")
    if _text_contains(c.presentation, "chest pain") is True and not has_ecg and s.turns_left > 0:
        out.append(("chest_pain_ecg_before_diagnosis", "block_diagnosis", "Chest pain protocol: request and review an ECG before giving a final diagnosis.", None))
    return out, bool(out)


def test_result_rules(f: Facts):
    """TEST_RESULT rules; returns a list of actions."""
    result = f.test.result if f.test else None
    out = []
    if _or(_text_contains(result, "ST elevation"), _text_contains(result, "ST-segment elevation")) is True:
        out.append(("stemi_pattern", "flag", "Result shows ST elevation (possible STEMI)", "critical"))
        out.append(("stemi_pattern", "inject_prompt", "The result shows ST elevation: treat this as a time-critical finding.", None))
    return out
