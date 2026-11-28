# Generated from ClinicRules.g4 by ANTLR 4.13.2
# encoding: utf-8
from antlr4 import *
from io import StringIO
import sys
if sys.version_info[1] > 5:
	from typing import TextIO
else:
	from typing.io import TextIO

def serializedATN():
    return [
        4,1,56,162,2,0,7,0,2,1,7,1,2,2,7,2,2,3,7,3,2,4,7,4,2,5,7,5,2,6,7,
        6,2,7,7,7,2,8,7,8,2,9,7,9,2,10,7,10,2,11,7,11,2,12,7,12,1,0,5,0,
        28,8,0,10,0,12,0,31,9,0,1,0,1,0,1,1,1,1,1,1,1,1,1,1,3,1,40,8,1,1,
        1,1,1,1,1,1,1,3,1,46,8,1,1,1,1,1,4,1,50,8,1,11,1,12,1,51,1,1,1,1,
        1,2,1,2,1,3,1,3,1,3,1,3,1,3,1,3,1,3,1,3,3,3,66,8,3,1,3,1,3,1,3,1,
        3,1,3,1,3,5,3,74,8,3,10,3,12,3,77,9,3,1,4,1,4,1,4,1,4,1,4,1,4,1,
        4,1,4,3,4,87,8,4,1,5,1,5,1,6,1,6,1,6,1,6,1,6,1,6,1,6,1,6,5,6,99,
        8,6,10,6,12,6,102,9,6,3,6,104,8,6,1,6,3,6,107,8,6,1,7,1,7,3,7,111,
        8,7,1,8,1,8,1,8,3,8,116,8,8,1,9,3,9,119,8,9,1,9,1,9,1,10,1,10,1,
        10,4,10,126,8,10,11,10,12,10,127,1,11,1,11,1,11,1,11,1,11,1,11,1,
        11,1,11,1,11,1,11,1,11,1,11,1,11,3,11,143,8,11,1,11,1,11,1,11,1,
        11,1,11,1,11,1,11,1,11,1,11,1,11,1,11,1,11,1,11,3,11,158,8,11,1,
        12,1,12,1,12,0,1,6,13,0,2,4,6,8,10,12,14,16,18,20,22,24,0,5,1,0,
        31,34,1,0,14,15,2,0,11,12,35,40,1,0,16,17,1,0,27,30,175,0,29,1,0,
        0,0,2,34,1,0,0,0,4,55,1,0,0,0,6,65,1,0,0,0,8,86,1,0,0,0,10,88,1,
        0,0,0,12,106,1,0,0,0,14,110,1,0,0,0,16,112,1,0,0,0,18,118,1,0,0,
        0,20,122,1,0,0,0,22,157,1,0,0,0,24,159,1,0,0,0,26,28,3,2,1,0,27,
        26,1,0,0,0,28,31,1,0,0,0,29,27,1,0,0,0,29,30,1,0,0,0,30,32,1,0,0,
        0,31,29,1,0,0,0,32,33,5,0,0,1,33,1,1,0,0,0,34,35,5,1,0,0,35,36,5,
        51,0,0,36,37,5,2,0,0,37,39,3,18,9,0,38,40,5,3,0,0,39,38,1,0,0,0,
        39,40,1,0,0,0,40,41,1,0,0,0,41,42,5,4,0,0,42,45,3,4,2,0,43,44,5,
        5,0,0,44,46,3,6,3,0,45,43,1,0,0,0,45,46,1,0,0,0,46,47,1,0,0,0,47,
        49,5,6,0,0,48,50,3,22,11,0,49,48,1,0,0,0,50,51,1,0,0,0,51,49,1,0,
        0,0,51,52,1,0,0,0,52,53,1,0,0,0,53,54,5,7,0,0,54,3,1,0,0,0,55,56,
        7,0,0,0,56,5,1,0,0,0,57,58,6,3,-1,0,58,59,5,41,0,0,59,60,3,6,3,0,
        60,61,5,42,0,0,61,66,1,0,0,0,62,66,3,8,4,0,63,64,5,10,0,0,64,66,
        3,6,3,3,65,57,1,0,0,0,65,62,1,0,0,0,65,63,1,0,0,0,66,75,1,0,0,0,
        67,68,10,2,0,0,68,69,5,8,0,0,69,74,3,6,3,3,70,71,10,1,0,0,71,72,
        5,9,0,0,72,74,3,6,3,2,73,67,1,0,0,0,73,70,1,0,0,0,74,77,1,0,0,0,
        75,73,1,0,0,0,75,76,1,0,0,0,76,7,1,0,0,0,77,75,1,0,0,0,78,79,3,12,
        6,0,79,80,3,10,5,0,80,81,3,12,6,0,81,87,1,0,0,0,82,83,3,12,6,0,83,
        84,5,13,0,0,84,85,7,1,0,0,85,87,1,0,0,0,86,78,1,0,0,0,86,82,1,0,
        0,0,87,9,1,0,0,0,88,89,7,2,0,0,89,11,1,0,0,0,90,107,3,16,8,0,91,
        107,5,52,0,0,92,107,7,3,0,0,93,107,3,20,10,0,94,103,5,43,0,0,95,
        100,3,14,7,0,96,97,5,45,0,0,97,99,3,14,7,0,98,96,1,0,0,0,99,102,
        1,0,0,0,100,98,1,0,0,0,100,101,1,0,0,0,101,104,1,0,0,0,102,100,1,
        0,0,0,103,95,1,0,0,0,103,104,1,0,0,0,104,105,1,0,0,0,105,107,5,44,
        0,0,106,90,1,0,0,0,106,91,1,0,0,0,106,92,1,0,0,0,106,93,1,0,0,0,
        106,94,1,0,0,0,107,13,1,0,0,0,108,111,3,16,8,0,109,111,5,52,0,0,
        110,108,1,0,0,0,110,109,1,0,0,0,111,15,1,0,0,0,112,115,3,18,9,0,
        113,116,5,51,0,0,114,116,5,49,0,0,115,113,1,0,0,0,115,114,1,0,0,
        0,115,116,1,0,0,0,116,17,1,0,0,0,117,119,5,48,0,0,118,117,1,0,0,
        0,118,119,1,0,0,0,119,120,1,0,0,0,120,121,5,50,0,0,121,19,1,0,0,
        0,122,125,5,51,0,0,123,124,5,47,0,0,124,126,5,51,0,0,125,123,1,0,
        0,0,126,127,1,0,0,0,127,125,1,0,0,0,127,128,1,0,0,0,128,21,1,0,0,
        0,129,130,5,20,0,0,130,131,5,52,0,0,131,132,5,18,0,0,132,133,3,24,
        12,0,133,134,5,46,0,0,134,158,1,0,0,0,135,136,5,21,0,0,136,137,5,
        52,0,0,137,158,5,46,0,0,138,139,5,22,0,0,139,142,5,52,0,0,140,141,
        5,19,0,0,141,143,5,52,0,0,142,140,1,0,0,0,142,143,1,0,0,0,143,144,
        1,0,0,0,144,158,5,46,0,0,145,146,5,23,0,0,146,147,5,52,0,0,147,158,
        5,46,0,0,148,149,5,24,0,0,149,150,5,52,0,0,150,158,5,46,0,0,151,
        152,5,25,0,0,152,153,5,52,0,0,153,158,5,46,0,0,154,155,5,26,0,0,
        155,156,5,52,0,0,156,158,5,46,0,0,157,129,1,0,0,0,157,135,1,0,0,
        0,157,138,1,0,0,0,157,145,1,0,0,0,157,148,1,0,0,0,157,151,1,0,0,
        0,157,154,1,0,0,0,158,23,1,0,0,0,159,160,7,4,0,0,160,25,1,0,0,0,
        17,29,39,45,51,65,73,75,86,100,103,106,110,115,118,127,142,157
    ]

