"""Hot-reloadable rule set: Phase-2 error recovery meets Phase-3 concurrency.

Operators may edit the ``.crl`` file while workers are running.  A reload must
never (a) crash the application on a syntax error or (b) let a worker see a
half-built rule set.  Both are solved the same way:

* the new text is parsed and checked **outside** the lock into a brand-new,
  immutable ``RuleEngine``;
* only if that fully succeeds is the *reference* swapped, inside the lock;
* on any ``ClinicRulesError`` the old engine keeps running and the diagnostics
  are returned to the caller.

Workers call :meth:`snapshot` once per reading and use that engine for the
whole evaluation.  Because the engine and AST are immutable, no worker needs a
lock *while evaluating*; the lock only protects the one-line reference swap
(a read-copy-update pattern).
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

from ..engine.engine import RuleEngine
from ..errors import ClinicRulesError, Diagnostic
from ..parsing import parse_rules
from ..semantics.checker import check_program


@dataclass(frozen=True)
class ReloadResult:
    """Outcome of a reload attempt."""

    ok: bool
    version: int
    diagnostics: tuple[Diagnostic, ...] = ()
    report: str = ""


class RuleSetHolder:
    """Holds the *current* engine and its version number (thread-safe)."""

    def __init__(self, source: str, source_name: str = "<rules>") -> None:
        engine = self._build(source, source_name)  # raises ClinicRulesError at start-up
        self._lock = threading.Lock()
        self._engine = engine
        self._version = 1

    @classmethod
    def from_file(cls, path: str | Path) -> "RuleSetHolder":
        p = Path(path)
        return cls(p.read_text(encoding="utf-8"), str(p))

    @staticmethod
    def _build(source: str, source_name: str) -> RuleEngine:
        program = check_program(parse_rules(source, source_name), source_name)
        return RuleEngine(program)

    def snapshot(self) -> tuple[RuleEngine, int]:
        """Return ``(engine, version)`` as one consistent pair."""
        with self._lock:
            return self._engine, self._version

    @property
    def version(self) -> int:
        with self._lock:
            return self._version

    def reload(self, source: str, source_name: str = "<rules>") -> ReloadResult:
        """Try to replace the rules; on error keep the old ones.

        Never raises for bad *rules*: syntax and semantic errors become a
        :class:`ReloadResult` with ``ok=False`` and the diagnostics.
        """
        try:
            new_engine = self._build(source, source_name)  # slow work, no lock held
        except ClinicRulesError as exc:
            return ReloadResult(False, self.version, exc.diagnostics, exc.report())
        with self._lock:  # fast: swap one reference
            self._engine = new_engine
            self._version += 1
            return ReloadResult(True, self._version)
