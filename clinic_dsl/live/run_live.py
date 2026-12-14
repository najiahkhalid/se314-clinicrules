"""Command-line demo of Phase 3.

    python -m clinic_dsl.live.run_live                     # 3 zones, 4 patients each
    python -m clinic_dsl.live.run_live --reload-demo       # hot-reload a BROKEN rule file mid-run
    python -m clinic_dsl.live.run_live --rules bad.crl     # syntax error at start-up: clean message, exit 2
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

from ..errors import ClinicRulesError
from .monitor import DEFAULT_RULES, ClinicMonitor
from .ruleset import RuleSetHolder

BROKEN = 'rule oops priority 50 on CASE_START\n  whne vitals.heart_rate > 100 bpm\nthen\n  flag "x" severity high;\nend\n'
EXTRA = ('rule mild_tachy priority 30 on CASE_START\n  when vitals.heart_rate > 100 bpm\n'
         'then\n  flag "Heart rate > 100 bpm" severity low;\nend\n')


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ClinicRules live telemetry demo (multi-threaded)")
    ap.add_argument("--rules", default=str(DEFAULT_RULES), help="path to a .crl file")
    ap.add_argument("--zones", type=int, default=3, help="number of zones (= worker threads)")
    ap.add_argument("--patients", type=int, default=4, help="patients per zone")
    ap.add_argument("--readings", type=int, default=60, help="readings per patient")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--reload-demo", action="store_true", help="hot-reload a broken, then a valid rule file mid-run")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(threadName)s %(message)s")

    try:
        holder = RuleSetHolder.from_file(args.rules)
    except ClinicRulesError as exc:      # graceful: message, not a traceback
        print(exc.report(), file=sys.stderr)
        print("Rules not loaded; nothing was started.", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"cannot read rules: {exc}", file=sys.stderr)
        return 2

    names = ["ICU", "ED", "Ward", "Paeds", "Cardiac", "Neuro"]
    zones = {names[i % len(names)] + (str(i // len(names) + 1) if i >= len(names) else ""):
             list(range(i * args.patients + 1, (i + 1) * args.patients + 1)) for i in range(args.zones)}
    monitor = ClinicMonitor(holder, zones, args.readings, args.seed,
                            interval=0.002 if args.reload_demo else 0.0)

    def reload_mid_run() -> None:
        time.sleep(0.05)
        bad = holder.reload(BROKEN, "live-edit.crl")
        print(f"\n[reload #1] ok={bad.ok}, still on rules v{bad.version}\n{bad.report}")
        good = holder.reload(Path(args.rules).read_text(encoding="utf-8") + "\n" + EXTRA, "live-edit.crl")
        print(f"[reload #2] ok={good.ok}, now on rules v{good.version}\n")

    summary = monitor.run(reload_mid_run if args.reload_demo else None)
    print(f"{summary.readings_produced} readings, {len(zones)} worker threads, {summary.seconds:.2f}s, rules v{summary.rules_version}")
    print("\nMetrics:")
    for k, v in sorted(summary.metrics.items()):
        print(f"  {k:28s} {v}")
    print("\nActions executed per rule (one rule firing can execute several actions):")
    for k, v in sorted(summary.rule_counts.items(), key=lambda kv: -kv[1]):
        print(f"  {k:28s} {v}")
    print(f"\nHalted patients (stop_consultation): {list(summary.halted_patients)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
