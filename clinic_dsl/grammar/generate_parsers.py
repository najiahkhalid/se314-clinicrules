"""Regenerate the ANTLR parsers for ClinicRules.g4 and DoctorCommand.g4.

Requires Java (11+) and ``pip install antlr4-tools==0.2.2``; the ``antlr4``
command downloads ``antlr4-4.13.2-complete.jar`` on first use.  The version
is pinned to 4.13.2 so that it matches ``antlr4-python3-runtime==4.13.2``.

Usage (from the repository root)::

    python clinic_dsl/grammar/generate_parsers.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ANTLR_VERSION = "4.13.2"
HERE = Path(__file__).resolve().parent
GRAMMARS = ("ClinicRules.g4", "DoctorCommand.g4")


def main() -> int:
    """Run the ANTLR tool for each grammar.

    Returns:
        0 on success, 1 if the ``antlr4`` command is missing or fails.

    Requires: run from any directory; Java 11+ and ``antlr4-tools`` installed.
    Ensures: ``generated/`` holds parsers for every grammar in :data:`GRAMMARS` when 0 is returned.
    """
    # look on PATH first, then next to this interpreter (an un-activated venv)
    tool = shutil.which("antlr4") or shutil.which("antlr4", path=str(Path(sys.executable).parent))
    if tool is None:
        print("antlr4 command not found: pip install antlr4-tools==0.2.2 (and install Java 11+)")
        return 1
    for grammar in GRAMMARS:
        cmd = [tool, "-v", ANTLR_VERSION, "-Dlanguage=Python3", "-visitor", "-o", "generated", grammar]
        print("running:", " ".join(cmd[1:]))
        result = subprocess.run(cmd, cwd=HERE)
        if result.returncode != 0:
            return 1
    (HERE / "generated" / "__init__.py").touch()
    return 0


if __name__ == "__main__":
    sys.exit(main())
