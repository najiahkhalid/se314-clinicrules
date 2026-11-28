# CASE_START rules over every case

Cases per dataset: MedQA = 107, MedQA_Ext = 215, NEJM = 15, NEJM_Ext = 120, MIMICIV = file not distributed

Note: MedQA is the first 107 cases of MedQA_Ext and NEJM is contained in NEJM_Ext, so counts overlap.
Rule `doctor_bias_mitigation` needs `--doctor_bias`; it is run without bias here (see the dialogue demo).

| Rule | Priority | MedQA | MedQA_Ext | NEJM | NEJM_Ext | Example case IDs (MedQA_Ext) |
|---|---|---|---|---|---|---|
| febrile_young_infant | 100 | 0 | 0 | 0 | 0 | - |
| hypoxaemia | 95 | 2 | 3 | 0 | 0 | 77, 96, 138 |
| adult_hypotension | 95 | 2 | 9 | 0 | 0 | 18, 93, 113, 138, 152 |
| sirs_screen | 90 | 5 | 21 | 0 | 0 | 9, 42, 58, 77, 83 |
| qsofa_positive | 85 | 4 | 10 | 0 | 0 | 51, 66, 75, 80, 118 |
| hypertensive_crisis | 80 | 0 | 1 | 0 | 0 | 214 |
| hyperpyrexia | 75 | 0 | 3 | 0 | 0 | 144, 179, 205 |
| chest_pain_needs_ecg | 70 | 2 | 8 | 0 | 3 | 77, 93, 136, 155, 156 |
| adult_tachycardia | 60 | 8 | 25 | 0 | 0 | 9, 12, 18, 49, 58 |
| doctor_bias_mitigation | 40 | 0 | 0 | 0 | 0 | - |
