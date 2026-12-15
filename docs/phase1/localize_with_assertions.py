"""Phase 1 bug-fix sprint: localizing bugs with runtime assertions.

For three bugs this script holds the ORIGINAL (buggy) logic, copied from the uploaded code, wrapped in an
assertion that states the function's postcondition.  Running it shows the assertion firing at the faulty
function (localization) and the fixed library function passing the same assertion.

    python docs/phase1/localize_with_assertions.py

6.102 reading 13 (Debugging): an assertion turns "wrong answer somewhere later" into "this function broke its
contract, right here".
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from clinic_dsl.context.normalize import _NUM, normalize_test_name, parse_rate          # noqa: E402
from clinic_dsl.ast_nodes.printer import format_number                                   # noqa: E402

NUMBER_TOKEN = re.compile(r"\d+(\.\d+)?")


# ---------------------------------------------------------------- BUG-1 (original printer.format_number)
def buggy_format_number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def check_format_number(fn, value: float) -> None:
    text = fn(value)
    assert NUMBER_TOKEN.fullmatch(text.lstrip("-")), f"format_number({value!r}) = {text!r} is not a grammar NUMBER"
    assert float(text) == value


# ---------------------------------------------------------------- BUG-2 (original engine required-tests check)
def buggy_add_required(required: list[str], test: str) -> None:
    if test not in required:
        required.append(test)


def check_add_required(fn) -> None:
    required: list[str] = []
    for test in ("ECG", "ecg"):
        fn(required, test)
    names = [normalize_test_name(t) for t in required]
    assert len(names) == len(set(names)), f"required_tests {required} holds one test under two spellings"


def fixed_add_required(required: list[str], test: str) -> None:
    if normalize_test_name(test) not in {normalize_test_name(t) for t in required}:
        required.append(test)


# ---------------------------------------------------------------- BUG-3 (original normalize.parse_rate)
def buggy_parse_rate(text: str, unit: str = "bpm"):
    rng = re.search(_NUM + r"\s*(?:to|-|–)\s*" + _NUM, text)
    if rng:
        return max(float(rng.group(1)), float(rng.group(2)))
    m = re.search(_NUM, text)
    return float(m.group(1)) if m else None


def check_parse_rate(fn, text: str) -> None:
    value = fn(text)
    first = re.search(_NUM, text)
    tail = re.match(r"\s*(?:to|-|–)\s*" + _NUM, text[first.end():]) if first else None
    allowed = {float(first.group(1))} | ({float(tail.group(1))} if tail else set())
    assert value in allowed, f"parse_rate({text!r}) = {value}; the reading is {sorted(allowed)}"


CASES = [
    ("BUG-1 format_number", lambda f: check_format_number(f, 0.00001), buggy_format_number, format_number),
    ("BUG-2 required tests", check_add_required, buggy_add_required, fixed_add_required),
    ("BUG-3 parse_rate", lambda f: check_parse_rate(f, "72 bpm (normal 60-100)"), buggy_parse_rate,
     lambda t: parse_rate(t, "bpm").value),
]


def main() -> int:
    ok = True
    for name, check, buggy, fixed in CASES:
        try:
            check(buggy)
            print(f"{name}: buggy version unexpectedly passed")
            ok = False
        except AssertionError as e:
            print(f"{name}: original logic -> AssertionError: {e}")
        try:
            check(fixed)
            print(f"{name}: fixed version  -> assertion holds")
        except AssertionError as e:
            print(f"{name}: fixed version FAILED: {e}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
