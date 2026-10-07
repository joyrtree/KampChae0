# G6 gate package — freeze and submit (prepared 2026-10-07, awaiting team APPROVE / REVISE / BLOCK)

What: assemble the final report and the submission ZIP for the frozen G3 B (presented as PACE); rubric R1–R6, T1, Z1. Excludes any new model, threshold, feature or calibration change.

## Compliance checklist (proposed status; the team sets the final status)

| ID | Requirement | Proposed status | Evidence |
|---|---|---|---|
| R1 | Data understanding & validation strategy | MET | Report ch. 1 (tables 1-1–1-6); `research/data_contract_v1.md`; `results/g1/` |
| R2a | Anomaly-probability model with defined target and calibration check | MET (limit stated: ~7 positives per fold; 14 rows without probability) | Report 2.1, 6.4; `results/g3/exp003b_*`; `results/exp022/run1/ablation_brier.csv` |
| R2b | ≥2 models incl. baseline, same protocol, F1 with counts/unit | MET | Report table 2-1 (7 arms, TP/21, FP/381) |
| R2c | Final-model selection rationale (F1 + delay + false alarms) | MET | Report 2.7; `research/DECISIONS.md` 2026-09-30 |
| R3 | Influencing variables, interactions, FN/FP conditions with exposure | MET | Report ch. 3; `results/g3/exp010_*`, `exp011_*` |
| R4 | Field use | MET (the "stop on consecutive alarms" rule is an unmeasured proposal, labelled as such) | Report ch. 4 |
| R5 | Differentiated method mapped to a named category, with ablation | MET | Report ch. 5 + table 2-4; EXP-022 (`research/experiments/EXP-022/`) |
| R6 | Run-All reproduces preprocessing → training → inference → results | MET (headless nbconvert; GUI Restart & Run All not demonstrated) | `verification/FRESH_RUN.md` |
| T1 | Early detection and normal-change false alarms reported | MET | Report 2.3, 2.6, 3.4, 4.2 |
| Z1 | ZIP: code, env file, training data, README, test prediction file | MET | `submission/KAMP_PACE_submission.zip` |

## Open items for the team

1. Team name: the report byline is the placeholder `[팀명 기입]`.
2. Test data: no separate test file was supplied. `test_predictions.csv` covers our held-out split (normal 472–598 × 3 folds + 21 abnormal bursts in rotation blocks). If the organizer supplies a test file, it would need a new inference cell.
3. Report format: delivered as PDF, DOCX and Markdown. Confirm whether the official notice requires HWP or a template.
4. A005 and the other 13 rows without a probability are left blank (§E5 not redefined).
5. Environment: verified on Python 3.11.17; the env files pin 3.11.15.
6. `kampye-b-next` was merged into `kampye` (design-md option A) before an explicit team A/B answer.
7. The EXP-022 ablation is a separate one-line command, not a Run-All cell.
