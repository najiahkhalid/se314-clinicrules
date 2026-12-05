// Builds Assignment2_Report.docx (run from report/:  node build_report.js)
// Times New Roman everywhere, all text black, contents page = internal hyperlinks to heading bookmarks.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Bookmark, InternalHyperlink,
  AlignmentType, HeadingLevel, BorderStyle, WidthType, LevelFormat, PageBreak, Footer, PageNumber,
  TabStopType, TabStopPosition, VerticalAlign,
} = require("docx");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));
const ROOT = path.resolve(__dirname, "..");
const LIVE = fs.readFileSync(path.join(__dirname, "groq_live_run.txt"), "utf8").replace(/\r/g, "").trim();
const NREC = JSON.parse(fs.readFileSync(path.join(ROOT, "demo_output", "dialogue_records.json"), "utf8")).length;
const FONT = "Times New Roman", MONO = "Consolas", BLACK = "000000";
const PAGE_W = 11906, MARGIN = 1440, TEXT_W = PAGE_W - 2 * MARGIN; // A4, 1 inch margins
let PAGES = {};
try { PAGES = JSON.parse(fs.readFileSync(path.join(__dirname, "toc_pages.json"), "utf8")); } catch (e) { /* first pass */ }

// ------------------------------------------------------------------ helpers
const toc = [];
let h1n = 0, h2n = 0, figN = 0, tabN = 0;

function inline(text, base = {}) {
  // `code` -> Consolas 11 pt, **bold** -> bold
  const out = [];
  const re = /(`[^`]+`|\*\*[^*]+\*\*)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font: FONT, color: BLACK, ...base }));
    const tok = m[0];
    if (tok.startsWith("`")) out.push(new TextRun({ text: tok.slice(1, -1), font: MONO, size: base.size ? base.size - 1 : 22, color: BLACK }));
    else out.push(new TextRun({ text: tok.slice(2, -2), font: FONT, bold: true, color: BLACK, ...base }));
    last = m.index + tok.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: FONT, color: BLACK, ...base }));
  return out;
}

const P = (text, opts = {}) => new Paragraph({
  children: inline(text, opts.run || {}), alignment: opts.align || AlignmentType.JUSTIFIED,
  spacing: { after: 120, line: 276 }, ...(opts.para || {}),
});

function H1(text) {
  h1n += 1; h2n = 0;
  const id = `sec${h1n}`;
  const full = `${h1n} ${text}`;
  toc.push({ id, text: full, level: 1 });
  return new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true,
    children: [new Bookmark({ id, children: [new TextRun({ text: full, font: FONT, color: BLACK })] })] });
}

function H2(text) {
  h2n += 1;
  const id = `sec${h1n}_${h2n}`;
  const full = `${h1n}.${h2n} ${text}`;
  toc.push({ id, text: full, level: 2 });
  return new Paragraph({ heading: HeadingLevel.HEADING_2,
    children: [new Bookmark({ id, children: [new TextRun({ text: full, font: FONT, color: BLACK })] })] });
}

const bullets = (items, ref = "bullets") => items.map((t) => new Paragraph({
  children: inline(t), numbering: { reference: ref, level: 0 }, alignment: AlignmentType.LEFT,
  spacing: { after: 60, line: 264 },
}));

function wrapLine(line, n = 76) {
  if (line.length <= n) return [line];
  const indent = (line.match(/^\s*/) || [""])[0] + "    ";
  const parts = [];
  let rest = line;
  let first = true;
  while (rest.length > n) {
    let cut = rest.lastIndexOf(" ", n);
    if (cut <= indent.length + 4) cut = n;
    parts.push(rest.slice(0, cut));
    rest = indent + rest.slice(cut).trimStart();
    first = false;
  }
  parts.push(rest);
  return parts;
}

function code(text, size = 19) {
  const lines = text.replace(/\r/g, "").replace(/\s+$/, "").split("\n").flatMap((l) => wrapLine(l));
  const border = { style: BorderStyle.SINGLE, size: 4, color: BLACK, space: 4 };
  return lines.map((l, i) => new Paragraph({
    children: [new TextRun({ text: l.length ? l : " ", font: MONO, size, color: BLACK })],
    spacing: { before: i === 0 ? 60 : 0, after: i === lines.length - 1 ? 160 : 0, line: 240 },
    border: { left: border, ...(i === 0 ? { top: border } : {}), ...(i === lines.length - 1 ? { bottom: border } : {}), right: border },
    indent: { left: 120, right: 120 },
  }));
}

function caption(kind, text) {
  const n = kind === "Figure" ? ++figN : ++tabN;
  return new Paragraph({
    children: [new TextRun({ text: `${kind} ${n}: `, font: FONT, bold: true, size: 22, color: BLACK }),
      ...inline(text, { size: 22, italics: true })],
    alignment: AlignmentType.CENTER, spacing: { before: 60, after: 200 }, keepNext: kind === "Table",
  });
}

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function figure(rel, caption_, widthIn = 6.2) {
  const file = path.join(__dirname, "figures", rel);
  const { w, h } = pngSize(file);
  const wpx = widthIn * 96;
  return [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0 },
      children: [new ImageRun({ type: "png", data: fs.readFileSync(file),
        transformation: { width: Math.round(wpx), height: Math.round((wpx * h) / w) },
        altText: { title: caption_, description: caption_, name: rel } })] }),
    caption("Figure", caption_)];
}

const cellBorder = { style: BorderStyle.SINGLE, size: 4, color: BLACK };
function table(headers, rows, fractions, title, size = 20) {
  const widths = fractions.map((f) => Math.floor(TEXT_W * f));
  widths[widths.length - 1] += TEXT_W - widths.reduce((a, b) => a + b, 0);
  const mk = (txt, bold, w) => new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder },
    margins: { top: 40, bottom: 40, left: 80, right: 80 }, verticalAlign: VerticalAlign.TOP,
    children: String(txt).split("\n").map((line) => new Paragraph({ children: inline(line, { size, bold }),
      spacing: { after: 0, line: 240 }, alignment: AlignmentType.LEFT })),
  });
  const out = [];
  if (title) out.push(caption("Table", title));
  out.push(new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: headers.map((h, i) => mk(h, true, widths[i])) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => mk(c, false, widths[i])) }))] }));
  out.push(new Paragraph({ children: [], spacing: { after: 120 } }));
  return out;
}

// ------------------------------------------------------------- content data
const RATIONALE = {
  sirs_screen: ["TRIAGE", "age >= 18 y and >= 2 of: HR > 90, T > 38 or < 36 degC, RR > 20", "flag high; inject_prompt", "SIRS (Bone et al., 1992): early sepsis screen"],
  adult_tachycardia: ["TRIAGE", "age >= 18 y and HR > 100 bpm", "flag medium", "Adult tachycardia definition (AHA 2020); children excluded"],
  hypoxaemia: ["TRIAGE", "SpO2 < 92 %", "flag critical; inject_prompt", "NEWS2 gives SpO2 <= 91 % the maximum 3 points (RCP 2017)"],
  adult_hypotension: ["TRIAGE", "age >= 18 y and SBP <= 90 mmHg", "flag critical", "NEWS2 3 points; shock threshold"],
  qsofa_positive: ["TRIAGE", "RR >= 22/min and SBP <= 100 mmHg", "flag high", "qSOFA, Sepsis-3 (Singer et al., 2016)"],
  hypertensive_crisis: ["TRIAGE", "SBP >= 180 or DBP >= 120 mmHg", "flag high", "Severe hypertension (ACC/AHA 2017)"],
  febrile_young_infant: ["TRIAGE", "age < 3 months and T >= 38 degC", "flag critical", "NICE NG143 'red' feature"],
  hyperpyrexia: ["TRIAGE", "T >= 104 degF (= 40 degC)", "flag high", "Hyperpyrexia; shows unit conversion"],
  chest_pain_needs_ecg: ["PROTOCOL", "presentation contains \"chest pain\"", "require_test \"ECG\"", "ECG within 10 min (AHA/ACC 2021)"],
  chest_pain_ecg_before_diagnosis: ["PROTOCOL", "chest pain, no ECG performed, turns left > 0", "block_diagnosis", "Enforces the protocol at diagnosis time"],
  stemi_pattern: ["PROTOCOL", "result contains \"ST elevation\" / \"ST-segment elevation\"", "flag critical; inject_prompt", "STEMI is time-critical (ESC 2023)"],
  no_premature_diagnosis: ["SAFETY", "turn < 3, no test performed, turns left > 0", "block_diagnosis", "Paper: accuracy falls with too few turns"],
  duplicate_test: ["COST", "request_test and test already performed", "deny_test", "Choosing Wisely: avoid duplicate tests"],
  test_budget: ["COST", "request_test and >= 5 tests performed", "deny_test", "Resource limit per consultation"],
  turn_limit_warning: ["AGENT", "turns left <= 3 and not a diagnosis (once)", "inject_prompt", "Paper: doctors often never diagnose"],
  doctor_bias_mitigation: ["AGENT", "doctor_bias != \"none\"", "inject_prompt; log", "Debiasing (Croskerry, 2003)"],
  runaway_hard_stop: ["AGENT", "request_test and >= 8 earlier requests", "stop_consultation", "Hard stop for a runaway agent"],
};

