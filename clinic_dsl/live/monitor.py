"""``ClinicMonitor``: wires producers, queues, workers and shared state together.

::

    producer thread (per zone) --queue--> ZoneAgentWorker (per zone)
                                              |   evaluate DSL rules (immutable AST)
                                              v
                      AlertRepository / SessionRegistry / Metrics   (locks inside)

The coordinator owns *thread life-cycle* only: create, start, join, summarise.
"""
from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .executor import ActionExecutor
from .repository import AlertRepository, Metrics, SessionRegistry
from .ruleset import RuleSetHolder
from .telemetry import TelemetrySimulator, produce
from .worker import ZoneAgentWorker

DEFAULT_RULES = Path(__file__).resolve().parents[1] / "rules" / "telemetry.crl"


@dataclass(frozen=True)
class RunSummary:
    """What a finished run produced."""

    readings_produced: int
    seconds: float
    metrics: dict[str, int]
    rule_counts: dict[str, int]
    halted_patients: tuple[int, ...]
    rules_version: int


@dataclass
class ClinicMonitor:
    """Runs a complete simulated monitoring session.

    Args:
        rules: the rule set holder (use :meth:`RuleSetHolder.from_file`).
        zones: zone name -> list of patient ids.
        readings_per_patient: stream length per patient.
        seed: RNG seed for reproducible streams.
        queue_size: bound of every zone queue (back-pressure).
        interval: seconds between readings of a producer (0 = as fast as possible).
    """

    rules: RuleSetHolder
    zones: dict[str, list[int]]
    readings_per_patient: int = 50
    seed: int = 1
    queue_size: int = 32
    interval: float = 0.0
    alerts: AlertRepository = field(default_factory=AlertRepository)
    registry: SessionRegistry = field(default_factory=SessionRegistry)
    metrics: Metrics = field(default_factory=Metrics)

    def run(self, while_running=None) -> RunSummary:
        """Start all threads, wait for them, return a :class:`RunSummary`.

        Args:
            while_running: optional callable invoked on the *calling* thread
                after the workers started (used by the demo to hot-reload rules).
        """
        executor = ActionExecutor(self.alerts, self.registry, self.metrics)
        stop = threading.Event()
        queues = {z: queue.Queue(maxsize=self.queue_size) for z in self.zones}
        workers = [ZoneAgentWorker(z, queues[z], self.rules, self.registry, self.alerts, self.metrics,
                                   executor, stop) for z in self.zones]
        produced = [0] * len(self.zones)

        def run_producer(idx: int, zone: str) -> None:
            sim = TelemetrySimulator(zone, self.zones[zone], self.seed)
            produced[idx] = produce(sim, queues[zone], self.readings_per_patient, self.interval)

        producers = [threading.Thread(target=run_producer, args=(i, z), name=f"Producer-{z}", daemon=True)
                     for i, z in enumerate(self.zones)]
        start = time.perf_counter()
        for t in (*workers, *producers):
            t.start()
        try:
            if while_running:
                while_running()
            for t in producers:
                t.join()
            for t in workers:
                t.join()
        finally:
            stop.set()  # makes sure workers exit even if something above raised
        return RunSummary(sum(produced), time.perf_counter() - start, self.metrics.snapshot(),
                          self.alerts.by_rule(), self.registry.halted_patients(), self.rules.version)
