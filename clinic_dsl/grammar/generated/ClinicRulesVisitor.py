# Generated from ClinicRules.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .ClinicRulesParser import ClinicRulesParser
else:
    from ClinicRulesParser import ClinicRulesParser

# This class defines a complete generic visitor for a parse tree produced by ClinicRulesParser.

class ClinicRulesVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by ClinicRulesParser#program.
    def visitProgram(self, ctx:ClinicRulesParser.ProgramContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#ruleDecl.
    def visitRuleDecl(self, ctx:ClinicRulesParser.RuleDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#event.
    def visitEvent(self, ctx:ClinicRulesParser.EventContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#orCondition.
    def visitOrCondition(self, ctx:ClinicRulesParser.OrConditionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#andCondition.
    def visitAndCondition(self, ctx:ClinicRulesParser.AndConditionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#notCondition.
    def visitNotCondition(self, ctx:ClinicRulesParser.NotConditionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#parenCondition.
    def visitParenCondition(self, ctx:ClinicRulesParser.ParenConditionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#comparisonCondition.
    def visitComparisonCondition(self, ctx:ClinicRulesParser.ComparisonConditionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#binaryComparison.
    def visitBinaryComparison(self, ctx:ClinicRulesParser.BinaryComparisonContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#knownComparison.
    def visitKnownComparison(self, ctx:ClinicRulesParser.KnownComparisonContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#compOp.
    def visitCompOp(self, ctx:ClinicRulesParser.CompOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#quantityOperand.
    def visitQuantityOperand(self, ctx:ClinicRulesParser.QuantityOperandContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#stringOperand.
    def visitStringOperand(self, ctx:ClinicRulesParser.StringOperandContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#boolOperand.
    def visitBoolOperand(self, ctx:ClinicRulesParser.BoolOperandContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#pathOperand.
    def visitPathOperand(self, ctx:ClinicRulesParser.PathOperandContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#listOperand.
    def visitListOperand(self, ctx:ClinicRulesParser.ListOperandContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#literal.
    def visitLiteral(self, ctx:ClinicRulesParser.LiteralContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#quantity.
    def visitQuantity(self, ctx:ClinicRulesParser.QuantityContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#signedNumber.
    def visitSignedNumber(self, ctx:ClinicRulesParser.SignedNumberContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#path.
    def visitPath(self, ctx:ClinicRulesParser.PathContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#flagAction.
    def visitFlagAction(self, ctx:ClinicRulesParser.FlagActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#injectPromptAction.
    def visitInjectPromptAction(self, ctx:ClinicRulesParser.InjectPromptActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#requireTestAction.
    def visitRequireTestAction(self, ctx:ClinicRulesParser.RequireTestActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#denyTestAction.
    def visitDenyTestAction(self, ctx:ClinicRulesParser.DenyTestActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#blockDiagnosisAction.
    def visitBlockDiagnosisAction(self, ctx:ClinicRulesParser.BlockDiagnosisActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#stopAction.
    def visitStopAction(self, ctx:ClinicRulesParser.StopActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#logAction.
    def visitLogAction(self, ctx:ClinicRulesParser.LogActionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ClinicRulesParser#level.
    def visitLevel(self, ctx:ClinicRulesParser.LevelContext):
        return self.visitChildren(ctx)



del ClinicRulesParser