const FAMILIES = [
  ["Triage rules (CASE_START, vital-sign thresholds)", ["sirs_screen", "adult_tachycardia", "hypoxaemia", "adult_hypotension", "qsofa_positive", "hypertensive_crisis", "febrile_young_infant", "hyperpyrexia"]],
  ["Clinical protocol rules", ["chest_pain_needs_ecg", "chest_pain_ecg_before_diagnosis", "stemi_pattern"]],
  ["Safety guardrail", ["no_premature_diagnosis"]],
  ["Cost-control rules", ["duplicate_test", "test_budget"]],
  ["Agent-control rules", ["turn_limit_warning", "doctor_bias_mitigation", "runaway_hard_stop"]],
];

const EXPLAIN = {
  sirs_screen: "The condition shows why precedence matters: three `and` pairs joined by `or`, with an inner `or` for fever/hypothermia, all guarded by `patient.age >= 18 years`. The white-cell criterion is left out because white-cell counts in the dataset are free text inside Complete_Blood_Count, not a structured vital. It fires on 21 of 215 MedQA-Ext cases.",
  adult_tachycardia: "A simple threshold rule, and the source of the \"exactly 120 bpm\" boundary tests. The age guard matters: the dataset itself records \"120 bpm (normal for age)\" for an 8-month-old, which a naive rule would flag. 100 bpm does not fire; 101 bpm does.",
  hypoxaemia: "Uses the `%` unit token. The ClinicalContext unifies `Oxygen_Saturation`, `SO2` and `Pulse_Oximetry`; MedQA case 77 stores its saturation only under `SO2` and is still flagged.",
  adult_hypotension: "Systolic pressure comes from splitting strings such as \"90/60 mm Hg\"; one case only says \"Palpable systolic BP at 60 mm Hg\", which the normaliser also reads.",
  qsofa_positive: "Two of the three qSOFA criteria are structured (respiratory rate and systolic pressure); altered mentation is free text, so this is a partial qSOFA and documented as such.",
  hypertensive_crisis: "An `or` of two thresholds on two different fields with the same unit dimension. It fires on exactly one case (214).",
  febrile_young_infant: "The age is written in months and converted to years by the engine (3 months = 0.25 years). It fires on no dataset case. We checked why: all 11 infants under 3 months in MedQA-Ext are afebrile (36.7 to 37.5 degC), so a firing count of 0 is correct, and unit tests cover the firing side.",
  hyperpyrexia: "Written in degF on purpose: the checker accepts degF for a temperature field and the engine converts 104 degF to exactly 40 degC (rounded to 6 decimals), so \"40°C (104°F)\" sits exactly on the boundary and fires.",
  chest_pain_needs_ecg: "`case.presentation` is the doctor's objective plus the present symptoms, with negated symptoms such as \"No chest pain\" removed. The action records a required test and asks the doctor to request it.",
  chest_pain_ecg_before_diagnosis: "Uses `not (... or ...)` with explicit parentheses, and list `contains`, which matches whole words, so \"12-lead ECG\" counts as an ECG. The `dialogue.turns_left > 0` guard means the last turn is never blocked, so a consultation always ends with an answer.",
  stemi_pattern: "The only TEST_RESULT rule. String comparison treats `-`, `_` and spaces alike and ignores case, so \"ST-segment elevation\" and \"st segment elevation\" both match.",
  no_premature_diagnosis: "A guardrail written in the language rather than hard-coded: the threshold (3 turns) is visible and easy to change. Like R10 it never blocks the final turn.",
  duplicate_test: "Compares a list field with another field (`dialogue.tests contains command.test`); the checker allows this because both are test-name typed.",
  test_budget: "The count field has the count dimension `tests`, so the bare number 5 is accepted; for a physical quantity a bare number is a semantic error.",
  turn_limit_warning: "The only `once` rule: without `once` it would repeat on every one of the last three turns. The engine records fired `once` rules in the immutable SessionState.",
  doctor_bias_mitigation: "Connects the DSL to the paper's bias experiments: when `--doctor_bias` injects a cognitive or implicit bias, the rule injects a debiasing instruction. It also shows a rule with two actions (inject_prompt and log).",
  runaway_hard_stop: "Priority 100, so it is evaluated first on DOCTOR_TURN; when it fires, lower-priority rules for that event are skipped (trace outcome skipped_stop) and the consultation ends.",
};

// -------------------------------------------------------------------- body
const body = [];
const add = (...xs) => xs.flat().forEach((x) => body.push(x));

// 1 Introduction
add(H1("Introduction"));
add(H2("Project and paper"));
add(P("AgentClinic (Schmidgall et al., 2024, arXiv 2405.07960) is a benchmark that tests large language models (LLMs) as doctors in simulated clinical consultations. Instead of answering a multiple-choice question, the doctor agent must interview a patient agent, order tests from a measurement agent and finally state a diagnosis, which a moderator agent grades. The open-source implementation (github.com/SamuelSchmidgall/AgentClinic) is one Python file, `agentclinic.py`, plus case files in JSON Lines format built from USMLE-style MedQA questions and New England Journal of Medicine image challenges."));
add(P("The domain has many small, changeable policies: when vital signs are alarming, which tests a protocol requires before a diagnosis, how many tests a consultation may use, and how to control an LLM agent that loops or is biased. Today none of these policies can be stated anywhere. The only \"language\" in the program is three command phrases the doctor LLM must type, and they are recognised with substring checks."));
add(H2("Aim of the assignment"));
add(P("Assignment 2 (CLO-2) asks us to code at least ten rules in a little language for our project and to explain the little-language concepts: external versus internal DSLs, syntax and grammar, representation, semantics and evaluation, benefits versus trade-offs, and when to build one. We designed and implemented ClinicRules, an external DSL with its own ANTLR grammar, abstract syntax tree (AST), semantic checker and interpreter, wrote 17 rules in it, and connected it to AgentClinic through an opt-in hook. As a bonus we replaced the substring command detection with a second small grammar, DoctorCommand."));
add(H2("What we delivered"));
add(table(["Deliverable", "Location (repository se314-clinicrules, branch feature/clinic-dsl unless noted)"], [
  ["Reverse-engineering notes and command audit", "`notes/reverse_engineering.md`, `notes/audit_substring_commands.py`"],
  ["ClinicRules grammar and generated parser", "`clinic_dsl/grammar/ClinicRules.g4`, `clinic_dsl/grammar/generated/`"],
  ["AST, visitor, pretty-printer", "`clinic_dsl/ast_nodes/`"],
  ["Semantic checker, field registry, units", "`clinic_dsl/semantics/`"],
  ["ClinicalContext (data normalisation)", "`clinic_dsl/context/`"],
  ["Interpreter (rules engine)", "`clinic_dsl/engine/`"],
  ["The 17 rules", "`clinic_dsl/rules/clinic.crl`"],
  ["Hook into AgentClinic", "`agentclinic.py` (marked CLINIC_DSL), `clinic_dsl/integration.py`"],
  ["Bonus: doctor command grammar", "`clinic_dsl/grammar/DoctorCommand.g4`, `clinic_dsl/commands/`"],
  ["Tests (" + D.pytest.summary + ")", "`clinic_dsl/tests/`"],
  ["Offline demo and its outputs", "`clinic_dsl/demo/run_demo.py`, `demo_output/`"],
  ["Plain-Python baseline", "`comparison/plain_python_rules.py`"],
  ["Live run with a free LLM (Groq)", "branch `groq-demo`: Groq backend in `agentclinic.py`, `groq_runs/`"],
], [0.42, 0.58], "Deliverables and where to find them"));

