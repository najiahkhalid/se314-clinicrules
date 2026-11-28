# Line counts: 17 rules in ClinicRules vs plain Python

Counted by `clinic_dsl/demo/run_demo.py` (code lines = non-blank, non-comment; Python docstrings excluded).

| Artefact | Total lines | Code lines |
|---|---|---|
| `clinic_dsl/rules/clinic.crl` (17 rules) | 174 | 94 |
| `comparison/plain_python_rules.py` (same 17 rules) | 148 | 95 |
| DSL infrastructure written by us (`clinic_dsl/**/*.py`, excl. tests, demo, generated) | - | 1452 |
| Grammars (`*.g4`, code lines) | - | 193 |
| ANTLR-generated parser code | 3284 | - |

| Size of the 17 rules | ClinicRules | Plain Python |
|---|---|---|
| Code lines | 94 | 95 (of which 69 in the four rule functions, 26 helpers/imports) |
| Non-whitespace characters | 3522 | 4666 |

**Honest reading.** In *lines* the two versions are about the same size: our rule layout puts `then` and `end` on their own lines, and the Python baseline reuses our ClinicalContext, so it does not have to parse the data itself. The DSL's advantages are not line count but: (1) every rule is checked before it runs (unknown fields, units, test names, priorities); the Python version fails silently or at runtime; (2) ordering, `once`, stop-skipping and unit conversion are done by the engine, while in Python they are hand-coded in each place (e.g. `104 degF` had to be converted by hand, and a new rule must be inserted at the right position in the right function); (3) a clinician can read and change a rule without reading Python.

The upfront cost is the infrastructure row: it only pays off when rules are added or changed often.
