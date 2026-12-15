# Phase 1 -- Bug-fix sprint log

Method (6.102 reading 13, Debugging): **reproduce -> localize -> fix -> keep a regression test**.
Every bug was found by probing the original code (`/clinic_dsl` as uploaded, 205 tests green) with
property-style scripts, not by reading failing tests. Regression tests live in
`clinic_dsl/tests/test_p1_regressions.py`; they were written first and **failed on the original code**
(`docs/phase1/baseline_failures_before_fix.txt`, 14 regression failures + 75 contract-lint failures).

**Localization evidence (runtime assertions):** `python docs/phase1/localize_with_assertions.py` runs the
original logic of BUG-1, BUG-2 and BUG-3 inside a postcondition assertion; the assertion fires in exactly the faulty
function, and the fixed library code passes the same assertion. Captured output: `docs/phase1/localization_output.txt`;
kept alive by `tests/test_p1_bug_localization.py`.

Honest scope note: none of these bugs is triggered by the 457 shipped dataset cases (all parsed values
were in plausible ranges); they are latent defects that appear for other inputs or other callers.

| # | Where | Symptom | Severity |
|---|---|---|---|
| 1 | `ast_nodes/printer.py: format_number` | printed program cannot be parsed again | medium |
| 2 | `engine/engine.py: evaluate, resolve` | same test required twice under two spellings | medium |
| 3 | `context/normalize.py: parse_rate` | reference range overrides the real reading | high (false tachycardia) |
| 4 | `context/clinical_context.py`, `engine/records.py`, `semantics/*` | caller-owned lists / global dicts mutable | medium |
| 5 | `facts.py: SessionState` | impossible state accepted (`turn=-3`) | low |
| 6 | `parsing.py` | deeply nested rule crashes host with `RecursionError` | medium |

## BUG-1 round trip broken for small numbers
* **Reproduce:** `rule r priority 5 on CASE_START when patient.age > 0.00001 years then log "x"; end`
  -> `print_program` writes `1e-05`; `parse_rules(print_program(p))` raises `mismatched input '-'`.
* **Localize:** the printed text differs from the parsed text first at the number token, so the faulty
  function is the one that renders numbers. Assertion added in `format_number`:
  `assert NUMBER_TOKEN.fullmatch(text)` -- fires on `repr(1e-05)` in the original logic.
* **Cause:** `repr(float)` switches to exponent notation below 1e-4; the grammar's `NUMBER` has no exponent.
* **Fix:** render with `Decimal(repr(x))` in `f` format; postcondition documented and asserted.
* **Test:** `test_bug1_*`.

## BUG-2 duplicate required tests
* **Reproduce:** rules `require_test "ECG"` and `require_test "ecg"` -> `required_tests == ("ECG", "ecg")`
  and two prompts "Please request ...".
* **Localize:** the engine claims names compare "case/separator-insensitively", but the `not in required`
  checks in `evaluate` and `resolve` use plain string equality (two places, same defect).
* **Fix:** compare `normalize_test_name(...)`; first spelling wins; one prompt per distinct test.
* **Test:** `test_bug2_*`.

## BUG-3 reference range read as the patient's value
* **Reproduce:** `parse_rate("72 bpm (normal 60-100)", "bpm").value == 100.0` (should be 72);
  `"HR 90, range 60-100"` -> 100. A rule `vitals.heart_rate > 99 bpm` would fire wrongly.
* **Localize:** the range regex was *searched* anywhere in the string. Postcondition added to the
  contract: "a known value equals a number that occurs in the text *as the reading*".
* **Fix:** the reading is the first number; it is a range only if that number is directly followed by
  `to` / `-` and a second number (`"varying from 88 to 110 bpm"` still gives 110).
* **Test:** `test_bug3_*` and partitions in `test_p1_partitions_normalize.py`.

## BUG-4 representation exposure
* **Reproduce:** `syms=["cough"]; c=ClinicalContext(..., symptoms=syms); syms.append("EVIL")` -> `c.symptoms`
  changes. Same for `Decision(prompts=[...])`. `FIELDS.pop("vitals.spo2")` succeeds and breaks every rule.
* **Localize:** frozen dataclasses stop *attribute assignment* only; they do not copy list arguments.
* **Fix:** `__post_init__` copies collections into tuples (`ClinicalContext`, `Decision`, `EngineResult`,
  `HookOutcome`, `ConditionTrace`); `FIELDS`, `UNITS`, `CANONICAL`, `VITAL_SYNONYMS`, `ACTION_EVENTS` are
  `MappingProxyType` read-only views.
* **Test:** `test_bug4_*`, plus the audit in `test_p1_immutability.py` (every dataclass frozen, no mutable field types).

## BUG-5 impossible session state
* **Reproduce:** `SessionState(max_turns=5, turn=-3)` is accepted; `turns_left` then reports 8.
* **Fix:** constructor rejects `turn < 0` and `test_requests < 0`; `RulesSession.doctor_turn` asserts `turn >= 1`.
* **Test:** `test_bug5_*`.

## BUG-6 deep nesting crashes the host
* **Reproduce:** a rule whose condition is 1000+ `and`-ed comparisons (or 1000 `not`s) ->
  `RecursionError` traceback, although the design promises "never a traceback" for bad rule files.
* **Localize:** the stack shows ANTLR's lexer/parser and `AstBuilder.visit` recursing; the application
  catches only `ClinicRulesError`.
* **Fix:** `parse_tree` / `parse_rules` convert `RecursionError` into a `ClinicRulesSyntaxError` with the
  message "condition is nested too deeply".
* **Test:** `test_bug6_*`.

## Not fixed (documented limitations for the team)
* `split_negated` treats any leading "Not ..." as negation ("Not able to walk" becomes a negated symptom).
* `parse_temperature` ignores a minus sign; `parse_age` needs the word "old".
* With several tests in one utterance only the first one gets a `TEST_RESULT` event.
