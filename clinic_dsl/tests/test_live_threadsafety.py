"""Thread-safety of the shared repositories (Phase 3)."""
from __future__ import annotations

import threading
from dataclasses import replace

from clinic_dsl.ast_nodes.nodes import ActionKind, Event
from clinic_dsl.engine.records import ActionRecord
from clinic_dsl.live.repository import AlertRepository, AtomicCounter, Metrics, SessionRegistry, UnsafeCounter


def run_threads(n: int, target) -> None:
    ts = [threading.Thread(target=target, args=(i,)) for i in range(n)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=30)
        assert not t.is_alive()


def rec(i: int) -> ActionRecord:
    return ActionRecord(i, "MedQA", Event.CASE_START, 0, "r", 1, ActionKind.LOG, "m")


def test_atomic_counter_loses_no_updates():
    c = AtomicCounter()
    run_threads(8, lambda _: [c.increment() for _ in range(2000)])
    assert c.value == 16000


def test_unsafe_counter_really_races():
    """Evidence that the race is real (so the locks above are not decoration)."""
    for _ in range(5):  # a race is probabilistic; five attempts make a miss astronomically unlikely
        c = UnsafeCounter()
        run_threads(8, lambda _: [c.increment() for _ in range(2000)])
        if c.value < 16000:
            return
    raise AssertionError("expected lost updates from the unprotected counter")


def test_metrics_exact_under_contention():
    m = Metrics()
    run_threads(8, lambda i: [m.inc("a") or m.inc(f"t{i}") for _ in range(1000)])
    snap = m.snapshot()
    assert snap["a"] == 8000 and all(snap[f"t{i}"] == 1000 for i in range(8))


def test_alert_repository_keeps_every_record_and_batches_stay_adjacent():
    repo = AlertRepository()
    run_threads(8, lambda i: [repo.add_many([rec(i), rec(i), rec(i)]) for _ in range(200)])
    records = repo.all()
    assert len(records) == 8 * 200 * 3
    for k in range(0, len(records), 3):  # add_many is atomic: triples are never interleaved
        assert records[k].case_id == records[k + 1].case_id == records[k + 2].case_id


def test_alert_repository_snapshot_is_a_copy():
    repo = AlertRepository()
    repo.add(rec(1))
    snap = repo.all()
    repo.add(rec(2))
    assert len(snap) == 1 and repo.count() == 2


def test_session_registry_update_is_atomic():
    reg = SessionRegistry()
    run_threads(8, lambda _: [reg.update(7, lambda s: replace(s, test_requests=s.test_requests + 1)) for _ in range(1000)])
    assert reg.get(7).test_requests == 8000


def test_session_registry_halt():
    reg = SessionRegistry()
    assert not reg.is_halted(3)
    reg.halt(3)
    assert reg.is_halted(3) and reg.halted_patients() == (3,)
