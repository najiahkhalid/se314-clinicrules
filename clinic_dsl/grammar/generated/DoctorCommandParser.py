# Generated from DoctorCommand.g4 by ANTLR 4.13.2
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
        4,1,8,48,2,0,7,0,2,1,7,1,2,2,7,2,2,3,7,3,2,4,7,4,2,5,7,5,1,0,5,0,
        14,8,0,10,0,12,0,17,9,0,1,0,1,0,1,1,1,1,3,1,23,8,1,1,2,1,2,1,2,1,
        2,1,2,1,2,1,2,3,2,32,8,2,1,3,1,3,5,3,36,8,3,10,3,12,3,39,9,3,1,4,
        4,4,42,8,4,11,4,12,4,43,1,5,1,5,1,5,0,0,6,0,2,4,6,8,10,0,3,2,0,4,
        4,7,7,2,0,4,4,6,7,1,0,4,7,47,0,15,1,0,0,0,2,22,1,0,0,0,4,31,1,0,
        0,0,6,33,1,0,0,0,8,41,1,0,0,0,10,45,1,0,0,0,12,14,3,2,1,0,13,12,
        1,0,0,0,14,17,1,0,0,0,15,13,1,0,0,0,15,16,1,0,0,0,16,18,1,0,0,0,
        17,15,1,0,0,0,18,19,5,0,0,1,19,1,1,0,0,0,20,23,3,4,2,0,21,23,3,10,
        5,0,22,20,1,0,0,0,22,21,1,0,0,0,23,3,1,0,0,0,24,25,5,1,0,0,25,26,
        5,4,0,0,26,32,3,6,3,0,27,32,5,2,0,0,28,29,5,3,0,0,29,30,5,4,0,0,
        30,32,3,8,4,0,31,24,1,0,0,0,31,27,1,0,0,0,31,28,1,0,0,0,32,5,1,0,
        0,0,33,37,5,7,0,0,34,36,7,0,0,0,35,34,1,0,0,0,36,39,1,0,0,0,37,35,
        1,0,0,0,37,38,1,0,0,0,38,7,1,0,0,0,39,37,1,0,0,0,40,42,7,1,0,0,41,
        40,1,0,0,0,42,43,1,0,0,0,43,41,1,0,0,0,43,44,1,0,0,0,44,9,1,0,0,
        0,45,46,7,2,0,0,46,11,1,0,0,0,5,15,22,31,37,43
    ]

