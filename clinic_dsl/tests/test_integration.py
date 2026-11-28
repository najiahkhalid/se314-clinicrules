"""End-to-end: agentclinic.main with the scripted offline LLM.

* Without the new flags the modified agentclinic.py prints exactly what the
  upstream file (commit b6fbe22) prints -- the original behaviour is unchanged.
* With --rules / --command_parser the hooks change the dialogue as specified.
* A broken rule file stops the program cleanly (exit code 2, no traceback).
"""
from __future__ import annotations

import contextlib
import io
import shutil
import subprocess

import pytest

from clinic_dsl.demo.mock_llm import REPO_ROOT, ScriptedLLM, load_agentclinic

UPSTREAM_COMMIT = "b6fbe22"
SCRIPT = ["DIAGNOSIS READY: Myocardial infarction", "What brings you in?", "REQUEST TEST: ECG", "REQUEST TEST: ECG",
          "I am not DIAGNOSIS READY yet.", "DIAGNOSIS READY: Acute myocardial infarction"]
RESULTS = {"ecg": "RESULTS: ST-segment elevation in leads II, III and aVF"}


def run_main(module, script=SCRIPT, n=3, dataset="MedQA", doctor_bias="None", turns=8, **flags):
    module.query_model = ScriptedLLM(script, RESULTS)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        module.main(None, None, "llm", doctor_bias, "None", "gpt4", "gpt4", "gpt4", "gpt4", n, dataset, False, turns, None, **flags)
    return out.getvalue()


@pytest.fixture()
def repo_cwd(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)  # the loaders open the .jsonl files by relative path


@pytest.fixture(scope="module")
def modified():
    return load_agentclinic(REPO_ROOT / "agentclinic.py", "agentclinic_modified")


@pytest.fixture(scope="module")
def upstream(tmp_path_factory):
    if shutil.which("git") is None:
        pytest.skip("git not available")
    src = subprocess.run(["git", "show", f"{UPSTREAM_COMMIT}:agentclinic.py"], cwd=REPO_ROOT,
                         capture_output=True, check=False)
    if src.returncode != 0:
        pytest.skip("upstream commit not available")
    path = tmp_path_factory.mktemp("upstream") / "agentclinic_upstream.py"
    path.write_bytes(src.stdout)
    return load_agentclinic(path, "agentclinic_upstream")


@pytest.mark.parametrize("dataset", ["MedQA", "MedQA_Ext", "NEJM"])
def test_without_flags_output_is_identical_to_upstream(repo_cwd, modified, upstream, dataset):
    expected = run_main(upstream, dataset=dataset)
    actual = run_main(modified, dataset=dataset)
    assert actual == expected
    assert "ClinicRules" not in actual and "Myocardial infarction" in actual


def test_without_flags_clinic_dsl_is_not_needed(repo_cwd, modified, monkeypatch):
    import builtins
    real_import = builtins.__import__

    def guarded(name, *a, **k):
        if name.startswith("clinic_dsl"):
            raise AssertionError("clinic_dsl imported without flags")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", guarded)
    run_main(modified, n=1)


def test_upstream_ends_on_negated_diagnosis_but_parser_does_not(repo_cwd, modified):
    script = ["What brings you in?", "REQUEST TEST: CBC", "Hmm.", "I am not DIAGNOSIS READY yet.", "DIAGNOSIS READY: Myasthenia gravis"]
    plain = run_main(modified, script, n=1)
    parsed = run_main(modified, script, n=1, command_parser=True)
    assert "Myasthenia gravis" not in plain.split("Correct answer")[0]          # upstream stopped at the negation
    assert "DIAGNOSIS READY: Myasthenia gravis" in parsed.split("Correct answer")[0]


def test_rules_change_the_dialogue(repo_cwd, modified):
    out = run_main(modified, n=1, rules_path="clinic_dsl/rules/clinic.crl", command_parser=True)
    assert "ClinicRules: loaded 17 rules" in out
    assert "diagnosis blocked. [Clinic rules] Too early to diagnose" in out     # R12
    assert "test denied. [Clinic rules] That test was already performed" in out  # R13
    assert "ClinicRules flags (scene 0): stemi_pattern [critical]" in out       # R11
    assert out.count("Measurement [") == 1


def test_rules_work_without_the_command_parser(repo_cwd, modified):
    out = run_main(modified, n=1, rules_path="clinic_dsl/rules/clinic.crl")
    assert "test denied" in out and "diagnosis blocked" in out


def test_injected_prompts_reach_the_doctor(repo_cwd, modified):
    llm = ScriptedLLM(SCRIPT, RESULTS)
    modified.query_model = llm
    with contextlib.redirect_stdout(io.StringIO()):
        modified.main(None, None, "llm", "recency", "None", "gpt4", "gpt4", "gpt4", "gpt4", 1, "MedQA", False, 8, None,
                      rules_path="clinic_dsl/rules/clinic.crl", command_parser=True)
    doctor_prompts = [p for who, p in llm.calls if who == "doctor"]
    assert any("Too early to diagnose" in p for p in doctor_prompts)
    assert any("ST elevation: treat this as a time-critical finding" in p for p in doctor_prompts)
    assert any("Only 3 turns remain" in p for p in doctor_prompts)


def test_broken_rule_file_exits_cleanly(repo_cwd, modified, tmp_path):
    bad = tmp_path / "bad.crl"
    bad.write_text('rule a priority 500 on CASE_START when vitals.heart_rate > 100 degC then log "x"; end\n'
                   'rule b priorty 1 on CASE_START then log "y"; end\n', encoding="utf-8")
    with pytest.raises(SystemExit) as info:
        run_main(modified, n=1, rules_path=str(bad))
    assert info.value.code == 2


def test_broken_rule_file_message(repo_cwd, modified, tmp_path, capsys):
    bad = tmp_path / "bad.crl"
    bad.write_text('rule a priority 5 on CASE_START when vitals.heart_rate > 100 degC then log "x"; end\n', encoding="utf-8")
    modified.query_model = ScriptedLLM(SCRIPT)
    with pytest.raises(SystemExit):
        modified.main(None, None, "llm", "None", "None", "gpt4", "gpt4", "gpt4", "gpt4", 1, "MedQA", False, 8, None, rules_path=str(bad))
    out = capsys.readouterr().out
    assert "bad.crl:1:38: semantic error: unit mismatch" in out and "Traceback" not in out
    assert modified.query_model.calls == []  # no LLM call happened


def test_missing_rule_file_exits_cleanly(repo_cwd, modified):
    with pytest.raises(SystemExit) as info:
        run_main(modified, n=1, rules_path="does/not/exist.crl")
    assert info.value.code == 2
