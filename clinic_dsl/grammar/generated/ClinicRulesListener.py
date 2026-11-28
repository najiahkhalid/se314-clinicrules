# Generated from ClinicRules.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .ClinicRulesParser import ClinicRulesParser
else:
    from ClinicRulesParser import ClinicRulesParser

# This class defines a complete listener for a parse tree produced by ClinicRulesParser.
class ClinicRulesListener(ParseTreeListener):

    # Enter a parse tree produced by ClinicRulesParser#program.
    def enterProgram(self, ctx:ClinicRulesParser.ProgramContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#program.
    def exitProgram(self, ctx:ClinicRulesParser.ProgramContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#ruleDecl.
    def enterRuleDecl(self, ctx:ClinicRulesParser.RuleDeclContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#ruleDecl.
    def exitRuleDecl(self, ctx:ClinicRulesParser.RuleDeclContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#event.
    def enterEvent(self, ctx:ClinicRulesParser.EventContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#event.
    def exitEvent(self, ctx:ClinicRulesParser.EventContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#orCondition.
    def enterOrCondition(self, ctx:ClinicRulesParser.OrConditionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#orCondition.
    def exitOrCondition(self, ctx:ClinicRulesParser.OrConditionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#andCondition.
    def enterAndCondition(self, ctx:ClinicRulesParser.AndConditionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#andCondition.
    def exitAndCondition(self, ctx:ClinicRulesParser.AndConditionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#notCondition.
    def enterNotCondition(self, ctx:ClinicRulesParser.NotConditionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#notCondition.
    def exitNotCondition(self, ctx:ClinicRulesParser.NotConditionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#parenCondition.
    def enterParenCondition(self, ctx:ClinicRulesParser.ParenConditionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#parenCondition.
    def exitParenCondition(self, ctx:ClinicRulesParser.ParenConditionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#comparisonCondition.
    def enterComparisonCondition(self, ctx:ClinicRulesParser.ComparisonConditionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#comparisonCondition.
    def exitComparisonCondition(self, ctx:ClinicRulesParser.ComparisonConditionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#binaryComparison.
    def enterBinaryComparison(self, ctx:ClinicRulesParser.BinaryComparisonContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#binaryComparison.
    def exitBinaryComparison(self, ctx:ClinicRulesParser.BinaryComparisonContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#knownComparison.
    def enterKnownComparison(self, ctx:ClinicRulesParser.KnownComparisonContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#knownComparison.
    def exitKnownComparison(self, ctx:ClinicRulesParser.KnownComparisonContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#compOp.
    def enterCompOp(self, ctx:ClinicRulesParser.CompOpContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#compOp.
    def exitCompOp(self, ctx:ClinicRulesParser.CompOpContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#quantityOperand.
    def enterQuantityOperand(self, ctx:ClinicRulesParser.QuantityOperandContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#quantityOperand.
    def exitQuantityOperand(self, ctx:ClinicRulesParser.QuantityOperandContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#stringOperand.
    def enterStringOperand(self, ctx:ClinicRulesParser.StringOperandContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#stringOperand.
    def exitStringOperand(self, ctx:ClinicRulesParser.StringOperandContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#boolOperand.
    def enterBoolOperand(self, ctx:ClinicRulesParser.BoolOperandContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#boolOperand.
    def exitBoolOperand(self, ctx:ClinicRulesParser.BoolOperandContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#pathOperand.
    def enterPathOperand(self, ctx:ClinicRulesParser.PathOperandContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#pathOperand.
    def exitPathOperand(self, ctx:ClinicRulesParser.PathOperandContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#listOperand.
    def enterListOperand(self, ctx:ClinicRulesParser.ListOperandContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#listOperand.
    def exitListOperand(self, ctx:ClinicRulesParser.ListOperandContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#literal.
    def enterLiteral(self, ctx:ClinicRulesParser.LiteralContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#literal.
    def exitLiteral(self, ctx:ClinicRulesParser.LiteralContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#quantity.
    def enterQuantity(self, ctx:ClinicRulesParser.QuantityContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#quantity.
    def exitQuantity(self, ctx:ClinicRulesParser.QuantityContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#signedNumber.
    def enterSignedNumber(self, ctx:ClinicRulesParser.SignedNumberContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#signedNumber.
    def exitSignedNumber(self, ctx:ClinicRulesParser.SignedNumberContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#path.
    def enterPath(self, ctx:ClinicRulesParser.PathContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#path.
    def exitPath(self, ctx:ClinicRulesParser.PathContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#flagAction.
    def enterFlagAction(self, ctx:ClinicRulesParser.FlagActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#flagAction.
    def exitFlagAction(self, ctx:ClinicRulesParser.FlagActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#injectPromptAction.
    def enterInjectPromptAction(self, ctx:ClinicRulesParser.InjectPromptActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#injectPromptAction.
    def exitInjectPromptAction(self, ctx:ClinicRulesParser.InjectPromptActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#requireTestAction.
    def enterRequireTestAction(self, ctx:ClinicRulesParser.RequireTestActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#requireTestAction.
    def exitRequireTestAction(self, ctx:ClinicRulesParser.RequireTestActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#denyTestAction.
    def enterDenyTestAction(self, ctx:ClinicRulesParser.DenyTestActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#denyTestAction.
    def exitDenyTestAction(self, ctx:ClinicRulesParser.DenyTestActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#blockDiagnosisAction.
    def enterBlockDiagnosisAction(self, ctx:ClinicRulesParser.BlockDiagnosisActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#blockDiagnosisAction.
    def exitBlockDiagnosisAction(self, ctx:ClinicRulesParser.BlockDiagnosisActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#stopAction.
    def enterStopAction(self, ctx:ClinicRulesParser.StopActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#stopAction.
    def exitStopAction(self, ctx:ClinicRulesParser.StopActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#logAction.
    def enterLogAction(self, ctx:ClinicRulesParser.LogActionContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#logAction.
    def exitLogAction(self, ctx:ClinicRulesParser.LogActionContext):
        pass


    # Enter a parse tree produced by ClinicRulesParser#level.
    def enterLevel(self, ctx:ClinicRulesParser.LevelContext):
        pass

    # Exit a parse tree produced by ClinicRulesParser#level.
    def exitLevel(self, ctx:ClinicRulesParser.LevelContext):
        pass



del ClinicRulesParser