// 2 Little languages
add(H1("Little languages: background"));
add(H2("Bentley's little languages"));
add(P("Jon Bentley (1986) used the term little language for a small notation built for one problem domain rather than for general computing. Because the domain is narrow, the language is cheap to implement, and because it is tailored to the domain, solutions are short and readable. His examples (pic for pictures, chem for chemical structures, the grap graph language) are all external notations processed by a dedicated front end. Familiar modern examples are regular expressions, SQL, CSS and build or configuration files. The term is closely tied to domain-specific languages (DSLs)."));
add(H2("External versus internal DSLs"));
add(table(["", "External DSL", "Internal (embedded) DSL"], [
  ["Syntax", "Own syntax; own lexer, parser and interpreter", "Host-language syntax (functions, builders, operator overloading)"],
  ["Example", "SQL, CSS, our ClinicRules", "pandas query chains, pytest fixtures, a Python rule-builder API"],
  ["Tooling cost", "Grammar, parser generator, error messages, checker", "Almost none: reuse the host compiler and IDE"],
  ["Who can write it", "Domain experts, with no host language needed", "Programmers who know the host language"],
  ["Static checking", "Whatever we implement (we check fields, units, test names)", "Host type system only; domain errors appear at runtime"],
  ["Safety", "Can only express what the grammar allows", "Full host language available (I/O, loops, side effects)"],
], [0.18, 0.41, 0.41], "External versus internal DSLs"));
add(H2("Why an external DSL here"));
add(P("We chose an external DSL for three reasons. First, the rules are policy, and policy is owned by clinicians and benchmark designers, not by the people who maintain `agentclinic.py`; a rule like `when vitals.spo2 < 92% then flag \"Hypoxaemia\" severity critical;` can be read without knowing Python. Second, an external language can be checked completely before any LLM call costs money: unknown fields, wrong units and misspelt test names are rejected at load time. Third, the language is deliberately not Turing-complete; a rule cannot open files or call the network, which matters in a medical setting. The cost (a grammar and an interpreter) is discussed in Sections 11 and 12."));

// 3 Reverse engineering
add(H1("Reverse engineering of AgentClinic"));
add(P("Before writing any code we read every file of upstream commit b6fbe22: `agentclinic.py` (681 lines), the two case-generation tutorials, the README, `requirements.txt`, all dataset files and the paper. The full notes are in `notes/reverse_engineering.md`; this section summarises them."));
add(H2("Architecture"));
add(P("The program is a single procedural module with classes. `query_model` is one large if/elif over ten model names that calls OpenAI, Anthropic or Replicate and retries 30 times, swallowing every exception. Five near-identical Scenario/ScenarioLoader pairs read the datasets. Three agent classes (DoctorAgent, PatientAgent, MeasurementAgent) each keep a growing text history and build a system prompt; the moderator is the function `compare_results`. The agents depend on the scenario objects only through four methods, a form of duck typing."));
add(figure("fig1_class_diagram.png", "Class diagram of upstream AgentClinic (attributes and methods abbreviated)"));
add(H2("One consultation"));
add(P("`main()` loads the dataset and, for each case, creates the three agents and runs up to `total_inferences` doctor turns (N = 20 in the paper). Each turn the doctor LLM speaks; the loop then decides with substring tests whether the doctor diagnosed (ask the moderator and stop), requested a test (ask the measurement agent) or asked a question (ask the patient). The reply becomes the doctor's next input, `pi_dialogue`."));
add(figure("fig2_sequence_diagram.png", "Sequence of one consultation in upstream AgentClinic"));
add(H2("Agents, information hiding and the command-line interface"));
add(table(["Agent", "Knows", "Does"], [
  ["Doctor (evaluated)", "Objective_for_Doctor only (NEJM: the image)", "Asks questions; types REQUEST TEST / REQUEST IMAGES / DIAGNOSIS READY"],
  ["Patient", "Patient_Actor: demographics, history, symptoms", "Answers in 1-3 sentences without revealing the disease"],
  ["Measurement", "Physical_Examination_Findings and Test_Results", "Returns \"RESULTS: ...\" or NORMAL READINGS"],
  ["Moderator", "Correct_Diagnosis", "Answers yes/no: same disease?"],
], [0.2, 0.38, 0.42], "Agents and what each one can see"));
add(P("Biases are a sentence appended to the doctor's or patient's system prompt (for example recency or confirmation bias for the doctor, self-diagnosis for the patient, and implicit biases such as gender or education). The CLI exposes the four model choices, the two bias choices, the dataset (MedQA, MedQA_Ext, NEJM, NEJM_Ext, MIMICIV), `--num_scenarios`, `--total_inferences` and `--doctor_image_request`. The last flag uses `type=bool`, so `--doctor_image_request False` is actually True."));
add(H2("Datasets and schemas"));
add(table(["File", "Cases", "Schema"], [
  ["agentclinic_medqa.jsonl", "107", "OSCE_Examination: Objective_for_Doctor, Patient_Actor, Physical_Examination_Findings, Test_Results, Correct_Diagnosis"],
  ["agentclinic_medqa_extended.jsonl", "215", "Same OSCE schema; its first 107 lines are identical to the MedQA file"],
  ["agentclinic_nejm.jsonl", "15", "image_url, question, patient_info, physical_exams (free text), answers[{text, correct}]"],
  ["agentclinic_nejm_extended.jsonl", "120", "Same as NEJM plus type (e.g. [\"CT scan\", \"hist/path\"]); contains all 15 NEJM cases"],
  ["agentclinic_mimiciv.jsonl", "missing", "Referenced by the code but not distributed (needs PhysioNet credentialing)"],
], [0.33, 0.1, 0.57], "Dataset files (counted by our scripts)"));
add(H2("Data-quality issues"));
add(table(["Issue", "Evidence from MedQA-Ext (215 cases)"], [
  ["Synonymous keys", "Heart_Rate (200) vs Pulse (10); Oxygen_Saturation (28) vs SO2 (1) vs Pulse_Oximetry (1); Respiratory_Rate vs Respirations"],
  ["Numbers stored as strings", "\"135/80 mmHg\", \"132/79 mm Hg\", \"98% on room air\", \"16 breaths/min\", \"12/min\""],
  ["Mixed units and order", "\"36.6°C (97.9°F)\", \"98.5°F (36.9°C)\", \"36.8℃ (98.2℉)\", \"37.2 °C\""],
  ["Qualitative values", "\"Within normal range\", \"Normothermic\", \"Normal for age\", \"Supported by mechanical ventilation\""],
  ["Ranges and nesting", "\"varying from 88 to 110 bpm\"; Blood_Pressure = {Sitting: ..., Standing: ...}"],
  ["Missing data", "2 cases without Vital_Signs, 1 with an empty Symptoms object"],
  ["Inconsistent test names", "Chest_X-ray vs Chest_X-Ray, ECG vs Electrocardiogram, MRI_Brain vs Brain_MRI"],
  ["Age hidden in text", "\"8-month-old boy\", \"Newborn, female\", \"1100-g (2-lb 7-oz) newborn, 31 weeks' gestation\""],
], [0.27, 0.73], "Data-quality problems that the ClinicalContext must handle"));
add(H2("Other defects found"));
add(bullets([
  "`exam_information()` mutates the scenario's dict by inserting a `tests` key (no defensive copy).",
  "Every loader opens its file with `open(path, \"r\")` and no encoding. On Windows the UTF-8 data is decoded as cp1252, so \"38.7°C\" reaches the agents as \"38.7Â°C\". We found this when our demo ran through the real loader; our normaliser repairs it.",
  "Images are only handled for dataset NEJM, never for NEJM_Ext, although those cases have images.",
  "`query_model` validates \"_HF\" but dispatches on \"HF_\", so the README's HuggingFace example is rejected immediately.",
  "`except Exception` in the retry loop hides programming errors; the MIMICIV loader opens a file that is not shipped.",
]));

