"""End-to-end: worker threads + DSL engine + live telemetry."""
from __future__ import annotations

import queue
import threading
from collections import Counter
from dataclasses import replace

from clinic_dsl.ast_nodes.nodes import ActionKind, Event
from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.facts import Facts, SessionState
from clinic_dsl.live.executor import ActionExecutor
from clinic_dsl.live.monitor import DEFAULT_RULES, ClinicMonitor
from clinic_dsl.live.repository import AlertRepository, Metrics, SessionRegistry
from clinic_dsl.live.ruleset import RuleSetHolder
from clinic_dsl.live.telemetry import SENTINEL, TelemetryReading, TelemetrySimulator
from clinic_dsl.live.worker import ZoneAgentWorker

ZONES = {"ICU": [1, 2, 3], "ED": [4, 5, 6], "Ward": [7, 8, 9], "Paeds": [10, 11, 12]}


def sequential_reference(holder: RuleSetHolder, zones, readings, seed):
    """Single-threaded evaluation of exactly the same streams (the oracle)."""
    engine, _ = holder.snapshot()
    out: Counter = Counter()
    halted: set[int] = set()
    states: dict[int, SessionState] = {}
    for zone, pids in zones.items():
        for r in TelemetrySimulator(zone, pids, seed).stream(readings):
            if r.patient_id in halted:
                continue
            ctx = ClinicalContext.from_case(r.to_case(), "MedQA", r.patient_id)
            st = replace(states.get(r.patient_id, SessionState(max_turns=1_000_000)), turn=r.seq)
            res = engine.evaluate(Event.CASE_START, Facts(ctx, st))
            states[r.patient_id] = res.state
            for rec in res.records:
                out[(r.patient_id, r.seq, rec.rule, rec.kind)] += 1
                if rec.kind is ActionKind.STOP_CONSULTATION:
                    halted.add(r.patient_id)
    return out, halted


def test_concurrent_run_equals_sequential_reference():
    holder = RuleSetHolder.from_file(DEFAULT_RULES)
    mon = ClinicMonitor(holder, ZONES, readings_per_patient=80, seed=7, queue_size=4)
    summary = mon.run()
    got = Counter((r.case_id, r.turn, r.rule, r.kind) for r in mon.alerts.all())
    expected, halted = sequential_reference(holder, ZONES, 80, 7)
    assert got == expected
    assert set(summary.halted_patients) == halted
    assert sum(expected.values()) > 0, "scenario should actually produce alerts"


def test_every_reading_is_accounted_for():
    mon = ClinicMonitor(RuleSetHolder.from_file(DEFAULT_RULES), ZONES, readings_per_patient=50, seed=3)
    s = mon.run()
    m = s.metrics
    assert s.readings_produced == 12 * 50
    assert m["readings_processed"] + m.get("dropped_after_stop", 0) + m.get("errors", 0) == s.readings_produced


def test_runs_are_repeatable():
    def once():
        mon = ClinicMonitor(RuleSetHolder.from_file(DEFAULT_RULES), ZONES, 60, seed=11)
        mon.run()
        return Counter((r.case_id, r.turn, r.rule, r.kind) for r in mon.alerts.all())
    assert once() == once()


def test_tiny_queue_does_not_deadlock_and_threads_end():
    before = threading.active_count()
    mon = ClinicMonitor(RuleSetHolder.from_file(DEFAULT_RULES), ZONES, 40, seed=2, queue_size=1)
    t = threading.Thread(target=mon.run)
    t.start()
    t.join(timeout=30)
    assert not t.is_alive(), "deadlock: run() did not finish"
    assert threading.active_count() == before


def _worker(rules_text=None):
    holder = RuleSetHolder.from_file(DEFAULT_RULES) if rules_text is None else RuleSetHolder(rules_text)
    alerts, reg, metrics = AlertRepository(), SessionRegistry(), Metrics()
    q: queue.Queue = queue.Queue()
    w = ZoneAgentWorker("T", q, holder, reg, alerts, metrics, ActionExecutor(alerts, reg, metrics))
    return w, q, alerts, reg, metrics


