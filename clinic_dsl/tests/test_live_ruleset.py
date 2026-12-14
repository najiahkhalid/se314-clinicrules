"""Error recovery + hot reload (Phase 2 meets Phase 3)."""
from __future__ import annotations

import threading

import pytest

from clinic_dsl.errors import ClinicRulesSemanticError, ClinicRulesSyntaxError
from clinic_dsl.live.monitor import DEFAULT_RULES
from clinic_dsl.live.ruleset import RuleSetHolder

GOOD = 'rule a priority 10 on CASE_START\n when vitals.heart_rate > 100 bpm\nthen\n flag "x" severity low;\nend\n'
SYNTAX = 'rule a priority 10 on CASE_START\n whne vitals.heart_rate > 100 bpm\nthen\n flag "x" severity low;\nend\n'
SEMANTIC = 'rule a priority 10 on CASE_START\n when vitals.heart_rate > 100 degC\nthen\n flag "x" severity low;\nend\n'


def test_default_rules_load():
    assert RuleSetHolder.from_file(DEFAULT_RULES).version == 1


def test_startup_with_bad_rules_raises_one_catchable_error():
    with pytest.raises(ClinicRulesSyntaxError):
        RuleSetHolder(SYNTAX)
    with pytest.raises(ClinicRulesSemanticError):
        RuleSetHolder(SEMANTIC)


@pytest.mark.parametrize("bad", [SYNTAX, SEMANTIC, "garbage ###", ""[:0] + "rule"])
def test_bad_reload_keeps_old_rules(bad):
    h = RuleSetHolder(GOOD)
    engine_before, _ = h.snapshot()
    res = h.reload(bad)
    assert not res.ok and res.diagnostics and res.version == 1
    engine_after, version = h.snapshot()
    assert engine_after is engine_before and version == 1


def test_good_reload_swaps_engine_and_bumps_version():
    h = RuleSetHolder(GOOD)
    old, _ = h.snapshot()
    res = h.reload(GOOD.replace("100", "110"))
    assert res.ok and res.version == 2 and h.snapshot()[0] is not old


def test_readers_always_get_a_consistent_pair_while_reloading():
    h = RuleSetHolder(GOOD)
    stop = threading.Event()
    problems: list[str] = []

    def reader() -> None:
        while not stop.is_set():
            engine, version = h.snapshot()
            if engine is None or version < 1:
                problems.append("inconsistent")

    ts = [threading.Thread(target=reader) for _ in range(4)]
    for t in ts:
        t.start()
    for i in range(200):
        h.reload(GOOD if i % 2 else SYNTAX)
    stop.set()
    for t in ts:
        t.join(timeout=10)
    assert not problems and h.version >= 100
