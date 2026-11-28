# Reverse engineering of AgentClinic (upstream commit `b6fbe22`)

All line numbers refer to the **unmodified** upstream `agentclinic.py` (681 lines).
Our later hook adds lines, so see `git show b6fbe22:agentclinic.py` to check them.

## 1. Repository inventory

| Path | Size | Role |
|---|---|---|
| `agentclinic.py` | 681 lines | The whole benchmark: LLM wrapper, scenario loaders, the four agents, the main loop, the CLI |
| `agentclinic_medqa.jsonl` | 107 cases | AgentClinic-MedQA (OSCE JSON per line) |
| `agentclinic_medqa_extended.jsonl` | 215 cases | MedQA-Ext. Its first 107 lines are **identical** to `agentclinic_medqa.jsonl` |
| `agentclinic_nejm.jsonl` | 15 cases | AgentClinic-NEJM (image + free text) |
| `agentclinic_nejm_extended.jsonl` | 120 cases | NEJM-Ext. Contains all 15 NEJM cases, plus a `type` field |
| `agentclinic_mimiciv.jsonl` | **missing** | Referenced at line 288 but not shipped (needs PhysioNet credentialing) -- `--agent_dataset MIMICIV` crashes with `FileNotFoundError` |
| `generate_cases/gen_medqa_tutorial.py` | 107 lines | Uses GPT-4 to turn MedQA vignettes into OSCE JSON (one-shot example prompt) |
| `generate_cases/gen_mimic_tutorial.py` | 211 lines | Builds per-patient dicts from MIMIC-IV CSVs, then asks GPT-4 for OSCE JSON |
| `requirements.txt` | 7 lines | `regex`, `openai==0.28.0` (old ChatCompletion API), `replicate`, `transformers`, `datasets`, `anthropic` |
| `media/AgentClinicPaper.pdf` | 15 pages | The paper (arXiv 2405.07960) |

There are no tests, no packages, no type hints and no docstrings (apart from two `"""Cognitive biases"""` banners).

## 2. Architecture

A single-module, procedural-with-classes design:

* **`query_model(model_str, prompt, system_prompt, ...)`** (l.20-178) -- one big `if/elif` over 10 model names, calling OpenAI (0.28 API), Anthropic or Replicate. Retries 30 times, sleeping 20 s, and **swallows every exception** (l.175), including programming errors.
* **Scenario classes** (l.182-378) -- five near-identical pairs `ScenarioX` + `ScenarioLoaderX`. MedQA/MedQA-Ext/MIMIC share an OSCE schema; NEJM/NEJM-Ext share a question/answers schema. A scenario exposes `patient_information()`, `examiner_information()`, `exam_information()`, `diagnosis_information()`.
* **Agents** -- `PatientAgent` (l.381), `DoctorAgent` (l.455), `MeasurementAgent` (l.533). Each keeps a growing text history `agent_hist`, builds a `system_prompt()` and calls `query_model`.
* **Moderator** -- the function `compare_results` (l.565): asks an LLM "Are these the same?" and expects `yes`/`no`.
* **`main(...)`** (l.570-659) -- loads the dataset, then for each scenario runs up to `total_inferences` turns.
* **CLI** (l.662-681) -- `argparse`.

### 2.1 Class diagram

```mermaid
classDiagram
    class ScenarioMedQA {
        +dict scenario_dict
        +dict tests
        +str diagnosis
        +dict patient_info
        +str examiner_info
        +dict physical_exams
        +patient_information() dict
        +examiner_information() str
        +exam_information() dict
        +diagnosis_information() str
    }
    class ScenarioNEJM {
        +str question
        +str image_url
        +str diagnosis
        +str patient_info
        +str physical_exams
        +patient_information() str
        +examiner_information() str
        +exam_information() str
        +diagnosis_information() str
    }
    class ScenarioLoaderMedQA {
        +list scenarios
        +int num_scenarios
        +sample_scenario()
        +get_scenario(id)
    }
    class ScenarioLoaderNEJM
    class PatientAgent {
        +str agent_hist
        +str backend
        +bias_present
        +generate_bias() str
        +inference_patient(question) str
        +system_prompt() str
        +reset()
        +add_hist(str)
    }
    class DoctorAgent {
        +int infs
        +int MAX_INFS
        +str agent_hist
        +bool img_request
        +generate_bias() str
        +inference_doctor(question, image_requested) str
        +system_prompt() str
        +reset()
    }
    class MeasurementAgent {
        +str agent_hist
        +information
        +inference_measurement(question) str
        +system_prompt() str
        +add_hist(str)
        +reset()
    }
    ScenarioLoaderMedQA "1" o-- "*" ScenarioMedQA
    ScenarioLoaderNEJM "1" o-- "*" ScenarioNEJM
    PatientAgent --> ScenarioMedQA : scenario
    DoctorAgent --> ScenarioMedQA : scenario
    MeasurementAgent --> ScenarioMedQA : scenario
    PatientAgent ..> query_model
    DoctorAgent ..> query_model
    MeasurementAgent ..> query_model
    compare_results ..> query_model
```