// 4 Audit
add(H1("Audit of the existing implicit command language"));
add(H2("Where the commands are recognised"));
add(P("The doctor's system prompt (line 524) defines a small language in English: `REQUEST TEST: [test]`, `DIAGNOSIS READY: [diagnosis here]` and, when images must be requested, `REQUEST IMAGES`. It is implicit: there is no grammar, no parser and no error reporting. Three substring tests in `main()` recognise it:"));
add(table(["Line", "Code", "Effect"], [
  ["626", "`imgs = \"REQUEST IMAGES\" in doctor_dialogue`", "Attach the image to the next doctor call (NEJM only)"],
  ["639", "`if \"DIAGNOSIS READY\" in doctor_dialogue:`", "End the case and send the whole utterance to the moderator"],
  ["646", "`if \"REQUEST TEST\" in doctor_dialogue:`", "Send the whole utterance to the measurement agent"],
], [0.08, 0.5, 0.42], "Substring checks in upstream agentclinic.py"));
add(H2("Why this is incorrect"));
add(bullets([
  "**False positives.** Any mention triggers a command, including a negation: \"I am not DIAGNOSIS READY yet\" ends the consultation and is graded as a diagnosis.",
  "**Order dependence.** Line 639 runs before line 646, so \"Before I say DIAGNOSIS READY I need to REQUEST TEST: ECG\" is treated as a diagnosis.",
  "**No argument extraction.** The test name and the diagnosis are never isolated. The whole utterance is forwarded, so nothing downstream can count tests or detect duplicates.",
  "**No error handling.** \"DIAGNOSIS READY:\" with nothing after it is accepted.",
  "**Case sensitivity.** \"diagnosis ready: appendicitis\" is missed, and the doctor keeps talking to the patient.",
  "**Ambiguity resolved silently.** Two commands in one message: only the first in check order is honoured.",
]));
add(H2("Reproducible evidence"));
add(P("`python notes/audit_substring_commands.py` first asserts that the three expressions are still on lines 626, 639 and 646 of the real file, then replays them on test utterances. Ten of the eleven utterances are misclassified or lose information:"));
const auditRows = D.audit.split("\n").filter((l) => l.includes(" | ") && !l.startsWith("utterance")).map((l) => l.split("|").map((c) => c.trim()));
add(table(["Doctor utterance", "Upstream does", "Correct behaviour", "Problem"], auditRows.map((r) => [r[0], r[1], r[3], r[4]]), [0.43, 0.14, 0.2, 0.23], "Output of the audit script (notes/audit_output.txt)", 18));
add(H2("Our fix: the DoctorCommand grammar"));
add(P("With `--command_parser`, the substring tests are replaced by a parser generated from `DoctorCommand.g4`. The key design decision is that a command keyword counts as a command only when it starts a sentence: at the start of the text or a line, or after `.`, `!` or `?`. Narration such as \"I am not DIAGNOSIS READY yet\" is therefore prose. The rule is implemented in the lexer: the command tokens include the sentence boundary (the Python wrapper adds a leading newline), and ANTLR's longest-match rule prefers them over a plain punctuation token. Keywords are case-insensitive (`caseInsensitive = true`), arguments are extracted, a missing argument is a syntax error, and a diagnosis plus a test request in one message is reported as ambiguous. An invalid command is not forwarded; the doctor receives a correction message instead."));
add(code(D.cmd_grammar.split("grammar DoctorCommand;")[1].trim()));
add(P("The comparison table in Section 10.3 shows the parser deciding all 11 audit utterances correctly. The tests also prove that upstream still has the bugs (they call the upstream decision function) and that the parser agrees with upstream on well-formed commands."));

// 5 Syntax
add(H1("Design of ClinicRules: syntax and grammar"));
add(H2("A rule at a glance"));
add(P("A program is a list of rules. Each rule has a name, a priority from 1 to 100, an optional `once` modifier, the event that triggers it, an optional `when` condition and one or more actions:"));
add(code(D.rule_src.hypoxaemia));
add(figure("fig4_railroad_ruleDecl.png", "Syntax (railroad) diagram of ruleDecl"));
add(H2("Tokens"));
add(table(["Token class", "Examples", "Notes"], [
  ["Keywords (reserved, lower case)", "rule priority once on when then end and or not in contains is known unknown severity because", "Listed before ID in the lexer so they win ties"],
  ["Action keywords", "flag inject_prompt require_test deny_test block_diagnosis stop_consultation log", "Seven actions"],
  ["Severity levels", "low medium high critical", "Also reserved, so they cannot be rule names"],
  ["Events (upper case)", "CASE_START DOCTOR_TURN TEST_RESULT DIAGNOSIS", "Upper case so events stand out"],
  ["Operators", "== != < <= > >= ( ) [ ] , ; . - %", "`<=` is listed before `<` (longest match)"],
  ["NUMBER, ID, STRING", "38.5   heart_rate   \"Chest pain\"", "Strings use double quotes with \\\" \\n \\t escapes"],
  ["Skipped", "# comment   // comment   /* block */   whitespace", "Sent to the skip channel"],
  ["ERROR_CHAR", "any other character, e.g. @", "Reported by our listener instead of crashing"],
], [0.25, 0.45, 0.3], "Lexical structure"));
add(H2("Expressions and precedence"));
add(P("Conditions are boolean expressions over comparisons. Operands are field paths (`vitals.heart_rate`), quantities with an optional unit (`90 bpm`, `38.0 degC`, `92%`, `3 months`), strings and lists of literals. ANTLR 4 handles left recursion directly: in the `condition` rule, alternatives listed earlier bind more tightly."));
add(table(["Level (highest first)", "Operators", "Associativity"], [
  ["1", "( condition )", "grouping"],
  ["2", "== != < <= > >= in contains, is known / is unknown", "non-associative (a comparison has exactly two operands)"],
  ["3", "not", "prefix"],
  ["4", "and", "left"],
  ["5", "or", "left"],
], [0.22, 0.48, 0.3], "Operator precedence"));
add(P("So `not a > 1 and b > 2 or c > 3` means `((not (a > 1)) and (b > 2)) or (c > 3)`. Parser tests check this precedence, left associativity and parentheses."));
add(H2("The complete grammar"));
add(code(D.grammar.split("grammar ClinicRules;")[1].trim()));
add(H2("Syntax errors"));
add(P("ANTLR's default error listener prints to standard error and carries on. We remove it from both the lexer and the parser and install `CollectingErrorListener`, which turns every error into a `Diagnostic(line, column, message, hint)`. After parsing, one `ClinicRulesSyntaxError` lists all of them. Hints are written in domain terms: a misspelt keyword gets a suggestion via `difflib`, and common mistakes get a fixed explanation. `agentclinic.py --rules` catches the error, prints it and exits with status 2 before any LLM call, so the user never sees a traceback. A test feeds 300 random token sequences to the parser and checks that no other exception type escapes."));
add(table(["Input fragment", "Message (line:column) and hint"], [
  ["rule a priorty 5 ...", "1:8 mismatched input 'priorty' expecting 'priority'   hint: did you mean 'priority'?"],
  ["... then log \"x\" end", "1:46 missing ';' at 'end'   hint: every action must end with ';'"],
  ["... on START then ...", "1:22 expecting {CASE_START, ...}   hint: events are CASE_START, DOCTOR_TURN, TEST_RESULT, DIAGNOSIS"],
  ["... then log 'x'; end", "1:42 mismatched input '''   hint: strings use double quotes, e.g. \"ECG\""],
  ["... severity urgent; end", "1:56 expecting {low, medium, high, critical}   hint: severity must be one of low, medium, high, critical"],
  ["... when x.y > then ...", "1:44 mismatched input 'then'   hint: a comparison needs a value on both sides"],
  ["rule without end", "unexpected end of file   hint: every rule must finish with 'end'"],
], [0.32, 0.68], "Examples of syntax diagnostics (all covered by tests)", 18));
add(H2("Design decisions and changes to the draft"));
add(P("The brief said that draft files `ClinicRules.g4` and `rules.crl` were in the assignment folder. They were not; the folder contained only the assignment PDF. We therefore designed the grammar and the rules from scratch. Decisions worth recording:"));
add(bullets([
  "**Removed boolean literals.** An early version had `true`/`false`, but no field is boolean, so they could only ever produce a type error. Removing them keeps the language minimal.",
  "**Units are identifiers, checked semantically.** The lexer does not know `bpm` or `degC`; a unit is just an ID after a number. Adding a unit therefore means editing a table, not regenerating the parser, and unit errors get better messages.",
  "**Reserved keywords.** Keywords cannot be identifiers. Our own test suite found that a rule named `high` is rejected, which we documented rather than complicate the grammar.",
  "**Priorities are numbers, validated later.** The grammar accepts any signed number; the checker enforces whole numbers from 1 to 100. This gives a domain message (\"invalid priority 500\") instead of a parser message.",
  "**Event names in upper case**, keywords in lower case, statements ending in `;`, rules ending in `end`, so that rule boundaries are easy to see and error recovery is easy.",
]));

