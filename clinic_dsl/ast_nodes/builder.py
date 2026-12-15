"""Visitor that turns an ANTLR parse tree into the immutable AST of :mod:`nodes`.

Why a *visitor* and not a listener?  A listener is driven by the tree walker
and its callbacks return nothing, so building a tree means keeping a manual
stack.  A visitor's ``visitX`` methods *return* values, so each method simply
returns the AST node for its sub-tree -- a direct, recursive translation.
"""
from __future__ import annotations

from ..grammar.generated.ClinicRulesParser import ClinicRulesParser
from ..grammar.generated.ClinicRulesVisitor import ClinicRulesVisitor
from .nodes import (
    Action, ActionKind, And, CompOp, Comparison, Condition, Event, FieldPath,
    KnownCheck, ListLit, Not, Operand, Or, Program, Quantity, Rule, Severity, StringLit,
)

_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


def unquote(token_text: str) -> str:
    """Strip the quotes of a STRING token and resolve ``\\n \\t \\" \\\\``.

    Args:
        token_text: raw token text including the surrounding quotes.
    Returns:
        The literal value.

    Requires: ``token_text`` is a STRING token (starts and ends with ``"``).
    Ensures: inverse of ``printer.quote``.
    """
    body = token_text[1:-1]
    out: list[str] = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            out.append(_ESCAPES.get(body[i + 1], body[i + 1]))
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


class AstBuilder(ClinicRulesVisitor):
    """Builds :class:`~clinic_dsl.ast_nodes.nodes.Program` from a ``program`` parse tree.

    Precondition: the parse tree came from a parse with **no** syntax errors
    (``parse_rules`` guarantees this), so every expected child exists.
    """

    # ---------------------------------------------------------------- program

    def visitProgram(self, ctx: ClinicRulesParser.ProgramContext) -> Program:
        return Program(tuple(self.visit(r) for r in ctx.ruleDecl()))

    def visitRuleDecl(self, ctx: ClinicRulesParser.RuleDeclContext) -> Rule:
        condition = self.visit(ctx.condition()) if ctx.condition() is not None else None
        return Rule(
            name=ctx.name.text,
            priority=self._number(ctx.priority),
            once=ctx.ONCE() is not None,
            event=Event(ctx.event().getText()),
            condition=condition,
            actions=tuple(self.visit(a) for a in ctx.action()),
            line=ctx.start.line,
            column=ctx.start.column + 1,
        )

    # ------------------------------------------------------------- conditions

    def visitParenCondition(self, ctx) -> Condition:
        return self.visit(ctx.condition())

    def visitComparisonCondition(self, ctx) -> Condition:
        return self.visit(ctx.comparison())

    def visitNotCondition(self, ctx) -> Condition:
        return Not(self.visit(ctx.condition()))

    def visitAndCondition(self, ctx) -> Condition:
        return And(self.visit(ctx.condition(0)), self.visit(ctx.condition(1)))

    def visitOrCondition(self, ctx) -> Condition:
        return Or(self.visit(ctx.condition(0)), self.visit(ctx.condition(1)))

    def visitBinaryComparison(self, ctx) -> Comparison:
        return Comparison(
            left=self.visit(ctx.left),
            op=CompOp(ctx.op.getText()),
            right=self.visit(ctx.right),
            line=ctx.start.line,
            column=ctx.start.column + 1,
        )

    def visitKnownComparison(self, ctx) -> KnownCheck:
        return KnownCheck(
            operand=self.visit(ctx.operand()),
            known=ctx.KNOWN() is not None,
            line=ctx.start.line,
            column=ctx.start.column + 1,
        )

    # --------------------------------------------------------------- operands

    def visitQuantityOperand(self, ctx) -> Operand:
        return self.visit(ctx.quantity())

    def visitStringOperand(self, ctx) -> Operand:
        return StringLit(unquote(ctx.STRING().getText()))

    def visitPathOperand(self, ctx) -> Operand:
        path = ctx.path()
        return FieldPath(tuple(t.getText() for t in path.ID()), line=path.start.line, column=path.start.column + 1)

    def visitListOperand(self, ctx) -> Operand:
        return ListLit(tuple(self.visit(item) for item in ctx.literal()))

    def visitLiteral(self, ctx):
        if ctx.quantity() is not None:
            return self.visit(ctx.quantity())
        return StringLit(unquote(ctx.STRING().getText()))

    def visitQuantity(self, ctx) -> Quantity:
        unit = None
        if ctx.unit is not None:
            unit = ctx.unit.text
        elif ctx.PERCENT() is not None:
            unit = "%"
        return Quantity(self._number(ctx.signedNumber()), unit)

    # ---------------------------------------------------------------- actions

    def visitFlagAction(self, ctx) -> Action:
        return self._action(ctx, ActionKind.FLAG, unquote(ctx.message.text), severity=Severity(ctx.level().getText()))

    def visitInjectPromptAction(self, ctx) -> Action:
        return self._action(ctx, ActionKind.INJECT_PROMPT, unquote(ctx.message.text))

    def visitRequireTestAction(self, ctx) -> Action:
        reason = unquote(ctx.message.text) if ctx.message is not None else ""
        return self._action(ctx, ActionKind.REQUIRE_TEST, reason, test=unquote(ctx.test.text))

    def visitDenyTestAction(self, ctx) -> Action:
        return self._action(ctx, ActionKind.DENY_TEST, unquote(ctx.message.text))

    def visitBlockDiagnosisAction(self, ctx) -> Action:
        return self._action(ctx, ActionKind.BLOCK_DIAGNOSIS, unquote(ctx.message.text))

    def visitStopAction(self, ctx) -> Action:
        return self._action(ctx, ActionKind.STOP_CONSULTATION, unquote(ctx.message.text))

    def visitLogAction(self, ctx) -> Action:
        return self._action(ctx, ActionKind.LOG, unquote(ctx.message.text))

    # ---------------------------------------------------------------- helpers

    @staticmethod
    def _action(ctx, kind: ActionKind, message: str, severity: Severity | None = None, test: str | None = None) -> Action:
        return Action(kind, message, severity, test, line=ctx.start.line, column=ctx.start.column + 1)

    @staticmethod
    def _number(ctx: ClinicRulesParser.SignedNumberContext) -> float:
        value = float(ctx.NUMBER().getText())
        return -value if ctx.MINUS() is not None else value
