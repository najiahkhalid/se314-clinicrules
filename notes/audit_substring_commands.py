"""Reproducible audit of AgentClinic's implicit doctor-command language.

The original ``agentclinic.py`` recognises the doctor's three commands with
plain substring tests.  This script

1. reads the *real* source of ``agentclinic.py`` and asserts that the three
   substring checks are still on the documented lines (so the evidence is
   tied to the code, not to a copy of it), and
2. replays the exact same boolean expressions over a set of doctor
   utterances, printing what the original main loop would do for each one.

Run (no API keys, no third-party packages needed)::

    python notes/audit_substring_commands.py
"""
from __future__ import annotations

from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "agentclinic.py"

#: (line number, exact expression) of the three substring checks in upstream b6fbe22.
EXPECTED = {
    626: '"REQUEST IMAGES" in doctor_dialogue',
    639: '"DIAGNOSIS READY" in doctor_dialogue',
    646: '"REQUEST TEST" in doctor_dialogue',
}

#: (utterance, what a correct parser should do, problem class).
CASES: list[tuple[str, str, str]] = [
    ("I am not DIAGNOSIS READY yet, tell me more about the pain.", "question", "false positive (negation)"),
    ("Before I say DIAGNOSIS READY I need to REQUEST TEST: ECG", "question (narration)", "order dependence + false positive"),
    ("Should I REQUEST TEST: Chest_X-Ray? No, first: when did it start?", "question", "false positive (mention)"),
    ("I will not REQUEST IMAGES for now.", "question", "false positive (negation)"),
    ("diagnosis ready: Acute appendicitis", "diagnosis(Acute appendicitis)", "case sensitivity (missed)"),
    ("DIAGNOSIS READY:", "error(missing diagnosis)", "no error handling"),
    ("REQUEST TEST:", "error(missing test name)", "no error handling"),
    ("REQUEST TEST: ECG. DIAGNOSIS READY: Myocardial infarction", "error(two commands)", "ambiguity silently resolved"),
    ("REQUEST TEST: Electrocardiogram", "request_test(Electrocardiogram)", "no argument extraction"),
    ("DIAGNOSIS READY: Pulmonary embolism", "diagnosis(Pulmonary embolism)", "no argument extraction"),
    ("How long have you had the cough?", "question", "-"),
]


def check_source_lines() -> list[str]:
    """Return the three source lines, asserting they match :data:`EXPECTED`.

    Raises:
        AssertionError: if ``agentclinic.py`` no longer contains the expected checks.
    """
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    found = []
    for lineno, expr in EXPECTED.items():
        text = lines[lineno - 1]
        assert expr in text, f"line {lineno} changed: {text!r}"
        found.append(f"agentclinic.py:{lineno}: {text.strip()}")
    return found


def original_decision(doctor_dialogue: str) -> str:
    """Replay the order of checks in ``main()`` (lines 639 then 646).

    Args:
        doctor_dialogue: one doctor utterance.
    Returns:
        ``"diagnosis"`` / ``"request_test"`` / ``"question"`` -- what the upstream loop does.
        No argument is ever extracted: the whole utterance is forwarded.
    """
    if "DIAGNOSIS READY" in doctor_dialogue:  # line 639 -- checked FIRST, ends the case
        return "diagnosis"
    if "REQUEST TEST" in doctor_dialogue:  # line 646
        return "request_test"
    return "question"


def main() -> None:
    """Print the source evidence and the decision table."""
    print("Source evidence (upstream commit b6fbe22):")
    for line in check_source_lines():
        print("  " + line)
    print()
    print(f"{'utterance':<60} | {'upstream does':<13} | {'imgs (l.626)':<12} | {'correct behaviour':<32} | problem")
    print("-" * 155)
    bad = 0
    for utterance, expected, problem in CASES:
        got = original_decision(utterance)
        if problem != "-":
            bad += 1
        imgs = str("REQUEST IMAGES" in utterance)  # line 626, NEJM + --doctor_image_request only
        print(f"{utterance[:58]:<60} | {got:<13} | {imgs:<12} | {expected:<32} | {problem}")
    print(f"\n{bad}/{len(CASES)} utterances are mis-classified or lose information "
          "(the upstream loop never extracts the test name or the diagnosis text).")


if __name__ == "__main__":
    main()