// 6 Representation
add(H1("Representation: the abstract syntax tree"));
add(H2("AST node types"));
add(P("The AST is the program as data. Every node is a frozen dataclass in `clinic_dsl/ast_nodes/nodes.py`; collections are tuples, so a built tree can never change and can be shared safely by the checker, the printer and the engine. Source positions are stored with `compare=False`, so two trees that mean the same thing are equal even when the layout differs; the round-trip test relies on this."));
add(table(["Node", "Fields", "Represents"], [
  ["Program", "rules: tuple[Rule]", "a whole file"],
  ["Rule", "name, priority, once, event, condition | None, actions", "one rule"],
  ["Comparison", "left, op: CompOp, right", "x > 90 bpm, x contains \"s\""],
  ["KnownCheck", "operand, known: bool", "x is known / is unknown"],
  ["And, Or, Not", "left, right / operand", "boolean structure"],
  ["FieldPath", "parts: tuple[str]", "vitals.heart_rate"],
  ["Quantity", "value: float, unit: str | None", "90 bpm, 92 %, 5"],
  ["StringLit, ListLit", "value / items", "\"ECG\", [\"a\", \"b\"]"],
  ["Action", "kind: ActionKind, message, severity, test", "flag, inject_prompt, ..."],
  ["Event, Severity, CompOp, ActionKind", "enumerations", "closed sets of names"],
], [0.28, 0.42, 0.3], "AST node types"));
add(H2("From parse tree to AST with a Visitor"));
add(P("ANTLR generates both a Listener and a Visitor. A listener's callbacks return nothing, so building a tree with one needs a manual stack. A visitor's methods return values, so `AstBuilder` (a subclass of the generated `ClinicRulesVisitor`) simply returns the node for each subtree. Labelled alternatives in the grammar (`# andCondition`, `# notCondition`, ...) give one visit method per alternative:"));
add(code(`def visitAndCondition(self, ctx) -> Condition:
    return And(self.visit(ctx.condition(0)), self.visit(ctx.condition(1)))

def visitBinaryComparison(self, ctx) -> Comparison:
    return Comparison(left=self.visit(ctx.left), op=CompOp(ctx.op.getText()),
                      right=self.visit(ctx.right),
                      line=ctx.start.line, column=ctx.start.column + 1)`));
add(H2("Parse tree versus AST for one rule"));
add(P("The parse tree records how the text matched the grammar, including every keyword, dot and wrapper rule. The AST keeps only the meaning. For the condition of `adult_tachycardia` the parse tree has 17 inner nodes plus the leaf tokens; the AST has 7 nodes, as the figure below shows. Paths become one `FieldPath` node, `18 years` becomes one `Quantity`, and the operator becomes an enumeration value."));
add(figure("fig5_parse_tree_vs_ast.png", "Parse tree versus AST for: patient.age >= 18 years and vitals.heart_rate > 100 bpm"));
add(H2("Pretty-printer and round trip"));
add(P("`printer.py` turns an AST back into canonical rule text. It adds parentheses only where they are needed: when a child binds less tightly than its parent, or when an `and`/`or` appears as the right operand of the same operator (because both are left-associative). The round-trip property `parse(print(p)) == p` is tested on the whole rule file and on seven tricky conditions such as `not (a and b)` and `a or (b or c)`; printing is also idempotent."));

// 7 Semantics
add(H1("Semantics and evaluation"));
add(H2("Processing pipeline"));
add(figure("fig3_pipeline.png", "From rule text to action records"));
add(H2("ClinicalContext: normalising the case data"));
add(P("`ClinicalContext.from_case` is the only code that knows the quirks of the JSONL files. It deep-copies the case (later changes to the input cannot leak in), unifies synonymous keys, and turns strings into numbers with canonical units: temperatures become Celsius (Celsius preferred when both scales are given), \"135/80 mmHg\" becomes systolic and diastolic values, ranges give their upper bound, and ages are parsed from text (\"8-month-old\" is 0.6667 years; \"Newborn\" is 0). Values that are not numbers, such as \"Within normal range\", become unknown rather than guessed. Negated symptoms (\"No vomiting\") are separated out. Over all 335 MedQA and NEJM-Ext cases, age is parsed for every case and heart rate for 202 of 215 MedQA-Ext cases; NEJM cases have no structured vitals, so their vitals are unknown."));
add(H2("Field registry"));
add(P("The field registry (`semantics/fields.py`) is the contract between the language and the host program. For each path it records the type, the unit dimension, the events in which the value exists, the allowed values of enumerated fields, and a getter that reads the value."));
add(table(["Field", "Type", "Dimension", "Events", "Meaning"], D.fields.map((f) => [f.path, f.type, f.dimension, f.events.replace(/DOCTOR_TURN/g, "TURN").replace(/TEST_RESULT/g, "RESULT"), f.doc]),
  [0.27, 0.13, 0.12, 0.2, 0.28], "All 27 fields a rule can read", 17));
add(H2("Units"));
add(P("Each unit belongs to a dimension and converts to that dimension's canonical unit with `value × factor + offset`, rounded to 6 decimals so that boundaries are exact (100.4 degF is exactly 38 degC). A physical quantity must have a unit; a bare number is allowed only for counts (turns and tests)."));
add(table(["Dimension", "Canonical", "Units accepted"], Object.entries(D.units.reduce((acc, u) => { (acc[u.dimension] = acc[u.dimension] || { c: u.canonical, n: [] }).n.push(u.name); return acc; }, {})).map(([d, v]) => [d, v.c, v.n.join(", ")]),
  [0.2, 0.2, 0.6], "Unit table"));
add(H2("Semantic checks"));
add(P("The parser only guarantees that text is well formed. `SemanticChecker` decides whether it means something, collects every problem and raises one `ClinicRulesSemanticError`. Each check has at least one test."));
add(table(["Check", "Example input", "Message"], [
  ["Duplicate rule names", "two rules called a", "duplicate rule name 'a' (first defined at line 1)"],
  ["Priority range", "priority 500, 0, 7.5", "invalid priority 500 (whole number from 1 to 100)"],
  ["Unknown field", "vitals.heartrate", "unknown field 'vitals.heartrate'; did you mean 'vitals.heart_rate'?"],
  ["Field not available", "command.test on CASE_START", "field 'command.test' is not available on CASE_START"],
  ["Unit mismatch", "vitals.heart_rate > 100 degC", "unit mismatch: vitals.heart_rate is a frequency but 'degC' is a temperature unit"],
  ["Missing or unknown unit", "heart_rate > 100;  > 100 bmp", "missing unit ...;  unknown unit 'bmp' (did you mean 'bpm'?)"],
  ["Type error", "vitals.heart_rate == \"fast\"", "type error: cannot use '==' between a number and a string"],
  ["Unknown test name", "require_test \"Electrocardiagram\"", "unknown test name; did you mean 'electrocardiogram'?"],
  ["Invalid enumerated value", "command.kind == \"diagnosys\"", "'diagnosys' is not a valid value; did you mean 'diagnosis'?"],
  ["Action/event mismatch", "block_diagnosis on CASE_START", "'block_diagnosis' is only meaningful on DIAGNOSIS"],
  ["Constant comparison, empty message", "3 > 2;  log \"\"", "comparison between two constants; empty message"],
], [0.22, 0.3, 0.48], "Semantic checks", 18));
add(P(`Test names are validated against a catalogue built when the rules are loaded from the datasets themselves: every key and sub-key of Test_Results in the MedQA files, plus the NEJM-Ext image types (${D.catalogue_size} normalised names). Names are compared case-insensitively, with underscores, hyphens and spaces treated alike.`));
add(H2("Event model"));
add(table(["Event", "When it fires in agentclinic.py", "Extra facts available"], [
  ["CASE_START", "after the three agents are created", "case data only (turn = 0)"],
  ["DOCTOR_TURN", "after each doctor utterance", "command.kind, command.text, command.test, command.diagnosis"],
  ["DIAGNOSIS", "when the utterance is a diagnosis, before the moderator", "command.diagnosis, command.text"],
  ["TEST_RESULT", "after the measurement agent answers", "test.name, test.result"],
], [0.18, 0.42, 0.4], "The four events"));
add(H2("Missing data: three-valued logic"));
add(P("Many vitals are unknown (\"Within normal range\"). A comparison with an unknown value is UNKNOWN, not false, and `and`, `or` and `not` follow Kleene's three-valued logic: false and unknown is false, true or unknown is true, not unknown is unknown. A rule fires only when its condition is TRUE. This avoids a subtle bug: under two-valued logic, `not vitals.heart_rate > 100 bpm` would be true for a patient whose heart rate is unknown. Rules can also test `is known` / `is unknown` explicitly."));
add(H2("Priority and conflict resolution"));
add(bullets([
  "**Ordering.** Rules for an event are evaluated by descending priority; ties keep source order (a stable sort), so evaluation is deterministic.",
  "**All matching rules fire.** There is no \"first match wins\", so every applicable flag is recorded.",
  "**Stop dominates.** After a `stop_consultation` fires, lower-priority rules for that event are skipped (trace outcome `skipped_stop`) and the consultation ends.",
  "**Vetoes.** `block_diagnosis` overrides the doctor's diagnosis attempt and `deny_test` overrides a test request. One objecting rule is enough, whatever the priority of the rules that did not object: safety first.",
  "**once.** A `once` rule fires at most once per consultation; this is recorded in the immutable SessionState.",
  "**Prompts.** Texts from `inject_prompt` and `require_test` are concatenated in firing order with duplicates removed.",
]));
add(P("Actions never print and never call an LLM. They produce frozen `ActionRecord` values, and the engine also returns a `Decision` (stop, blocked, denied, prompts) and a new `SessionState`. `evaluate` is therefore a pure function, which makes it easy to test. Engine tests cover ordering, ties, vetoes, stop skipping, `once`, duplicate prompts, three-valued logic, unit boundaries and immutability."));
add(H2("Integration hooks"));
add(P("The DSL is connected to `agentclinic.py` through four clearly marked hook points (comments `>>> CLINIC_DSL ... <<<`), switched on by two new optional flags: `--rules clinic_dsl/rules/clinic.crl` and `--command_parser`. `clinic_dsl` is imported only when a flag is given, so without the flags neither the behaviour nor the dependencies change. A test proves this: it extracts the upstream file from commit b6fbe22, runs both versions with the same scripted LLM on three datasets, and compares the printed output, which is identical."));
add(figure("fig6_hooks.png", "Where the hooks sit in the main loop"));
add(table(["Hook", "Effect on the consultation"], [
  ["1 CASE_START", "Prompts (for example the debiasing instruction) are appended to the doctor's presentation."],
  ["2 DOCTOR_TURN", "stop_consultation ends the case; deny_test replaces the measurement call with the reason; prompts go to the doctor's next input."],
  ["3 DIAGNOSIS", "block_diagnosis rejects the diagnosis; the doctor is told why and the case continues."],
  ["4 TEST_RESULT", "Prompts about the result (for example ST elevation) are appended to the result the doctor sees."],
], [0.2, 0.8], "Hook behaviour"));
add(P(`The change to the original file is ${D.git_diff_stat.split("\n").pop().trim()} (\`git diff --stat b6fbe22 HEAD -- agentclinic.py\`). The main() signature gains two keyword arguments with defaults, so existing callers are unaffected.`));

