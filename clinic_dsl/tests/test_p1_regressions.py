"""Phase 1 regression tests for the immutability bugs (BUG-4 representation exposure, BUG-5 impossible state).

Written before the fixes and seen to fail on the unmodified code; the other regression tests arrive with the
bug-fix sprint branch.  6.102 reading 13 (Debugging): reproduce, localize, fix, keep a regression test.
"""
from __future__ import annotations

import pytest

from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.context.normalize import Measurement
from clinic_dsl.engine.records import Decision
from clinic_dsl.facts import SessionState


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


def _six_vitals():
    names = ("heart_rate", "respiratory_rate", "temperature", "systolic_bp", "diastolic_bp", "spo2")
    return tuple((n, Measurement(None, "bpm")) for n in names)
