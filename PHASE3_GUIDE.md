# Phase 2 + Phase 3 guide (read this first)

> Language: **Python** (the repo is Python + ANTLR4). Everything below uses Python's
> `threading`, `queue` and `Lock`, the equivalents of Java's `Thread`, `BlockingQueue` and `synchronized`.

## 1. Where your project stands against the brief

| Requirement | Status in the repo | What to do |
|---|---|---|
| ANTLR grammar (`.g4`) for automation policies | **Already done:** `clinic_dsl/grammar/ClinicRules.g4` | Nothing. Just *explain* it (section 3). |
| Parse scripts -> AST with a custom visitor | **Already done:** `ast_nodes/builder.py` (`AstBuilder(ClinicRulesVisitor)`) | Nothing. Diagram: `fig7`. |
| Recover from syntax errors without crashing | **Already done:** `errors.py` (`CollectingErrorListener`), `parsing.py` | Nothing. New: *hot reload* proves it under load (`ruleset.py`). Diagram: `fig8`. |
| Multi-threaded workers (`ZoneAgentWorker`) on live simulated streams | **MISSING -> added** `live/worker.py`, `live/telemetry.py`, `live/monitor.py` | Copy files in. |
| Race-condition protection (locks / atomics) | **MISSING -> added** `live/repository.py` | Copy files in. Diagram: `fig10`. |
| DSL execution engine running AST actions on live data | Engine **exists** (`engine/engine.py`); live *action execution* **missing -> added** `live/executor.py` | Copy files in. |
| Git: feature branches, atomic commits, merged PRs with peer reviews | **Cannot be generated:** it must really happen on GitHub | Follow `docs/GIT_WORKFLOW.md`. |

So Phase 2 is finished; you only need to **add Phase 3** and **do the Git workflow honestly**.

## 2. What was added (all new files, no existing file is modified)

```
clinic_dsl/live/__init__.py
clinic_dsl/live/telemetry.py     simulated live data (TelemetryReading, TelemetrySimulator, producer)
clinic_dsl/live/repository.py    thread-safe shared state (AtomicCounter, Metrics, AlertRepository, SessionRegistry)
clinic_dsl/live/ruleset.py       RuleSetHolder: hot-reload rules, bad text never breaks running workers
clinic_dsl/live/executor.py      ActionExecutor: AST actions -> real effects
clinic_dsl/live/worker.py        ZoneAgentWorker (threading.Thread)
clinic_dsl/live/monitor.py       ClinicMonitor: starts/joins producers + workers
clinic_dsl/live/run_live.py      demo CLI        (python -m clinic_dsl.live.run_live)
clinic_dsl/live/race_demo.py     race-condition demo (python -m clinic_dsl.live.race_demo)
clinic_dsl/rules/telemetry.crl   6 rules for live vitals (uses the SAME language/grammar)
clinic_dsl/tests/test_live_*.py  26 new tests
report/figures/make_phase3_figures.py + fig7..fig10 PNGs
```

**Mapping to the wording of the brief.** `ZoneAgentWorker` there is a smart-building example. In
*your* domain a zone is a hospital area (ICU, ED, Ward); the "live data stream" is bedside vital
signs; the "automation policy" is a ClinicRules `.crl` file.

## 3. Concepts explained (so you can answer in the viva)

### 3.1 Grammar -> lexer -> parser -> parse tree -> AST (Phase 2)

* **Grammar (`ClinicRules.g4`)** has two halves. *Lexer rules* (UPPER_CASE: `RULE`, `NUMBER`, `ID`, `STRING`...)
  chop text into **tokens**. *Parser rules* (lower-case: `ruleDecl`, `condition`, `action`...) say how tokens combine.
* ANTLR generates `ClinicRulesLexer.py` / `ClinicRulesParser.py` from it (`grammar/generate_parsers.py`).
* The **parse tree** (concrete syntax tree) mirrors the grammar rule by rule and keeps every token, including
  keywords and `;`. It is noisy. See **fig7 (a)**.
* The **AST** keeps only meaning: a `Rule` with name, priority, event, a condition tree and actions. See **fig7 (b)**.
  Our AST nodes are *frozen dataclasses* (`ast_nodes/nodes.py`), so they can never change after construction. That
  immutability is what makes Phase 3 safe (section 3.3).
* **Visitor**: `AstBuilder(ClinicRulesVisitor)` walks the parse tree and returns one AST node per grammar
  rule (`visitRuleDecl` -> `Rule`, `visitAndCondition` -> `And`...). A **listener** would instead be called
  automatically on enter/exit of each node (good for side effects); a **visitor** returns values (good for building trees).
  You used a visitor: say why.
* **Precedence** (`not` > `and` > `or`) comes from the order of alternatives in the `condition` rule.

### 3.2 Error handling (Phase 2) and why it matters in Phase 3

ANTLR by default prints to stderr and tries to continue. We replaced that with
`CollectingErrorListener` (`errors.py`): it **collects** every lexer/parser problem as a `Diagnostic`
(line, column, message, "did you mean 'when'?"). At the end of a phase **one** exception type
(`ClinicRulesError`) carries *all* diagnostics. Callers catch that one type: no traceback, no crash.
See **fig8**.

Phase 3 adds a real use: `RuleSetHolder.reload(text)` is called *while threads are running*. If the new text is
broken, the diagnostics are returned and the **old rules keep running**. Try `--reload-demo`.

### 3.3 Concurrency in one page

* **Thread** = an independent flow of execution inside one process. A **race condition** appears when
  two threads read-modify-write the same data and the result depends on timing. See **fig10**:
  `counter += 1` is really *read, add, write*; two threads can both read 5 and both write 6.
