# G5R — fixed final read of the frozen G4R candidates, with the missing reporting added

Verification against the 16 registered EXP-016 outputs: **허용오차 내 수치 재현 PASS (numerical reproduction within tolerance)** (16/16 files, 7,726,128 cells, 0 unmatched rows). Independent recomputation audit: **PASS**.

Registered G4 verdict REJECT and the original G3 B submission fallback are unchanged. G5R is a fixed characterization: nothing was fit, tuned, re-thresholded or selected after the G4R freeze.

## Retrospective real read, n=4 (one abnormal recording: 21 bursts; 127 normal bursts)

Seed range shown as min–max; it is seed variability, not uncertainty about new failures (E8). B-G3 is the original G3 B (fit 0–351); B-MATCHED is refit on 0–219 like the networks.

| mode | budget | seeds | TP_mean | TP_min | TP_max | FP_mean | FP_min | FP_max | recall_mean | precision_mean | F1_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B-G3 | 1/120 | 1 | 18 | 18 | 18 | 0 | 0 | 0 | 0.857143 | 1 | 0.923077 |
| B-G3 | 6/120 | 1 | 18 | 18 | 18 | 0 | 0 | 0 | 0.857143 | 1 | 0.923077 |
| B-MATCHED | 1/120 | 1 | 17 | 17 | 17 | 0 | 0 | 0 | 0.809524 | 1 | 0.894737 |
| B-MATCHED | 6/120 | 1 | 18 | 18 | 18 | 0 | 0 | 0 | 0.857143 | 1 | 0.923077 |
| SYN-HCAP | 1/120 | 3 | 15.3333 | 14 | 16 | 0.666667 | 0 | 2 | 0.730159 | 0.958333 | 0.828829 |
| SYN-HCAP | 6/120 | 3 | 17 | 17 | 17 | 0.666667 | 0 | 2 | 0.809524 | 0.964912 | 0.879825 |
| SYN-HINF | 1/120 | 3 | 16.3333 | 16 | 17 | 0.666667 | 0 | 2 | 0.777778 | 0.964912 | 0.85991 |
| SYN-HINF | 6/120 | 3 | 18 | 17 | 19 | 0.666667 | 0 | 2 | 0.857143 | 0.964912 | 0.907692 |
| SYN-HMORE | 1/120 | 3 | 16 | 14 | 18 | 0.333333 | 0 | 1 | 0.761905 | 0.977778 | 0.85524 |
| SYN-HMORE | 6/120 | 3 | 17.6667 | 17 | 19 | 1.33333 | 0 | 2 | 0.84127 | 0.933166 | 0.883166 |
| SYN-HSEQ | 1/120 | 3 | 16 | 16 | 16 | 0.666667 | 0 | 2 | 0.761905 | 0.962963 | 0.850081 |
| SYN-HSEQ | 6/120 | 3 | 17.6667 | 17 | 18 | 1.66667 | 1 | 2 | 0.84127 | 0.914035 | 0.876016 |
| SYN-OCE | 1/120 | 3 | 16 | 15 | 17 | 0.333333 | 0 | 1 | 0.761905 | 0.979167 | 0.856804 |
| SYN-OCE | 6/120 | 3 | 17 | 16 | 18 | 0.666667 | 0 | 1 | 0.809524 | 0.961874 | 0.878992 |
| SYN-OVCE | 1/120 | 3 | 15 | 14 | 16 | 0.666667 | 0 | 2 | 0.714286 | 0.958333 | 0.818318 |
| SYN-OVCE | 6/120 | 3 | 16.6667 | 16 | 17 | 1 | 0 | 2 | 0.793651 | 0.945304 | 0.862281 |

Per-block detections (A/B/C, k/7), precision/recall, AUROC/AUPRC and per-seed rows: `analysis/retrospective_headline.csv`, `analysis/threshold_free.csv`.

## Normal false alarms in the low-amplitude regime R_LOW (88 of 127 normal test bursts)

Exploratory slice table (E7): events/exposure inside vs outside the slice.

| detector | budget | events | exposure | rate | events_outside | exposure_outside | rate_outside |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B-G3.s0 | 1/120 | 0 | 88 | 0 | 0 | 39 | 0 |
| B-G3.s0 | 6/120 | 0 | 88 | 0 | 0 | 39 | 0 |
| B-MATCHED.s0 | 1/120 | 0 | 88 | 0 | 0 | 39 | 0 |
| B-MATCHED.s0 | 6/120 | 0 | 88 | 0 | 0 | 39 | 0 |
| SYN-HCAP.s0 | 1/120 | 0 | 88 | 0 | 2 | 39 | 0.0512821 |
| SYN-HCAP.s0 | 6/120 | 0 | 88 | 0 | 2 | 39 | 0.0512821 |
| SYN-HSEQ.s0 | 1/120 | 0 | 88 | 0 | 2 | 39 | 0.0512821 |
| SYN-HSEQ.s0 | 6/120 | 0 | 88 | 0 | 2 | 39 | 0.0512821 |

