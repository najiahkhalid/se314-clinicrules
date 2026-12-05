# Onboarding: learning this project from zero

> **Completely new to little languages, parsers or the paper? Read `FOUNDATIONS.md` first** (2–3 hours). It teaches the basic ideas this guide assumes.

*For group members who are completely new to the project.* Follow the stages in order: big picture first, then the original project, then one rule end to end, then the details. Total time is about **6–8 hours over 3–4 days**. Do Stages 0–4 together; Stage 5 is split between members.

---

## Stage 0: Get it running (30 min, everyone)

Clone the repo and set it up (details in **section 7 of `VIVA_GUIDE.md`**):

```bash
git clone -b feature/clinic-dsl https://github.com/najiahkhalid/se314-clinicrules.git
cd se314-clinicrules
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install antlr4-python3-runtime==4.13.2 antlr4-tools==0.2.2 pytest
python -m pytest
python -m clinic_dsl.demo.run_demo
```

**Checkpoint:** you see `205 passed` and a `demo_output/` folder. If not, fix this first; seeing things run makes the rest easier to follow.

---

## Stage 1: The big picture (1 hour)

Read these, in this order, and nothing else yet:

1. **The assignment PDF.** It's 2 pages and shows exactly what the marker wants.
2. **`VIVA_GUIDE.md` sections 1–3**: the project in 5 lines, how AgentClinic works, and where each assignment item is satisfied.
3. **Report sections 1 and 2** (`Assignment2_Report.pdf`): what a little language is, and external vs internal DSLs.

**Checkpoint:** each person explains to the group, in 2 minutes and without notes:
- what AgentClinic does,
- what our DSL does,
- why we chose an *external* DSL.

---

## Stage 2: The original project and its bug (1 hour)

1. **Report section 3**: the four agents and one consultation (Figures 1 and 2).
2. Open `agentclinic.py` and find `main()` (near the bottom). Trace one loop by hand: the doctor speaks, then a diagnosis, a test or a question.
3. **Report section 4** (the bug). Then run:
   ```bash
   python notes/audit_substring_commands.py
   ```
   Look at the table and make sure you understand why "I am not DIAGNOSIS READY yet" is treated as a diagnosis.

**Checkpoint:** you can say what's wrong with `"DIAGNOSIS READY" in doctor_dialogue` and give two examples.

---

## Stage 3: Follow one rule end to end (1.5 hours, the most important stage)

1. **`VIVA_GUIDE.md` section 5**: one rule going from text → tokens → parse tree → AST → check → engine → action.
2. Open `demo_output/walkthrough.txt` and compare it with that section; it's the real output.
3. Skim these files, in pipeline order:

   | Step | File | What to look at |
   |---|---|---|
   | Rules | `clinic_dsl/rules/clinic.crl` | the rules themselves (easy to read) |
   | Grammar | `clinic_dsl/grammar/ClinicRules.g4` | the language definition |
   | AST | `clinic_dsl/ast_nodes/nodes.py` | the tree classes |
   | Checks | `clinic_dsl/semantics/checker.py` | only the table at the top |
   | Engine | `clinic_dsl/engine/engine.py` | only the docstring at the top |

4. **Hands-on, which matters more than reading.** Copy `clinic_dsl/rules/clinic.crl` to `copy.crl`, break it on purpose, and see the error message:
   - change `100 bpm` to `100 degC` (unit error)
   - misspell `priority` as `priorty` (syntax error)
   - change a priority to `500` (semantic error)

   ```bash
   python -c "from clinic_dsl.parsing import parse_file; from clinic_dsl.semantics.checker import check_program; check_program(parse_file('copy.crl'))"
   ```

**Checkpoint:** you can draw the pipeline from memory (Figure 3 in the report).

---

## Stage 4: See it working inside AgentClinic (45 min)

1. Read `demo_output/dialogue_transcripts.txt`. In scenario A, find where a diagnosis was blocked, where a test was denied, and why each happened.
2. **`VIVA_GUIDE.md` section 4**: what we changed in `agentclinic.py`. Search that file for `CLINIC_DSL` to see every hook.
3. Read `demo_output/case_start_flags.md`: how many cases each rule flagged.

---

## Stage 5: Split the deep dive (1–2 hours each, in parallel)

Each person becomes the expert on one area, then teaches it to the others in 10 minutes.

| Person | Area | Read | Report section |
|---|---|---|---|
| A | Grammar and parsing, syntax errors | `ClinicRules.g4`, `parsing.py`, `errors.py` | 5 |
| B | AST, Visitor, pretty-printer, round trip | `clinic_dsl/ast_nodes/` | 6 |
| C | Semantics: checker, units, data normalisation | `clinic_dsl/semantics/`, `clinic_dsl/context/` | 7.1–7.5 |
| D | Engine, conflict rules, hooks, DoctorCommand | `clinic_dsl/engine/`, `integration.py`, `clinic_dsl/commands/` | 4.4, 7.6–7.9 |

Everyone also reads **report section 8 (the 17 rules)** and picks 3–4 rules to be able to explain.

---

## Stage 6: Viva practice (1–2 hours, together)

1. **Report sections 11–13**: benefits vs trade-offs, when to build a DSL, and limitations. Examiners like these.
2. **`VIVA_GUIDE.md` section 8**: quiz each other on all 36 questions. Answer out loud before reading the model answer.
3. **`VIVA_GUIDE.md` section 9 (weak points).** Everyone must be able to answer these honestly. The most likely ones are:
   - "Did you run it with a real LLM?" (Once, one case on free Groq, branch `groq-demo`. It shows the hooks work, not that accuracy improves.)
   - "Is the DSL shorter than Python?" (Not in lines; explain why it's still worth it.)
4. **Mock viva:** one person plays the examiner and picks random questions and random rules.

---

## Housekeeping

- **Fill in names first.** Put names and registration numbers on the report's title page. Decide who does it so you don't get conflicting edits.
- **Don't edit code before the viva unless something is broken.** If you do change something, run `python -m pytest` and the demo again.
- **To get updates from the group:** `git pull`. To share your changes: commit, then `git push`.
- **Have one line ready for "what did you do?"** Each person should be able to say "I can explain X", matching their Stage 5 area.

> If you follow the stages in order, by the end of Stage 3 you'll understand about 80% of the project. Stages 4–6 are about being able to defend it.