(`ScenarioMedQAExtended`, `ScenarioMIMICIVQA` are copies of `ScenarioMedQA`; `ScenarioNEJMExtended` is a copy of `ScenarioNEJM`; each has its own loader. The agents depend only on the duck-typed scenario interface.)

### 2.2 Sequence diagram of one consultation

```mermaid
sequenceDiagram
    participant M as main()
    participant D as DoctorAgent
    participant P as PatientAgent
    participant X as MeasurementAgent
    participant Mod as compare_results (moderator)
    participant L as query_model (LLM)
    M->>M: scenario = loader.get_scenario(id)
    M->>D: DoctorAgent(scenario, bias, max_infs)
    M->>P: PatientAgent(scenario, bias)
    M->>X: MeasurementAgent(scenario)
    loop _inf_id in range(total_inferences)
        M->>M: imgs = "REQUEST IMAGES" in previous doctor_dialogue (NEJM only)
        M->>D: inference_doctor(pi_dialogue, imgs)
        D->>L: history + patient reply, system prompt
        L-->>D: doctor_dialogue
        alt "DIAGNOSIS READY" in doctor_dialogue
            M->>Mod: compare_results(doctor_dialogue, correct)
            Mod->>L: "Are these the same?"
            L-->>Mod: yes / no
            M->>M: update accuracy, break
        else "REQUEST TEST" in doctor_dialogue
            M->>X: inference_measurement(doctor_dialogue)
            X->>L: OSCE exam findings + request
            L-->>X: "RESULTS: ..."
            M->>P: add_hist(results)
        else ordinary question
            M->>P: inference_patient(doctor_dialogue)
            P->>L: symptoms + history
            L-->>P: patient reply
            M->>X: add_hist(reply)
        end
    end
```

### 2.3 Data flow

```
JSONL line --json.loads--> dict --ScenarioX--> four views:
   Patient_Actor              -> PatientAgent system prompt ("symptoms")
   Objective_for_Doctor       -> DoctorAgent system prompt ("presentation")
   Physical_Examination_Findings + Test_Results -> MeasurementAgent system prompt
   Correct_Diagnosis          -> moderator (compare_results)
Dialogue: doctor text -> (substring tests) -> patient or measurement -> back to doctor as pi_dialogue
```

Information hiding between agents is by **which dict is pasted into which prompt** -- the doctor never sees `Correct_Diagnosis` or `Test_Results` directly.

## 3. Role of each agent (code + paper)

| Agent | Code | Knows | Does |
|---|---|---|---|
| Doctor (evaluated) | `DoctorAgent` | objective only (`Objective_for_Doctor`, or "What is the most likely diagnosis?" for NEJM) + image for NEJM | asks questions, emits `REQUEST TEST: x`, `REQUEST IMAGES`, `DIAGNOSIS READY: y`; limited to `MAX_INFS` turns |
| Patient | `PatientAgent` | `Patient_Actor` (demographics, history, symptoms) | answers in 1-3 sentences, must not reveal the diagnosis |
| Measurement | `MeasurementAgent` | physical exam + test results | answers `RESULTS: ...`, or `NORMAL READINGS` if not in data |
| Moderator | `compare_results` | correct diagnosis | judges equivalence (handles abbreviations like "PE") |

**Biases** (paper sec. "Language agent biases", code l.400-432, 476-510): a sentence appended to the system prompt. Cognitive: recency, frequency, false_consensus, confirmation, status_quo (doctor), self_diagnosis (patient). Implicit: gender, race, sexual_orientation, cultural, education, religion, socioeconomic. The paper reports e.g. Mixtral-8x7B doctor accuracy dropping 37% -> 29% under cognitive bias; GPT-4 was more robust (max 4% absolute drop) but patient confidence/compliance dropped a lot under implicit bias.

