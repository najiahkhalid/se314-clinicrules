# Phase 1 -- UML (Mermaid; renders on GitHub and in VS Code)

6.102 mapping: reading 06 (ADT operations: creators / producers / observers / mutators),
reading 11 (recursive data type `Condition`). `tests/test_p1_uml_sync.py` fails if a class named
here no longer exists in the code.

## 1. Domain model: the AST (a recursive data type)

```mermaid
classDiagram
    class Program { +rules: tuple~Rule~ +by_event(Event) tuple~Rule~ }
    class Rule { +name +priority +once +event +condition +actions }
    class Action { +kind: ActionKind +message +severity +test }
    class Condition { <<union>> }
    class Comparison { +left +op: CompOp +right }
    class KnownCheck { +operand +known }
    class Not { +operand }
    class And { +left +right }
    class Or { +left +right }
    class Quantity { +value +unit }
    class StringLit { +value }
    class FieldPath { +parts +dotted }
    class ListLit { +items }
    Program "1" o-- "*" Rule
    Rule "1" o-- "1..*" Action
    Rule "1" o-- "0..1" Condition
    Condition <|-- Comparison
    Condition <|-- KnownCheck
    Condition <|-- Not
    Condition <|-- And
    Condition <|-- Or
    Not --> Condition : operand
    And --> Condition : left, right
    Or --> Condition : left, right
    Comparison --> Quantity
    Comparison --> StringLit
    Comparison --> FieldPath
    Comparison --> ListLit
```

## 2. Facts, engine and results (all immutable)

```mermaid
classDiagram
    class Facts { +context +state +command +test }
    class ClinicalContext { +case_id +dataset +age +vitals +symptoms +from_case() +vital() +has_test() +raw_case() }
    class Measurement { +value +unit +known }
    class SessionState { +max_turns +turn +tests_performed +fired_once +turns_left }
    class CommandInfo { +kind +text +test +diagnosis }
    class TestInfo { +name +result }
    class RuleEngine { +evaluate() +resolve() +eval_condition() +eval_operand() +ordered_rules() }
    class ActionRecord { +rule +kind +message +as_dict() }
    class RuleTrace { +rule +priority +outcome }
    class Decision { +stop +diagnosis_blocked +test_denied +prompts +feedback() }
    class EngineResult { +records +trace +decision +state +fired }
    class ConditionTrace { +op +text +truth +children }
    Facts o-- ClinicalContext
    Facts o-- SessionState
    Facts o-- CommandInfo
    Facts o-- TestInfo
    ClinicalContext o-- Measurement
    RuleEngine ..> Facts : reads
    RuleEngine ..> EngineResult : returns
    EngineResult o-- ActionRecord
    EngineResult o-- RuleTrace
    EngineResult o-- Decision
    EngineResult o-- SessionState : successor
    ConditionTrace o-- ConditionTrace : children
```

## 3. Host integration and diagnostics

```mermaid
classDiagram
    class RulesRuntime { +load() +start_case() +sessions }
    class RulesSession { +case_start() +doctor_turn() +diagnosis() +test_result() +records +summary() }
    class HookOutcome { +event +decision +records +feedback }
    class Diagnostic { +phase +line +column +message +hint }
    class ClinicRulesError { +diagnostics +report() }
    RulesRuntime "1" o-- "*" RulesSession
    RulesSession ..> RuleEngine
    RulesSession ..> HookOutcome : returns
    ClinicRulesError o-- Diagnostic
```

## 4. Sequence: one doctor turn

```mermaid
sequenceDiagram
    participant Main as agentclinic.py
    participant S as RulesSession
    participant E as RuleEngine
    Main->>S: doctor_turn(text, turn)
    S->>S: state = replace(state, turn=turn)
    S->>E: evaluate(DOCTOR_TURN, Facts)
    E->>E: for rule in priority order: eval_condition (recursive)
    E-->>S: EngineResult(records, trace, decision, new state)
    S->>S: adopt new state, append records
    S-->>Main: HookOutcome(decision, feedback)
```
