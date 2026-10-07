# EXP-022 — report (PACE module ablation on the frozen G3 B)

Card: `card.md`, committed before any result at `f6bef68`. Module: `src/kamp/exp022_pace_ablation.py`. Outputs: `results/exp022/run1/` (run2 byte-identical, 7/7 files, `results/exp022/determinism.json`). Report/evaluation work on the frozen model: G3 B is unchanged and stays the submission model. Not a gate decision.

## Run record
- Command: `PYTHONPATH=src python -m kamp.exp022_pace_ablation --out results/exp022/run1` (and `--out results/exp022/run2`).
- Environment: Python 3.11.17, numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1 (the `requirements.txt` pins; Python patch level differs from the pinned 3.11.15). CPU only.
- Runtime: about 4 s per run.
- Reused unchanged: `ModelB`, `policy_alarm`, `fit_policy`, `fit_policy_amended`, `build_v_n`, `canonicalize`, `assign_bursts`, `drop_exact_duplicate_rows`, `WITHIN_DAY`, the §E5 Platt settings (lbfgs, C = 1e6, calibration = 120 validation normals + fold calibration block).

## Stop rule — PASS `[VERIFIED]`
PACE-FULL reproduces the frozen G3 B numbers: TP 18 / FP 0 at both budgets, F1 0.9231, Brier 0.008432, first alarms 12/4/2 at n = 2/3/4, within-day forward 8 and 22, backward 2 and 5 of 176 (`run1/verification.json`, 13/13 checks).

## Results `[VERIFIED]` (`run1/ablation_summary.csv`)
Unit: burst. Abnormal = one recording, 21 bursts (k/21). Normal test = 3 folds × 127 = 381 decisions. Within-day = report alarms / 176 normal bursts of one day (development). Latency = median first-alarm time of detected bursts. Brier = mean of 3 folds, report bursts evaluable at the decision score (131–132 for prefix rows, 133 for whole-burst rows).

| Detector | Module OFF | TP/21 (1/120 · 6/120) | FP/381 | F1 | Latency median (s) | Within-day fwd /176 | Within-day bwd /176 | Brier |
|---|---|---|---|---|---|---|---|---|
| PACE-FULL | none | 18 · 18 | 0 · 0 | 0.9231 · 0.9231 | 0.1 · 0.1 | 8 · 22 | 2 · 5 | 0.0084 |
| ABL-RAW | M1 canonicalization | 18 · 18 | 0 · 0 | 0.9231 · 0.9231 | 0.1 · 0.1 | 8 · 24 | 3 · 5 | 0.0083 |
| ABL-WHOLE | M2 prefix (whole burst, one end check) | 20 · 21 | 3 · 9 | 0.9091 · 0.8235 | 2.85 · 2.7 | 1 · 5 | 7 · 13 | 0.0061 |
| ABL-N4ONLY | M3 sequence (single check at 0.3 s) | 17 · 18 | 0 · 0 | 0.8947 · 0.9231 | 0.3 · 0.3 | 6 · 9 | 2 · 3 | 0.0084 |
| ABL-INDEP | M3 joint budget | 18 · 19 | 0 · 6 | 0.9231 · 0.8261 | 0.1 · 0.1 | 8 · 29 | 2 · 10 | 0.0084 |
| ABL-SHAREDQ | M3 amended rule | 18 · 18 | 0 · 0 | 0.9231 · 0.9231 | 0.1 · 0.1 | 8 · 16 | 2 · 2 | 0.0084 |
| ABL-CHI2 | M4 calibration | 18 · 18 | 0 · 0 | 0.9231 · 0.9231 | 0.1 · 0.1 | 8 · 22 | 2 · 5 | 0.0906 |
| PLAIN-MD | M1 + M2 + M3 + M4 | 20 · 21 | 3 · 9 | 0.9091 · 0.8235 | 2.85 · 2.7 | 1 · 5 | 7 · 13 | 0.0929 |
| ABL-INV | scoring core: pinv → inv | 18 · 18 | 0 · 3 | 0.9231 · 0.8571 | 0.2 · 0.2 | 9 · 12 | 4 · 5 | 0.0084 |

