# Dialogue rules exercised by the scripted consultations

| Rule | Event | Fired in scenario |
|---|---|---|
| runaway_hard_stop | DOCTOR_TURN | B |
| duplicate_test | DOCTOR_TURN | A |
| test_budget | DOCTOR_TURN | B |
| turn_limit_warning | DOCTOR_TURN | A, C |
| no_premature_diagnosis | DIAGNOSIS | A |
| chest_pain_ecg_before_diagnosis | DIAGNOSIS | A |
| stemi_pattern | TEST_RESULT | B |

CASE_START rule doctor_bias_mitigation fired in scenario C: True
