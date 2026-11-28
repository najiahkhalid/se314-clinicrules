# Generated from DoctorCommand.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .DoctorCommandParser import DoctorCommandParser
else:
    from DoctorCommandParser import DoctorCommandParser

# This class defines a complete generic visitor for a parse tree produced by DoctorCommandParser.

class DoctorCommandVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by DoctorCommandParser#utterance.
    def visitUtterance(self, ctx:DoctorCommandParser.UtteranceContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#segment.
    def visitSegment(self, ctx:DoctorCommandParser.SegmentContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#requestTest.
    def visitRequestTest(self, ctx:DoctorCommandParser.RequestTestContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#requestImages.
    def visitRequestImages(self, ctx:DoctorCommandParser.RequestImagesContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#diagnosisReady.
    def visitDiagnosisReady(self, ctx:DoctorCommandParser.DiagnosisReadyContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#testName.
    def visitTestName(self, ctx:DoctorCommandParser.TestNameContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#diagnosisText.
    def visitDiagnosisText(self, ctx:DoctorCommandParser.DiagnosisTextContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by DoctorCommandParser#prose.
    def visitProse(self, ctx:DoctorCommandParser.ProseContext):
        return self.visitChildren(ctx)



del DoctorCommandParser