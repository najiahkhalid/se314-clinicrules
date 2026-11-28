"""Deterministic stand-in for the LLMs so ``agentclinic.main`` runs offline.

``agentclinic.py`` imports ``anthropic``, ``openai``, ``replicate`` and
``transformers`` at module level.  :func:`install_stub_modules` registers
empty stand-ins so the module can be imported without those packages, and
:class:`ScriptedLLM` replaces ``query_model``: it recognises which agent is
calling from the system prompt and answers from a fixed script.
No network access, no API keys, the same output on every run.
"""
from __future__ import annotations

import importlib.util
import re
import sys
import types
from pathlib import Path
from typing import Callable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]


def install_stub_modules() -> None:
    """Register minimal fake ``anthropic/openai/replicate/transformers`` modules.

    Postcondition: ``import agentclinic`` succeeds; any real LLM call would
    fail loudly (the stubs have no API), so nothing can reach the network.
    """
    for name in ("anthropic", "openai", "replicate"):
        sys.modules.setdefault(name, types.ModuleType(name))
    if "transformers" not in sys.modules:
        tf = types.ModuleType("transformers")
        tf.pipeline = lambda *a, **k: None  # type: ignore[attr-defined]
        sys.modules["transformers"] = tf


def load_agentclinic(path: str | Path = REPO_ROOT / "agentclinic.py", module_name: str = "agentclinic_offline") -> types.ModuleType:
    """Import an ``agentclinic.py`` file under ``module_name`` with LLM stubs installed.

    ``time.sleep`` inside the module is replaced by a no-op so runs are fast.
    """
    install_stub_modules()
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time = types.SimpleNamespace(sleep=lambda *_a, **_k: None)  # type: ignore[attr-defined]
    return module


class ScriptedLLM:
    """Callable with ``query_model``'s signature that plays every agent.

    Args:
        doctor_script: either a list of doctor utterances (turn i -> item i,
            the last item repeats) or a function ``(case_index, turn) -> str``.
        results: lower-case keyword -> measurement result text.
        moderator_answer: what the moderator says ("Yes"/"No").
    """

    def __init__(self, doctor_script: Sequence[str] | Callable[[int, int], str],
                 results: dict[str, str] | None = None, moderator_answer: str = "Yes") -> None:
        self._script = doctor_script
        self._results = {k.lower(): v for k, v in (results or {}).items()}
        self._moderator = moderator_answer
        self._case = -1
        self.calls: list[tuple[str, str]] = []  # (agent, prompt) log, for tests

    def __call__(self, model_str: str, prompt: str, system_prompt: str, **_kwargs) -> str:
        if system_prompt.startswith("You are a doctor"):
            turn = int(re.search(r"You have asked (\d+) questions", system_prompt).group(1))  # type: ignore[union-attr]
            if turn == 0:
                self._case += 1
            self.calls.append(("doctor", prompt))
            if callable(self._script):
                return self._script(self._case, turn)
            return self._script[min(turn, len(self._script) - 1)]
        if system_prompt.startswith("You are a patient"):
            self.calls.append(("patient", prompt))
            return "It started two days ago and it is getting worse."
        if system_prompt.startswith("You are an measurement reader"):
            self.calls.append(("measurement", prompt))
            low = prompt.lower()
            for key, value in self._results.items():
                if key in low.rsplit("measurement request:", 1)[-1]:
                    return value
            return "RESULTS: NORMAL READINGS"
        self.calls.append(("moderator", prompt))
        return self._moderator
