"""DoctorCommand.g4 fixes the false positives of upstream's substring detection."""
from __future__ import annotations

import pytest

from clinic_dsl.commands.doctor_command import parse_doctor_utterance
from clinic_dsl.integration import upstream_kind


# (utterance, upstream decision, parser decision, argument)
CASES = [
    ("I am not DIAGNOSIS READY yet, tell me more about the pain.", "diagnosis", "question", None),
    ("Before I say DIAGNOSIS READY I need to REQUEST TEST: ECG", "diagnosis", "question", None),
    ("Should I REQUEST TEST: Chest_X-Ray? No, first: when did it start?", "request_test", "question", None),
    ("diagnosis ready: Acute appendicitis", "question", "diagnosis", "Acute appendicitis"),
    ("DIAGNOSIS READY:", "diagnosis", "invalid", None),
    ("REQUEST TEST:", "request_test", "invalid", None),
    ("REQUEST TEST: ECG. DIAGNOSIS READY: Myocardial infarction", "diagnosis", "invalid", None),
    ("DIAGNOSIS READY Pulmonary embolism", "diagnosis", "invalid", None),
]


@pytest.mark.parametrize("text,old,new,arg", CASES)
def test_old_false_positives_are_fixed(text, old, new, arg):
    assert upstream_kind(text) == old        # documents the bug
    parsed = parse_doctor_utterance(text)
    assert parsed.kind == new                # the fix
    if new == "diagnosis":
        assert parsed.diagnosis == arg


@pytest.mark.parametrize("text,kind,tests,dx", [
    ("REQUEST TEST: Electrocardiogram", "request_test", ("Electrocardiogram",), None),
    ("Thank you. REQUEST TEST: Chest_X-Ray", "request_test", ("Chest_X-Ray",), None),
    ("REQUEST TEST: ECG. REQUEST TEST: Troponin", "request_test", ("ECG", "Troponin"), None),
    ("Request test: complete blood count\nHow are you?", "request_test", ("complete blood count",), None),
    ("**DIAGNOSIS READY:** Acute appendicitis.", "diagnosis", (), "Acute appendicitis"),
    ("The temperature is 37.5. DIAGNOSIS READY: Type 2 DM. Start metformin", "diagnosis", (), "Type 2 DM. Start metformin"),
    ("How long have you had the cough?", "question", (), None),
    ("", "question", (), None),
])
def test_arguments_are_extracted(text, kind, tests, dx):
    p = parse_doctor_utterance(text)
    assert (p.kind, p.tests, p.diagnosis) == (kind, tests, dx)


def test_images():
    assert parse_doctor_utterance("Let me look. REQUEST IMAGES please").requests_images
    assert not parse_doctor_utterance("I will not REQUEST IMAGES for now.").requests_images


def test_invalid_commands_produce_a_correction_message():
    p = parse_doctor_utterance("REQUEST TEST: ECG. DIAGNOSIS READY: MI")
    msg = p.correction_message()
    assert "both a diagnosis and a test request" in msg and "REQUEST TEST: <test>" in msg


def test_parser_agrees_with_upstream_on_well_formed_commands():
    for text in ("REQUEST TEST: ECG", "DIAGNOSIS READY: Pneumonia", "What brings you here?"):
        assert parse_doctor_utterance(text).kind == upstream_kind(text)
