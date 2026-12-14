"""Phase-3 diagrams.  Run from the repository root:

    python report/figures/make_phase3_figures.py

Figures 7 and 8 are generated from the REAL parser output (not hand-drawn),
so they can never drift out of sync with the grammar / AST classes.
"""
from __future__ import annotations

import dataclasses
import sys
from enum import Enum
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent
from matplotlib import font_manager  # noqa: E402

_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({"font.family": "Times New Roman" if "Times New Roman" in _have else "DejaVu Serif", "font.size": 10})

from antlr4.tree.Tree import TerminalNode  # noqa: E402

from clinic_dsl.parsing import make_parser, parse_rules  # noqa: E402

SAMPLE = '''rule tachy priority 60 on CASE_START
  when vitals.heart_rate > 120 bpm
then
  flag "Tachycardia" severity medium;
end
'''


# ----------------------------------------------------------- generic tree drawing
class T:
    def __init__(self, label, children=(), terminal=False):
        self.label, self.children, self.terminal = label, list(children), terminal


def layout(node, depth=0, state=None):
    state = state if state is not None else {"x": 0}
    node.depth = depth
    if not node.children:
        node.x = state["x"]; state["x"] += 1
    else:
        for c in node.children:
            layout(c, depth + 1, state)
        node.x = (node.children[0].x + node.children[-1].x) / 2
    return state["x"]


def collect(node, acc):
    acc.append(node)
    for c in node.children:
        collect(c, acc)
    return acc


def draw_tree(ax, root, xs=1.25, ys=1.0, fs=8.5):
    leaves = layout(root)
    nodes = collect(root, [])
    maxd = max(n.depth for n in nodes)
    pos = lambda n: (n.x * xs, -n.depth * ys)  # noqa: E731
    for n in nodes:
        for c in n.children:
            ax.plot([pos(n)[0], pos(c)[0]], [pos(n)[1] - 0.15, pos(c)[1] + 0.15], color="black", lw=0.8, zorder=1)
    for n in nodes:
        x, y = pos(n)
        ax.text(x, y, n.label, ha="center", va="center", fontsize=fs, zorder=2,
                bbox=dict(boxstyle="round,pad=0.25" if n.terminal else "square,pad=0.25",
                          fc="#eeeeee" if n.terminal else "white", ec="black", lw=0.8))
    ax.set_xlim(-1, leaves * xs); ax.set_ylim(-maxd * ys - 0.6, 0.6); ax.axis("off")


def antlr_to_T(ctx, parser):
    if isinstance(ctx, TerminalNode):
        return T(_short(ctx.getText().replace("\n", "")), terminal=True)
    return T(parser.ruleNames[ctx.getRuleIndex()], [antlr_to_T(c, parser) for c in ctx.getChildren()])


def _short(t):
    return t if len(t) < 14 else t[:12] + '..."'


def ast_to_T(obj):
    if isinstance(obj, tuple):
        raise TypeError
    scal, kids = [], []
    for f in dataclasses.fields(obj):
        if f.name in ("line", "column"):
            continue
        v = getattr(obj, f.name)
        if dataclasses.is_dataclass(v):
            kids.append(ast_to_T(v))
        elif isinstance(v, tuple) and v and dataclasses.is_dataclass(v[0]):
            kids += [ast_to_T(i) for i in v]
        elif isinstance(v, tuple) and v and all(isinstance(i, str) for i in v):
            scal.append(f"{f.name}={'.'.join(v)}")
        elif v is not None and v is not False and not isinstance(v, tuple):
            scal.append(f"{f.name}={v.value if isinstance(v, Enum) else (int(v) if isinstance(v, float) and v.is_integer() else v)}")
    return T(type(obj).__name__ + ("\n" + "\n".join(scal) if scal else ""), kids)


