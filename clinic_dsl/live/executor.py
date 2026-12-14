"""DSL execution: turning AST *actions* into real effects on live data.

The rule engine is deliberately pure: it returns :class:`ActionRecord`
values and does nothing.  The :class:`ActionExecutor` is the "host" side that
makes them happen, by dispatching on ``record.kind`` through a table (an
interpreter-style *command dispatch*).

    flag               -> store the alert, count it by severity
    inject_prompt      -> store a clinician note
    require_test       -> store a test order
    stop_consultation  -> halt the patient's stream (later readings are dropped)
    deny_test / block_diagnosis -> no meaning for telemetry; recorded as vetoes
    log                -> write to the ``logging`` module (itself thread-safe)
"""
from __future__ import annotations

import logging
from typing import Callable

from ..ast_nodes.nodes import ActionKind
from ..engine.records import ActionRecord
from .repository import AlertRepository, Metrics, SessionRegistry

log = logging.getLogger("clinic.live")


class ActionExecutor:
    """Applies executed actions to the shared repositories.

    Args:
        alerts: where every record is stored.
        registry: patient sessions (``stop_consultation`` halts a patient here).
        metrics: counters.

    The executor has no state of its own, so one instance can be shared by all
    workers; all mutation happens inside the lock-protected collaborators.
    """

    def __init__(self, alerts: AlertRepository, registry: SessionRegistry, metrics: Metrics) -> None:
        self._alerts = alerts
        self._registry = registry
        self._metrics = metrics
        self._handlers: dict[ActionKind, Callable[[ActionRecord, int], None]] = {
            ActionKind.FLAG: self._flag,
            ActionKind.INJECT_PROMPT: self._note,
            ActionKind.REQUIRE_TEST: self._order,
            ActionKind.STOP_CONSULTATION: self._stop,
            ActionKind.DENY_TEST: self._veto,
            ActionKind.BLOCK_DIAGNOSIS: self._veto,
            ActionKind.LOG: self._log,
        }

    def execute(self, records: tuple[ActionRecord, ...], patient_id: int) -> None:
        """Execute ``records`` (all produced by one evaluation) for one patient."""
        if not records:
            return
        self._alerts.add_many(records)  # one atomic append: a reading's records stay together
        for rec in records:
            self._handlers[rec.kind](rec, patient_id)

    # -- handlers ------------------------------------------------------------
    def _flag(self, rec: ActionRecord, pid: int) -> None:
        self._metrics.inc(f"flag.{rec.severity.value if rec.severity else 'none'}")

    def _note(self, rec: ActionRecord, pid: int) -> None:
        self._metrics.inc("clinician_notes")

    def _order(self, rec: ActionRecord, pid: int) -> None:
        self._metrics.inc("test_orders")

    def _stop(self, rec: ActionRecord, pid: int) -> None:
        self._registry.halt(pid)
        self._metrics.inc("patients_halted")
        log.warning("patient %s halted by rule %s: %s", pid, rec.rule, rec.message)

    def _veto(self, rec: ActionRecord, pid: int) -> None:
        self._metrics.inc("vetoes")

    def _log(self, rec: ActionRecord, pid: int) -> None:
        log.info("[%s] patient %s: %s", rec.rule, pid, rec.message)
