"""Catalogue of test names that really occur in the AgentClinic datasets.

``require_test "X"`` and comparisons such as ``command.test == "X"`` are
validated against this catalogue, so a typo like ``"Electrocardiagram"`` is
caught when the rules are loaded instead of silently never matching.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from ..context.normalize import normalize_test_name

#: repository root (the folder that holds agentclinic.py and the .jsonl files)
REPO_ROOT = Path(__file__).resolve().parents[2]

OSCE_FILES = ("agentclinic_medqa.jsonl", "agentclinic_medqa_extended.jsonl", "agentclinic_mimiciv.jsonl")
NEJM_FILES = ("agentclinic_nejm.jsonl", "agentclinic_nejm_extended.jsonl")


def _collect_keys(node: object, depth: int, out: set[str]) -> None:
    """Add dict keys of ``node`` up to ``depth`` levels (e.g. CBC -> WBC)."""
    if depth == 0 or not isinstance(node, dict):
        return
    for key, value in node.items():
        out.add(key)
        _collect_keys(value, depth - 1, out)


@lru_cache(maxsize=4)
def load_test_catalogue(root: str = str(REPO_ROOT)) -> frozenset[str]:
    """Return the normalised names of every test found in the datasets.

    Sources: ``Test_Results`` keys and their sub-keys (two levels, so both
    ``Complete_Blood_Count`` and ``WBC`` are valid) in the OSCE files, and the
    ``type`` list of NEJM-Ext (``ECG``, ``MRI``, ``CT scan`` ...).
    Missing files (MIMIC-IV is not distributed) are skipped.

    Args:
        root: folder containing the ``.jsonl`` files.
    Returns:
        Normalised names (see :func:`normalize_test_name`).

    Requires: ``root`` is a directory path (missing dataset files are skipped, not an error).
    Ensures: an immutable ``frozenset``; the result is cached per ``root``.
    """
    names: set[str] = set()
    base = Path(root)
    for fname in OSCE_FILES:
        path = base / fname
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                tests = json.loads(line).get("OSCE_Examination", {}).get("Test_Results", {})
                _collect_keys(tests, 2, names)
    for fname in NEJM_FILES:
        path = base / fname
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                names.update(json.loads(line).get("type", []))
    return frozenset(normalize_test_name(n) for n in names)
