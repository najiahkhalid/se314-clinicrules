"""Phase 1 -- the UML in docs/phase1/UML.md may only name classes that exist (diagram cannot rot silently).

Testing strategy: every ``class X`` line of every Mermaid block -> X is a class defined somewhere in clinic_dsl.
"""
from __future__ import annotations

import importlib
import pkgutil
import re
from pathlib import Path

import clinic_dsl

UML = Path(__file__).resolve().parents[2] / "docs" / "phase1" / "UML.md"
NOT_CLASSES = {"Condition"}   # Condition is a typing Union alias, drawn as <<union>>


def _defined():
    names = set()
    for info in pkgutil.walk_packages(clinic_dsl.__path__, "clinic_dsl."):
        if ".tests" in info.name or ".generated" in info.name or ".demo" in info.name:
            continue
        mod = importlib.import_module(info.name)
        names |= {n for n, o in vars(mod).items() if isinstance(o, type) and o.__module__ == mod.__name__}
        names |= {n for n in vars(mod)}
    return names


def test_every_class_in_the_diagrams_exists():
    declared = set(re.findall(r"^\s*class (\w+)", UML.read_text(encoding="utf-8"), re.M))
    assert len(declared) >= 25
    assert not (declared - _defined()), declared - _defined()