All proxies (regime, load proxy, burst length; misses by rotation block and length) and the two-proxy grid: `analysis/condition_slices.csv`, `analysis/interaction_grid.csv`.

## Operating points

31 of 124 fixed threshold vectors have a zero cap (locked nominal 1/120 → 0/60); 31 are degenerate (all thresholds at the fit-block maximum, or zero alarms with a positive cap); 0 do not use their full cap. Comparisons across such rows are not at a matched achieved rate (E6). Details: `analysis/operating_points.csv`.

## Probability quality on the real blocks (uncalibrated synthetic-objective sigmoids)

| mode | Brier_mean_over_seeds | Brier_sd |
| --- | --- | --- |
| SYN-HCAP | 0.0879105 | 0.00115288 |
| SYN-HFAIL | 0.0903303 | 0.000695457 |
| SYN-HINF | 0.0871982 | 0.00120594 |
| SYN-HMORE | 0.0880527 | 0.00119708 |
| SYN-HOFF | 0.1616 | 0.00523574 |
| SYN-HSEQ | 0.0873224 | 0.00174348 |
| SYN-HSHUFF | 0.0879062 | 0.00104451 |
| SYN-OCE | 0.185112 | 0.0147666 |
| SYN-OLFF | 0.77592 | 0.0503479 |
| SYN-OVCE | 0.185112 | 0.0147666 |

Reliability bins with counts: `analysis/reliability_real.csv`. These outputs estimate a synthetic training objective; the real blocks were already consumed. No probability claim for R2 rests on them.

## Locked synthetic (budget 6/120 → 3/60), n=4

