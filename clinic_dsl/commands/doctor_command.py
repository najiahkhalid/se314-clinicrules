"""Parser for the doctor agent's command language (``DoctorCommand.g4``).

Replaces upstream's substring tests (``"DIAGNOSIS READY" in text``) when
``agentclinic.py --command_parser`` is given.  A keyword is a command only
when it starts a sentence, and arguments are extracted and validated.

Resolution of one utterance into a single ``kind``:

* any syntax error (e.g. ``DIAGNOSIS READY:`` with nothing after it) -> ``invalid``
* a diagnosis together with a test request -> ``invalid`` (ambiguous)
* a diagnosis -> ``diagnosis``
* one or more test requests -> ``request_test`` (``tests`` lists them all)
* only ``REQUEST IMAGES`` -> ``request_images``
* no command -> ``question``
"""
from __future__ import annotations

from dataclasses import dataclass

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

from ..grammar.generated.DoctorCommandLexer import DoctorCommandLexer
from ..grammar.generated.DoctorCommandParser import DoctorCommandParser
from ..grammar.generated.DoctorCommandVisitor import DoctorCommandVisitor


@dataclass(frozen=True)
class DoctorCommand:
    """One command found in an utterance.

    Attributes:
        kind: ``request_test``, ``request_images`` or ``diagnosis``.
        argument: test name or diagnosis text ("" for images).
    """

    kind: str
    argument: str = ""


@dataclass(frozen=True)
class ParsedUtterance:
    """Result of parsing one doctor utterance (immutable).

    Attributes:
        text: the original utterance.
        commands: commands in order of appearance.
        errors: human-readable problems ("" free means valid).
    """

    text: str
    commands: tuple[DoctorCommand, ...] = ()
    errors: tuple[str, ...] = ()

    @property
    def kind(self) -> str:
        """The single resolved kind (see module docstring).

        Requires: nothing.
        Ensures: one of ``invalid``, ``diagnosis``, ``request_test``, ``request_images``, ``question``.
        """
        kinds = {c.kind for c in self.commands}
        if self.errors or ("diagnosis" in kinds and "request_test" in kinds):
            return "invalid"
        if "diagnosis" in kinds:
            return "diagnosis"
        if "request_test" in kinds:
            return "request_test"
        if "request_images" in kinds:
            return "request_images"
        return "question"

    @property
    def problems(self) -> tuple[str, ...]:
        """Errors plus the ambiguity problem, if any.

        Requires: nothing.
        Ensures: empty exactly when the utterance has no syntax error and no diagnosis+test clash.
        """
        kinds = {c.kind for c in self.commands}
        extra = ("both a diagnosis and a test request in one message",) if {"diagnosis", "request_test"} <= kinds else ()
        return self.errors + extra

    @property
    def requests_images(self) -> bool:
        """True if a ``REQUEST IMAGES`` command is present.

        Requires: nothing.
        Ensures: ``True`` exactly when some command has kind ``request_images``.
        """
        return any(c.kind == "request_images" for c in self.commands)

    @property
    def tests(self) -> tuple[str, ...]:
        """All requested test names, in order.

        Requires: nothing.
        Ensures: one name per ``request_test`` command, in order of appearance.
        """
        return tuple(c.argument for c in self.commands if c.kind == "request_test")

    @property
    def diagnosis(self) -> str | None:
        """The diagnosis text, or ``None``.

        Requires: nothing.
        Ensures: the argument of the first ``diagnosis`` command, or ``None`` if there is none.
        """
        for c in self.commands:
            if c.kind == "diagnosis":
                return c.argument
        return None

    def correction_message(self) -> str:
        """Feedback for the doctor agent when ``kind == 'invalid'``.

        Returns:
            A message listing the problems and the three legal command forms.

        Requires: nothing (meaningful when ``kind == "invalid"``).
        Ensures: mentions every entry of ``problems``.
        """
        return ("[Command error] " + "; ".join(self.problems) +
                ". Use exactly one of: 'REQUEST TEST: <test>', 'REQUEST IMAGES', 'DIAGNOSIS READY: <diagnosis>'.")


class _Listener(ErrorListener):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):  # noqa: N802
        text = getattr(offendingSymbol, "text", "") or ""
        if text == "<EOF>" or "missing" in msg or "expecting" in msg:
            self.messages.append("a command is missing its argument or ':' (" + msg + ")")
        else:
            self.messages.append(msg)


class _Extractor(DoctorCommandVisitor):
    """Collects commands; arguments are sliced from the original text so spacing is kept."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.commands: list[DoctorCommand] = []

    def _slice(self, ctx) -> str:
        if ctx is None or ctx.start is None or ctx.stop is None or ctx.stop.stop < ctx.start.start:
            return ""
        return self.source[ctx.start.start: ctx.stop.stop + 1].strip().strip("*\"'`").strip()

    def visitRequestTest(self, ctx):
        self.commands.append(DoctorCommand("request_test", self._slice(ctx.testName())))

    def visitRequestImages(self, ctx):
        self.commands.append(DoctorCommand("request_images"))

    def visitDiagnosisReady(self, ctx):
        self.commands.append(DoctorCommand("diagnosis", self._slice(ctx.diagnosisText()).rstrip(".!? ")))


def parse_doctor_utterance(text: str) -> ParsedUtterance:
    """Parse one doctor utterance.

    Args:
        text: what the doctor agent said (any string; never raises on bad input).
    Returns:
        A :class:`ParsedUtterance`.

    Requires: nothing -- any string (or ``None``) is accepted.
    Ensures: never raises on bad input; ``result.text == text``.
    """
    source = "\n" + (text or "")  # leading newline = sentence boundary for the first sentence
    listener = _Listener()
    lexer = DoctorCommandLexer(InputStream(source))
    lexer.removeErrorListeners()
    lexer.addErrorListener(listener)
    parser = DoctorCommandParser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(listener)
    tree = parser.utterance()
    extractor = _Extractor(source)
    extractor.visit(tree)
    errors = list(listener.messages)
    for c in extractor.commands:
        if c.kind != "request_images" and not c.argument:
            errors.append(f"{c.kind.replace('_', ' ')} without an argument")
    return ParsedUtterance(text or "", tuple(extractor.commands), tuple(dict.fromkeys(errors)))