**Evaluation**: diagnostic accuracy = moderator "yes" / scenarios (printed running percentage at l.643). The paper also found accuracy is best at N=20 turns (25% at N=10, 43% at N=30).

## 4. CLI arguments (l.663-677)

| Flag | Type / default | Notes |
|---|---|---|
| `--openai_api_key` | str | |
| `--replicate_api_key` | str | |
| `--inf_type` | `llm` / `human_doctor` / `human_patient` | human modes use `input()` |
| `--doctor_bias` | str, `'None'` | 12 choices |
| `--patient_bias` | str, `'None'` | 11 choices |
| `--doctor_llm`, `--patient_llm`, `--measurement_llm`, `--moderator_llm` | str, `gpt4` | validated inside `query_model` (l.21) |
| `--agent_dataset` | str, `MedQA` | `MedQA`, `MedQA_Ext`, `NEJM`, `NEJM_Ext`, `MIMICIV` |
| `--doctor_image_request` | **`type=bool`**, False | argparse bug: `--doctor_image_request False` is **True** (`bool("False")`) |
| `--num_scenarios` | int, None (= all) | |
| `--total_inferences` | int, 20 | |
| `--anthropic_api_key` | str | |

## 5. Dataset schemas

### 5.1 MedQA / MedQA-Ext (OSCE)

```
{"OSCE_Examination": {
   "Objective_for_Doctor": str,
   "Patient_Actor": {"Demographics": str, "History": str,
                     "Symptoms": {"Primary_Symptom": str, "Secondary_Symptoms": [str]},
                     "Past_Medical_History": str, "Social_History": str, "Review_of_Systems": str,
                     ["Current_Medications" | "Medications" | "Drug_History" | "Family_History"]},
   "Physical_Examination_Findings": {"Vital_Signs": {...}, "<X>_Examination": {...}, ...},
   "Test_Results": {"<Test_Name>": str | dict, ...},
   "Correct_Diagnosis": str }}
```

Counts (measured by `notes/` analysis): MedQA 107 cases, MedQA-Ext 215, NEJM 15, NEJM-Ext 120. All lines parse as JSON.

### 5.2 NEJM / NEJM-Ext

```
{"image_url": str, "question": str, "patient_info": str (free text),
 "physical_exams": str (free text), "answers": [{"text": str, "correct": bool}],
 ["type": [str]  -- Ext only, e.g. ["CT scan", "hist/path"]]}
```

There are **no structured vitals** in NEJM; only free text. Our `ClinicalContext` therefore exposes demographics (age/sex parsed from text) and leaves vitals as *unknown* for NEJM.

### 5.3 Data-quality issues found (MedQA-Ext, 215 cases)

| Issue | Evidence |
|---|---|
| Synonymous vital keys | `Heart_Rate` (200) vs `Pulse` (10); `Oxygen_Saturation` (28) vs `SO2` (1) vs `Pulse_Oximetry` (1); `Respiratory_Rate` (200) vs `Respirations` (1); `Blood_Pressure` (204) vs `Blood_Pressure_Right_Upper_Extremity` (1) |
| Numbers stored as strings with units | `"135/80 mmHg"`, `"132/79 mm Hg"`, `"98% on room air"`, `"16 breaths/min"`, `"12/min"` |
| Mixed units and order | `"36.6°C (97.9°F)"` vs `"98.5°F (36.9°C)"` vs `"102°F (38.9°C)"`; also the `℃` (U+2103) character in `"36.8℃ (98.2℉)"` and `"37.2 °C"` with a space |
| Qualitative instead of numeric | `"Within normal range"`, `"Normothermic"`, `"Normal for age"`, `"Not provided"`, `"Elevated"`, `"Supported by mechanical ventilation"` |
| Ranges / free text | `"Irregularly irregular rate varying from 88 to 110 bpm"`, `"96/min and regular"` |
| Nested values | `Blood_Pressure = {"Sitting": "130/80 mmHg", "Standing": "110/65 mmHg"}`; `Vision = {"Left_Eye": ...}` |
| Wrong types | `Within_Normal_Limits: true` used as a *key* in Vital_Signs |
| Missing data | 2 cases have no `Vital_Signs`; 1 case has an empty `Symptoms` dict; 1 lacks `Past_Medical_History` |
| Inconsistent test names | `Chest_X-ray` vs `Chest_X-Ray`; `ECG` vs `Electrocardiogram`; `MRI_Brain` vs `Brain_MRI`; `Blood_Test` vs `Blood_Tests` vs `Blood_Work`; `ESR` vs `Erythrocyte_Sedimentation_Rate`; plus catch-alls `Imaging`, `Additional_Tests` |
| Demographics free text | `"35-year-old female"`, `"8-month-old boy"`, `"Newborn, female"`, `"2-day-old male infant"`, `"1100-g (2-lb 7-oz) newborn, 31 weeks' gestation"`, `"23-year-old college student"` (no sex) |
| README out of date | says MedQA has 215 and NEJM 120 cases, but those are the `_extended` files |

