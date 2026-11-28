# Substring detection (upstream) vs DoctorCommand.g4

| Utterance | Upstream (`in` checks) | DoctorCommand parser | Extracted argument |
|---|---|---|---|
| `I am not DIAGNOSIS READY yet, tell me more about the pain.` | diagnosis | question | - |
| `Before I say DIAGNOSIS READY I need to REQUEST TEST: ECG` | diagnosis | question | - |
| `Should I REQUEST TEST: Chest_X-Ray? No, first: when did it start?` | request_test | question | - |
| `I will not REQUEST IMAGES for now.` | question | question | - |
| `diagnosis ready: Acute appendicitis` | question | diagnosis | Acute appendicitis |
| `DIAGNOSIS READY:` | diagnosis | invalid | - |
| `REQUEST TEST:` | request_test | invalid | - |
| `REQUEST TEST: ECG. DIAGNOSIS READY: Myocardial infarction` | diagnosis | invalid | Myocardial infarction |
| `REQUEST TEST: Electrocardiogram` | request_test | request_test | Electrocardiogram |
| `DIAGNOSIS READY: Pulmonary embolism` | diagnosis | diagnosis | Pulmonary embolism |
| `How long have you had the cough?` | question | question | - |

The parser's decision matches the correct behaviour column of notes/audit_output.txt for 11/11 utterances.