| mode | cell | severity | alarm_rate_seed_mean | alarm_rate_seed_min | alarm_rate_seed_max | meaning |
| --- | --- | --- | --- | --- | --- | --- |
| B-MATCHED | P01 current shift onset1 | 0.25 | 0.0932203 | 0.0932203 | 0.0932203 | parent-mean detection rate at n=4 |
| B-MATCHED | P01 current shift onset1 | 0.5 | 0.0932203 | 0.0932203 | 0.0932203 | parent-mean detection rate at n=4 |
| B-MATCHED | P01 current shift onset1 | 1 | 0.110169 | 0.110169 | 0.110169 | parent-mean detection rate at n=4 |
| B-MATCHED | P01 current shift onset1 | 2 | 0.322034 | 0.322034 | 0.322034 | parent-mean detection rate at n=4 |
| SYN-HCAP | P01 current shift onset1 | 0.25 | 0.135593 | 0.110169 | 0.186441 | parent-mean detection rate at n=4 |
| SYN-HCAP | P01 current shift onset1 | 0.5 | 0.220339 | 0.169492 | 0.29661 | parent-mean detection rate at n=4 |
| SYN-HCAP | P01 current shift onset1 | 1 | 0.420904 | 0.355932 | 0.466102 | parent-mean detection rate at n=4 |
| SYN-HCAP | P01 current shift onset1 | 2 | 0.714689 | 0.686441 | 0.762712 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P01 current shift onset1 | 0.25 | 0.166667 | 0.0762712 | 0.29661 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P01 current shift onset1 | 0.5 | 0.254237 | 0.161017 | 0.40678 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P01 current shift onset1 | 1 | 0.454802 | 0.398305 | 0.533898 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P01 current shift onset1 | 2 | 0.734463 | 0.677966 | 0.805085 | parent-mean detection rate at n=4 |
| B-MATCHED | P02 vibration-1 shift onset1 | 0.25 | 0.101695 | 0.101695 | 0.101695 | parent-mean detection rate at n=4 |
| B-MATCHED | P02 vibration-1 shift onset1 | 0.5 | 0.101695 | 0.101695 | 0.101695 | parent-mean detection rate at n=4 |
| B-MATCHED | P02 vibration-1 shift onset1 | 1 | 0.110169 | 0.110169 | 0.110169 | parent-mean detection rate at n=4 |
| B-MATCHED | P02 vibration-1 shift onset1 | 2 | 0.118644 | 0.118644 | 0.118644 | parent-mean detection rate at n=4 |
| SYN-HCAP | P02 vibration-1 shift onset1 | 0.25 | 0.121469 | 0.059322 | 0.220339 | parent-mean detection rate at n=4 |
| SYN-HCAP | P02 vibration-1 shift onset1 | 0.5 | 0.141243 | 0.101695 | 0.211864 | parent-mean detection rate at n=4 |
| SYN-HCAP | P02 vibration-1 shift onset1 | 1 | 0.200565 | 0.135593 | 0.29661 | parent-mean detection rate at n=4 |
| SYN-HCAP | P02 vibration-1 shift onset1 | 2 | 0.474576 | 0.40678 | 0.567797 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P02 vibration-1 shift onset1 | 0.25 | 0.158192 | 0.059322 | 0.313559 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P02 vibration-1 shift onset1 | 0.5 | 0.19209 | 0.110169 | 0.330508 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P02 vibration-1 shift onset1 | 1 | 0.225989 | 0.152542 | 0.355932 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P02 vibration-1 shift onset1 | 2 | 0.519774 | 0.389831 | 0.644068 | parent-mean detection rate at n=4 |
| B-MATCHED | P04 held-family AI0 sample3 | 0.25 | 0.101695 | 0.101695 | 0.101695 | parent-mean detection rate at n=4 |
| B-MATCHED | P04 held-family AI0 sample3 | 0.5 | 0.0932203 | 0.0932203 | 0.0932203 | parent-mean detection rate at n=4 |
| B-MATCHED | P04 held-family AI0 sample3 | 1 | 0.0932203 | 0.0932203 | 0.0932203 | parent-mean detection rate at n=4 |
| B-MATCHED | P04 held-family AI0 sample3 | 2 | 0.110169 | 0.110169 | 0.110169 | parent-mean detection rate at n=4 |
| SYN-HCAP | P04 held-family AI0 sample3 | 0.25 | 0.135593 | 0.0762712 | 0.220339 | parent-mean detection rate at n=4 |
| SYN-HCAP | P04 held-family AI0 sample3 | 0.5 | 0.132768 | 0.0762712 | 0.220339 | parent-mean detection rate at n=4 |
| SYN-HCAP | P04 held-family AI0 sample3 | 1 | 0.138418 | 0.0677966 | 0.228814 | parent-mean detection rate at n=4 |
| SYN-HCAP | P04 held-family AI0 sample3 | 2 | 0.135593 | 0.0847458 | 0.186441 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P04 held-family AI0 sample3 | 0.25 | 0.138418 | 0.0423729 | 0.279661 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P04 held-family AI0 sample3 | 0.5 | 0.146893 | 0.0423729 | 0.29661 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P04 held-family AI0 sample3 | 1 | 0.163842 | 0.0677966 | 0.305085 | parent-mean detection rate at n=4 |
| SYN-HSEQ | P04 held-family AI0 sample3 | 2 | 0.169492 | 0.0847458 | 0.29661 | parent-mean detection rate at n=4 |
| B-MATCHED | P03 gain corruption (assumed normal) | 0.02 | 0.101695 | 0.101695 | 0.101695 | false alarm rate |
| SYN-HCAP | P03 gain corruption (assumed normal) | 0.02 | 0.135593 | 0.0677966 | 0.237288 | false alarm rate |
| SYN-HSEQ | P03 gain corruption (assumed normal) | 0.02 | 0.158192 | 0.0508475 | 0.305085 | false alarm rate |
| B-MATCHED | locked actual normals | 0 | 0.1 | 0.1 | 0.1 | false alarm rate |
| SYN-HCAP | locked actual normals | 0 | 0.127778 | 0.0833333 | 0.2 | false alarm rate |
| SYN-HSEQ | locked actual normals | 0 | 0.144444 | 0.05 | 0.283333 | false alarm rate |

## What G5R changed relative to the registered G5, and what it leaves open

- Added (rules/EVALUATION.md): per-block k/7 (E2); precision, recall, class ratio, AUROC/AUPRC, CPU time per decision (E4); per-regime and per-proxy false alarms and misses with in/out exposure (E1, E7, E11); a two-proxy grid (E11); operating-point degeneracy and matched-rate flags (E6, E9); real-block reliability with bin counts (E4/E5); seed-disagreement counts (E1/E8); the submission model G3 B in the same tables.
- Automated: the independent recomputation audit now runs inside the Run-All instead of as a separate step.
- Left open for the team (protocol changes, not made here): the A005 gap where an n2/n3 alarm coexists with an undefined n4 probability (`final/normal_probability_coverage.csv`); a real-label probability calibration layer for the networks (§E5 is frozen); the zero-cap locked operating point.
- Limits unchanged: one already-consumed abnormal recording with a date/acquisition confound; synthetic positives are hypotheses; n2/n3/n4 are 0.1/0.2/0.3 s of burst observation, not physical lead time.