## 6. Other defects found while reading (not fixed -- out of scope, but relevant to the viva)

1. `exam_information()` (l.197-200 and copies) **mutates** `self.physical_exams` by inserting `"tests"`; calling it twice is harmless only by luck. (Our `ClinicalContext` deep-copies instead.)
2. `--doctor_image_request` uses `type=bool` (l.674): every non-empty string is `True`.
3. Images are only handled when `dataset == "NEJM"` (l.624); `NEJM_Ext` cases never get their image even though they have `image_url`.
4. `query_model` validates `"_HF"` (l.21) but dispatches on `"HF_"` (l.168), so the README's `HF_mistralai/...` example is rejected immediately with `No model by the name ...`; even if it passed, l.172 raises `"Sorry, fixing TODO :3"`, which the retry loop would swallow 30 times (30 x 20 s = 10 min).
5. `except Exception: time.sleep(timeout); continue` (l.175) hides `KeyError`, `NameError`, etc.
6. The `MIMICIV` loader opens a file that is not in the repository.
7. `inference_doctor` returns the string `"Maximum inferences reached"` as if the doctor had said it.
8. **Encoding bug on Windows**: every loader uses `open("<file>.jsonl", "r")` without `encoding=` (l.208, 248, 288, 328, 368), so on Windows the UTF-8 files are decoded as cp1252: `"38.7°C"` becomes `"38.7Â°C"` and `"36.8℃"` becomes `"36.8â„ƒ"`. The corrupted text is what the agents' prompts contain. Found while running our demo through the real loader; `ClinicalContext` repairs it (`normalize.repair_mojibake`).
9. `re.sub("\s+", ...)` uses an invalid escape in a normal string (DeprecationWarning, SyntaxWarning on 3.12).

## 7. Audit of the existing implicit command language

The doctor's system prompt (l.524) *defines a little language* in English:
`REQUEST TEST: [test]`, `DIAGNOSIS READY: [diagnosis here]`, and (if `img_request`) `REQUEST IMAGES`.
It is "implicit" because there is no grammar, no parser and no error reporting -- it is
recognised by three substring tests:

| Line | Code | Effect |
|---|---|---|
| 626 | `imgs = "REQUEST IMAGES" in doctor_dialogue` | attach image to the **next** doctor call (NEJM + `img_request` only) |
| 639 | `if "DIAGNOSIS READY" in doctor_dialogue:` | **end the case** and send the whole utterance to the moderator |
| 646 | `if "REQUEST TEST" in doctor_dialogue:` | send the whole utterance to the measurement agent |

### Why this is incorrect

1. **False positives.** Any mention of a keyword triggers it, including negations:
   `"I am not DIAGNOSIS READY yet"` ends the consultation and is graded as a diagnosis.
2. **Order dependence.** Line 639 is tested before line 646, so `"Before I say DIAGNOSIS READY I need to REQUEST TEST: ECG"` is treated as a diagnosis, the test is never run.
3. **No argument extraction.** The test name and diagnosis are never isolated; the whole utterance (including chit-chat) is forwarded, and the measurement agent must guess which test was meant. A rule engine cannot, for example, count duplicate tests.
4. **No error handling.** `"DIAGNOSIS READY:"` with no diagnosis or `"REQUEST TEST:"` with no name are accepted silently.
5. **Case sensitivity.** `"diagnosis ready: appendicitis"` is *missed* (false negative) -- the doctor then keeps talking to the patient.
6. **Ambiguity resolved silently.** Two commands in one utterance -> only the first in check order is honoured, without a warning.

### Reproducible evidence

`python notes/audit_substring_commands.py` (output saved in `notes/audit_output.txt`) asserts
that the three expressions are still at lines 626/639/646 and replays them:
10 of 11 utterances are misclassified or lose information. Our `DoctorCommand.g4`
parser (see `clinic_dsl/commands/`) fixes all of them; the tests are in
`clinic_dsl/tests/test_doctor_command.py`.
