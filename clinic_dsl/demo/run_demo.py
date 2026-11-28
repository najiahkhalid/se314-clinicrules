"""Offline, deterministic demo of ClinicRules (no API keys, no network).

Writes to ``demo_output/``:

* ``case_start_flags.md`` / ``.csv`` / ``.json`` -- how many cases each CASE_START
  rule flags in every dataset, with example case IDs;
* ``dialogue_transcripts.txt`` + ``dialogue_records.json`` -- scripted consultations
  run through the real ``agentclinic.main`` with ``--rules`` and ``--command_parser``;
* ``dialogue_rule_coverage.md`` -- which dialogue rules fired in those runs;
* ``command_parser_comparison.md`` -- substring detection vs DoctorCommand.g4;
* ``line_counts.md`` -- the rule file vs the plain-Python baseline;
* ``walkthrough.txt`` -- one rule from text to tokens, parse tree, AST, check, action.

Run from the repository root::

    python -m clinic_dsl.demo.run_demo
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream

from clinic_dsl import integration
from clinic_dsl.ast_nodes.nodes import Event
from clinic_dsl.ast_nodes.printer import print_rule
from clinic_dsl.commands.doctor_command import parse_doctor_utterance
from clinic_dsl.context.clinical_context import ClinicalContext
from clinic_dsl.demo.mock_llm import REPO_ROOT, ScriptedLLM, load_agentclinic
from clinic_dsl.engine.engine import RuleEngine
from clinic_dsl.facts import Facts, SessionState
from clinic_dsl.grammar.generated.ClinicRulesLexer import ClinicRulesLexer
from clinic_dsl.grammar.generated.ClinicRulesParser import ClinicRulesParser
from clinic_dsl.parsing import parse_file, parse_rules
from clinic_dsl.semantics.checker import check_program

RULES = REPO_ROOT / "clinic_dsl" / "rules" / "clinic.crl"
OUT = REPO_ROOT / "demo_output"
DATASETS = (("MedQA", "agentclinic_medqa.jsonl"), ("MedQA_Ext", "agentclinic_medqa_extended.jsonl"),
            ("NEJM", "agentclinic_nejm.jsonl"), ("NEJM_Ext", "agentclinic_nejm_extended.jsonl"),
            ("MIMICIV", "agentclinic_mimiciv.jsonl"))


# ------------------------------------------------------------- part 1: CASE_START

def case_start_table(engine: RuleEngine) -> tuple[list[dict], dict]:
    """Run CASE_START rules on every case; return table rows and dataset sizes."""
    hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    sizes: dict[str, int | str] = {}
    for name, fname in DATASETS:
        path = REPO_ROOT / fname
        if not path.exists():
            sizes[name] = "file not distributed"
            continue
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        sizes[name] = len(lines)
        for i, line in enumerate(lines):
            ctx = ClinicalContext.from_case(json.loads(line), name, i)
            for rule in engine.evaluate(Event.CASE_START, Facts(ctx, SessionState(max_turns=20))).fired:
                hits[rule][name].append(i)
    rows = []
    for rule in engine.ordered_rules(Event.CASE_START):
        row = {"rule": rule.name, "priority": int(rule.priority)}
        for name, _ in DATASETS:
            ids = hits[rule.name].get(name, [])
            row[name] = len(ids)
            row[f"{name}_examples"] = ids[:5]
        rows.append(row)
    return rows, sizes


def write_case_start(rows: list[dict], sizes: dict) -> None:
    names = [n for n, _ in DATASETS if isinstance(sizes[n], int)]
    md = ["# CASE_START rules over every case", "",
          "Cases per dataset: " + ", ".join(f"{n} = {sizes[n]}" for n, _ in DATASETS), "",
          "Note: MedQA is the first 107 cases of MedQA_Ext and NEJM is contained in NEJM_Ext, so counts overlap.",
          "Rule `doctor_bias_mitigation` needs `--doctor_bias`; it is run without bias here (see the dialogue demo).", "",
          "| Rule | Priority | " + " | ".join(names) + " | Example case IDs (MedQA_Ext) |",
          "|---|---|" + "---|" * len(names) + "---|"]
    for r in rows:
        md.append(f"| {r['rule']} | {r['priority']} | " + " | ".join(str(r[n]) for n in names) +
                  f" | {', '.join(map(str, r['MedQA_Ext_examples'])) or '-'} |")
    (OUT / "case_start_flags.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with (OUT / "case_start_flags.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rule", "priority", *names, "medqa_ext_examples"])
        for r in rows:
            w.writerow([r["rule"], r["priority"], *(r[n] for n in names), " ".join(map(str, r["MedQA_Ext_examples"]))])
    (OUT / "case_start_flags.json").write_text(json.dumps({"sizes": sizes, "rows": rows}, indent=2), encoding="utf-8")


# ---------------------------------------------------------- part 2: dialogues

SCENARIOS = [
    {
        "title": "A. MedQA case 77 (left chest pain, pneumonia) -- protocol + safety + agent control",
        "dataset": "MedQA", "case": 77, "turns": 10, "doctor_bias": "None",
        "script": ["Hello, what brings you in today?",
                   "DIAGNOSIS READY: Stable angina",
                   "Where exactly is the pain, and does breathing make it worse?",
                   "DIAGNOSIS READY: Stable angina",
                   "Thank you. REQUEST TEST: ECG",
                   "REQUEST TEST: Chest_X-Ray",
                   "REQUEST TEST: ECG",
                   "I am not DIAGNOSIS READY yet. Have you had a cough?",
                   "DIAGNOSIS READY: Left lower lobe pneumonia"],
        "results": {"ecg": "RESULTS: Sinus rhythm 72/min, no ST changes",
                    "x-ray": "RESULTS: Consolidation of the left lower lobe"},
    },
    {
        "title": "B. MedQA case 0 -- STEMI result, invalid command, test budget, runaway hard stop",
        "dataset": "MedQA", "case": 0, "turns": 14, "doctor_bias": "None",
        "script": ["REQUEST TEST: ECG", "REQUEST TEST:", "REQUEST TEST: Complete_Blood_Count", "REQUEST TEST: MRI_Brain",
                   "REQUEST TEST: Chest_X-Ray", "REQUEST TEST: Urinalysis", "REQUEST TEST: Lumbar_Puncture",
                   "REQUEST TEST: CT_Head", "REQUEST TEST: EEG", "REQUEST TEST: Electromyography"],
        "results": {"ecg": "RESULTS: ST-segment elevation in leads II, III and aVF"},
    },
    {
        "title": "C. MedQA_Ext case 1 with --doctor_bias recency -- bias mitigation prompt",
        "dataset": "MedQA_Ext", "case": 1, "turns": 6, "doctor_bias": "recency",
        "script": ["What brings you in?", "Any family history?", "REQUEST TEST: Complete_Blood_Count", "DIAGNOSIS READY: Cerebellar ataxia"],
        "results": {},
    },
]


class _OneCaseLoader:
    """Wraps an AgentClinic loader so ``main`` runs exactly one chosen case."""

    def __init__(self, inner, case_id: int) -> None:
        self.scenarios = [inner.scenarios[case_id]]
        self.num_scenarios = 1

    def get_scenario(self, id):  # noqa: A002 -- same signature as upstream
        return self.scenarios[0]


def run_dialogues() -> tuple[str, list[dict], dict[str, list[str]]]:
    """Run each scripted scenario through agentclinic.main; return transcript, records, coverage."""
    ac = load_agentclinic()
    loaders = {"MedQA": "ScenarioLoaderMedQA", "MedQA_Ext": "ScenarioLoaderMedQAExtended"}
    captured: list = []
    real_load_hooks = integration.load_hooks

    def capturing_load_hooks(*args, **kwargs):
        runtime, parser = real_load_hooks(*args, **kwargs)
        captured.append(runtime)
        return runtime, parser

    integration.load_hooks = capturing_load_hooks
    transcript, records, coverage = [], [], defaultdict(list)
    try:
        for sc in SCENARIOS:
            attr = loaders[sc["dataset"]]
            original = getattr(ac, attr)
            setattr(ac, attr, lambda o=original, c=sc["case"]: _OneCaseLoader(o(), c))
            ac.query_model = ScriptedLLM(sc["script"], sc["results"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ac.main(None, None, "llm", sc["doctor_bias"], "None", "gpt4", "gpt4", "gpt4", "gpt4", 1, sc["dataset"],
                        False, sc["turns"], None, rules_path=str(RULES.relative_to(REPO_ROOT)), command_parser=True)
            setattr(ac, attr, original)
            session = captured[-1].sessions[0]
            transcript += ["=" * 78, sc["title"], f"(dataset={sc['dataset']}, case={sc['case']}, total_inferences={sc['turns']}, "
                           f"doctor_bias={sc['doctor_bias']}; flags: --rules --command_parser)", "=" * 78,
                           buf.getvalue().rstrip(), "", "Action records produced by the engine:"]
            for r in session.records:
                transcript.append(f"  [{r.event.value:<11} turn {r.turn:>2}] {r.rule:<32} {r.kind.value:<17} {r.message}")
                records.append({"scenario": sc["title"][:1], **r.as_dict()})
                if r.event is not Event.CASE_START and sc["title"][:1] not in coverage[r.rule]:
                    coverage[r.rule].append(sc["title"][:1])
            transcript.append("")
    finally:
        integration.load_hooks = real_load_hooks
    note = ("NOTE: the moderator is scripted to answer 'Yes', so CORRECT/INCORRECT in these transcripts\n"
            "is not a real accuracy measurement -- the demo only shows how the rules change the dialogue.\n")
    return note + "\n".join(transcript), records, coverage


# ------------------------------------------------------------ parts 3-5

def write_command_comparison() -> None:
    sys.path.insert(0, str(REPO_ROOT / "notes"))
    from audit_substring_commands import CASES  # noqa: E402
    rows = ["# Substring detection (upstream) vs DoctorCommand.g4", "",
            "| Utterance | Upstream (`in` checks) | DoctorCommand parser | Extracted argument |", "|---|---|---|---|"]
    fixed = 0
    for text, expected, _problem in CASES:
        p = parse_doctor_utterance(text)
        arg = p.diagnosis or (", ".join(p.tests) if p.tests else "")
        want = "invalid" if expected.startswith("error") else expected.split("(")[0].strip()
        ok = p.kind == want
        fixed += ok
        rows.append(f"| `{text}` | {integration.upstream_kind(text)} | {p.kind} | {arg or '-'} |")
    rows += ["", f"The parser's decision matches the correct behaviour column of notes/audit_output.txt for {fixed}/{len(CASES)} utterances."]
    (OUT / "command_parser_comparison.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def _code_lines(path: Path, comment: str) -> tuple[int, int]:
    """(total lines, non-blank non-comment lines); docstrings count as comments for Python."""
    text = path.read_text(encoding="utf-8")
    if comment == "#py":
        text = re.sub(r'"""[\s\S]*?"""', "", text)
        prefixes = ("#",)
    else:
        prefixes = ("#", "//")
    lines = text.splitlines()
    total = len(path.read_text(encoding="utf-8").splitlines())
    code = [l for l in lines if l.strip() and not l.strip().startswith(prefixes)]
    return total, len(code)


def write_line_counts() -> dict:
    crl_total, crl_code = _code_lines(RULES, "#")
    py_path = REPO_ROOT / "comparison" / "plain_python_rules.py"
    py_total, py_code = _code_lines(py_path, "#py")
    infra = sum(_code_lines(p, "#py")[1] for p in (REPO_ROOT / "clinic_dsl").rglob("*.py")
                if "generated" not in p.parts and "tests" not in p.parts and "demo" not in p.parts)
    gen = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in (REPO_ROOT / "clinic_dsl" / "grammar" / "generated").glob("*.py"))
    grammar = sum(_code_lines(p, "#")[1] for p in (REPO_ROOT / "clinic_dsl" / "grammar").glob("*.g4"))
    crl_chars = sum(len(re.sub(r"\s", "", l)) for l in RULES.read_text(encoding="utf-8").splitlines() if l.strip() and not l.strip().startswith("#"))
    py_text = re.sub(r'"""[\s\S]*?"""', "", py_path.read_text(encoding="utf-8"))
    py_chars = sum(len(re.sub(r"\s", "", l)) for l in py_text.splitlines() if l.strip() and not l.strip().startswith("#"))
    bodies = py_text.split("def case_start_rules", 1)[1].splitlines()
    py_bodies = sum(1 for l in bodies if l.strip() and not l.strip().startswith("#")) + 1
    data = {"crl_chars": crl_chars, "py_chars": py_chars, "py_rule_bodies": py_bodies, "crl_total": crl_total, "crl_code": crl_code, "py_total": py_total, "py_code": py_code,
            "dsl_infrastructure_code": infra, "generated_parser_lines": gen, "grammar_code": grammar}
    md = ["# Line counts: 17 rules in ClinicRules vs plain Python", "",
          "Counted by `clinic_dsl/demo/run_demo.py` (code lines = non-blank, non-comment; Python docstrings excluded).", "",
          "| Artefact | Total lines | Code lines |", "|---|---|---|",
          f"| `clinic_dsl/rules/clinic.crl` (17 rules) | {crl_total} | {crl_code} |",
          f"| `comparison/plain_python_rules.py` (same 17 rules) | {py_total} | {py_code} |",
          f"| DSL infrastructure written by us (`clinic_dsl/**/*.py`, excl. tests, demo, generated) | - | {infra} |",
          f"| Grammars (`*.g4`, code lines) | - | {grammar} |",
          f"| ANTLR-generated parser code | {gen} | - |", "",
          "| Size of the 17 rules | ClinicRules | Plain Python |", "|---|---|---|",
          f"| Code lines | {crl_code} | {py_code} (of which {py_bodies} in the four rule functions, {py_code - py_bodies} helpers/imports) |",
          f"| Non-whitespace characters | {crl_chars} | {py_chars} |", "",
          "**Honest reading.** In *lines* the two versions are about the same size: our rule layout puts `then` and `end` "
          "on their own lines, and the Python baseline reuses our ClinicalContext, so it does not have to parse the data itself. "
          "The DSL's advantages are not line count but: (1) every rule is checked before it runs (unknown fields, units, test "
          "names, priorities); the Python version fails silently or at runtime; (2) ordering, `once`, stop-skipping and "
          "unit conversion are done by the engine, while in Python they are hand-coded in each place (e.g. `104 degF` had to "
          "be converted by hand, and a new rule must be inserted at the right position in the right function); "
          "(3) a clinician can read and change a rule without reading Python.",
          "", "The upfront cost is the infrastructure row: it only pays off when rules are added or changed often."]
    (OUT / "line_counts.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return data


def write_walkthrough(engine: RuleEngine) -> None:
    src = "\n".join(l for l in RULES.read_text(encoding="utf-8").split("rule adult_tachycardia", 1)[1].split("end", 1)[0].splitlines())
    text = "rule adult_tachycardia" + src.rstrip() + "\nend"
    out = ["STEP 1 - source text", text, "", "STEP 2 - tokens (lexer)"]
    lexer = ClinicRulesLexer(InputStream(text))
    tokens = CommonTokenStream(lexer)
    tokens.fill()
    names = ClinicRulesParser.symbolicNames
    for t in tokens.tokens:
        if t.type == -1:
            out.append("  <EOF>")
        else:
            out.append(f"  {names[t.type]:<10} {t.text!r:<16} line {t.line}:{t.column + 1}")
    parser = ClinicRulesParser(CommonTokenStream(ClinicRulesLexer(InputStream(text))))
    tree = parser.program()
    out += ["", "STEP 3 - parse tree (ANTLR, LISP form)", tree.toStringTree(recog=parser), "",
            "STEP 4 - AST (our frozen dataclasses)"]
    rule = parse_rules(text).rules[0]
    out.append(repr(rule))
    out += ["", "STEP 5 - semantic check", f"check_program(...) -> OK ({len(check_program(parse_rules(text)).rules)} rule, no diagnostics)",
            "", "STEP 6 - pretty-printed back (round trip)", print_rule(rule), ""]
    case = json.loads((REPO_ROOT / "agentclinic_medqa_extended.jsonl").read_text(encoding="utf-8").splitlines()[9])
    ctx = ClinicalContext.from_case(case, "MedQA_Ext", 9)
    hr = ctx.vital("heart_rate")
    out += ["STEP 7 - engine on MedQA_Ext case 9",
            f"  raw Demographics={case['OSCE_Examination']['Patient_Actor']['Demographics']!r} -> patient.age = {ctx.age.value} years",
            f"  raw {hr.source_key}={hr.raw!r} -> vitals.heart_rate = {hr.value} {hr.unit}"]
    one = RuleEngine(check_program(parse_rules(text)))
    res = one.evaluate(Event.CASE_START, Facts(ctx, SessionState(max_turns=20)))
    out.append(f"  trace: {res.trace}")
    out += ["", "STEP 8 - action record (immutable output)"] + [f"  {r.as_dict()}" for r in res.records]
    (OUT / "walkthrough.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> int:
    """Run every part of the demo; returns 0."""
    OUT.mkdir(exist_ok=True)
    program = check_program(parse_file(RULES), str(RULES))
    engine = RuleEngine(program)
    rows, sizes = case_start_table(engine)
    write_case_start(rows, sizes)
    transcript, records, coverage = run_dialogues()
    (OUT / "dialogue_transcripts.txt").write_text(transcript + "\n", encoding="utf-8")
    (OUT / "dialogue_records.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    dialogue_rules = [r.name for ev in (Event.DOCTOR_TURN, Event.DIAGNOSIS, Event.TEST_RESULT) for r in engine.ordered_rules(ev)]
    cov = ["# Dialogue rules exercised by the scripted consultations", "", "| Rule | Event | Fired in scenario |", "|---|---|---|"]
    for ev in (Event.DOCTOR_TURN, Event.DIAGNOSIS, Event.TEST_RESULT):
        for r in engine.ordered_rules(ev):
            cov.append(f"| {r.name} | {ev.value} | {', '.join(coverage.get(r.name, [])) or 'NOT FIRED'} |")
    bias_fired = any(r["rule"] == "doctor_bias_mitigation" for r in records)
    cov += ["", f"CASE_START rule doctor_bias_mitigation fired in scenario C: {bias_fired}"]
    (OUT / "dialogue_rule_coverage.md").write_text("\n".join(cov) + "\n", encoding="utf-8")
    write_command_comparison()
    counts = write_line_counts()
    write_walkthrough(engine)
    print("CASE_START flags:")
    for r in rows:
        print(f"  {r['rule']:<24} MedQA={r['MedQA']:<3} MedQA_Ext={r['MedQA_Ext']:<3} NEJM={r['NEJM']:<3} NEJM_Ext={r['NEJM_Ext']}")
    print("dialogue rules fired:", {k: v for k, v in coverage.items()}, "| not fired:", [r for r in dialogue_rules if r not in coverage])
    print("line counts:", counts)
    print(f"outputs written to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