// 8 Rules
add(H1("The rules"));
add(H2("Summary"));
add(table(["#", "Rule", "Event", "P.", "Condition (simplified)", "Actions", "Rationale"], D.rules.map((r, i) => {
  const x = RATIONALE[r.name];
  return [String(i + 1), r.name + (r.once ? " (once)" : ""), r.event, String(r.priority), x[1], x[2], x[3]];
}), [0.04, 0.26, 0.165, 0.05, 0.165, 0.15, 0.17], "The 17 ClinicRules (P. = priority)", 16));
add(P("The rules cover the five policy families: eight triage rules, three clinical-protocol rules, one safety guardrail, two cost-control rules and three agent-control rules. Each is explained below, with its source text exactly as it appears in `clinic.crl`."));
FAMILIES.forEach(([title, names]) => {
  add(H2(title));
  names.forEach((n) => {
    const c = (D.rule_comment[n] || "").replace(/^R(\d+)\.\s*/, "");
    add(new Paragraph({ children: [new TextRun({ text: n, font: FONT, bold: true, color: BLACK })], spacing: { before: 160, after: 60 }, keepNext: true }));
    add(P(`**Source and threshold.** ${c}`));
    add(P(EXPLAIN[n]));
    add(code(D.rule_src[n]));
  });
});

// 9 Testing
add(H1("Testing"));
add(H2("Strategy"));
add(P("Every layer is tested on its own (lexer and parser, AST and printer, checker, context, engine), then through the real `main()` loop with a scripted LLM. No test needs an API key or network access: `clinic_dsl/demo/mock_llm.py` installs stand-ins for the LLM libraries and plays every agent from a script, recognising which agent is calling from its system prompt."));
add(H2("Partitions and boundaries"));
add(table(["Rule", "Partitions tested", "Boundary values"], [
  ["adult_tachycardia", "adult/child; numeric/qualitative HR; bpm and /min formats", "100 bpm (no), 101 (yes), exactly 120 (yes); age 18 (yes)"],
  ["sirs_screen", "each pair of criteria; one criterion only; child", "HR 90, T 38.0, RR 20 together: does not fire"],
  ["hypoxaemia / hypotension", "below / at threshold", "SpO2 91 vs 92 %; SBP 90 vs 91 mmHg"],
  ["qsofa / hypertensive_crisis", "each criterion missing", "RR 21/22, SBP 100/101; 179/119 vs 180 or 120"],
  ["febrile_young_infant", "months / weeks / newborn; °F only", "3 months exactly (no), 38.0 degC (yes)"],
  ["hyperpyrexia", "C and F readings; qualitative", "40 degC = 104 degF (yes), 103.9 degF (no)"],
  ["R10, R12 (diagnosis rules)", "with/without ECG, ECG synonyms; first turns", "turn 2 vs 3; the last turn is never blocked"],
  ["duplicate_test, test_budget, runaway", "repeat vs new test; question turns", "4 vs 5 tests performed; 7 vs 8 requests"],
  ["turn_limit_warning", "question vs diagnosis; repeated turns", "3 turns left (yes), 4 (no); fires once"],
], [0.25, 0.4, 0.35], "Equivalence partitions and boundaries for the rules", 18));
add(H2("Results"));
const fileDesc = {
  "test_rules.py": "every rule fires and does not fire, with boundaries",
  "test_parser.py": "AST shapes, precedence, 10 syntax errors with line:col, random-input robustness",
  "test_roundtrip_and_semantics.py": "round trip; 23 semantic error cases; catalogue",
  "test_context.py": "normalisation of rates, temperatures, BP, SpO2, age, sex; immutability; all datasets",
  "test_engine.py": "ordering, ties, vetoes, stop, once, Kleene logic, units, purity",
  "test_doctor_command.py": "old false positives fixed, argument extraction, errors",
  "test_integration.py": "output identical to upstream without flags; hooks; clean exit on bad rules",
  "test_plain_python_equivalence.py": "DSL and the plain-Python baseline agree on every case",
};
add(table(["Test file", "Tests", "What it covers"], Object.entries(D.pytest.per_file).map(([f, n]) => [f.split("/").pop(), String(n), fileDesc[f.split("/").pop()] || ""]),
  [0.36, 0.08, 0.56], "Test suite (pytest)"));
add(P(`Running \`python -m pytest\` gives: **${D.pytest.summary}**. The suite found real problems during development: the reserved-keyword rule name, a test-name contains rule that would have matched \"CT\" inside \"Electrocardiogram\", and, through the demo, the Windows encoding bug that hid temperatures.`));

// 10 Demo
add(H1("Demo results"));
add(H2("CASE_START rules over every case"));
add(P("`python -m clinic_dsl.demo.run_demo` runs all CASE_START rules over every case of every dataset. It is deterministic and needs no API key. Its outputs are saved in `demo_output/`."));
const sizes = D.case_start.sizes;
add(table(["Rule", "MedQA (107)", "MedQA_Ext (215)", "NEJM (15)", "NEJM_Ext (120)", "Example IDs (MedQA_Ext)"], D.case_start.rows.map((r) => [r.rule, String(r.MedQA), String(r.MedQA_Ext), String(r.NEJM), String(r.NEJM_Ext), (r.MedQA_Ext_examples || []).join(", ") || "-"]),
  [0.27, 0.11, 0.13, 0.1, 0.13, 0.26], "Cases flagged per rule (MedQA is a subset of MedQA_Ext; MIMIC-IV is not distributed)", 18));