def reading(seq=1, pid=1, **kw):
    base = dict(patient_id=pid, zone="T", seq=seq, age_years=40, heart_rate=80, resp_rate=16,
                temp_c=36.8, systolic=120, diastolic=80, spo2=97)
    base.update(kw)
    return TelemetryReading(**base)


def test_critical_reading_fires_rule_and_executes_actions():
    w, _, alerts, _, metrics = _worker()
    w.process(reading(spo2=85))
    kinds = {r.kind for r in alerts.all()}
    assert {r.rule for r in alerts.all()} == {"severe_hypoxaemia"}
    assert kinds == {ActionKind.FLAG, ActionKind.REQUIRE_TEST}
    assert metrics.get("flag.critical") == 1 and metrics.get("test_orders") == 1


def test_missing_sensor_value_is_unknown_not_zero():
    w, _, alerts, _, _ = _worker()
    w.process(reading(spo2=None))
    assert {r.rule for r in alerts.all()} == {"spo2_sensor_dropout"}  # no hypoxaemia alarm from a missing value


def test_once_rule_fires_once_per_patient_across_readings():
    w, _, alerts, _, _ = _worker()
    for seq in range(1, 6):
        w.process(reading(seq=seq, temp_c=38.5))
    assert sum(r.rule == "first_fever_notice" for r in alerts.all()) == 2  # flag + inject_prompt, once
    w.process(reading(seq=1, pid=2, temp_c=38.5))   # a different patient has their own 'once'
    assert sum(r.rule == "first_fever_notice" and r.case_id == 2 for r in alerts.all()) == 2


def test_stop_consultation_halts_patient_stream():
    w, _, alerts, reg, metrics = _worker()
    w.process(reading(seq=1, systolic=65, diastolic=40))
    assert reg.is_halted(1)
    n = alerts.count()
    w.process(reading(seq=2, spo2=80))
    assert alerts.count() == n and metrics.get("dropped_after_stop") == 1


def test_poison_reading_does_not_kill_worker_thread():
    class Poison:
        patient_id = 99
        def to_case(self):
            raise RuntimeError("corrupt frame")
    w, q, alerts, _, metrics = _worker()
    for item in (Poison(), reading(spo2=85), SENTINEL):
        q.put(item)
    w.start()
    w.join(timeout=10)
    assert not w.is_alive()
    assert metrics.get("errors") == 1 and metrics.get("readings_processed") == 1 and alerts.count() > 0


def test_stop_event_ends_idle_worker():
    holder = RuleSetHolder.from_file(DEFAULT_RULES)
    alerts, reg, metrics = AlertRepository(), SessionRegistry(), Metrics()
    stop = threading.Event()
    w = ZoneAgentWorker("T", queue.Queue(), holder, reg, alerts, metrics, ActionExecutor(alerts, reg, metrics), stop)
    w.start()
    stop.set()
    w.join(timeout=5)
    assert not w.is_alive()


def test_rules_swapped_mid_run_take_effect_without_crash():
    holder = RuleSetHolder.from_file(DEFAULT_RULES)
    mon = ClinicMonitor(holder, ZONES, 150, seed=5, interval=0.001)
    extra = ('rule any_reading priority 1 on CASE_START\n when vitals.heart_rate > 0 bpm\n'
             'then\n log "seen";\nend\n')
    results = []

    def reloader():
        results.append(holder.reload("rule broken", "x"))
        results.append(holder.reload(DEFAULT_RULES.read_text(encoding="utf-8") + extra, "x"))

    s = mon.run(reloader)
    assert [r.ok for r in results] == [False, True]
    assert s.rules_version == 2 and s.metrics.get("errors", 0) == 0
    assert s.rule_counts.get("any_reading", 0) > 0
