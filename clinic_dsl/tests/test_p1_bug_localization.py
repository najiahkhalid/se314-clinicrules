"""Phase 1 -- the assertion-based localization demo keeps working (buggy logic trips, fixed code holds)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "phase1" / "localize_with_assertions.py"
spec = importlib.util.spec_from_file_location("localize_with_assertions", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


@pytest.mark.parametrize("name,check,buggy,fixed", mod.CASES, ids=[c[0] for c in mod.CASES])
def test_assertion_trips_on_original_logic_and_holds_on_fixed_code(name, check, buggy, fixed):
    with pytest.raises(AssertionError):
        check(buggy)
    check(fixed)