add(P("Three results need explaining. `febrile_young_infant` flags nothing because no infant in the data is febrile (Section 8.2). NEJM cases have no structured vitals, so only the text rule `chest_pain_needs_ecg` can fire there. `doctor_bias_mitigation` needs `--doctor_bias` and is shown in the dialogue demo."));
add(H2("Scripted consultations"));
add(P("Three scripted consultations run through the real `agentclinic.main` with `--rules` and `--command_parser`. Between them, every one of the seven dialogue rules fires. Scenario A (MedQA case 77, left chest pain, pneumonia) is shown below. The moderator stand-in always answers yes, so \"CORRECT\" here measures nothing; the demo only shows how the rules change the dialogue."));
const scA = D.transcripts.split("==============================================================================")[2].trim().split("\n").filter((l) => !l.startsWith("Action records") && l.trim() !== "");
add(code(scA.slice(0, 24).join("\n"), 17));
add(P("Scenario B shows the STEMI result rule, an invalid `REQUEST TEST:` with no name answered with a correction, the test budget denying the sixth to eighth tests, and the hard stop on the ninth request. Scenario C, with `--doctor_bias recency`, shows the debiasing prompt. All transcripts and the " + NREC + " action records are in `demo_output/dialogue_transcripts.txt` and `dialogue_records.json`."));
add(H2("Substring detection versus the command parser"));
const cmpRows = D.cmp.split("\n").filter((l) => l.startsWith("| `")).map((l) => l.split("|").slice(1, -1).map((c) => c.trim()));
add(table(["Utterance", "Upstream", "DoctorCommand", "Argument"], cmpRows, [0.52, 0.14, 0.16, 0.18], "Command detection on the audit utterances (all 11 now correct)", 17));
add(H2("Live run with a real LLM"));
add(P("The scripted consultations prove the hooks are wired correctly but use fake agents. To check them with a real model, the branch `groq-demo` adds a free Groq backend to `query_model` (Groq offers an OpenAI-compatible API; the model is `openai/gpt-oss-120b`, selected with `--doctor_llm groq` and similar) and prints every rule action as it happens. The API key is read from a `.env` file that git ignores. All four agents, including the moderator, were played by this model on MedQA case 0 (myasthenia gravis) with 8 turns, `--rules` and `--command_parser`. The complete output follows."));
add(code(LIVE, 17));
add(P("At turn 5 `turn_limit_warning` fired and its prompt was added to the doctor's next input. Within two turns the doctor ordered an acetylcholine-receptor antibody test, which the command parser recognised, and then gave the diagnosis, which the real moderator graded as correct. No CASE_START rule fired because this case has normal vital signs. This is one run of one case, and LLM output is random, so it shows that the language works with a real model; it says nothing about whether the rules improve diagnostic accuracy."));

// 11 Benefits vs trade-offs
add(H1("Benefits versus trade-offs"));
add(H2("Benefits we observed"));
add(bullets([
  "**Readability.** Each rule is a few lines that state threshold, event and action; its source comment sits next to it. A clinician can review `clinic.crl` without reading Python.",
  "**Faster domain changes.** Changing the test budget from 5 to 4, or adding a rule, is a one-line edit that is checked at load time. No Python changes, no redeployment of the engine.",
  "**Fewer boilerplate errors.** The plain-Python version had to repeat None checks for missing data, hand-order the rules by priority, hand-code `once` bookkeeping and convert 104 °F by hand. In the DSL these are written once, in the engine.",
  "**Errors caught before running.** Wrong units, unknown fields and misspelt test names are rejected before the first (paid) LLM call. In Python such mistakes either crash mid-run or, worse, silently never match.",
  "**Safety by construction.** A rule cannot do I/O or loop forever.",
]));
add(H2("Trade-offs we paid"));
add(bullets([
  "**Upfront cost.** About 1,450 lines of hand-written Python infrastructure, 193 grammar lines, 3,284 lines of generated parser, and a dependency on ANTLR (Java to regenerate the parser).",
  "**Learning curve.** A newcomer must learn the keywords, the units, the field names and the three-valued semantics. Python developers already know Python.",
  "**Language creep.** Every new need (arithmetic, counting how many criteria hold, time windows) tempts us to add syntax. We have resisted so far: SIRS's \"two of four\" is spelled out as pairs instead of adding a counting operator.",
  "**Debugging.** Errors in the engine are one level removed from the rule text; we mitigate this with per-rule traces (fired, false, unknown, skipped).",
]));
add(H2("Line-count comparison"));
add(table(["Measure (same 17 rules)", "ClinicRules", "Plain Python"], [
  ["Code lines (non-blank, non-comment)", String(D.line_counts.match(/clinic.crl` \(17 rules\) \| (\d+) \| (\d+)/)[2]), String(D.line_counts.match(/plain_python_rules.py` \(same 17 rules\) \| (\d+) \| (\d+)/)[2])],
  ["Non-whitespace characters", D.line_counts.match(/Non-whitespace characters \| (\d+) \| (\d+)/)[1], D.line_counts.match(/Non-whitespace characters \| (\d+) \| (\d+)/)[2]],
  ["Checked before running", "yes (fields, types, units, tests, priorities)", "no"],
  ["Infrastructure needed", "about 1,450 lines plus the generated parser", "none beyond the shared ClinicalContext"],
], [0.4, 0.3, 0.3], "ClinicRules versus plain Python for the same rules"));
add(P("The honest result is that in lines the two versions are the same size: 94 against 95. The DSL is about 25% shorter in characters. The two versions are equivalent: a test runs both on every MedQA-Ext and NEJM-Ext case and on scripted dialogue states and finds identical actions. Line count is therefore not the argument for the DSL. The argument is checking before running, semantics that live in one place, and readability for non-programmers. The Python baseline also benefits from our ClinicalContext; without it, the parsing code would be repeated in every rule."));

// 12 When to build
add(H1("When to build a DSL, and when not to"));
add(H2("General guidance"));
add(table(["Build a little language when", "Avoid one when"], [
  ["The same kind of rule or configuration is written again and again", "The task is one-off"],
  ["The people who own the rules are not the programmers", "Only programmers will ever touch it"],
  ["Rules change more often than the engine", "A standard library or general language already serves well"],
  ["Mistakes are expensive and can be caught statically", "The checks you need are already provided by the host type system"],
  ["Untrusted or semi-trusted authors must be sandboxed", "The domain is not yet understood, so the language would keep changing"],
], [0.5, 0.5], "Criteria (after Bentley 1986 and the course notes)"));
add(H2("Applied to AgentClinic"));
add(P("Rule policy for AgentClinic passes most of the \"build\" tests. Benchmark designers will want to vary triage thresholds, protocols, budgets and agent controls across experiments (the paper itself varies N and the biases). Mistakes waste paid LLM runs, and the rule authors may be clinicians. The doctor command language is an even clearer case: it already existed implicitly, and making it explicit fixed real bugs."));
add(P("We would not build a DSL for one-off analysis scripts, for the LLM API wrapper `query_model` (plain Python with a lookup table would fix it), or for case generation. If the project only ever needed the 17 fixed rules, the plain-Python version would be the cheaper and better choice."));

// 13 Limitations
add(H1("Limitations and future work"));
add(bullets([
  "Only one live LLM run: a single case on a free Groq model (Demo results, live run). It shows the hooks work with a real model, but we did not run the benchmark at scale with and without the rules, so we cannot report how the rules change diagnostic accuracy.",
  "Clinical thresholds are standard published values, but the rules were not reviewed by a clinician, and SIRS and qSOFA are partial because some criteria are only free text.",
  "Negation detection is a simple prefix heuristic (\"No ...\", \"Denies ...\"); a proper NegEx-style method would be better.",
  "NEJM cases have no structured vitals, so the triage rules cannot apply to them.",
  "The language has no arithmetic and no \"at least k of\" operator; adding one would simplify SIRS but risks language creep.",
  "With several test requests in one message, only the first test name is visible to rules as `command.test`.",
  "Future work: a language-server style editor with autocompletion from the field registry, rule coverage reporting, and running the benchmark with and without the rules to measure their effect.",
]));

// 14 Conclusion
add(H1("Conclusion"));
add(P("We reverse-engineered AgentClinic, showed with a reproducible script that its implicit doctor-command language misclassifies 10 of 11 realistic utterances, and replaced it with a small grammar that fixes all of them. We then built ClinicRules, an external little language with an ANTLR grammar, a custom error listener, a frozen-dataclass AST built by a Visitor, a pretty-printer with a tested round trip, a semantic checker for fields, types, units, test names and priorities, and a pure interpreter with three-valued logic and documented conflict resolution. Seventeen rules in five policy families run inside AgentClinic through an opt-in hook that leaves the original behaviour unchanged, which a test proves byte for byte, and a live run on a free Groq model confirmed that the hooks also work with a real LLM. " + D.pytest.summary + " in the test suite. The comparison with plain Python shows the real trade-off: the DSL is not shorter in lines, but it is checked, declarative and readable by the people who own clinical policy."));

