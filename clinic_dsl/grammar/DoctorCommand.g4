/*
 * DoctorCommand -- the doctor agent's command language, made explicit.
 *
 *   REQUEST TEST: <test name>
 *   REQUEST IMAGES
 *   DIAGNOSIS READY: <diagnosis text>
 *
 * Upstream AgentClinic recognised these with substring tests ("X" in text),
 * which fires on mentions such as "I am not DIAGNOSIS READY yet".
 *
 * Here a command keyword is only a command when it STARTS A SENTENCE:
 * at the beginning of the text or a line, or right after '.', '!' or '?'.
 * The Python wrapper prepends "\n" so the first sentence also has a boundary.
 * Keywords are case-insensitive; a mid-sentence keyword is ordinary prose.
 *
 * Generate with:  antlr4 -v 4.13.2 -Dlanguage=Python3 -visitor -o generated DoctorCommand.g4
 */
grammar DoctorCommand;

options { caseInsensitive = true; }

// ----------------------------------------------------------------- parser

utterance
    : segment* EOF
    ;

segment
    : command
    | prose
    ;

command
    : REQUEST_TEST COLON testName                   # requestTest
    | REQUEST_IMAGES                                # requestImages
    | DIAGNOSIS_READY COLON diagnosisText           # diagnosisReady
    ;

// A test name ends at the end of the sentence.
testName
    : WORD (WORD | COLON)*
    ;

// A diagnosis runs to the end of the line (it may contain full stops, e.g. "Type 2 DM. Start metformin").
diagnosisText
    : (WORD | COLON | PUNCT)+
    ;

prose
    : WORD | COLON | PUNCT | NL
    ;

// ------------------------------------------------------------------ lexer

REQUEST_TEST    : BOUNDARY DECOR* 'request' SP+ 'test' SP* ;
REQUEST_IMAGES  : BOUNDARY DECOR* 'request' SP+ 'images' DECOR* ;
DIAGNOSIS_READY : BOUNDARY DECOR* 'diagnosis' SP+ 'ready' SP* ;

COLON : ':' DECOR* ;
NL    : '\r'? '\n' ;
PUNCT : [.!?] ;
WORD  : ~[ \t\r\n:.!?]+ ;
WS    : SP+ -> skip ;

// sentence boundary: newline or end-of-sentence punctuation, then blanks
fragment BOUNDARY : ('\r'? '\n' | [.!?]) SP* ;
// markdown / quote decoration LLMs often put around commands: **DIAGNOSIS READY:**
fragment DECOR    : [*"'`] ;
fragment SP       : [ \t] ;
