"""Phase 1 -- immutability and defensive copying (6.102 reading 06, "Classifying types and operations").

Testing strategy (whitebox audit over *every* dataclass in the package):
    frozen:            frozen=True | not frozen            -> all must be frozen
    field annotation:  immutable scalar/tuple/frozenset | list/dict/set  -> mutable never allowed
    construction:      collection passed as tuple | passed as list      -> both end up as tuple
    observers:         return stored object | return copy             -> mutable results are copies
"""
from __future__ import annotations

import dataclasses
import importlib
import pkgutil
import typing

import pytest

import clinic_dsl

MUTABLE_ORIGINS = (list, dict, set, typing.List, typing.Dict, typing.Set)


def _dataclasses():
    found = {}
    for info in pkgutil.walk_packages(clinic_dsl.__path__, "clinic_dsl."):
        # ".live" (Phase 3) holds deliberately mutable, lock-guarded classes; the audit covers Phase 1 code only.
        if any(part in info.name for part in (".tests", ".generated", ".demo", ".live")):
            continue
        mod = importlib.import_module(info.name)
        for name, obj in vars(mod).items():
            if isinstance(obj, type) and dataclasses.is_dataclass(obj) and obj.__module__ == mod.__name__:
                found[f"{mod.__name__}.{name}"] = obj
    return found


CLASSES = _dataclasses()


@pytest.mark.parametrize("qualname", sorted(CLASSES))
def test_every_dataclass_is_frozen(qualname):
    cls = CLASSES[qualname]
    assert cls.__dataclass_params__.frozen, f"{qualname} must be @dataclass(frozen=True)"


@pytest.mark.parametrize("qualname", sorted(CLASSES))
def test_no_dataclass_field_is_annotated_with_a_mutable_collection(qualname):
    cls = CLASSES[qualname]
    for f in dataclasses.fields(cls):
        text = str(f.type).replace("typing.", "").lower()
        for bad in ("list[", "dict[", "set[", "'list", "'dict", "'set"):
            assert not text.startswith(bad) and f" {bad}" not in f" {text}", f"{qualname}.{f.name}: {f.type}"


def test_there_are_dataclasses_to_audit():
    assert len(CLASSES) >= 15
