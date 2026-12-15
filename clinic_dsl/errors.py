"""Diagnostics shared by every phase (syntax, semantics) and the ANTLR error listener.

Design: phases never print and never let an ANTLR exception escape.  They
*collect* :class:`Diagnostic` records and, at the end of the phase, raise a
single :class:`ClinicRulesError` subclass that carries all of them.  The
application (``agentclinic.py --rules``) catches that one exception type,
prints the messages and exits cleanly -- the user never sees a traceback.

6.102 mapping: reading 04/05 (a failing phase has a *specified* outcome: one exception type that
carries every diagnostic), reading 06 (``Diagnostic`` is an immutable value), reading 13
(precise ``line:column`` + hint messages shorten debugging).
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass

from antlr4.error.ErrorListener import ErrorListener

#: Keywords offered as "did you mean" suggestions for misspellings.
KEYWORDS: tuple[str, ...] = (
    "rule", "priority", "once", "on", "when", "then", "end", "and", "or", "not",
    "in", "contains", "is", "known", "unknown", "severity", "because",
    "flag", "inject_prompt", "require_test", "deny_test", "block_diagnosis",
    "stop_consultation", "log", "low", "medium", "high", "critical",
    "CASE_START", "DOCTOR_TURN", "TEST_RESULT", "DIAGNOSIS",
)


@dataclass(frozen=True)
class Diagnostic:
    """One problem found in a rule file.

    Attributes:
        phase: ``"syntax"`` or ``"semantic"``.
        line: 1-based line number.
        column: 1-based column number (ANTLR's 0-based column + 1).
        message: what is wrong.
        hint: how to fix it (may be empty).
    """

    phase: str
    line: int
    column: int
    message: str
    hint: str = ""

    def format(self, source_name: str = "<rules>") -> str:
        """Return ``file:line:col: phase error: message (hint: ...)``.

        Args:
            source_name: file name to show.
        Returns:
            One line, plus an indented hint line when a hint exists.

        Requires: nothing.
        Ensures: contains the line and column of the problem.
        """
        text = f"{source_name}:{self.line}:{self.column}: {self.phase} error: {self.message}"
        return f"{text}\n    hint: {self.hint}" if self.hint else text


class ClinicRulesError(Exception):
    """Base class: a phase failed; ``diagnostics`` lists every problem found.

    Args:
        diagnostics: at least one diagnostic.
        source_name: file name used when formatting.
    """

    def __init__(self, diagnostics: list[Diagnostic] | tuple[Diagnostic, ...], source_name: str = "<rules>") -> None:
        self.diagnostics: tuple[Diagnostic, ...] = tuple(diagnostics)
        self.source_name = source_name
        super().__init__(self.report())

    def report(self) -> str:
        """Return all diagnostics, one per line, ready to print.

        Returns:
            The formatted diagnostics joined by newlines.

        Requires: nothing.
        Ensures: one formatted entry per diagnostic, in the order they were collected.
        """
        return "\n".join(d.format(self.source_name) for d in self.diagnostics)


class ClinicRulesSyntaxError(ClinicRulesError):
    """Raised when the lexer or parser reported at least one error."""


class ClinicRulesSemanticError(ClinicRulesError):
    """Raised when the semantic checker found at least one error."""


def suggest(word: str, candidates: tuple[str, ...] | list[str] = KEYWORDS) -> str:
    """Return a "did you mean" hint for ``word`` or an empty string.

    Args:
        word: the offending text.
        candidates: the valid spellings.
    Returns:
        ``"did you mean 'when'?"`` when a close match exists, else ``""``.

    Requires: nothing.
    Ensures: the suggestion (if any) is one of ``candidates``.
    """
    match = difflib.get_close_matches(word, list(candidates), n=1, cutoff=0.75)
    return f"did you mean '{match[0]}'?" if match else ""


class CollectingErrorListener(ErrorListener):
    """ANTLR error listener that records friendly diagnostics instead of printing.

    ANTLR's default ``ConsoleErrorListener`` writes to stderr and lets the parser
    continue; we replace it (on both lexer and parser) with this listener.

    Postcondition: after parsing, :attr:`diagnostics` contains one entry per
    reported error, in the order they were reported.
    """

    def __init__(self) -> None:
        super().__init__()
        self._diagnostics: list[Diagnostic] = []

    @property
    def diagnostics(self) -> tuple[Diagnostic, ...]:
        """Recorded diagnostics (an immutable snapshot).

        Requires: nothing.
        Ensures: a new tuple each call, so callers cannot alter the listener's internal list.
        """
        return tuple(self._diagnostics)

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):  # noqa: N802 (ANTLR API)
        """Translate an ANTLR error into a :class:`Diagnostic` with a hint."""
        text = getattr(offendingSymbol, "text", None)
        message, hint = self._explain(msg, text)
        self._diagnostics.append(Diagnostic("syntax", line, column + 1, message, hint))

    @staticmethod
    def _explain(msg: str, text: str | None) -> tuple[str, str]:
        """Rewrite ANTLR's terse messages into domain language.

        Args:
            msg: ANTLR's message, e.g. ``"mismatched input 'whne' expecting ..."``.
            text: the offending token text, if any.
        Returns:
            ``(message, hint)``.
        """
        hint = ""
        if msg.startswith("token recognition error"):
            bad = msg.split("at:", 1)[-1].strip()
            return f"unexpected character {bad}", "strings use double quotes; comments start with # or //"
        if text == "<EOF>":
            if "'end'" in msg or "end" in msg:
                hint = "every rule must finish with 'end'"
            return "unexpected end of file (" + msg + ")", hint or "a rule looks incomplete"
        if text is not None and text not in KEYWORDS:
            hint = suggest(text)
        if text in ("'", "`"):
            return msg, "strings use double quotes, e.g. \"ECG\""
        if "expecting {'[', '-', NUMBER, ID, STRING}" in msg:
            return msg, "a comparison needs a value on both sides, e.g. vitals.heart_rate > 100 bpm"
        if "expecting ';'" in msg or ("missing ';'" in msg):
            hint = hint or "every action must end with ';'"
        elif "expecting {'low', 'medium', 'high', 'critical'}" in msg:
            hint = "severity must be one of low, medium, high, critical"
        elif "CASE_START" in msg and "expecting" in msg:
            hint = hint or "events are CASE_START, DOCTOR_TURN, TEST_RESULT, DIAGNOSIS"
        elif "'then'" in msg and not hint:
            hint = "a rule needs 'then' followed by at least one action"
        elif "'priority'" in msg and not hint:
            hint = "write: rule <name> priority <1-100> on <EVENT>"
        return msg, hint