def fig_parse_tree_and_ast():
    parser, _ = make_parser(SAMPLE)
    pt = antlr_to_T(parser.program(), parser)
    ast = ast_to_T(parse_rules(SAMPLE))
    fig = plt.figure(figsize=(21, 7.6))
    ax1 = fig.add_axes([0.0, 0.0, 0.76, 0.93]); ax2 = fig.add_axes([0.78, 0.0, 0.22, 0.93])
    draw_tree(ax1, pt, xs=1.45, ys=1.05, fs=7.5)
    draw_tree(ax2, ast, xs=1.9, ys=1.55, fs=8)
    ax1.set_title("(a) ANTLR parse tree: concrete syntax (grey = tokens, keywords and punctuation included)", fontsize=11)
    ax2.set_title("(b) Our AST: only meaning", fontsize=11)
    fig.savefig(OUT / "fig7_parse_tree_vs_ast_full_rule.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- flow diagrams
def box(ax, x, y, w, h, text, fs=9, dashed=False, fill="white", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fill, ec="black",
                                lw=1.0, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal")


def arrow(ax, p, q, text="", dashed=False, fs=8, off=(0, 0.1), rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, lw=0.9, color="black",
                                 ls="--" if dashed else "-", connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, ha="center", va="bottom", fontsize=fs)


def fig_pipeline_errors():
    fig, ax = plt.subplots(figsize=(13, 5.6)); ax.set_xlim(0, 13); ax.set_ylim(0, 5.6); ax.axis("off")
    ys = 3.6
    steps = [("Rule text\n(.crl)", 0.2), ("Lexer\n(tokens)", 2.2), ("Parser\n(parse tree)", 4.2),
             ("AstBuilder\n(visitor)", 6.2), ("Semantic\nchecker", 8.2), ("RuleEngine\n(immutable AST)", 10.4)]
    for t, x in steps:
        box(ax, x, ys, 1.7, 1.0, t, bold=True)
    for (_, a), (_, b) in zip(steps, steps[1:]):
        arrow(ax, (a + 1.7, ys + 0.5), (b, ys + 0.5))
    box(ax, 2.2, 1.7, 4.0, 0.9, "CollectingErrorListener\n(lexer + parser errors -> Diagnostic list)", fs=8.5, dashed=True)
    arrow(ax, (3.05, ys), (3.5, 2.6), "syntax error", dashed=True, off=(-0.9, 0.0))
    arrow(ax, (5.05, ys), (4.9, 2.6), "syntax error", dashed=True, off=(0.8, 0.0))
    arrow(ax, (9.05, ys), (8.7, 2.6), "semantic error\n(raises directly)", dashed=True, off=(1.0, -0.1))
    ax.text(6.7, 2.3, "then", fontsize=8, ha="center")
    box(ax, 7.2, 1.7, 3.0, 0.9, "raise ClinicRulesError\n(carries ALL diagnostics)", fs=8.5, dashed=True)
    arrow(ax, (6.2, 2.15), (7.2, 2.15), dashed=True)
    box(ax, 4.2, 0.1, 4.6, 0.95, "Caller catches ONE exception type:\nprints file:line:col + hint, never a traceback", fs=8.5, fill="#eeeeee")
    arrow(ax, (8.7, 1.7), (7.4, 1.05), dashed=True)
    box(ax, 9.3, 0.1, 3.5, 0.95, "start-up: exit code 2\nhot reload: keep OLD rules running", fs=8.5, fill="#eeeeee")
    arrow(ax, (8.8, 0.55), (9.3, 0.55))
    ax.text(6.5, 5.3, "Front end with graceful error recovery (Phase 2 + hot reload of Phase 3)", ha="center", fontsize=12, weight="bold")
    fig.savefig(OUT / "fig8_pipeline_error_recovery.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


def fig_concurrency():
    fig, ax = plt.subplots(figsize=(15, 7)); ax.set_xlim(0, 16.2); ax.set_ylim(-0.2, 7.2); ax.axis("off")
    ys = [5.0, 3.3, 1.6]
    for z, y in zip(["ICU", "ED", "Ward"], ys):
        box(ax, 0.1, y, 2.0, 1.0, f"Producer-{z}\n(simulated\nmonitors)", fs=8.5)
        box(ax, 2.9, y + 0.1, 1.9, 0.8, "queue.Queue\n(bounded, thread-safe)", fs=8, dashed=True)
        box(ax, 5.6, y, 2.3, 1.0, f"ZoneAgentWorker-{z}\n(thread)\nevaluate DSL rules", fs=8.5, bold=True)
        arrow(ax, (2.1, y + 0.5), (2.9, y + 0.5), "put")
        arrow(ax, (4.8, y + 0.5), (5.6, y + 0.5), "get")
        arrow(ax, (7.9, y + 0.8), (9.6, y + 0.8))            # worker -> executor
        arrow(ax, (8.5, y + 0.2), (7.9, y + 0.2))            # holder bus -> worker
    ax.plot([8.5, 8.5], [0.95, ys[0] + 0.2], color="black", lw=0.9, ls="--")
    box(ax, 6.9, -0.1, 3.0, 0.95, "RuleSetHolder\nimmutable engine + AST\n(reference swap under a Lock)", fs=8.5, fill="#eeeeee")
    box(ax, 9.6, 1.6, 2.4, 4.4, "ActionExecutor\n\ndispatch table\non ActionKind:\nflag, inject_prompt,\nrequire_test, stop,\nlog ...", fs=8.5, bold=True)
    for t, y in [("AlertRepository\n(Lock)", 4.9), ("SessionRegistry\n(Lock)", 3.4), ("Metrics\n(Lock)", 1.9)]:
        box(ax, 13.2, y, 2.8, 0.95, t, fs=8.5, fill="#eeeeee")
        arrow(ax, (12.0, y + 0.47), (13.2, y + 0.47))
    ax.text(14.6, 6.25, "SHARED mutable state:\nevery access is inside `with lock:`", ha="center", fontsize=9, style="italic")
    ax.text(3.0, 6.4, "One queue + one thread per zone:\na patient is always handled by the same thread", ha="center", fontsize=9, style="italic")
    ax.text(3.0, 0.3, "Workers also read/update SessionRegistry directly\n(per-patient state: fired_once, halted)", ha="center", fontsize=8.5, style="italic")
    ax.text(8.1, 7.0, "Phase 3 runtime architecture", ha="center", fontsize=13, weight="bold")
    fig.savefig(OUT / "fig9_concurrency_architecture.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


def fig_race():
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    def panel(ax, title, rows, note):
        ax.set_xlim(0, 10); ax.set_ylim(0, 8.4); ax.axis("off"); ax.set_title(title, fontsize=12, weight="bold")
        ax.plot([2.5, 2.5], [0.9, 7.6], color="black", lw=1); ax.plot([6.5, 6.5], [0.9, 7.6], color="black", lw=1)
        ax.text(2.5, 7.9, "Thread A", ha="center", weight="bold"); ax.text(6.5, 7.9, "Thread B", ha="center", weight="bold")
        ax.text(9.2, 7.9, "counter", ha="center", weight="bold")
        for i, (who, txt, val) in enumerate(rows):
            y = 7.1 - i * 0.78
            x = 2.5 if who == "A" else 6.5
            ax.text(x, y, txt, ha="center", va="center", fontsize=8.5,
                    bbox=dict(boxstyle="round,pad=0.25", fc="#eeeeee" if "wait" in txt or "lock" in txt else "white", ec="black", lw=0.8))
            ax.text(9.2, y, val, ha="center", va="center", fontsize=9)
        ax.text(5, 0.35, note, ha="center", fontsize=9.5, weight="bold")
    panel(axes[0], "WITHOUT a lock: lost update", [
        ("A", "read counter -> 5", "5"), ("B", "read counter -> 5", "5"), ("A", "write 5 + 1", "6"),
        ("B", "write 5 + 1", "6")], "Two increments, counter rose by 1  (expected 7)")
    panel(axes[1], "WITH `with lock:` : correct", [
        ("A", "acquire lock", "5"), ("A", "read 5, write 6", "6"), ("A", "release lock", "6"),
        ("B", "acquire lock (had to wait)", "6"), ("B", "read 6, write 7", "7"), ("B", "release lock", "7")],
        "Two increments, counter rose by 2")
    fig.savefig(OUT / "fig10_race_condition.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    fig_parse_tree_and_ast(); fig_pipeline_errors(); fig_concurrency(); fig_race()
    print("figures written to", OUT)
