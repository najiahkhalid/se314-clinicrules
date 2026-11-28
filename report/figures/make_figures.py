"""Draw the report's diagrams (black and white, Times New Roman) with matplotlib.

Run from the repository root:  python report/figures/make_figures.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 10, "text.color": "black"})


def box(ax, x, y, w, h, title, lines=(), round_=False, bold=True, fs=9, dashed=False):
    """Draw a box whose lower-left corner is (x, y); title on top, optional compartment lines."""
    style = "round,pad=0.02,rounding_size=0.08" if round_ else "square,pad=0"
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fill=False, lw=1.0, ls="--" if dashed else "-"))
    if lines:
        ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=fs, weight="bold" if bold else "normal")
        ax.plot([x, x + w], [y + h - 0.42, y + h - 0.42], color="black", lw=0.8)
        for i, line in enumerate(lines):
            ax.text(x + 0.08, y + h - 0.55 - i * 0.26, line, ha="left", va="top", fontsize=fs - 2)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal")


def arrow(ax, p, q, text="", style="-|>", dashed=False, fs=8.5, offset=(0, 0.08), rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, lw=0.9, color="black",
                                 ls="--" if dashed else "-", connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2 + offset[0], (p[1] + q[1]) / 2 + offset[1], text, ha="center", va="bottom", fontsize=fs)


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w * 1.6)
    ax.set_ylim(0, h * 1.6)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 1 class diagram
def class_diagram():
    fig, ax = canvas(6.4, 4.6)
    box(ax, 0.1, 4.7, 2.9, 2.5, "ScenarioMedQA (3 copies)", [
        "scenario_dict, tests, diagnosis", "patient_info, examiner_info", "physical_exams",
        "patient_information()", "examiner_information()", "exam_information()", "diagnosis_information()"], fs=8.5)
    box(ax, 0.1, 2.0, 2.9, 2.25, "ScenarioNEJM (2 copies)", [
        "question, image_url, diagnosis", "patient_info, physical_exams", "patient_information()",
        "examiner_information()", "exam_information()", "diagnosis_information()"], fs=8.5)
    box(ax, 0.1, 0.05, 2.9, 1.35, "ScenarioLoader* (5 classes)", ["scenarios, num_scenarios", "sample_scenario()", "get_scenario(id)"], fs=8.5)
    box(ax, 4.0, 5.3, 2.8, 1.9, "DoctorAgent", ["infs, MAX_INFS, agent_hist", "bias_present, img_request",
                                              "inference_doctor()", "system_prompt()", "generate_bias()"])
    box(ax, 4.0, 3.2, 2.8, 1.6, "PatientAgent", ["agent_hist, bias_present", "inference_patient()",
                                               "system_prompt(), add_hist()"])
    box(ax, 4.0, 1.2, 2.8, 1.6, "MeasurementAgent", ["agent_hist, information", "inference_measurement()",
                                                   "system_prompt(), add_hist()"])
    box(ax, 7.7, 5.7, 2.4, 1.0, "main()\n+ argparse CLI", fs=8.5)
    box(ax, 7.7, 3.5, 2.4, 1.0, "compare_results()\n(moderator agent)", fs=8.5)
    box(ax, 7.7, 1.3, 2.4, 1.1, "query_model()\nOpenAI / Anthropic /\nReplicate", fs=8.5)
    arrow(ax, (1.5, 1.4), (1.5, 2.0))
    ax.text(1.6, 1.55, "creates", fontsize=8)
    for y_from, y_to in ((6.2, 6.0), (4.0, 5.5), (2.0, 3.1)):
        arrow(ax, (4.0, y_from), (3.0, y_to), dashed=True)
    ax.text(3.05, 4.6, "scenario", fontsize=8)
    for y in (5.6, 3.5, 1.9):
        arrow(ax, (6.8, y), (7.7, 1.85), dashed=True)
    ax.text(7.05, 2.6, "uses", fontsize=8)
    arrow(ax, (8.9, 3.5), (8.9, 2.4), dashed=True)
    ax.text(9.0, 2.9, "uses", fontsize=8)
    arrow(ax, (7.7, 6.2), (6.8, 6.6))
    ax.text(7.0, 6.55, "creates", fontsize=8)
    arrow(ax, (8.9, 5.7), (8.9, 4.5))
    ax.text(9.0, 5.0, "calls", fontsize=8)
    save(fig, "fig1_class_diagram.png")


# ----------------------------------------------------------- 2 sequence diagram
def sequence_diagram():
    fig, ax = canvas(6.4, 5.2)
    names = ["main()", "DoctorAgent", "PatientAgent", "Measurement" + chr(10) + "Agent", "Moderator", "LLM"]
    xs = [0.7, 2.4, 4.1, 5.8, 7.5, 9.4]
    top = 7.7
    for n, x in zip(names, xs):
        box(ax, x - 0.75, top, 1.5, 0.55, n, fs=8)
    y = top - 0.2
    ax.text(xs[0] - 0.6, y - 0.1, "load scenario, create the three agents", fontsize=8, va="top")
    y -= 0.45
    loop_top = y
    y -= 0.3

    def msg(a, b, text, dy=0.42, dashed=False):
        nonlocal y
        y -= dy
        arrow(ax, (xs[a], y), (xs[b], y), text, dashed=dashed, fs=7.5)

    def frame(text):
        nonlocal y
        y -= 0.3
        ax.plot([0.05, 10.2], [y, y], color="black", lw=0.6, ls=":")
        ax.text(0.12, y - 0.04, text, fontsize=8, va="top", weight="bold")
        y -= 0.15

    msg(0, 1, "inference_doctor(pi_dialogue)")
    msg(1, 5, "history + system prompt")
    msg(5, 1, "doctor_dialogue", dashed=True)
    frame('alt  "DIAGNOSIS READY" in text  (line 639)')
    msg(0, 4, "compare_results(dialogue, correct)")
    msg(4, 5, '"Are these the same?"')
    msg(5, 0, "yes / no -> accuracy, break", dashed=True)
    frame('else  "REQUEST TEST" in text  (line 646)')
    msg(0, 3, "inference_measurement(dialogue)")
    msg(3, 5, "exam findings + request")
    msg(5, 0, '"RESULTS: ..." -> pi_dialogue', dashed=True)
    frame("else  (ordinary question)")
    msg(0, 2, "inference_patient(dialogue)")
    msg(2, 5, "symptoms + history")
    msg(5, 0, "patient reply -> pi_dialogue", dashed=True)
    bottom = y - 0.25
    ax.add_patch(FancyBboxPatch((0.05, bottom), 10.15, loop_top - bottom, boxstyle="square,pad=0", fill=False, lw=0.8))
    ax.text(0.12, loop_top - 0.04, "loop  for _inf_id in range(total_inferences)", fontsize=8, va="top", weight="bold")
    for x in xs:
        ax.plot([x, x], [bottom - 0.2, top], color="black", lw=0.6, ls=(0, (4, 3)))
    ax.set_ylim(bottom - 0.4, top + 0.7)
    save(fig, "fig2_sequence_diagram.png")


# ------------------------------------------------------------- 3 DSL pipeline
def pipeline():
    fig, ax = canvas(6.4, 3.4)
    row1 = [("clinic.crl@(rule text)", False), ("ClinicRulesLexer@(ANTLR)", True), ("token stream", False),
            ("ClinicRulesParser@(ANTLR)", True), ("parse tree", False)]
    row2 = [("AstBuilder@(Visitor)", True), ("AST@(frozen dataclasses)", False), ("SemanticChecker", True),
            ("RuleEngine", True), ("ActionRecords@+ Decision", False)]
    W, H, gap = 1.62, 0.8, 0.45
    def lay(row, y):
        xs = [0.1 + i * (W + gap) for i in range(len(row))]
        for (t, proc), x in zip(row, xs):
            box(ax, x, y, W, H, t.replace("@", "\n"), round_=not proc, bold=proc, fs=8)
        for i in range(len(row) - 1):
            arrow(ax, (xs[i] + W, y + H / 2), (xs[i + 1], y + H / 2))
        return xs
    x1 = lay(row1, 3.7)
    x2 = lay(row2, 1.9)
    ax.plot([x1[-1] + W / 2, x1[-1] + W / 2, x2[0] + W / 2], [3.7, 3.3, 3.3], color="black", lw=0.9)
    arrow(ax, (x2[0] + W / 2, 3.3), (x2[0] + W / 2, 1.9 + H))
    ax.text(0.1, 4.75, "Syntax (front end)", fontsize=9, weight="bold")
    ax.text(2.3, 2.95, "Representation  ->  semantics & evaluation", fontsize=9, weight="bold")
    box(ax, 1.4, 0.2, 2.9, 0.8, "CollectingErrorListener\nsyntax errors -> line:col + hint", bold=False, fs=8, dashed=True)
    ax.text(1.4, 1.1, "attached to the lexer and the parser", fontsize=7.5, style="italic")
    box(ax, 5.0, 0.2, 2.0, 0.8, "field registry, units,\ntest catalogue", bold=False, fs=8, dashed=True)
    arrow(ax, (x2[2] + W / 2 + 0.3, 1.0), (x2[2] + W / 2, 1.9), dashed=True)
    box(ax, 8.4, 0.2, 1.7, 0.8, "ClinicalContext\n+ SessionState", bold=False, fs=8, dashed=True)
    arrow(ax, (9.2, 1.0), (x2[3] + W / 2, 1.9), dashed=True)
    save(fig, "fig3_pipeline.png")


def railroad():
    fig, ax = canvas(6.4, 1.9)
    y = 1.6
    items = [("rule", 1), ("ID", 0), ("priority", 1), ("signedNumber", 0), ("once", 1), ("on", 1), ("event", 0),
             ("when", 1), ("condition", 0), ("then", 1), ("action", 0), ("end", 1)]
    widths = {n: 0.16 + (0.098 if not t else 0.088) * len(n) for n, t in items}
    x = 0.3
    ax.plot([0.0, 0.3], [y, y], color="black", lw=1)
    ax.plot([0.0, 0.0], [y - 0.15, y + 0.15], color="black", lw=1.5)
    pos = {}
    for name, terminal in items:
        w = widths[name]
        box(ax, x, y - 0.17, w, 0.34, name, round_=bool(terminal), bold=not terminal, fs=7.5)
        pos[name] = (x, x + w)
        nxt = x + w + 0.2
        ax.plot([x + w, nxt], [y, y], color="black", lw=1)
        x = nxt
    ax.plot([x, x], [y - 0.15, y + 0.15], color="black", lw=1.5)

    def bypass(a, b, label, below=0.55):
        x0, x1 = pos[a][0] - 0.1, pos[b][1] + 0.1
        ax.plot([x0, x0, x1, x1], [y, y - below, y - below, y], color="black", lw=0.9)
        ax.text((x0 + x1) / 2, y - below - 0.05, label, ha="center", va="top", fontsize=7.5)

    bypass("once", "once", "optional")
    bypass("when", "condition", "optional (no 'when' = always)")
    a0, a1 = pos["action"][0] - 0.1, pos["action"][1] + 0.1
    ax.plot([a1, a1, a0, a0], [y, y + 0.45, y + 0.45, y], color="black", lw=0.9)
    ax.text((a0 + a1) / 2, y + 0.5, "repeat (1 or more)", ha="center", fontsize=7.5)
    ax.text(0.0, 2.55, "ruleDecl", fontsize=10, weight="bold")
    ax.text(0.0, 0.45, "rounded box = keyword (terminal);  square box = non-terminal (another grammar rule)", fontsize=8, style="italic")
    save(fig, "fig4_railroad_ruleDecl.png")


# ------------------------------------------------------- 5 parse tree vs AST
def tree(ax, node, x0, x1, ytop, dy, fs):
    """Tidy top-down layout: each leaf gets an equal horizontal slot in [x0, x1]."""
    def leaves(n):
        return 1 if not n[1] else sum(leaves(k) for k in n[1])
    total = leaves(node)
    slot = (x1 - x0) / total

    def place(n, first_leaf, depth):
        label, kids = n
        if kids:
            xs, leaf = [], first_leaf
            for k in kids:
                xs.append(place(k, leaf, depth + 1))
                leaf += leaves(k)
            x = sum(xs) / len(xs)
            for cx, k in zip(xs, kids):
                ax.plot([x, cx], [ytop - depth * dy - 0.15, ytop - (depth + 1) * dy + 0.15], color="black", lw=0.5)
        else:
            x = x0 + (first_leaf + 0.5) * slot
        ax.text(x, ytop - depth * dy, label, ha="center", va="center", fontsize=fs,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="black", lw=0.5))
        return x
    place(node, 0, 0)


def parse_tree_vs_ast():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.5), gridspec_kw={"width_ratios": [1.7, 1]})
    for a in (a1, a2):
        a.axis("off"); a.set_xlim(0, 10); a.set_ylim(0, 6.4)
    cmp1 = ("comparison", [("operand", [("path", [("patient", []), (".", []), ("age", [])])]), ("compOp\n>=", []),
                           ("operand", [("quantity", [("signed" + chr(10) + "Number", [("18", [])]), ("years", [])])])])
    cmp2 = ("comparison", [("operand", [("path", [("vitals", []), (".", []), ("heart_rate", [])])]), ("compOp\n>", []),
                           ("operand", [("quantity", [("signed" + chr(10) + "Number", [("100", [])]), ("bpm", [])])])])
    pt = ("condition (and)", [("condition", [cmp1]), ("and", []), ("condition", [cmp2])])
    tree(a1, pt, 0.0, 10.0, 6.0, 0.95, 6.3)
    a1.set_title("ANTLR parse tree of the 'when' clause", fontsize=9)
    ast = ("And", [("Comparison  >=", [("FieldPath\npatient.age", []), ("Quantity\n18 years", [])]),
                   ("Comparison  >", [("FieldPath\nvitals.heart_rate", []), ("Quantity\n100 bpm", [])])])
    tree(a2, ast, 0.0, 10.0, 5.6, 1.7, 7)
    a2.set_title("Our AST: 7 nodes, no punctuation", fontsize=9)
    fig.tight_layout()
    save(fig, "fig5_parse_tree_vs_ast.png")


# ------------------------------------------------------- 6 hook points in main()
def hooks():
    fig, ax = canvas(6.4, 4.2)
    W = 3.6
    xs = 0.4
    rows = [
        (6.0, "create Doctor / Patient / Measurement agents", False),
        (5.2, "HOOK 1  CASE_START  -> prompts added to doctor prompt", True),
        (4.4, "doctor speaks  (inference_doctor)", False),
        (3.6, "HOOK 2  DOCTOR_TURN  -> stop?  deny_test?  prompts", True),
        (2.8, "diagnosis?  ->  HOOK 3  DIAGNOSIS  -> block_diagnosis?", True),
        (2.0, "test?  -> measurement agent  -> HOOK 4  TEST_RESULT", True),
        (1.2, "otherwise -> patient agent replies", False),
    ]
    for y, text, hook in rows:
        box(ax, xs, y, 6.2, 0.55, text, bold=hook, fs=7.5, dashed=not hook)
    for i in range(len(rows) - 1):
        arrow(ax, (xs + 3.1, rows[i][0]), (xs + 3.1, rows[i + 1][0] + 0.55))
    ax.plot([xs + 6.2, xs + 6.7, xs + 6.7], [1.47, 1.47, 4.67], color="black", lw=0.9)
    arrow(ax, (xs + 6.7, 4.67), (xs + 6.2, 4.67))
    ax.text(xs + 6.8, 3.0, "next turn", fontsize=8, rotation=90, va="center")
    box(ax, 7.75, 3.3, 2.45, 2.2, "clinic_dsl.integration", ["RulesRuntime.load()", "RulesSession", " .case_start()",
                                                          " .doctor_turn()", " .diagnosis()", " .test_result()"], fs=8)
    ax.text(xs, 0.6, "bold = new hook (only when --rules is given); dashed = unchanged upstream step", fontsize=8, style="italic")
    save(fig, "fig6_hooks.png")


if __name__ == "__main__":
    class_diagram(); sequence_diagram(); pipeline(); railroad(); parse_tree_vs_ast(); hooks()
    print("figures written to", OUT)