class ClinicRulesParser ( Parser ):

    grammarFileName = "ClinicRules.g4"

    atn = ATNDeserializer().deserialize(serializedATN())

    decisionsToDFA = [ DFA(ds, i) for i, ds in enumerate(atn.decisionToState) ]

    sharedContextCache = PredictionContextCache()

    literalNames = [ "<INVALID>", "'rule'", "'priority'", "'once'", "'on'", 
                     "'when'", "'then'", "'end'", "'and'", "'or'", "'not'", 
                     "'in'", "'contains'", "'is'", "'known'", "'unknown'", 
                     "'true'", "'false'", "'severity'", "'because'", "'flag'", 
                     "'inject_prompt'", "'require_test'", "'deny_test'", 
                     "'block_diagnosis'", "'stop_consultation'", "'log'", 
                     "'low'", "'medium'", "'high'", "'critical'", "'CASE_START'", 
                     "'DOCTOR_TURN'", "'TEST_RESULT'", "'DIAGNOSIS'", "'=='", 
                     "'!='", "'<='", "'>='", "'<'", "'>'", "'('", "')'", 
                     "'['", "']'", "','", "';'", "'.'", "'-'", "'%'" ]

    symbolicNames = [ "<INVALID>", "RULE", "PRIORITY", "ONCE", "ON", "WHEN", 
                      "THEN", "END", "AND", "OR", "NOT", "IN", "CONTAINS", 
                      "IS", "KNOWN", "UNKNOWN", "TRUE", "FALSE", "SEVERITY", 
                      "BECAUSE", "FLAG", "INJECT_PROMPT", "REQUIRE_TEST", 
                      "DENY_TEST", "BLOCK_DIAGNOSIS", "STOP_CONSULTATION", 
                      "LOG", "LOW", "MEDIUM", "HIGH", "CRITICAL", "CASE_START", 
                      "DOCTOR_TURN", "TEST_RESULT", "DIAGNOSIS", "EQ", "NEQ", 
                      "LE", "GE", "LT", "GT", "LPAREN", "RPAREN", "LBRACK", 
                      "RBRACK", "COMMA", "SEMI", "DOT", "MINUS", "PERCENT", 
                      "NUMBER", "ID", "STRING", "LINE_COMMENT", "BLOCK_COMMENT", 
                      "WS", "ERROR_CHAR" ]

    RULE_program = 0
    RULE_ruleDecl = 1
    RULE_event = 2
    RULE_condition = 3
    RULE_comparison = 4
    RULE_compOp = 5
    RULE_operand = 6
    RULE_literal = 7
    RULE_quantity = 8
    RULE_signedNumber = 9
    RULE_path = 10
    RULE_action = 11
    RULE_level = 12

    ruleNames =  [ "program", "ruleDecl", "event", "condition", "comparison", 
                   "compOp", "operand", "literal", "quantity", "signedNumber", 
                   "path", "action", "level" ]

    EOF = Token.EOF
    RULE=1
    PRIORITY=2
    ONCE=3
    ON=4
    WHEN=5
    THEN=6
    END=7
    AND=8
    OR=9
    NOT=10
    IN=11
    CONTAINS=12
    IS=13
    KNOWN=14
    UNKNOWN=15
    TRUE=16
    FALSE=17
    SEVERITY=18
    BECAUSE=19
    FLAG=20
    INJECT_PROMPT=21
    REQUIRE_TEST=22
    DENY_TEST=23
    BLOCK_DIAGNOSIS=24
    STOP_CONSULTATION=25
    LOG=26
    LOW=27
    MEDIUM=28
    HIGH=29
    CRITICAL=30
    CASE_START=31
    DOCTOR_TURN=32
    TEST_RESULT=33
    DIAGNOSIS=34
    EQ=35
    NEQ=36
    LE=37
    GE=38
    LT=39
    GT=40
    LPAREN=41
    RPAREN=42
    LBRACK=43
    RBRACK=44
    COMMA=45
    SEMI=46
    DOT=47
    MINUS=48
    PERCENT=49
    NUMBER=50
    ID=51
    STRING=52
    LINE_COMMENT=53
    BLOCK_COMMENT=54
    WS=55
    ERROR_CHAR=56

    def __init__(self, input:TokenStream, output:TextIO = sys.stdout):
        super().__init__(input, output)
        self.checkVersion("4.13.2")
        self._interp = ParserATNSimulator(self, self.atn, self.decisionsToDFA, self.sharedContextCache)
        self._predicates = None




    class ProgramContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def EOF(self):
            return self.getToken(ClinicRulesParser.EOF, 0)

        def ruleDecl(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ClinicRulesParser.RuleDeclContext)
            else:
                return self.getTypedRuleContext(ClinicRulesParser.RuleDeclContext,i)


        def getRuleIndex(self):
            return ClinicRulesParser.RULE_program

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterProgram" ):
                listener.enterProgram(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitProgram" ):
                listener.exitProgram(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitProgram" ):
                return visitor.visitProgram(self)
            else:
                return visitor.visitChildren(self)




    def program(self):

        localctx = ClinicRulesParser.ProgramContext(self, self._ctx, self.state)
        self.enterRule(localctx, 0, self.RULE_program)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 29
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==1:
                self.state = 26
                self.ruleDecl()
                self.state = 31
                self._errHandler.sync(self)
                _la = self._input.LA(1)

            self.state = 32
            self.match(ClinicRulesParser.EOF)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class RuleDeclContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.name = None # Token
            self.priority = None # SignedNumberContext

        def RULE(self):
            return self.getToken(ClinicRulesParser.RULE, 0)

        def PRIORITY(self):
            return self.getToken(ClinicRulesParser.PRIORITY, 0)

        def ON(self):
            return self.getToken(ClinicRulesParser.ON, 0)

        def event(self):
            return self.getTypedRuleContext(ClinicRulesParser.EventContext,0)


        def THEN(self):
            return self.getToken(ClinicRulesParser.THEN, 0)

        def END(self):
            return self.getToken(ClinicRulesParser.END, 0)

        def ID(self):
            return self.getToken(ClinicRulesParser.ID, 0)

        def signedNumber(self):
            return self.getTypedRuleContext(ClinicRulesParser.SignedNumberContext,0)


        def ONCE(self):
            return self.getToken(ClinicRulesParser.ONCE, 0)

        def WHEN(self):
            return self.getToken(ClinicRulesParser.WHEN, 0)

        def condition(self):
            return self.getTypedRuleContext(ClinicRulesParser.ConditionContext,0)


        def action(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ClinicRulesParser.ActionContext)
            else:
                return self.getTypedRuleContext(ClinicRulesParser.ActionContext,i)


        def getRuleIndex(self):
            return ClinicRulesParser.RULE_ruleDecl

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterRuleDecl" ):
                listener.enterRuleDecl(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitRuleDecl" ):
                listener.exitRuleDecl(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRuleDecl" ):
                return visitor.visitRuleDecl(self)
            else:
                return visitor.visitChildren(self)




    def ruleDecl(self):

        localctx = ClinicRulesParser.RuleDeclContext(self, self._ctx, self.state)
        self.enterRule(localctx, 2, self.RULE_ruleDecl)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 34
            self.match(ClinicRulesParser.RULE)
            self.state = 35
            localctx.name = self.match(ClinicRulesParser.ID)
            self.state = 36
            self.match(ClinicRulesParser.PRIORITY)
            self.state = 37
            localctx.priority = self.signedNumber()
            self.state = 39
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==3:
                self.state = 38
                self.match(ClinicRulesParser.ONCE)


            self.state = 41
            self.match(ClinicRulesParser.ON)
            self.state = 42
            self.event()
            self.state = 45
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==5:
                self.state = 43
                self.match(ClinicRulesParser.WHEN)
                self.state = 44
                self.condition(0)


            self.state = 47
            self.match(ClinicRulesParser.THEN)
            self.state = 49 
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while True:
                self.state = 48
                self.action()
                self.state = 51 
                self._errHandler.sync(self)
                _la = self._input.LA(1)
                if not ((((_la) & ~0x3f) == 0 and ((1 << _la) & 133169152) != 0)):
                    break

            self.state = 53
            self.match(ClinicRulesParser.END)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class EventContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def CASE_START(self):
            return self.getToken(ClinicRulesParser.CASE_START, 0)

        def DOCTOR_TURN(self):
            return self.getToken(ClinicRulesParser.DOCTOR_TURN, 0)

        def TEST_RESULT(self):
            return self.getToken(ClinicRulesParser.TEST_RESULT, 0)

        def DIAGNOSIS(self):
            return self.getToken(ClinicRulesParser.DIAGNOSIS, 0)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_event

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterEvent" ):
                listener.enterEvent(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitEvent" ):
                listener.exitEvent(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitEvent" ):
                return visitor.visitEvent(self)
            else:
                return visitor.visitChildren(self)




    def event(self):

        localctx = ClinicRulesParser.EventContext(self, self._ctx, self.state)
        self.enterRule(localctx, 4, self.RULE_event)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 55
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 32212254720) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ConditionContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return ClinicRulesParser.RULE_condition

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)


    class OrConditionContext(ConditionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ConditionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def condition(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ClinicRulesParser.ConditionContext)
            else:
                return self.getTypedRuleContext(ClinicRulesParser.ConditionContext,i)

        def OR(self):
            return self.getToken(ClinicRulesParser.OR, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterOrCondition" ):
                listener.enterOrCondition(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitOrCondition" ):
                listener.exitOrCondition(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitOrCondition" ):
                return visitor.visitOrCondition(self)
            else:
                return visitor.visitChildren(self)


    class AndConditionContext(ConditionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ConditionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def condition(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ClinicRulesParser.ConditionContext)
            else:
                return self.getTypedRuleContext(ClinicRulesParser.ConditionContext,i)

        def AND(self):
            return self.getToken(ClinicRulesParser.AND, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterAndCondition" ):
                listener.enterAndCondition(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitAndCondition" ):
                listener.exitAndCondition(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitAndCondition" ):
                return visitor.visitAndCondition(self)
            else:
                return visitor.visitChildren(self)


    class NotConditionContext(ConditionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ConditionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def NOT(self):
            return self.getToken(ClinicRulesParser.NOT, 0)
        def condition(self):
            return self.getTypedRuleContext(ClinicRulesParser.ConditionContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterNotCondition" ):
                listener.enterNotCondition(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitNotCondition" ):
                listener.exitNotCondition(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitNotCondition" ):
                return visitor.visitNotCondition(self)
            else:
                return visitor.visitChildren(self)


    class ParenConditionContext(ConditionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ConditionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def LPAREN(self):
            return self.getToken(ClinicRulesParser.LPAREN, 0)
        def condition(self):
            return self.getTypedRuleContext(ClinicRulesParser.ConditionContext,0)

        def RPAREN(self):
            return self.getToken(ClinicRulesParser.RPAREN, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterParenCondition" ):
                listener.enterParenCondition(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitParenCondition" ):
                listener.exitParenCondition(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitParenCondition" ):
                return visitor.visitParenCondition(self)
            else:
                return visitor.visitChildren(self)


    class ComparisonConditionContext(ConditionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ConditionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def comparison(self):
            return self.getTypedRuleContext(ClinicRulesParser.ComparisonContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterComparisonCondition" ):
                listener.enterComparisonCondition(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitComparisonCondition" ):
                listener.exitComparisonCondition(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitComparisonCondition" ):
                return visitor.visitComparisonCondition(self)
            else:
                return visitor.visitChildren(self)



    def condition(self, _p:int=0):
        _parentctx = self._ctx
        _parentState = self.state
        localctx = ClinicRulesParser.ConditionContext(self, self._ctx, _parentState)
        _prevctx = localctx
        _startState = 6
        self.enterRecursionRule(localctx, 6, self.RULE_condition, _p)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 65
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [41]:
                localctx = ClinicRulesParser.ParenConditionContext(self, localctx)
                self._ctx = localctx
                _prevctx = localctx

                self.state = 58
                self.match(ClinicRulesParser.LPAREN)
                self.state = 59
                self.condition(0)
                self.state = 60
                self.match(ClinicRulesParser.RPAREN)
                pass
            elif token in [16, 17, 43, 48, 50, 51, 52]:
                localctx = ClinicRulesParser.ComparisonConditionContext(self, localctx)
                self._ctx = localctx
                _prevctx = localctx
                self.state = 62
                self.comparison()
                pass
            elif token in [10]:
                localctx = ClinicRulesParser.NotConditionContext(self, localctx)
                self._ctx = localctx
                _prevctx = localctx
                self.state = 63
                self.match(ClinicRulesParser.NOT)
                self.state = 64
                self.condition(3)
                pass
            else:
                raise NoViableAltException(self)

            self._ctx.stop = self._input.LT(-1)
            self.state = 75
            self._errHandler.sync(self)
            _alt = self._interp.adaptivePredict(self._input,6,self._ctx)
            while _alt!=2 and _alt!=ATN.INVALID_ALT_NUMBER:
                if _alt==1:
                    if self._parseListeners is not None:
                        self.triggerExitRuleEvent()
                    _prevctx = localctx
                    self.state = 73
                    self._errHandler.sync(self)
                    la_ = self._interp.adaptivePredict(self._input,5,self._ctx)
                    if la_ == 1:
                        localctx = ClinicRulesParser.AndConditionContext(self, ClinicRulesParser.ConditionContext(self, _parentctx, _parentState))
                        self.pushNewRecursionContext(localctx, _startState, self.RULE_condition)
                        self.state = 67
                        if not self.precpred(self._ctx, 2):
                            from antlr4.error.Errors import FailedPredicateException
                            raise FailedPredicateException(self, "self.precpred(self._ctx, 2)")
                        self.state = 68
                        self.match(ClinicRulesParser.AND)
                        self.state = 69
                        self.condition(3)
                        pass

                    elif la_ == 2:
                        localctx = ClinicRulesParser.OrConditionContext(self, ClinicRulesParser.ConditionContext(self, _parentctx, _parentState))
                        self.pushNewRecursionContext(localctx, _startState, self.RULE_condition)
                        self.state = 70
                        if not self.precpred(self._ctx, 1):
                            from antlr4.error.Errors import FailedPredicateException
                            raise FailedPredicateException(self, "self.precpred(self._ctx, 1)")
                        self.state = 71
                        self.match(ClinicRulesParser.OR)
                        self.state = 72
                        self.condition(2)
                        pass

             
                self.state = 77
                self._errHandler.sync(self)
                _alt = self._interp.adaptivePredict(self._input,6,self._ctx)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.unrollRecursionContexts(_parentctx)
        return localctx


    class ComparisonContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return ClinicRulesParser.RULE_comparison

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)



    class BinaryComparisonContext(ComparisonContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ComparisonContext
            super().__init__(parser)
            self.left = None # OperandContext
            self.op = None # CompOpContext
            self.right = None # OperandContext
            self.copyFrom(ctx)

        def operand(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ClinicRulesParser.OperandContext)
            else:
                return self.getTypedRuleContext(ClinicRulesParser.OperandContext,i)

        def compOp(self):
            return self.getTypedRuleContext(ClinicRulesParser.CompOpContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterBinaryComparison" ):
                listener.enterBinaryComparison(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitBinaryComparison" ):
                listener.exitBinaryComparison(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitBinaryComparison" ):
                return visitor.visitBinaryComparison(self)
            else:
                return visitor.visitChildren(self)


    class KnownComparisonContext(ComparisonContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ComparisonContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def operand(self):
            return self.getTypedRuleContext(ClinicRulesParser.OperandContext,0)

        def IS(self):
            return self.getToken(ClinicRulesParser.IS, 0)
        def KNOWN(self):
            return self.getToken(ClinicRulesParser.KNOWN, 0)
        def UNKNOWN(self):
            return self.getToken(ClinicRulesParser.UNKNOWN, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterKnownComparison" ):
                listener.enterKnownComparison(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitKnownComparison" ):
                listener.exitKnownComparison(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitKnownComparison" ):
                return visitor.visitKnownComparison(self)
            else:
                return visitor.visitChildren(self)



    def comparison(self):

        localctx = ClinicRulesParser.ComparisonContext(self, self._ctx, self.state)
        self.enterRule(localctx, 8, self.RULE_comparison)
        self._la = 0 # Token type
        try:
            self.state = 86
            self._errHandler.sync(self)
            la_ = self._interp.adaptivePredict(self._input,7,self._ctx)
            if la_ == 1:
                localctx = ClinicRulesParser.BinaryComparisonContext(self, localctx)
                self.enterOuterAlt(localctx, 1)
                self.state = 78
                localctx.left = self.operand()
                self.state = 79
                localctx.op = self.compOp()
                self.state = 80
                localctx.right = self.operand()
                pass

            elif la_ == 2:
                localctx = ClinicRulesParser.KnownComparisonContext(self, localctx)
                self.enterOuterAlt(localctx, 2)
                self.state = 82
                self.operand()
                self.state = 83
                self.match(ClinicRulesParser.IS)
                self.state = 84
                _la = self._input.LA(1)
                if not(_la==14 or _la==15):
                    self._errHandler.recoverInline(self)
                else:
                    self._errHandler.reportMatch(self)
                    self.consume()
                pass


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class CompOpContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def EQ(self):
            return self.getToken(ClinicRulesParser.EQ, 0)

        def NEQ(self):
            return self.getToken(ClinicRulesParser.NEQ, 0)

        def LT(self):
            return self.getToken(ClinicRulesParser.LT, 0)

        def LE(self):
            return self.getToken(ClinicRulesParser.LE, 0)

        def GT(self):
            return self.getToken(ClinicRulesParser.GT, 0)

        def GE(self):
            return self.getToken(ClinicRulesParser.GE, 0)

        def IN(self):
            return self.getToken(ClinicRulesParser.IN, 0)

        def CONTAINS(self):
            return self.getToken(ClinicRulesParser.CONTAINS, 0)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_compOp

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterCompOp" ):
                listener.enterCompOp(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitCompOp" ):
                listener.exitCompOp(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitCompOp" ):
                return visitor.visitCompOp(self)
            else:
                return visitor.visitChildren(self)




    def compOp(self):

        localctx = ClinicRulesParser.CompOpContext(self, self._ctx, self.state)
        self.enterRule(localctx, 10, self.RULE_compOp)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 88
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 2164663523328) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class OperandContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return ClinicRulesParser.RULE_operand

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)



    class BoolOperandContext(OperandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.OperandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def TRUE(self):
            return self.getToken(ClinicRulesParser.TRUE, 0)
        def FALSE(self):
            return self.getToken(ClinicRulesParser.FALSE, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterBoolOperand" ):
                listener.enterBoolOperand(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitBoolOperand" ):
                listener.exitBoolOperand(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitBoolOperand" ):
                return visitor.visitBoolOperand(self)
            else:
                return visitor.visitChildren(self)


    class StringOperandContext(OperandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.OperandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterStringOperand" ):
                listener.enterStringOperand(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitStringOperand" ):
                listener.exitStringOperand(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitStringOperand" ):
                return visitor.visitStringOperand(self)
            else:
                return visitor.visitChildren(self)


    class PathOperandContext(OperandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.OperandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def path(self):
            return self.getTypedRuleContext(ClinicRulesParser.PathContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterPathOperand" ):
                listener.enterPathOperand(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitPathOperand" ):
                listener.exitPathOperand(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitPathOperand" ):
                return visitor.visitPathOperand(self)
            else:
                return visitor.visitChildren(self)


    class ListOperandContext(OperandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.OperandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def LBRACK(self):
            return self.getToken(ClinicRulesParser.LBRACK, 0)
        def RBRACK(self):
            return self.getToken(ClinicRulesParser.RBRACK, 0)
        def literal(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ClinicRulesParser.LiteralContext)
            else:
                return self.getTypedRuleContext(ClinicRulesParser.LiteralContext,i)

        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(ClinicRulesParser.COMMA)
            else:
                return self.getToken(ClinicRulesParser.COMMA, i)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterListOperand" ):
                listener.enterListOperand(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitListOperand" ):
                listener.exitListOperand(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitListOperand" ):
                return visitor.visitListOperand(self)
            else:
                return visitor.visitChildren(self)


    class QuantityOperandContext(OperandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.OperandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def quantity(self):
            return self.getTypedRuleContext(ClinicRulesParser.QuantityContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterQuantityOperand" ):
                listener.enterQuantityOperand(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitQuantityOperand" ):
                listener.exitQuantityOperand(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitQuantityOperand" ):
                return visitor.visitQuantityOperand(self)
            else:
                return visitor.visitChildren(self)



    def operand(self):

        localctx = ClinicRulesParser.OperandContext(self, self._ctx, self.state)
        self.enterRule(localctx, 12, self.RULE_operand)
        self._la = 0 # Token type
        try:
            self.state = 106
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [48, 50]:
                localctx = ClinicRulesParser.QuantityOperandContext(self, localctx)
                self.enterOuterAlt(localctx, 1)
                self.state = 90
                self.quantity()
                pass
            elif token in [52]:
                localctx = ClinicRulesParser.StringOperandContext(self, localctx)
                self.enterOuterAlt(localctx, 2)
                self.state = 91
                self.match(ClinicRulesParser.STRING)
                pass
            elif token in [16, 17]:
                localctx = ClinicRulesParser.BoolOperandContext(self, localctx)
                self.enterOuterAlt(localctx, 3)
                self.state = 92
                _la = self._input.LA(1)
                if not(_la==16 or _la==17):
                    self._errHandler.recoverInline(self)
                else:
                    self._errHandler.reportMatch(self)
                    self.consume()
                pass
            elif token in [51]:
                localctx = ClinicRulesParser.PathOperandContext(self, localctx)
                self.enterOuterAlt(localctx, 4)
                self.state = 93
                self.path()
                pass
            elif token in [43]:
                localctx = ClinicRulesParser.ListOperandContext(self, localctx)
                self.enterOuterAlt(localctx, 5)
                self.state = 94
                self.match(ClinicRulesParser.LBRACK)
                self.state = 103
                self._errHandler.sync(self)
                _la = self._input.LA(1)
                if (((_la) & ~0x3f) == 0 and ((1 << _la) & 5910974510923776) != 0):
                    self.state = 95
                    self.literal()
                    self.state = 100
                    self._errHandler.sync(self)
                    _la = self._input.LA(1)
                    while _la==45:
                        self.state = 96
                        self.match(ClinicRulesParser.COMMA)
                        self.state = 97
                        self.literal()
                        self.state = 102
                        self._errHandler.sync(self)
                        _la = self._input.LA(1)



                self.state = 105
                self.match(ClinicRulesParser.RBRACK)
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class LiteralContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def quantity(self):
            return self.getTypedRuleContext(ClinicRulesParser.QuantityContext,0)


        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_literal

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterLiteral" ):
                listener.enterLiteral(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitLiteral" ):
                listener.exitLiteral(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitLiteral" ):
                return visitor.visitLiteral(self)
            else:
                return visitor.visitChildren(self)




    def literal(self):

        localctx = ClinicRulesParser.LiteralContext(self, self._ctx, self.state)
        self.enterRule(localctx, 14, self.RULE_literal)
        try:
            self.state = 110
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [48, 50]:
                self.enterOuterAlt(localctx, 1)
                self.state = 108
                self.quantity()
                pass
            elif token in [52]:
                self.enterOuterAlt(localctx, 2)
                self.state = 109
                self.match(ClinicRulesParser.STRING)
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class QuantityContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.unit = None # Token

        def signedNumber(self):
            return self.getTypedRuleContext(ClinicRulesParser.SignedNumberContext,0)


        def PERCENT(self):
            return self.getToken(ClinicRulesParser.PERCENT, 0)

        def ID(self):
            return self.getToken(ClinicRulesParser.ID, 0)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_quantity

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterQuantity" ):
                listener.enterQuantity(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitQuantity" ):
                listener.exitQuantity(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitQuantity" ):
                return visitor.visitQuantity(self)
            else:
                return visitor.visitChildren(self)




    def quantity(self):

        localctx = ClinicRulesParser.QuantityContext(self, self._ctx, self.state)
        self.enterRule(localctx, 16, self.RULE_quantity)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 112
            self.signedNumber()
            self.state = 115
            self._errHandler.sync(self)
            la_ = self._interp.adaptivePredict(self._input,12,self._ctx)
            if la_ == 1:
                self.state = 113
                localctx.unit = self.match(ClinicRulesParser.ID)

            elif la_ == 2:
                self.state = 114
                self.match(ClinicRulesParser.PERCENT)


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class SignedNumberContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def NUMBER(self):
            return self.getToken(ClinicRulesParser.NUMBER, 0)

        def MINUS(self):
            return self.getToken(ClinicRulesParser.MINUS, 0)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_signedNumber

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterSignedNumber" ):
                listener.enterSignedNumber(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitSignedNumber" ):
                listener.exitSignedNumber(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitSignedNumber" ):
                return visitor.visitSignedNumber(self)
            else:
                return visitor.visitChildren(self)




    def signedNumber(self):

        localctx = ClinicRulesParser.SignedNumberContext(self, self._ctx, self.state)
        self.enterRule(localctx, 18, self.RULE_signedNumber)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 118
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==48:
                self.state = 117
                self.match(ClinicRulesParser.MINUS)


            self.state = 120
            self.match(ClinicRulesParser.NUMBER)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class PathContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def ID(self, i:int=None):
            if i is None:
                return self.getTokens(ClinicRulesParser.ID)
            else:
                return self.getToken(ClinicRulesParser.ID, i)

        def DOT(self, i:int=None):
            if i is None:
                return self.getTokens(ClinicRulesParser.DOT)
            else:
                return self.getToken(ClinicRulesParser.DOT, i)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_path

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterPath" ):
                listener.enterPath(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitPath" ):
                listener.exitPath(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitPath" ):
                return visitor.visitPath(self)
            else:
                return visitor.visitChildren(self)




    def path(self):

        localctx = ClinicRulesParser.PathContext(self, self._ctx, self.state)
        self.enterRule(localctx, 20, self.RULE_path)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 122
            self.match(ClinicRulesParser.ID)
            self.state = 125 
            self._errHandler.sync(self)
            _alt = 1
            while _alt!=2 and _alt!=ATN.INVALID_ALT_NUMBER:
                if _alt == 1:
                    self.state = 123
                    self.match(ClinicRulesParser.DOT)
                    self.state = 124
                    self.match(ClinicRulesParser.ID)

                else:
                    raise NoViableAltException(self)
                self.state = 127 
                self._errHandler.sync(self)
                _alt = self._interp.adaptivePredict(self._input,14,self._ctx)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ActionContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return ClinicRulesParser.RULE_action

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)



    class InjectPromptActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.message = None # Token
            self.copyFrom(ctx)

        def INJECT_PROMPT(self):
            return self.getToken(ClinicRulesParser.INJECT_PROMPT, 0)
        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterInjectPromptAction" ):
                listener.enterInjectPromptAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitInjectPromptAction" ):
                listener.exitInjectPromptAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitInjectPromptAction" ):
                return visitor.visitInjectPromptAction(self)
            else:
                return visitor.visitChildren(self)


    class FlagActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.message = None # Token
            self.copyFrom(ctx)

        def FLAG(self):
            return self.getToken(ClinicRulesParser.FLAG, 0)
        def SEVERITY(self):
            return self.getToken(ClinicRulesParser.SEVERITY, 0)
        def level(self):
            return self.getTypedRuleContext(ClinicRulesParser.LevelContext,0)

        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterFlagAction" ):
                listener.enterFlagAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitFlagAction" ):
                listener.exitFlagAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFlagAction" ):
                return visitor.visitFlagAction(self)
            else:
                return visitor.visitChildren(self)


    class StopActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.message = None # Token
            self.copyFrom(ctx)

        def STOP_CONSULTATION(self):
            return self.getToken(ClinicRulesParser.STOP_CONSULTATION, 0)
        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterStopAction" ):
                listener.enterStopAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitStopAction" ):
                listener.exitStopAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitStopAction" ):
                return visitor.visitStopAction(self)
            else:
                return visitor.visitChildren(self)


    class DenyTestActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.message = None # Token
            self.copyFrom(ctx)

        def DENY_TEST(self):
            return self.getToken(ClinicRulesParser.DENY_TEST, 0)
        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterDenyTestAction" ):
                listener.enterDenyTestAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitDenyTestAction" ):
                listener.exitDenyTestAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitDenyTestAction" ):
                return visitor.visitDenyTestAction(self)
            else:
                return visitor.visitChildren(self)


    class LogActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.message = None # Token
            self.copyFrom(ctx)

        def LOG(self):
            return self.getToken(ClinicRulesParser.LOG, 0)
        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterLogAction" ):
                listener.enterLogAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitLogAction" ):
                listener.exitLogAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitLogAction" ):
                return visitor.visitLogAction(self)
            else:
                return visitor.visitChildren(self)


    class RequireTestActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.test = None # Token
            self.message = None # Token
            self.copyFrom(ctx)

        def REQUIRE_TEST(self):
            return self.getToken(ClinicRulesParser.REQUIRE_TEST, 0)
        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self, i:int=None):
            if i is None:
                return self.getTokens(ClinicRulesParser.STRING)
            else:
                return self.getToken(ClinicRulesParser.STRING, i)
        def BECAUSE(self):
            return self.getToken(ClinicRulesParser.BECAUSE, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterRequireTestAction" ):
                listener.enterRequireTestAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitRequireTestAction" ):
                listener.exitRequireTestAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRequireTestAction" ):
                return visitor.visitRequireTestAction(self)
            else:
                return visitor.visitChildren(self)


    class BlockDiagnosisActionContext(ActionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a ClinicRulesParser.ActionContext
            super().__init__(parser)
            self.message = None # Token
            self.copyFrom(ctx)

        def BLOCK_DIAGNOSIS(self):
            return self.getToken(ClinicRulesParser.BLOCK_DIAGNOSIS, 0)
        def SEMI(self):
            return self.getToken(ClinicRulesParser.SEMI, 0)
        def STRING(self):
            return self.getToken(ClinicRulesParser.STRING, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterBlockDiagnosisAction" ):
                listener.enterBlockDiagnosisAction(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitBlockDiagnosisAction" ):
                listener.exitBlockDiagnosisAction(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitBlockDiagnosisAction" ):
                return visitor.visitBlockDiagnosisAction(self)
            else:
                return visitor.visitChildren(self)



    def action(self):

        localctx = ClinicRulesParser.ActionContext(self, self._ctx, self.state)
        self.enterRule(localctx, 22, self.RULE_action)
        self._la = 0 # Token type
        try:
            self.state = 157
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [20]:
                localctx = ClinicRulesParser.FlagActionContext(self, localctx)
                self.enterOuterAlt(localctx, 1)
                self.state = 129
                self.match(ClinicRulesParser.FLAG)
                self.state = 130
                localctx.message = self.match(ClinicRulesParser.STRING)
                self.state = 131
                self.match(ClinicRulesParser.SEVERITY)
                self.state = 132
                self.level()
                self.state = 133
                self.match(ClinicRulesParser.SEMI)
                pass
            elif token in [21]:
                localctx = ClinicRulesParser.InjectPromptActionContext(self, localctx)
                self.enterOuterAlt(localctx, 2)
                self.state = 135
                self.match(ClinicRulesParser.INJECT_PROMPT)
                self.state = 136
                localctx.message = self.match(ClinicRulesParser.STRING)
                self.state = 137
                self.match(ClinicRulesParser.SEMI)
                pass
            elif token in [22]:
                localctx = ClinicRulesParser.RequireTestActionContext(self, localctx)
                self.enterOuterAlt(localctx, 3)
                self.state = 138
                self.match(ClinicRulesParser.REQUIRE_TEST)
                self.state = 139
                localctx.test = self.match(ClinicRulesParser.STRING)
                self.state = 142
                self._errHandler.sync(self)
                _la = self._input.LA(1)
                if _la==19:
                    self.state = 140
                    self.match(ClinicRulesParser.BECAUSE)
                    self.state = 141
                    localctx.message = self.match(ClinicRulesParser.STRING)


                self.state = 144
                self.match(ClinicRulesParser.SEMI)
                pass
            elif token in [23]:
                localctx = ClinicRulesParser.DenyTestActionContext(self, localctx)
                self.enterOuterAlt(localctx, 4)
                self.state = 145
                self.match(ClinicRulesParser.DENY_TEST)
                self.state = 146
                localctx.message = self.match(ClinicRulesParser.STRING)
                self.state = 147
                self.match(ClinicRulesParser.SEMI)
                pass
            elif token in [24]:
                localctx = ClinicRulesParser.BlockDiagnosisActionContext(self, localctx)
                self.enterOuterAlt(localctx, 5)
                self.state = 148
                self.match(ClinicRulesParser.BLOCK_DIAGNOSIS)
                self.state = 149
                localctx.message = self.match(ClinicRulesParser.STRING)
                self.state = 150
                self.match(ClinicRulesParser.SEMI)
                pass
            elif token in [25]:
                localctx = ClinicRulesParser.StopActionContext(self, localctx)
                self.enterOuterAlt(localctx, 6)
                self.state = 151
                self.match(ClinicRulesParser.STOP_CONSULTATION)
                self.state = 152
                localctx.message = self.match(ClinicRulesParser.STRING)
                self.state = 153
                self.match(ClinicRulesParser.SEMI)
                pass
            elif token in [26]:
                localctx = ClinicRulesParser.LogActionContext(self, localctx)
                self.enterOuterAlt(localctx, 7)
                self.state = 154
                self.match(ClinicRulesParser.LOG)
                self.state = 155
                localctx.message = self.match(ClinicRulesParser.STRING)
                self.state = 156
                self.match(ClinicRulesParser.SEMI)
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class LevelContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def LOW(self):
            return self.getToken(ClinicRulesParser.LOW, 0)

        def MEDIUM(self):
            return self.getToken(ClinicRulesParser.MEDIUM, 0)

        def HIGH(self):
            return self.getToken(ClinicRulesParser.HIGH, 0)

        def CRITICAL(self):
            return self.getToken(ClinicRulesParser.CRITICAL, 0)

        def getRuleIndex(self):
            return ClinicRulesParser.RULE_level

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterLevel" ):
                listener.enterLevel(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitLevel" ):
                listener.exitLevel(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitLevel" ):
                return visitor.visitLevel(self)
            else:
                return visitor.visitChildren(self)




    def level(self):

        localctx = ClinicRulesParser.LevelContext(self, self._ctx, self.state)
        self.enterRule(localctx, 24, self.RULE_level)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 159
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 2013265920) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx



    def sempred(self, localctx:RuleContext, ruleIndex:int, predIndex:int):
        if self._predicates == None:
            self._predicates = dict()
        self._predicates[3] = self.condition_sempred
        pred = self._predicates.get(ruleIndex, None)
        if pred is None:
            raise Exception("No predicate with index:" + str(ruleIndex))
        else:
            return pred(localctx, predIndex)

    def condition_sempred(self, localctx:ConditionContext, predIndex:int):
            if predIndex == 0:
                return self.precpred(self._ctx, 2)
         

            if predIndex == 1:
                return self.precpred(self._ctx, 1)
         




