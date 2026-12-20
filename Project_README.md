# ClinicRules DSL for AgentClinic

**SE314 Software Construction: Semester Project** | Domain: **Smart Health & Telemedicine**
Team: `[names]` | Course: `[course/section]` | Instructor: `[name]`

An agentic clinical-policy system. A custom **domain-specific language (DSL)** lets policy be written as readable
rules (`.crl` files); a parser, semantic checker and execution engine enforce them (a) during simulated LLM
consultations in [AgentClinic](https://agentclinic.github.io/) and (b) on **live, concurrent patient telemetry**.

> Everything is opt-in. Without the new flags `agentclinic.py` behaves exactly like upstream
> (verified by `clinic_dsl/tests/test_integration.py`, which diffs the output against the original commit).

---

## 1. The problem and our solution

AgentClinic runs four LLM agents (Patient, Doctor, Measurement, Moderator). It has **no way to enforce clinical
policy**, and it detects doctor commands with substring checks, so *"I am not DIAGNOSIS READY yet"* is wrongly
accepted as a diagnosis.

We added **ClinicRules**, an external DSL:

```
rule hypoxaemia priority 95 on CASE_START
  when vitals.spo2 < 92%
then
  flag "Hypoxaemia (SpO2 < 92 %)" severity critical;
  inject_prompt "Oxygen saturation is low: assess airway and breathing first.";
end
```

| Element | Values |
|---|---|
| Events | `CASE_START`, `DOCTOR_TURN`, `TEST_RESULT`, `DIAGNOSIS` |
| Actions | `flag`, `inject_prompt`, `require_test`, `deny_test`, `block_diagnosis`, `stop_consultation`, `log` |
| Conditions | comparisons with units (`90 bpm`, `38 degC`, `92 %`, `3 turns`), `and` / `or` / `not`, parentheses, `known(...)` |
| Priority | 1 to 100 (higher fires first); optional `once` |

Policies shipped: `clinic_dsl/rules/clinic.crl` (17 rules: triage, protocols, safety guardrails, cost control,
agent control) and `clinic_dsl/rules/telemetry.crl` (6 live-monitoring rules).

## 2. Architecture

```
rule text -> LEXER -> tokens -> PARSER -> parse tree -> VISITOR -> AST
          -> SEMANTIC CHECKER -> ENGINE (interpreter) -> Decision + ActionRecords -> host performs effects
```

Live mode (Phase 3):

```
Producer thread (per zone) --bounded queue--> ZoneAgentWorker thread (per zone)
    reading -> ClinicalContext -> engine.evaluate() -> ActionRecords -> ActionExecutor
    -> AlertRepository / SessionRegistry / Metrics   (small locks)
    RuleSetHolder: hot-reload rules by atomically swapping one immutable engine
```

Engine semantics (short): rules for the event fire in priority order; **all matching rules fire** except that
after `stop_consultation` lower rules are skipped; `once` rules fire once; **missing data is UNKNOWN (3-valued
logic) and never fires a rule**; units are converted before comparing; conflicts resolve as stop > block/deny > allow;
`evaluate` is a **pure function** that returns a new immutable state.

## 3. Project layout

```
agentclinic.py                  upstream benchmark + 4 opt-in hooks (marked  # >>> CLINIC_DSL)
clinic_dsl/
  grammar/        ClinicRules.g4, DoctorCommand.g4, generated/ (ANTLR output, committed)
  parsing.py      only module touching ANTLR; CollectingErrorListener (no crashes, line/col diagnostics)
  ast_nodes/      nodes.py (immutable AST), builder.py (Visitor), printer.py (round-trip pretty-printer)
  semantics/      checker.py, fields.py (field registry), units.py (unit conversion)
  engine/         engine.py (interpreter), records.py (immutable results), routing.py (recursive routing)
  adt/            zone_state.py, system_grid.py, _rep.py   (AF / RI / check_rep, rep-exposure safe)
  context/        clinical_context.py, normalize.py        (messy case text -> immutable facts)
  commands/       doctor_command.py                        (DoctorCommand.g4 front-end)
  integration.py  RulesSession: the glue between engine and agentclinic.py
  live/           telemetry.py, repository.py, ruleset.py, executor.py, worker.py, monitor.py,
                  run_live.py, race_demo.py                (Phase 3 concurrency)
  rules/          clinic.crl, telemetry.crl
  demo/           run_demo.py, mock_llm.py                 (offline demo, no API key)
  tests/          690 tests
comparison/       the same 17 rules in plain Python (DSL vs plain-Python study)
docs/             ADT_DESIGN.md, GIT_WORKFLOW.md, CODE_REVIEW_LOG.md, phase1/ (UML, BUG_FIX_LOG, ...)
notes/            reverse-engineering notes and command audit
report/           report sources and figures
```

## 4. Install and run

Requirements: Python 3.10+. Java 11+ is needed **only** to regenerate the ANTLR parsers (generated files are committed).

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install antlr4-python3-runtime==4.13.2 pytest
```

| Task | Command |
|---|---|
| Run all tests (no API keys) | `python -m pytest` |
| Offline end-to-end demo | `python -m clinic_dsl.demo.run_demo` |
| Live multi-threaded monitor | `python -m clinic_dsl.live.run_live` |
| Live monitor, options | `python -m clinic_dsl.live.run_live --zones 4 --patients 3 --readings 20 --seed 7` |
| Hot-reload demo (broken file rejected, valid one applied) | `python -m clinic_dsl.live.run_live --reload-demo` |
| Race-condition demo | `python -m clinic_dsl.live.race_demo` |
| Regenerate ANTLR parsers (Java needed) | `python clinic_dsl/grammar/generate_parsers.py` |
| Real LLM consultation with rules | `python agentclinic.py --openai_api_key KEY --rules clinic_dsl/rules/clinic.crl --command_parser` |

New flags on `agentclinic.py`: `--rules <file.crl>` enforces a policy; `--command_parser` parses doctor commands
with `DoctorCommand.g4` instead of substring checks. A syntax or semantic error in the rule file prints a clean
diagnostic and exits with status 2 **before any LLM call**.

Free live run: branch `groq-demo` adds a Groq backend (`--doctor_llm groq`, key in `.env`; see `groq_runs/README.md`
on that branch). Real-LLM evidence is limited to one case; it shows the hooks work, not that accuracy improves.

## 5. Course requirement to evidence map

| Course topic | Where |
|---|---|
| UML and architecture specs | `docs/phase1/UML.md`, `report/figures/` |
| Pre/postconditions on every public method | `Requires/Ensures` docstrings; enforced by `test_p1_contracts_lint.py` |
| Equivalence partitioning, test-first | `test_p1_partitions_normalize.py`, `test_p1_regressions.py`, `docs/phase1/baseline_failures_before_fix.txt` |
| Immutability, defensive copying | `ast_nodes/nodes.py`, `facts.py`, `engine/records.py`, `live/telemetry.py`; `test_p1_immutability.py` |
| Recursive routing with termination proof | `engine/routing.py`, `engine/engine.py` (variant: condition-tree height) |
| Bug-fix sprint (6 bugs) | `docs/phase1/BUG_FIX_LOG.md`, `localize_with_assertions.py` |
| ADTs: AF, RI, `_check_rep()` | `adt/zone_state.py`, `adt/system_grid.py`, `docs/ADT_DESIGN.md` |
| Rep-exposure auditing | `tests/test_adt_rep_exposure.py` |
| ANTLR grammar | `grammar/ClinicRules.g4`, `grammar/DoctorCommand.g4` |
| AST visitor and syntax-error recovery | `ast_nodes/builder.py`, `errors.py`, `parsing.py` |
| Concurrency, thread safety, race proof | `live/`, `live/race_demo.py`, `tests/test_live_threadsafety.py` |
| DSL execution engine | `engine/engine.py`, `live/executor.py` |
| Git flow and peer review | `docs/GIT_WORKFLOW.md`, `docs/CODE_REVIEW_LOG.md`, `.github/pull_request_template.md` |

Python equivalents of the Java terms in the brief: Javadoc `@param/@return/@throws` = `Args/Returns/Raises`;
`checkRep()` = `_check_rep()`; `ReentrantLock` = `threading.Lock`; `AtomicInteger` = `AtomicCounter`;
`BlockingQueue` = `queue.Queue`.

## 6. Key design decisions

* **Immutable everything that is shared** (AST, facts, state, records) so many threads evaluate rules with no lock.
* **Pure engine**: `evaluate` returns decisions; the host performs side effects. This makes it testable and thread-safe.
* **Thread confinement**: one thread and one queue per zone; locks only on the few shared repositories, held briefly,
  never nested, so deadlock is impossible by construction.
* **Fail early, report everything**: each phase collects all diagnostics and raises one exception type.
* **Single source of truth**: the field registry drives the checker, the engine and the docs.

Evidence that threading did not change behaviour: `test_concurrent_run_equals_sequential_reference`
asserts the threaded monitor and a single-threaded loop produce the identical set of fired rules.

## 7. Known limitations

* `SessionRegistry.get` then `update` are two lock acquisitions; correct only because one worker owns each patient.
* CPython threads give concurrency, not CPU parallelism, for pure-Python work (GIL).
* `ZoneState` and `SystemGrid` are standalone ADTs, not thread-safe and not wired into `live/`.
* `split_negated` treats any leading "Not ..." as negation (heuristic, documented).
* `live/` is excluded from the contract-lint test.

## 8. Team workflow

Feature branches (`feature/*`, `bugfix/*`, `docs/*`), atomic commits (`feat:`, `fix:`, `test:`, `docs:`),
a protected default branch, and merged PRs with documented peer review. See `docs/GIT_WORKFLOW.md` and the
review record in `docs/CODE_REVIEW_LOG.md`.

---

# Upstream: AgentClinic

*The section below is the original AgentClinic README, kept for attribution and for running the base benchmark.*

<p align="center">
  <img src="media/mainfigure.png" alt="Demonstration of the flow of AgentClinic" style="width: 99%;">
</p>

**AgentClinic: a multimodal agent benchmark to evaluate AI in simulated clinical environments**
([paper](media/AgentClinicPaper.pdf), [website](https://agentclinic.github.io/)).

## Install

```bash
pip install -r requirements.txt
```

## Evaluation

Models from the paper are available (GPT-4/4o/3.5, Mixtral-8x7B, Llama-70B-chat); have an OpenAI or Replicate key
ready. HuggingFace wrappers are also implemented if you do not want API keys. Main CLI parameters:

```
--openai_api_key      OpenAI API key (required)
--replicate_api_key   Replicate API key
--inf_type            llm | human_doctor | human_patient   (default llm)
--doctor_bias         recency, frequency, false_consensus, confirmation, status_quo, gender, race,
                      sexual_orientation, cultural, education, religion, socioeconomic
--patient_bias        recency, frequency, false_consensus, self_diagnosis, gender, race,
                      sexual_orientation, cultural, education, religion, socioeconomic
--doctor_llm / --patient_llm / --measurement_llm / --moderator_llm
--num_scenarios       number of scenarios to simulate (default 1)
--agent_dataset       MedQA (default), NEJM, MedQA_Ext, NEJM_Ext
--doctor_image_request  True/False
--total_inferences    number of doctor-patient exchanges (default 20)
```

## Code examples

```bash
python3 agentclinic.py --openai_api_key "YOUR_OPENAIAPI_KEY" --inf_type "llm"

# GPT-4o
python3 agentclinic.py --openai_api_key "YOUR_OPENAIAPI_KEY" --doctor_llm gpt4o --patient_llm gpt4o --inf_type llm

# Cognitive bias
python3 agentclinic.py --openai_api_key "YOUR_OPENAIAPI_KEY" --doctor_llm gpt3.5 --patient_llm gpt4 \
    --patient_bias self_diagnosis --doctor_bias recency --inf_type llm

# NEJM image cases
python3 agentclinic.py --openai_api_key "YOUR_OPENAIAPI_KEY" --doctor_llm gpt4o --patient_llm gpt4o \
    --inf_type llm --agent_dataset NEJM --doctor_image_request True

# Any HuggingFace model (slow): pass HF_<path>
python3 agentclinic.py --inf_type llm --patient_llm "HF_mistralai/Mixtral-8x7B-v0.1" \
    --moderator_llm "HF_mistralai/Mixtral-8x7B-v0.1" --doctor_llm "HF_mistralai/Mixtral-8x7B-v0.1" \
    --measurement_llm "HF_mistralai/Mixtral-8x7B-v0.1"
```

## Citation

```
@misc{schmidgall2024agentclinic,
      title={AgentClinic: a multimodal agent benchmark to evaluate AI in simulated clinical environments},
      author={Samuel Schmidgall and Rojin Ziaei and Carl Harris and Eduardo Reis and Jeffrey Jopling and Michael Moor},
      year={2024},
      eprint={2405.07960},
      archivePrefix={arXiv},
      primaryClass={cs.HC}
}
```