Validation policy alarms used (/120, budget 1 · 6): PACE-FULL 1 · 6; ABL-INDEP **3 · 13** (budget exceeded 3.0× and 2.2×); ABL-SHAREDQ **0** · 6 (degenerate at 1/120); all other rows 1 · 6.

## Readings under the card's rule
- **M1 canonicalization — no measured performance effect.** Detection, F1 and Brier are equal within 0.0002; within-day alarms differ by one or two bursts in opposite directions (backward 1/120 3 vs 2, forward 6/120 24 vs 22). Its job is leakage removal (G1: a single sample identified the file with 100% accuracy before canonicalization); this ablation shows the removal costs nothing measurable.
- **M2 causal prefix — trade-off: decision 28× earlier and zero test false alarms, at the cost of two to three detections.** Without it (conventional whole-burst Mahalanobis) the median decision moves from 0.1 s to 2.85 s / 2.7 s, test false alarms rise from 0 to 3 / 9 of 381, and F1 falls from 0.9231 to 0.9091 / 0.8235. Waiting for the whole burst detects 20 / 21 bursts (including 3, 8, 18, which no prefix model catches within 0.3 s) and gives a lower Brier (0.0061; fold 3 is perfectly separated so its Platt fold Brier is 0.0). Within-day alarms are lower forward (1 / 5 vs 8 / 22) and higher backward (7 / 13 vs 2 / 5).
- **M3 sequence — trade-off: earliness and short-burst coverage vs within-day alarms.** A single check at 0.3 s moves every alarm from 0.1–0.3 s to 0.3 s (0 alarms at 0.1 s instead of 12) and misses abnormal burst 5, which is only 3 samples long and is caught by PACE at 0.1 s (1/120: 17 vs 18). It raises fewer within-day alarms (forward 6 / 9 vs 8 / 22, backward 2 / 3 vs 2 / 5).
- **M3 joint budget — contributes (false-alarm control).** With each check given the full budget, the policy exceeds its validation budget at both budgets (3/120 and 13/120), and at 6/120 test false alarms rise 0 → 6, F1 falls 0.9231 → 0.8261, within-day alarms rise 22 → 29 and 5 → 10.
- **M3 amended rule — trade-off.** The historical shared-q rule is degenerate at 1/120 (uses 0 of its 1 validation alarm); detection is the same. At 6/120 it raises fewer within-day alarms (16 vs 22, 2 vs 5) because its thresholds sit higher. The amended rule's contribution is a non-degenerate operating point that spends exactly the stated budget.
- **M4 calibration — contributes (probability accuracy).** The textbook chi-square probability of the same score has Brier 0.0906 vs 0.0084 (10.7× higher). Detection is identical by construction.
- **All four OFF (PLAIN-MD) vs PACE-FULL.** PACE is better on F1 at both budgets (0.9231 vs 0.9091 / 0.8235), test false alarms (0 vs 3 / 9), decision time (0.1 s vs 2.85 s median) and Brier (0.0084 vs 0.0929, 11×). PLAIN-MD detects more bursts (20 / 21 vs 18) by waiting for the whole burst and raises fewer forward within-day alarms (1 / 5 vs 8 / 22) but more backward (7 / 13 vs 2 / 5).
- **Scoring core: pseudo-inverse (supplementary).** The plain inverse makes 229 n = 2 scores negative (rank 6/15), alarms at 0.1 s fall 12 → 6 / 7, and at 6/120 test false alarms rise 0 → 3.

## Limits
- One abnormal recording (21 bursts) already consumed during design; normal test block also consumed; within-day counts come from one day and two directions — not field rates. No intervals are given.
- ABL-WHOLE / PLAIN-MD Brier uses 133 report bursts per fold (short bursts are evaluable for whole-burst statistics) vs 131–132 for prefix rows; fold 3 of ABL-WHOLE is perfectly separated, which drives its Platt fold Brier to 0.
- Current-channel information and date/acquisition differences cannot be separated in this data.
- This is an ablation of a frozen model. No row replaces PACE-FULL, and no threshold, feature or calibration was tuned after reading these results.