* The `race_demo` makes it visible: 40 000 increments without a lock end far below 40 000 (the number differs on every run), with a lock always exactly 40 000.
  (Python's GIL does **not** save you: it only guarantees single bytecodes, not your read-modify-write.)
* **Tools used** (Java equivalent in brackets):
  `threading.Lock` + `with lock:` (`synchronized`/`ReentrantLock`),
  `queue.Queue(maxsize=n)` (`ArrayBlockingQueue`, gives **back-pressure**),
  `threading.Event` (`volatile boolean`/cancellation flag),
  `AtomicCounter` = int + Lock (`AtomicInteger`).
* **Design choices that keep it correct (and simple):**
  1. **Immutability**: AST, `RuleEngine`, `ClinicalContext`, `SessionState`, `ActionRecord` never change, so
     many threads can evaluate the same rules at once *with no lock at all*.
  2. **Confinement**: one thread + one queue per zone; a patient's readings are always processed in order by the
     same thread, so `once` rules and per-patient state need no per-patient lock.
  3. **Small critical sections**: locks only guard the few shared mutable objects (`repository.py`), never the rule evaluation.
  4. **No nested locks**: no code holds one lock while taking another, so deadlock cannot occur.
  5. **Copy on read**: query methods return tuples/dicts copies (no "list changed during iteration").
  6. **Poison pill**: producers end each queue with `SENTINEL`, so workers stop cleanly; `stop_event` is the emergency exit.
  7. **Fault isolation**: one corrupt reading is counted as an error; the worker thread survives.

### 3.4 DSL execution on live data (the data path, fig9)

```
TelemetrySimulator -> queue -> ZoneAgentWorker.process(reading):
    reading.to_case()           -> OSCE-style dict            (missing sensor => key omitted)
    ClinicalContext.from_case() -> immutable facts            (existing code, reused)
    engine.evaluate(CASE_START) -> ActionRecords + new state  (existing code, reused; pure)
    ActionExecutor.execute()    -> alerts / notes / orders / halt patient / log
```
A reading is modelled as a `CASE_START` event ("fresh facts about a patient"). **Unknown** values (sensor
dropout) never fire a rule: the engine's three-valued logic (already in Phase 2) handles it.
`stop_consultation` halts the patient: later readings are dropped (`dropped_after_stop`).

### 3.5 The diagrams

| File | Shows |
|---|---|
| `report/figures/fig7_parse_tree_vs_ast_full_rule.png` | parse tree vs AST of a complete rule (generated from the real parser) |
| `report/figures/fig8_pipeline_error_recovery.png` | text -> tokens -> tree -> AST -> check -> engine, and where each error goes |
| `report/figures/fig9_concurrency_architecture.png` | producers, queues, worker threads, executor, locked shared state |
| `report/figures/fig10_race_condition.png` | lost update without a lock vs correct update with one |

The older `fig5_parse_tree_vs_ast.png` (only the `when` clause) is still valid; fig7 shows the whole rule.

![parse tree vs AST](report/figures/fig7_parse_tree_vs_ast_full_rule.png)
![error recovery](report/figures/fig8_pipeline_error_recovery.png)
![architecture](report/figures/fig9_concurrency_architecture.png)
![race condition](report/figures/fig10_race_condition.png)

## 4. How to run and prove it

```bash
python -m pytest                              # 228 passed (202 old + 26 new)
python -m clinic_dsl.live.run_live            # 3 zones x 4 patients x 60 readings, 3 worker threads
python -m clinic_dsl.live.run_live --reload-demo   # broken rule file hot-loaded mid-run -> rejected, old rules kept
python -m clinic_dsl.live.race_demo           # lost updates WITHOUT lock vs exact WITH lock
python report/figures/make_phase3_figures.py  # regenerate fig7-fig10
```
The key test, `test_concurrent_run_equals_sequential_reference`, runs the multi-threaded monitor and a plain
single-threaded loop over the same seeded data and asserts the **identical** set of fired rules. That is your
evidence that threading did not change the behaviour.

## 5. Viva cheat sheet

* *Why a visitor?* We need a value (AST node) per rule; listeners return nothing.
* *Parse tree vs AST?* fig7: the AST drops keywords/punctuation and has dedicated node types.
* *Is the engine thread-safe?* Yes by construction: immutable program, `evaluate` is pure, shared state is behind locks.
* *Why not one lock around everything?* It would serialise the workers (no parallelism). Locks only guard tiny shared updates.
* *Does Python's GIL make locks unnecessary?* No, see `race_demo` (read-modify-write is not atomic).
* *Honest limitation:* CPython threads give concurrency, not CPU parallelism, for pure-Python work; for CPU speed-up
  you would use `multiprocessing`. For I/O-bound streams (the real use) threads are the right tool.
* *Another limitation:* `SessionRegistry.get` then `update` is two steps; correct only because a patient is owned by one
  worker. If two workers could share a patient you would need a per-patient lock or to evaluate inside `update`.
* *How do hot reloads avoid half-built rule sets?* Build the new engine outside the lock, swap one reference inside it.

## 6. README snippet to append (optional)

```markdown
## Phase 3: live multi-threaded rule execution
`python -m clinic_dsl.live.run_live` streams simulated vitals through one `ZoneAgentWorker` thread per zone,
evaluating `clinic_dsl/rules/telemetry.crl` (parsed to an immutable AST) and executing the actions.
See `PHASE3_GUIDE.md` and `docs/GIT_WORKFLOW.md`.
```
