"""Front end: rule text -> tokens -> parse tree -> AST.

This is the only module that touches ANTLR for ClinicRules.

6.102 mapping: reading 12 (grammars and parsing -- Phase 2 owns the grammar; this module only
adds the *robustness* contract below), reading 04 (specs), reading 13 (BUG-6).
"""
from __future__ import annotations

from pathlib import Path

from antlr4 import CommonTokenStream, InputStream

from .ast_nodes.builder import AstBuilder
from .ast_nodes.nodes import Program
from .errors import ClinicRulesSyntaxError, CollectingErrorListener, Diagnostic
from .grammar.generated.ClinicRulesLexer import ClinicRulesLexer
from .grammar.generated.ClinicRulesParser import ClinicRulesParser


def make_parser(text: str) -> tuple[ClinicRulesParser, CollectingErrorListener]:
    """Create a parser for ``text`` with our listener installed on lexer and parser.

    Args:
        text: ClinicRules source.
    Returns:
        ``(parser, listener)``; nothing has been parsed yet.

    Requires: ``text`` is a string.
    Ensures: ANTLR's console listener is removed from both lexer and parser; ``listener`` collects every error.
    """
    listener = CollectingErrorListener()
    lexer = ClinicRulesLexer(InputStream(text))
    lexer.removeErrorListeners()  # drop ANTLR's ConsoleErrorListener (prints to stderr)
    lexer.addErrorListener(listener)
    parser = ClinicRulesParser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(listener)
    return parser, listener


def parse_tree(text: str, source_name: str = "<rules>") -> ClinicRulesParser.ProgramContext:
    """Parse ``text`` and return the raw ANTLR parse tree.

    Args:
        text: ClinicRules source.
        source_name: file name shown in diagnostics.
    Returns:
        The ANTLR parse tree of the whole program.
    Raises:
        ClinicRulesSyntaxError: if the lexer or parser reported any error, or the input is nested
            so deeply that the parser's recursion limit was reached.

    Requires: ``text`` is a string.
    Ensures: never lets a ``RecursionError`` escape; on success the tree has no syntax errors.
    """
    parser, listener = make_parser(text)
    try:
        tree = parser.program()
    except RecursionError:
        raise ClinicRulesSyntaxError([_too_deep()], source_name) from None
    if listener.diagnostics:
        raise ClinicRulesSyntaxError(listener.diagnostics, source_name)
    return tree


def parse_rules(text: str, source_name: str = "<rules>") -> Program:
    """Parse ClinicRules source into an immutable :class:`Program` AST.

    Args:
        text: rule source.
        source_name: file name shown in diagnostics.
    Returns:
        The AST.  No semantic checks are performed here (see ``semantics.checker``).
    Raises:
        ClinicRulesSyntaxError: with every syntax error found (line:column + hint).

    Requires: ``text`` is a string.
    Ensures: the returned program contains every rule in source order; the only exception that can
        escape is :class:`ClinicRulesSyntaxError` (never ``RecursionError``).
    """
    tree = parse_tree(text, source_name)
    try:
        return AstBuilder().visit(tree)
    except RecursionError:
        raise ClinicRulesSyntaxError([_too_deep()], source_name) from None


def _too_deep() -> Diagnostic:
    return Diagnostic("syntax", 1, 1, "condition is nested too deeply",
                      "split the condition into several rules; a few hundred nested and/or/not levels are the limit")


def parse_file(path: str | Path) -> Program:
    """Read and parse a ``.crl`` file (UTF-8).

    Args:
        path: file to read.
    Returns:
        The parsed program.
    Raises:
        OSError: if the file cannot be read.
        ClinicRulesSyntaxError: on syntax errors.

    Requires: ``path`` names a UTF-8 text file.
    Ensures: same as :func:`parse_rules` applied to the file's text.
    """
    p = Path(path)
    return parse_rules(p.read_text(encoding="utf-8"), source_name=str(p))
