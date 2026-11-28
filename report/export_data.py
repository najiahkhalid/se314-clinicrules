"""Collect facts for the report from the code itself (run from the repository root).

    python report/export_data.py   ->  report/data.json
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from clinic_dsl.parsing import parse_file  # noqa: E402
from clinic_dsl.ast_nodes.printer import print_rule  # noqa: E402
from clinic_dsl.semantics.fields import FIELDS  # noqa: E402
from clinic_dsl.semantics.units import UNITS, CANONICAL  # noqa: E402
from clinic_dsl.semantics.catalogue import load_test_catalogue  # noqa: E402


def rule_sources() -> dict[str, str]:
    """Each rule's source text exactly as written in clinic.crl (without comments)."""
    text = (ROOT / "clinic_dsl/rules/clinic.crl").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^rule (\w+).*?^end$", text, re.S | re.M):
        out[m.group(1)] = m.group(0)
    return out


def rule_comments() -> dict[str, str]:
    text = (ROOT / "clinic_dsl/rules/clinic.crl").read_text(encoding="utf-8")
    out, buf = {}, []
    for line in text.splitlines():
        if line.startswith("# R"):
            buf = [line[2:]]
        elif line.startswith("#") and buf:
            buf.append(line[1:].strip())
        elif line.startswith("rule "):
            out[line.split()[1]] = " ".join(buf)
            buf = []
    return out


def pytest_summary() -> dict:
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True)
    last = [l for l in r.stdout.splitlines() if l.strip()][-1]
    col = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-p", "no:cacheprovider"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    per_file = Counter(l.split("::")[0] for l in col.splitlines() if "::" in l)
    return {"summary": last.strip("= "), "per_file": dict(per_file), "returncode": r.returncode}


def main() -> None:
    program = parse_file(ROOT / "clinic_dsl/rules/clinic.crl")
    data = {
        "rules": [{"name": r.name, "priority": int(r.priority), "event": r.event.value, "once": r.once,
                   "actions": [a.kind.value for a in r.actions]} for r in program.rules],
        "rule_src": rule_sources(),
        "rule_comment": rule_comments(),
        "fields": [{"path": s.path, "type": s.type.value, "dimension": s.dimension or "",
                    "events": "all" if len(s.events) == 4 else ", ".join(sorted(e.value for e in s.events)),
                    "doc": s.doc} for s in FIELDS.values()],
        "units": [{"name": u.name, "dimension": u.dimension, "canonical": CANONICAL[u.dimension],
                   "factor": round(u.factor, 6), "offset": round(u.offset, 6)} for u in UNITS.values()],
        "catalogue_size": len(load_test_catalogue()),
        "pytest": pytest_summary(),
        "case_start": json.loads((ROOT / "demo_output/case_start_flags.json").read_text(encoding="utf-8")),
        "audit": (ROOT / "notes/audit_output.txt").read_text(encoding="utf-8"),
        "grammar": (ROOT / "clinic_dsl/grammar/ClinicRules.g4").read_text(encoding="utf-8"),
        "cmd_grammar": (ROOT / "clinic_dsl/grammar/DoctorCommand.g4").read_text(encoding="utf-8"),
        "walkthrough": (ROOT / "demo_output/walkthrough.txt").read_text(encoding="utf-8"),
        "line_counts": (ROOT / "demo_output/line_counts.md").read_text(encoding="utf-8"),
        "transcripts": (ROOT / "demo_output/dialogue_transcripts.txt").read_text(encoding="utf-8"),
        "coverage": (ROOT / "demo_output/dialogue_rule_coverage.md").read_text(encoding="utf-8"),
        "cmp": (ROOT / "demo_output/command_parser_comparison.md").read_text(encoding="utf-8"),
        "printed_rule": print_rule(program.rules[1]),
        "git_diff_stat": subprocess.run(["git", "diff", "--stat", "b6fbe22", "HEAD", "--", "agentclinic.py"], cwd=ROOT,
                                        capture_output=True, text=True).stdout.strip(),
    }
    (ROOT / "report/data.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print("pytest:", data["pytest"]["summary"], "| rules:", len(data["rules"]), "| fields:", len(data["fields"]))


if __name__ == "__main__":
    main()
