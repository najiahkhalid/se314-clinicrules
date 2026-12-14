"""Shared, thread-safe state: where concurrency bugs would happen.

Every object here is touched by *several* worker threads at once, so every
mutation is protected by a ``threading.Lock``.  The rule of thumb used
throughout: **a lock guards one invariant, is held for as little time as
possible, and no lock is ever held while calling into another lock-owning
object** (so deadlock is impossible by construction).

Java -> Python vocabulary
-------------------------
``synchronized`` / ``ReentrantLock``  -> ``threading.Lock`` / ``RLock`` (``with lock:``)
``AtomicInteger``                     -> :class:`AtomicCounter` (a Lock around an int)
``ConcurrentHashMap``                 -> a dict guarded by a Lock (:class:`SessionRegistry`)
``BlockingQueue``                     -> ``queue.Queue``
"""
from __future__ import annotations

import threading
from collections import Counter
from dataclasses import dataclass
from typing import Callable

from ..ast_nodes.nodes import ActionKind
from ..engine.records import ActionRecord
from ..facts import SessionState


class AtomicCounter:
    """An integer whose read-modify-write operations are atomic.

    ``x += 1`` is *three* steps (load, add, store).  Two threads can load the
    same value and both store value+1, losing one update.  The lock makes the
    three steps indivisible.
    """

    def __init__(self, value: int = 0) -> None:
        self._value = value
        self._lock = threading.Lock()

    def increment(self, by: int = 1) -> int:
        """Add ``by`` and return the new value, atomically."""
        with self._lock:
            self._value += by
            return self._value

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


class UnsafeCounter:
    """Deliberately **broken** counter used only by the race-condition demo/test.

    The ``time.sleep(0)`` between the read and the write forces a thread switch
    inside the critical section, so lost updates become near-certain instead of
    rare.  Never use this class for real work.
    """

    def __init__(self) -> None:
        self.value = 0

    def increment(self) -> None:
        current = self.value      # 1. read
        import time
        time.sleep(0)             # (yield the CPU: another thread may run here)
        self.value = current + 1  # 3. write a stale value


class Metrics:
    """Named counters shared by all workers (processed, errors, per-zone ...)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: Counter[str] = Counter()

    def inc(self, name: str, by: int = 1) -> None:
        with self._lock:
            self._counts[name] += by

    def get(self, name: str) -> int:
        with self._lock:
            return self._counts[name]

    def snapshot(self) -> dict[str, int]:
        """Return a *copy*, so callers can read it without holding the lock."""
        with self._lock:
            return dict(self._counts)


class AlertRepository:
    """Append-only log of executed actions, shared by every worker.

    Writers call :meth:`add`; readers call the query methods, which return
    *copies* (tuples) so nobody iterates the live list while another thread
    appends to it (the classic ``ConcurrentModificationException``).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._records: list[ActionRecord] = []

    def add(self, record: ActionRecord) -> None:
        with self._lock:
            self._records.append(record)

    def add_many(self, records: tuple[ActionRecord, ...] | list[ActionRecord]) -> None:
        """Append several records as one atomic step (they stay adjacent)."""
        with self._lock:
            self._records.extend(records)

    def all(self) -> tuple[ActionRecord, ...]:
        with self._lock:
            return tuple(self._records)

    def count(self) -> int:
        with self._lock:
            return len(self._records)

    def by_kind(self, kind: ActionKind) -> tuple[ActionRecord, ...]:
        return tuple(r for r in self.all() if r.kind is kind)

    def by_rule(self) -> dict[str, int]:
        """How many times each rule fired (rule name -> count)."""
        return dict(Counter(r.rule for r in self.all()))


@dataclass
class _Entry:
    state: SessionState
    halted: bool = False


class SessionRegistry:
    """Per-patient :class:`SessionState` (``fired_once`` etc.), shared by workers.

    ``SessionState`` itself is immutable; the registry replaces it with a new
    one after every evaluation.  Replacing must be atomic, therefore
    :meth:`update` runs the whole read-compute-write sequence under the lock.
    """

    def __init__(self, max_turns: int = 1_000_000) -> None:
        self._lock = threading.Lock()
        self._entries: dict[int, _Entry] = {}
        self._max_turns = max_turns

    def get(self, patient_id: int) -> SessionState:
        """Return the patient's state, creating a fresh one on first use."""
        with self._lock:
            return self._entry(patient_id).state

    def update(self, patient_id: int, fn: Callable[[SessionState], SessionState]) -> SessionState:
        """Atomically replace the state with ``fn(old_state)``."""
        with self._lock:
            entry = self._entry(patient_id)
            entry.state = fn(entry.state)
            return entry.state

    def halt(self, patient_id: int) -> None:
        """Mark the patient's stream as stopped (``stop_consultation`` fired)."""
        with self._lock:
            self._entry(patient_id).halted = True

    def is_halted(self, patient_id: int) -> bool:
        with self._lock:
            return self._entry(patient_id).halted

    def halted_patients(self) -> tuple[int, ...]:
        with self._lock:
            return tuple(sorted(p for p, e in self._entries.items() if e.halted))

    def _entry(self, patient_id: int) -> _Entry:
        # caller must hold self._lock
        if patient_id not in self._entries:
            self._entries[patient_id] = _Entry(SessionState(max_turns=self._max_turns))
        return self._entries[patient_id]
