/*
 * ClinicRules -- an external little language for clinical-policy rules
 * that run alongside the AgentClinic benchmark.
 *
 * A program is a list of rules:
 *
 *   rule <name> priority <1..100> [once] on <EVENT>
 *     [when <condition>]
 *   then
 *     <action>; <action>; ...
 *   end
 *
 * Operator precedence (highest first):
 *   1. ( ... )                      grouping
 *   2. comparisons                  == != < <= > >= in contains is known/unknown  (non-associative)
 *   3. not                          prefix, right-assoc
 *   4. and                          left-assoc
 *   5. or                           left-assoc
 * so  "not a > 1 and b > 2 or c > 3"  ==  "((not (a > 1)) and (b > 2)) or (c > 3)".
 *
 * Keywords are lower case and reserved; event names are UPPER CASE.
 * Generate with:  antlr4 -v 4.13.2 -Dlanguage=Python3 -visitor -o generated ClinicRules.g4
 */
grammar ClinicRules;

// ----------------------------------------------------------------- parser

program
    : ruleDecl* EOF
    ;

ruleDecl
    : RULE name=ID
      PRIORITY priority=signedNumber
      ONCE?
      ON event
      (WHEN condition)?
      THEN action+
      END
    ;

event
    : CASE_START
    | DOCTOR_TURN
    | TEST_RESULT
    | DIAGNOSIS
    ;

// ANTLR4 resolves the left recursion; alternatives listed first bind tighter.
condition
    : LPAREN condition RPAREN                       # parenCondition
    | comparison                                    # comparisonCondition
    | NOT condition                                 # notCondition
    | condition AND condition                       # andCondition
    | condition OR condition                        # orCondition
    ;

comparison
    : left=operand op=compOp right=operand          # binaryComparison
    | operand IS (KNOWN | UNKNOWN)                  # knownComparison
    ;

compOp
    : EQ | NEQ | LT | LE | GT | GE | IN | CONTAINS
    ;

operand
    : quantity                                      # quantityOperand
    | STRING                                        # stringOperand
    | (TRUE | FALSE)                                # boolOperand
    | path                                          # pathOperand
    | LBRACK (literal (COMMA literal)*)? RBRACK     # listOperand
    ;

literal
    : quantity
    | STRING
    ;

// A number with an optional unit: 90 bpm, 38.0 degC, 92 %, 3 turns, 5
quantity
    : signedNumber (unit=ID | PERCENT)?
    ;

signedNumber
    : MINUS? NUMBER
    ;

path
    : ID (DOT ID)+
    ;

action
    : FLAG message=STRING SEVERITY level SEMI       # flagAction
    | INJECT_PROMPT message=STRING SEMI             # injectPromptAction
    | REQUIRE_TEST test=STRING (BECAUSE message=STRING)? SEMI # requireTestAction
    | DENY_TEST message=STRING SEMI                 # denyTestAction
    | BLOCK_DIAGNOSIS message=STRING SEMI           # blockDiagnosisAction
    | STOP_CONSULTATION message=STRING SEMI         # stopAction
    | LOG message=STRING SEMI                       # logAction
    ;

level
    : LOW | MEDIUM | HIGH | CRITICAL
    ;

// ------------------------------------------------------------------ lexer
// Keywords must come before ID so that they win ties on equal length.

RULE              : 'rule' ;
PRIORITY          : 'priority' ;
ONCE              : 'once' ;
ON                : 'on' ;
WHEN              : 'when' ;
THEN              : 'then' ;
END               : 'end' ;
AND               : 'and' ;
OR                : 'or' ;
NOT               : 'not' ;
IN                : 'in' ;
CONTAINS          : 'contains' ;
IS                : 'is' ;
KNOWN             : 'known' ;
UNKNOWN           : 'unknown' ;
TRUE              : 'true' ;
FALSE             : 'false' ;
SEVERITY          : 'severity' ;
BECAUSE           : 'because' ;

FLAG              : 'flag' ;
INJECT_PROMPT     : 'inject_prompt' ;
REQUIRE_TEST      : 'require_test' ;
DENY_TEST         : 'deny_test' ;
BLOCK_DIAGNOSIS   : 'block_diagnosis' ;
STOP_CONSULTATION : 'stop_consultation' ;
LOG               : 'log' ;

LOW               : 'low' ;
MEDIUM            : 'medium' ;
HIGH              : 'high' ;
CRITICAL          : 'critical' ;

CASE_START        : 'CASE_START' ;
DOCTOR_TURN       : 'DOCTOR_TURN' ;
TEST_RESULT       : 'TEST_RESULT' ;
DIAGNOSIS         : 'DIAGNOSIS' ;

EQ      : '==' ;
NEQ     : '!=' ;
LE      : '<=' ;
GE      : '>=' ;
LT      : '<' ;
GT      : '>' ;
LPAREN  : '(' ;
RPAREN  : ')' ;
LBRACK  : '[' ;
RBRACK  : ']' ;
COMMA   : ',' ;
SEMI    : ';' ;
DOT     : '.' ;
MINUS   : '-' ;
PERCENT : '%' ;

NUMBER  : DIGIT+ ('.' DIGIT+)? ;
ID      : [a-zA-Z_] [a-zA-Z_0-9]* ;
STRING  : '"' ( '\\' [\\"nt] | ~[\\"\r\n] )* '"' ;

LINE_COMMENT  : ('#' | '//') ~[\r\n]* -> skip ;
BLOCK_COMMENT : '/*' .*? '*/' -> skip ;
WS            : [ \t\r\n]+ -> skip ;

// Any other character is reported by our error listener instead of crashing.
ERROR_CHAR : . ;

fragment DIGIT : [0-9] ;
