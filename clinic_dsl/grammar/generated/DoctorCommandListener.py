# Generated from DoctorCommand.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .DoctorCommandParser import DoctorCommandParser
else:
    from DoctorCommandParser import DoctorCommandParser

# This class defines a complete listener for a parse tree produced by DoctorCommandParser.
class DoctorCommandListener(ParseTreeListener):

    # Enter a parse tree produced by DoctorCommandParser#utterance.
    def enterUtterance(self, ctx:DoctorCommandParser.UtteranceContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#utterance.
    def exitUtterance(self, ctx:DoctorCommandParser.UtteranceContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#segment.
    def enterSegment(self, ctx:DoctorCommandParser.SegmentContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#segment.
    def exitSegment(self, ctx:DoctorCommandParser.SegmentContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#requestTest.
    def enterRequestTest(self, ctx:DoctorCommandParser.RequestTestContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#requestTest.
    def exitRequestTest(self, ctx:DoctorCommandParser.RequestTestContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#requestImages.
    def enterRequestImages(self, ctx:DoctorCommandParser.RequestImagesContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#requestImages.
    def exitRequestImages(self, ctx:DoctorCommandParser.RequestImagesContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#diagnosisReady.
    def enterDiagnosisReady(self, ctx:DoctorCommandParser.DiagnosisReadyContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#diagnosisReady.
    def exitDiagnosisReady(self, ctx:DoctorCommandParser.DiagnosisReadyContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#testName.
    def enterTestName(self, ctx:DoctorCommandParser.TestNameContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#testName.
    def exitTestName(self, ctx:DoctorCommandParser.TestNameContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#diagnosisText.
    def enterDiagnosisText(self, ctx:DoctorCommandParser.DiagnosisTextContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#diagnosisText.
    def exitDiagnosisText(self, ctx:DoctorCommandParser.DiagnosisTextContext):
        pass


    # Enter a parse tree produced by DoctorCommandParser#prose.
    def enterProse(self, ctx:DoctorCommandParser.ProseContext):
        pass

    # Exit a parse tree produced by DoctorCommandParser#prose.
    def exitProse(self, ctx:DoctorCommandParser.ProseContext):
        pass



del DoctorCommandParser