class DoctorCommandParser ( Parser ):

    grammarFileName = "DoctorCommand.g4"

    atn = ATNDeserializer().deserialize(serializedATN())

    decisionsToDFA = [ DFA(ds, i) for i, ds in enumerate(atn.decisionToState) ]

    sharedContextCache = PredictionContextCache()

    literalNames = [  ]

    symbolicNames = [ "<INVALID>", "REQUEST_TEST", "REQUEST_IMAGES", "DIAGNOSIS_READY", 
                      "COLON", "NL", "PUNCT", "WORD", "WS" ]

    RULE_utterance = 0
    RULE_segment = 1
    RULE_command = 2
    RULE_testName = 3
    RULE_diagnosisText = 4
    RULE_prose = 5

    ruleNames =  [ "utterance", "segment", "command", "testName", "diagnosisText", 
                   "prose" ]

    EOF = Token.EOF
    REQUEST_TEST=1
    REQUEST_IMAGES=2
    DIAGNOSIS_READY=3
    COLON=4
    NL=5
    PUNCT=6
    WORD=7
    WS=8

    def __init__(self, input:TokenStream, output:TextIO = sys.stdout):
        super().__init__(input, output)
        self.checkVersion("4.13.2")
        self._interp = ParserATNSimulator(self, self.atn, self.decisionsToDFA, self.sharedContextCache)
        self._predicates = None




    class UtteranceContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def EOF(self):
            return self.getToken(DoctorCommandParser.EOF, 0)

        def segment(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(DoctorCommandParser.SegmentContext)
            else:
                return self.getTypedRuleContext(DoctorCommandParser.SegmentContext,i)


        def getRuleIndex(self):
            return DoctorCommandParser.RULE_utterance

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterUtterance" ):
                listener.enterUtterance(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitUtterance" ):
                listener.exitUtterance(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitUtterance" ):
                return visitor.visitUtterance(self)
            else:
                return visitor.visitChildren(self)




    def utterance(self):

        localctx = DoctorCommandParser.UtteranceContext(self, self._ctx, self.state)
        self.enterRule(localctx, 0, self.RULE_utterance)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 15
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while (((_la) & ~0x3f) == 0 and ((1 << _la) & 254) != 0):
                self.state = 12
                self.segment()
                self.state = 17
                self._errHandler.sync(self)
                _la = self._input.LA(1)

            self.state = 18
            self.match(DoctorCommandParser.EOF)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class SegmentContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def command(self):
            return self.getTypedRuleContext(DoctorCommandParser.CommandContext,0)


        def prose(self):
            return self.getTypedRuleContext(DoctorCommandParser.ProseContext,0)


        def getRuleIndex(self):
            return DoctorCommandParser.RULE_segment

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterSegment" ):
                listener.enterSegment(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitSegment" ):
                listener.exitSegment(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitSegment" ):
                return visitor.visitSegment(self)
            else:
                return visitor.visitChildren(self)




    def segment(self):

        localctx = DoctorCommandParser.SegmentContext(self, self._ctx, self.state)
        self.enterRule(localctx, 2, self.RULE_segment)
        try:
            self.state = 22
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [1, 2, 3]:
                self.enterOuterAlt(localctx, 1)
                self.state = 20
                self.command()
                pass
            elif token in [4, 5, 6, 7]:
                self.enterOuterAlt(localctx, 2)
                self.state = 21
                self.prose()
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


    class CommandContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return DoctorCommandParser.RULE_command

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)



    class DiagnosisReadyContext(CommandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a DoctorCommandParser.CommandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def DIAGNOSIS_READY(self):
            return self.getToken(DoctorCommandParser.DIAGNOSIS_READY, 0)
        def COLON(self):
            return self.getToken(DoctorCommandParser.COLON, 0)
        def diagnosisText(self):
            return self.getTypedRuleContext(DoctorCommandParser.DiagnosisTextContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterDiagnosisReady" ):
                listener.enterDiagnosisReady(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitDiagnosisReady" ):
                listener.exitDiagnosisReady(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitDiagnosisReady" ):
                return visitor.visitDiagnosisReady(self)
            else:
                return visitor.visitChildren(self)


    class RequestImagesContext(CommandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a DoctorCommandParser.CommandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def REQUEST_IMAGES(self):
            return self.getToken(DoctorCommandParser.REQUEST_IMAGES, 0)

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterRequestImages" ):
                listener.enterRequestImages(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitRequestImages" ):
                listener.exitRequestImages(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRequestImages" ):
                return visitor.visitRequestImages(self)
            else:
                return visitor.visitChildren(self)


    class RequestTestContext(CommandContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a DoctorCommandParser.CommandContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def REQUEST_TEST(self):
            return self.getToken(DoctorCommandParser.REQUEST_TEST, 0)
        def COLON(self):
            return self.getToken(DoctorCommandParser.COLON, 0)
        def testName(self):
            return self.getTypedRuleContext(DoctorCommandParser.TestNameContext,0)


        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterRequestTest" ):
                listener.enterRequestTest(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitRequestTest" ):
                listener.exitRequestTest(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRequestTest" ):
                return visitor.visitRequestTest(self)
            else:
                return visitor.visitChildren(self)



    def command(self):

        localctx = DoctorCommandParser.CommandContext(self, self._ctx, self.state)
        self.enterRule(localctx, 4, self.RULE_command)
        try:
            self.state = 31
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [1]:
                localctx = DoctorCommandParser.RequestTestContext(self, localctx)
                self.enterOuterAlt(localctx, 1)
                self.state = 24
                self.match(DoctorCommandParser.REQUEST_TEST)
                self.state = 25
                self.match(DoctorCommandParser.COLON)
                self.state = 26
                self.testName()
                pass
            elif token in [2]:
                localctx = DoctorCommandParser.RequestImagesContext(self, localctx)
                self.enterOuterAlt(localctx, 2)
                self.state = 27
                self.match(DoctorCommandParser.REQUEST_IMAGES)
                pass
            elif token in [3]:
                localctx = DoctorCommandParser.DiagnosisReadyContext(self, localctx)
                self.enterOuterAlt(localctx, 3)
                self.state = 28
                self.match(DoctorCommandParser.DIAGNOSIS_READY)
                self.state = 29
                self.match(DoctorCommandParser.COLON)
                self.state = 30
                self.diagnosisText()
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


    class TestNameContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def WORD(self, i:int=None):
            if i is None:
                return self.getTokens(DoctorCommandParser.WORD)
            else:
                return self.getToken(DoctorCommandParser.WORD, i)

        def COLON(self, i:int=None):
            if i is None:
                return self.getTokens(DoctorCommandParser.COLON)
            else:
                return self.getToken(DoctorCommandParser.COLON, i)

        def getRuleIndex(self):
            return DoctorCommandParser.RULE_testName

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterTestName" ):
                listener.enterTestName(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitTestName" ):
                listener.exitTestName(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitTestName" ):
                return visitor.visitTestName(self)
            else:
                return visitor.visitChildren(self)




    def testName(self):

        localctx = DoctorCommandParser.TestNameContext(self, self._ctx, self.state)
        self.enterRule(localctx, 6, self.RULE_testName)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 33
            self.match(DoctorCommandParser.WORD)
            self.state = 37
            self._errHandler.sync(self)
            _alt = self._interp.adaptivePredict(self._input,3,self._ctx)
            while _alt!=2 and _alt!=ATN.INVALID_ALT_NUMBER:
                if _alt==1:
                    self.state = 34
                    _la = self._input.LA(1)
                    if not(_la==4 or _la==7):
                        self._errHandler.recoverInline(self)
                    else:
                        self._errHandler.reportMatch(self)
                        self.consume() 
                self.state = 39
                self._errHandler.sync(self)
                _alt = self._interp.adaptivePredict(self._input,3,self._ctx)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class DiagnosisTextContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def WORD(self, i:int=None):
            if i is None:
                return self.getTokens(DoctorCommandParser.WORD)
            else:
                return self.getToken(DoctorCommandParser.WORD, i)

        def COLON(self, i:int=None):
            if i is None:
                return self.getTokens(DoctorCommandParser.COLON)
            else:
                return self.getToken(DoctorCommandParser.COLON, i)

        def PUNCT(self, i:int=None):
            if i is None:
                return self.getTokens(DoctorCommandParser.PUNCT)
            else:
                return self.getToken(DoctorCommandParser.PUNCT, i)

        def getRuleIndex(self):
            return DoctorCommandParser.RULE_diagnosisText

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterDiagnosisText" ):
                listener.enterDiagnosisText(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitDiagnosisText" ):
                listener.exitDiagnosisText(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitDiagnosisText" ):
                return visitor.visitDiagnosisText(self)
            else:
                return visitor.visitChildren(self)




    def diagnosisText(self):

        localctx = DoctorCommandParser.DiagnosisTextContext(self, self._ctx, self.state)
        self.enterRule(localctx, 8, self.RULE_diagnosisText)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 41 
            self._errHandler.sync(self)
            _alt = 1
            while _alt!=2 and _alt!=ATN.INVALID_ALT_NUMBER:
                if _alt == 1:
                    self.state = 40
                    _la = self._input.LA(1)
                    if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 208) != 0)):
                        self._errHandler.recoverInline(self)
                    else:
                        self._errHandler.reportMatch(self)
                        self.consume()

                else:
                    raise NoViableAltException(self)
                self.state = 43 
                self._errHandler.sync(self)
                _alt = self._interp.adaptivePredict(self._input,4,self._ctx)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ProseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def WORD(self):
            return self.getToken(DoctorCommandParser.WORD, 0)

        def COLON(self):
            return self.getToken(DoctorCommandParser.COLON, 0)

        def PUNCT(self):
            return self.getToken(DoctorCommandParser.PUNCT, 0)

        def NL(self):
            return self.getToken(DoctorCommandParser.NL, 0)

        def getRuleIndex(self):
            return DoctorCommandParser.RULE_prose

        def enterRule(self, listener:ParseTreeListener):
            if hasattr( listener, "enterProse" ):
                listener.enterProse(self)

        def exitRule(self, listener:ParseTreeListener):
            if hasattr( listener, "exitProse" ):
                listener.exitProse(self)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitProse" ):
                return visitor.visitProse(self)
            else:
                return visitor.visitChildren(self)




    def prose(self):

        localctx = DoctorCommandParser.ProseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 10, self.RULE_prose)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 45
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 240) != 0)):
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





