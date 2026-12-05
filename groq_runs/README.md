# Live run with a free Groq LLM (branch `groq-demo`)

This branch adds a **free Groq backend** to `agentclinic.py`, so the full simulation
(doctor, patient, measurement and moderator agents) can run with a real LLM.
The main branch `feature/clinic-dsl` is unchanged; its offline mock demo is still the
reproducible evidence used in the report.

## Setup (once)

1. Get a free API key at <https://console.groq.com> → *API Keys*.
2. Create a file called `.env` in the repo root containing one line:
   ```
   GROQ_API_KEY=gsk_your_key_here
   ```
   `.env` is in `.gitignore`, so it is never committed. **Never paste the key into code.**
3. Install the libraries the original `agentclinic.py` imports (it uses the *old* OpenAI API):
   ```bash
   pip install "openai==0.28.1" anthropic replicate transformers
   ```

## Run (1 case, 8 turns, our rules and command parser on)

```bash
python -X utf8 -W ignore::SyntaxWarning agentclinic.py --agent_dataset MedQA --num_scenarios 1 --total_inferences 8 --doctor_llm groq --patient_llm groq --measurement_llm groq --moderator_llm groq --rules clinic_dsl/rules/clinic.crl --command_parser
```

- `-X utf8` is needed on Windows (the model outputs characters the default console encoding cannot print).
- `groq` uses `openai/gpt-oss-120b`; pick another model with `groq:<model-id>`, e.g. `--doctor_llm groq:qwen/qwen3.8-27b`.
- Every rule action is printed live as `[ClinicRules] EVENT turn N: rule 'name' ... -> action: message`.
- Keep `--num_scenarios` small: each case makes about 20 API calls and the free tier is rate-limited
  (failed calls are printed as `[groq] call failed, retrying ...` and retried automatically).

## Recorded result

[`live_run_medqa_case0.txt`](live_run_medqa_case0.txt): MedQA case 0 (myasthenia gravis).
`turn_limit_warning` fired at turn 5 and injected *"Only 3 turns remain ..."* into the doctor's prompt;
the doctor then ordered an acetylcholine-receptor antibody test and diagnosed **myasthenia gravis (correct)**.
LLM output is random, so a rerun will produce a different conversation.
