# G4/G5 source-backed sequential study — completed execution

Original registered G4 verdict: **REJECT**. The later normal-loss preference is post-observation. The submission fallback remains original G3 B. G5 is a fixed-candidate characterization, not a new selection round.

Actual-normal loss: seed mean/sample SD; common finite causal-prefix cases for BCE/Brier, all parents for alarms. Synthetic-objective sigmoids are not calibrated field-health probabilities.

| scope | mode | normal_BCE_mean | normal_BCE_sd | alarms_mean | loss_parents | all_normal_parents |
| --- | --- | --- | --- | --- | --- | --- |
| forward | SYN-HCAP | 0.730789 | 0.0299065 | 20 | 167 | 176 |
| forward | SYN-HINF | 0.685066 | 0.0312581 | 21.6667 | 167 | 176 |
| forward | SYN-HMORE | 0.595731 | 0.0329498 | 21.3333 | 167 | 176 |
| forward | SYN-HSEQ | 0.66804 | 0.0297825 | 21.3333 | 167 | 176 |
| locked | SYN-HCAP | 0.537132 | 0.0451192 | 2.66667 | 59 | 60 |
| locked | SYN-HINF | 0.504064 | 0.0409202 | 3.33333 | 59 | 60 |
| locked | SYN-HMORE | 0.477091 | 0.0293946 | 3.33333 | 59 | 60 |
| locked | SYN-HSEQ | 0.492219 | 0.0401485 | 3.33333 | 59 | 60 |
| primary | SYN-HCAP | 0.528007 | 0.0225985 | 3.66667 | 59 | 66 |
| primary | SYN-HINF | 0.497356 | 0.0218709 | 3.66667 | 59 | 66 |
| primary | SYN-HMORE | 0.472775 | 0.0145695 | 3 | 59 | 66 |
| primary | SYN-HSEQ | 0.48676 | 0.0217071 | 3.66667 | 59 | 66 |
| retrospective | SYN-HCAP | 0.332762 | 0.010689 | 0.666667 | 125 | 127 |
| retrospective | SYN-HINF | 0.330528 | 0.0133616 | 0.666667 | 125 | 127 |
| retrospective | SYN-HMORE | 0.33118 | 0.0115856 | 0.333333 | 125 | 127 |
| retrospective | SYN-HSEQ | 0.330205 | 0.012933 | 0.666667 | 125 | 127 |
| reverse | SYN-HCAP | 0.665459 | 0.00563954 | 18.3333 | 167 | 176 |
| reverse | SYN-HINF | 0.625007 | 0.0196499 | 18 | 167 | 176 |
| reverse | SYN-HMORE | 0.559437 | 0.042647 | 18.6667 | 167 | 176 |
| reverse | SYN-HSEQ | 0.611393 | 0.023808 | 16.3333 | 167 | 176 |

Retrospective n4 metrics: one abnormal recording, 21 bursts; normal exposure is 127 bursts. Matched B uses the new 0–219 fit subset and is distinct from original G3 B.

| mode | budget | TP_mean | FP_mean | FN_mean | F1_mean | F1_sd |
| --- | --- | --- | --- | --- | --- | --- |
| B-MATCHED | 1 | 17 | 0 | 4 | 0.894737 |  |
| B-MATCHED | 6 | 18 | 0 | 3 | 0.923077 |  |
| SYN-HCAP | 1 | 15.3333 | 0.666667 | 5.66667 | 0.828829 | 0.0624162 |
| SYN-HCAP | 6 | 17 | 0.666667 | 4 | 0.879825 | 0.0258288 |
| SYN-HFAIL | 1 | 15.3333 | 0.666667 | 5.66667 | 0.829224 | 0.0378632 |
| SYN-HFAIL | 6 | 17 | 1 | 4 | 0.872914 | 0.0377983 |
| SYN-HINF | 1 | 16.3333 | 0.666667 | 4.66667 | 0.85991 | 0.00858223 |
| SYN-HINF | 6 | 18 | 0.666667 | 3 | 0.907692 | 0.0517447 |
| SYN-HMORE | 1 | 16 | 0.333333 | 5 | 0.85524 | 0.0731262 |
| SYN-HMORE | 6 | 17.6667 | 1.33333 | 3.33333 | 0.883166 | 0.0291569 |
| SYN-HOFF | 1 | 14.6667 | 0.666667 | 6.33333 | 0.807808 | 0.0442115 |
| SYN-HOFF | 6 | 16.6667 | 0.666667 | 4.33333 | 0.869867 | 0.0227841 |
| SYN-HSEQ | 1 | 16 | 0.666667 | 5 | 0.850081 | 0.0256067 |
| SYN-HSEQ | 6 | 17.6667 | 1.66667 | 3.33333 | 0.876016 | 0.0250619 |
| SYN-HSHUFF | 1 | 15 | 0.666667 | 6 | 0.818318 | 0.0555961 |
| SYN-HSHUFF | 6 | 17.3333 | 0.666667 | 3.66667 | 0.889271 | 0.0368438 |
| SYN-OCE | 1 | 16 | 0.333333 | 5 | 0.856804 | 0.0425397 |
| SYN-OCE | 6 | 17 | 0.666667 | 4 | 0.878992 | 0.0409629 |
| SYN-OLFF | 1 | 4.33333 | 1.66667 | 16.6667 | 0.314766 | 0.16457 |
| SYN-OLFF | 6 | 6 | 9.33333 | 15 | 0.339569 | 0.176647 |
| SYN-OVCE | 1 | 15 | 0.666667 | 6 | 0.818318 | 0.0555961 |
| SYN-OVCE | 6 | 16.6667 | 1 | 4.33333 | 0.862281 | 0.0283837 |

BCE reductions do not establish fewer thresholded alarms or unique failure-teacher utility. Compare HSEQ to HINF, HCAP, shuffled targeting and the extra-normal HMORE rival; preserve all failures in acceptance_checks.csv. Normal-only risk is a local guidance objective. Weak/held-family safeguards and both chronological directions remain separate checks.

An earlier n2/n3 alarm can coexist with an undefined n4 probability. All such alarms remain in the full-policy denominator; normal_probability_coverage.csv records them explicitly. Finite-cohort loss does not close the original probability-coverage issue or certify the probability-model rubric row. Matched B is a score-only diagnostic here.

All 34 preserved rounded chronological observations agree with the rerun: True. This is numerical summary agreement, not byte recovery of lost models.

First n2/n3/n4 alarms occur after 0.1/0.2/0.3 seconds of burst observation; actual physical failure onset is unavailable. Synthetic positives implement hypotheses, not validated physical faults. Signal change is necessary for observability and does not prove detectability. Supplied-real evaluation was already consumed during prior design and remains retrospective/date-confounded. Three fitted prefix heads form one sequential policy; the final H* heads have no teacher in inference. Only the declared original source functions are reused, not three complete published models.

Reproduction: notebooks/G4_G5_RUN_ALL.ipynb; configs/paper_sources.json; requirements_g4_g5.txt. Independent audit and next-step proposal are separate artifacts. Execution is not human gate acceptance.
