"""``ZoneAgentWorker``: one thread per zone that evaluates the DSL on live data.

Life cycle of a worker thread::

    start() -> loop { inbox.get() -> evaluate rules -> execute actions }
            -> SENTINEL received (or stop_event set) -> thread ends

Design decisions (all examinable in a viva):

* **One thread per zone, one queue per zone.**  A patient belongs to exactly
  one zone, so one patient's readings are always processed in order by one
  thread.  That makes ``once`` rules and per-patient state correct without a
  per-patient lock.
* **A bad reading never kills the worker.**  ``process`` is wrapped in
  ``try/except``; the error is counted and the loop continues.
* **No lock is held while the rules run.**  The engine is immutable; the
  shared repositories lock only for their own tiny critical sections.
"""
from __future__ import annotations

import logging
import queue
import threading
from dataclasses import replace

from ..ast_nodes.nodes import Event
from ..context.clinical_context import ClinicalContext
from ..facts import Facts
from .executor import ActionExecutor
from .repository import AlertRepository, Metrics, SessionRegistry
from .ruleset import RuleSetHolder
from .telemetry import SENTINEL, TelemetryReading

log = logging.getLogger("clinic.live")


class ZoneAgentWorker(threading.Thread):
    """Consumes readings of one zone and evaluates ``CASE_START`` rules on each.

    A telemetry reading is modelled as a ``CASE_START`` event: "here is a fresh
    set of facts about this patient".  (The other events belong to the
    doctor/patient dialogue of AgentClinic.)

    Args:
        zone: zone name (also the thread name).
        inbox: bounded ``queue.Queue`` of readings, ended by ``SENTINEL``.
        rules: the hot-reloadable rule set.
        registry / alerts / metrics: shared, thread-safe repositories.
        executor: applies the actions.
        stop_event: optional ``threading.Event`` for an early, cooperative stop.
    """

    def __init__(self, zone: str, inbox: "queue.Queue[TelemetryReading | None]", rules: RuleSetHolder,
                 registry: SessionRegistry, alerts: AlertRepository, metrics: Metrics,
                 executor: ActionExecutor, stop_event: threading.Event | None = None) -> None:
        super().__init__(name=f"ZoneAgentWorker-{zone}", daemon=True)
        self.zone = zone
        self._inbox = inbox
        self._rules = rules
        self._registry = registry
        self._alerts = alerts
        self._metrics = metrics
        self._executor = executor
        self._stop_event = stop_event or threading.Event()

    def run(self) -> None:
        """Thread body: loop until the SENTINEL arrives or ``stop_event`` is set."""
        while True:
            try:
                item = self._inbox.get(timeout=0.2)  # timeout so we can notice stop_event
            except queue.Empty:
                if self._stop_event.is_set():
                    return
                continue
            if item is SENTINEL:
                return
            try:
                self.process(item)
            except Exception:  # noqa: BLE001 -- a poisoned reading must not kill the thread
                self._metrics.inc("errors")
                log.exception("%s: failed to process %r", self.name, item)

    def process(self, reading: TelemetryReading) -> None:
        """Evaluate every ``CASE_START`` rule for one reading and execute the actions."""
        pid = reading.patient_id
        if self._registry.is_halted(pid):
            self._metrics.inc("dropped_after_stop")
            return
        ctx = ClinicalContext.from_case(reading.to_case(), "MedQA", pid)
        engine, version = self._rules.snapshot()          # one consistent engine for this reading
        state = replace(self._registry.get(pid), turn=reading.seq)
        result = engine.evaluate(Event.CASE_START, Facts(ctx, state))
        self._registry.update(pid, lambda old: replace(
            old, turn=reading.seq, fired_once=result.state.fired_once, required_tests=result.state.required_tests))
        self._executor.execute(result.records, pid)
        self._metrics.inc("readings_processed")
        self._metrics.inc(f"zone.{self.zone}.processed")
        if result.fired:
            self._metrics.inc("readings_with_alerts")