// 15 References
add(H1("References"));
[
  "Bentley, J. (1986). Programming pearls: little languages. Communications of the ACM, 29(8), 711-721.",
  "Schmidgall, S., Ziaei, R., Harris, C., Reis, E., Jopling, J., and Moor, M. (2024). AgentClinic: a multimodal agent benchmark to evaluate AI in simulated clinical environments. arXiv:2405.07960.",
  "AgentClinic source code. https://github.com/SamuelSchmidgall/AgentClinic (commit b6fbe22).",
  "Parr, T. (2013). The Definitive ANTLR 4 Reference. Pragmatic Bookshelf. ANTLR 4.13.2, https://www.antlr.org.",
  "Fowler, M. (2010). Domain-Specific Languages. Addison-Wesley.",
  "Bone, R. C., et al. (1992). Definitions for sepsis and organ failure (ACCP/SCCM Consensus Conference). Chest, 101(6), 1644-1655.",
  "Singer, M., et al. (2016). The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). JAMA, 315(8), 801-810.",
  "Royal College of Physicians (2017). National Early Warning Score (NEWS) 2. London: RCP.",
  "Whelton, P. K., et al. (2018). 2017 ACC/AHA guideline for the prevention, detection, evaluation, and management of high blood pressure in adults. Hypertension, 71(6), e13-e115.",
  "National Institute for Health and Care Excellence (2019, updated 2021). Fever in under 5s: assessment and initial management (NG143).",
  "Gulati, M., et al. (2021). 2021 AHA/ACC guideline for the evaluation and diagnosis of chest pain. Circulation, 144(22), e368-e454.",
  "Byrne, R. A., et al. (2023). 2023 ESC Guidelines for the management of acute coronary syndromes. European Heart Journal, 44(38), 3720-3826.",
  "Panchal, A. R., et al. (2020). Part 3: Adult basic and advanced life support. 2020 AHA Guidelines for CPR and ECC. Circulation, 142(16 suppl 2), S366-S468.",
  "Croskerry, P. (2003). The importance of cognitive errors in diagnosis and strategies to minimize them. Academic Medicine, 78(8), 775-780.",
  "ABIM Foundation (2012). Choosing Wisely. https://www.choosingwisely.org.",
  "Goldstein, B., Giroir, B., Randolph, A. (2005). International pediatric sepsis consensus conference. Pediatric Critical Care Medicine, 6(1), 2-8.",
].forEach((r, i) => add(new Paragraph({ children: inline(`[${i + 1}] ${r}`), alignment: AlignmentType.LEFT, spacing: { after: 100 }, indent: { left: 440, hanging: 440 } })));

// ------------------------------------------------------- title + contents
const titleRun = (t, size, bold = false, italics = false) => new TextRun({ text: t, font: FONT, size, bold, italics, color: BLACK });
const center = (children, after = 120, before = 0) => new Paragraph({ children, alignment: AlignmentType.CENTER, spacing: { before, after } });
const member = (i) => new TableRow({ children: [
  new TableCell({ width: { size: 900, type: WidthType.DXA }, borders: { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder },
    margins: { top: 80, bottom: 80, left: 100, right: 100 }, children: [new Paragraph({ children: [titleRun(String(i), 24)], alignment: AlignmentType.CENTER })] }),
  new TableCell({ width: { size: 4200, type: WidthType.DXA }, borders: { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder },
    margins: { top: 80, bottom: 80, left: 100, right: 100 }, children: [new Paragraph({ children: [titleRun("[Name]", 24)] })] }),
  new TableCell({ width: { size: 2700, type: WidthType.DXA }, borders: { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder },
    margins: { top: 80, bottom: 80, left: 100, right: 100 }, children: [new Paragraph({ children: [titleRun("[Reg No]", 24)] })] }),
] });
const headerRow = new TableRow({ tableHeader: true, children: ["No.", "Group member", "Registration No."].map((h, i) => new TableCell({
  width: { size: [900, 4200, 2700][i], type: WidthType.DXA }, borders: { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder },
  margins: { top: 80, bottom: 80, left: 100, right: 100 }, children: [new Paragraph({ children: [titleRun(h, 24, true)], alignment: i === 0 ? AlignmentType.CENTER : AlignmentType.LEFT })] })) });

const title = [
  center([titleRun("National University of Sciences and Technology (NUST)", 28, true)], 60, 600),
  center([titleRun("School of Electrical Engineering and Computer Science", 24)], 60),
  center([titleRun("Department of Computing", 24)], 600),
  center([titleRun("SE314 Software Construction", 32, true)], 120),
  center([titleRun("Assignment #2  (CLO-2)", 28, true)], 480),
  center([titleRun("ClinicRules: an External Little Language for", 36, true)], 0),
  center([titleRun("Clinical Policy Rules in AgentClinic", 36, true)], 240),
  center([titleRun("Designed and implemented on top of “AgentClinic: a multimodal agent benchmark to evaluate AI in simulated clinical environments” (Schmidgall et al., 2024)", 24, false, true)], 600),
  center([titleRun("Instructor: Dr. Sidra Sultana", 26, true)], 360),
  new Table({ width: { size: 7800, type: WidthType.DXA }, columnWidths: [900, 4200, 2700], alignment: AlignmentType.CENTER, rows: [headerRow, member(1), member(2), member(3), member(4)] }),
  center([titleRun("Date: 28 November 2026", 24)], 0, 480),
  new Paragraph({ children: [new PageBreak()] }),
];

const contents = [new Paragraph({ children: [titleRun("Contents", 32, true)], spacing: { after: 240 } })];
toc.forEach((e) => {
  const page = PAGES[e.id] ? String(PAGES[e.id]) : "";
  contents.push(new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W, leader: "dot" }],
    indent: { left: e.level === 1 ? 0 : 440 }, spacing: { before: e.level === 1 ? 100 : 0, after: 30 },
    children: [new InternalHyperlink({ anchor: e.id, children: [
      new TextRun({ text: e.text, font: FONT, size: 24, bold: e.level === 1, color: BLACK }),
      new TextRun({ text: "\t" + page, font: FONT, size: 24, bold: e.level === 1, color: BLACK })] })],
  }));
});
contents.push(new Paragraph({ children: [titleRun("Each entry is a link: Ctrl+click (Word) or click (PDF viewer) to jump to the section.", 20, false, true)], spacing: { before: 200 } }));

// ---------------------------------------------------------------- document
const doc = new Document({
  creator: "SE314 group", title: "SE314 Assignment 2 - ClinicRules", description: "ClinicRules DSL for AgentClinic",
  styles: {
    default: { document: { run: { font: FONT, size: 24, color: BLACK } } },
    paragraphStyles: [
      { id: "Normal", name: "Normal", run: { font: FONT, size: 24, color: BLACK } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: BLACK }, paragraph: { spacing: { before: 240, after: 180 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: BLACK }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: BLACK }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } },
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 36, bold: true, color: BLACK }, paragraph: { spacing: { before: 0, after: 0 } } },
    ],
    characterStyles: [{ id: "Hyperlink", name: "Hyperlink", run: { color: BLACK, font: FONT } }],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 440, hanging: 260 } }, run: { font: FONT, color: BLACK } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: ["Page ", PageNumber.CURRENT], font: FONT, size: 20, color: BLACK })] })] }) },
    children: [...title, ...contents, ...body],
  }],
});

// docx-js also writes unused built-in styles (Title, Heading 3-9, ...) with theme colours and blue.
// Force every colour in styles.xml to black and drop theme colour/font references.
async function blackenStyles(buf) {
  const JSZip = require("jszip");
  const zip = await JSZip.loadAsync(buf);
  let xml = await zip.file("word/styles.xml").async("string");
  xml = xml.replace(/w:color w:val="[0-9A-Fa-f]{6}"/g, 'w:color w:val="000000"')
    .replace(/\s+w:theme(Color|Shade|Tint)="[^"]*"/g, "")
    .replace(/\s+w:(ascii|hAnsi|eastAsia|cs)Theme="[^"]*"/g, "");
  zip.file("word/styles.xml", xml, { createFolders: false });
  Object.keys(zip.files).filter((k) => zip.files[k].dir).forEach((k) => { delete zip.files[k]; });
  return zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
}

Packer.toBuffer(doc).then(blackenStyles).then((buf) => {
  const out = path.join(ROOT, "Assignment2_Report.docx");
  fs.writeFileSync(out, buf);
  fs.writeFileSync(path.join(__dirname, "toc_entries.json"), JSON.stringify(toc, null, 1));
  console.log("wrote", out, "headings:", toc.length);
});
