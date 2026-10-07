# EXP-022 — PACE module ablation (frozen B: each module OFF vs ON, F1 + Brier + latency + within-day false alarms)

## Before running (fixed before any result is seen)
- **Date / version / approval:** 2026-10-07, card v1. Post-freeze report/evaluation work requested by the team in chat (2026-10-07 20:59 KST: "ablation 으로 평가해야되니까 진행하고 kampye에 커밋 푸쉬해"). The model is NOT changed: G3 B stays the submission model whatever this card shows. This is not a candidate search and not a gate decision.
- **Question (one):** For the frozen G3 B pipeline (report name **PACE** = Mahalanobis distance + four pipeline modules), what does each module contribute when it alone is switched OFF, measured by detection (F1, TP/FP/FN), probability accuracy (Brier), decision latency and normal-change false alarms under the frozen protocol?
- **Rubric rows:** R2 (ablation in the performance evaluation, selection rationale), R5 (differentiated method with OFF/ON evidence). Report: chapter 2 ablation table, chapter 5 OFF/ON table.
- **The four PACE modules (definitions for this card):**
  1. **M1 precision canonicalization** — `data_audit.canonicalize()` (vibration to 1e-4, current to the shared ADC quantum) before any feature.
  2. **M2 causal prefix features** — 15 statistics (mean, sd ddof=1, min, max, mean|diff| × AI0, AI1, AI2) over samples 1..n only, n ∈ {2, 3, 4} (0.1 / 0.2 / 0.3 s).
  3. **M3 sequential joint-budget alarm** — first alarm among n = 2, 3, 4 (`policy_alarm`), thresholds set jointly on the 120 validation normals so the FULL policy stays within the budget, amended rank descent N→2 (`fit_policy_amended`).
  4. **M4 probability calibration + abstention** — Platt (lbfgs logistic regression, C = 1e6) on the n = 4 score, calibration set = 120 validation normals + the fold's abnormal calibration block; bursts unevaluable at every check abstain and stay in denominators.
  The scoring core (standardize on normal 0–351, sample covariance, Moore–Penrose pseudo-inverse, squared Mahalanobis distance; `ModelB`) is the existing classical method and is not counted as a module.
- **Detectors (one row each; every row changes exactly what its name says, everything else identical to PACE-FULL):**
  - `PACE-FULL` — frozen G3 B. Must reproduce the frozen numbers (stop rule below).
  - `ABL-RAW` (−M1) — features from raw CSV values (no canonicalization); same duplicate drop and burst rule.
  - `ABL-WHOLE` (−M2, and therefore no sequence) — conventional burst-level Mahalanobis: the same 15 statistics over the WHOLE burst, one check at the burst end, threshold by the same amended rule on validation (single check), Platt on that score. Decision time = (burst length − 1) × 0.1 s.
  - `ABL-N4ONLY` (−M3 sequence) — single check at n = 4 (0.3 s) only, threshold by the same rule.
  - `ABL-INDEP` (−M3 joint budget) — each of n = 2, 3, 4 gets its own threshold at the FULL budget as if it were alone (`fit_policy_amended(val, budget, (k,))`), then the sequential OR policy.
  - `ABL-SHAREDQ` (−M3 amended rule) — the historical shared-q rule (`fit_policy`).
  - `ABL-CHI2` (−M4 calibration) — probability = chi-square CDF of the n = 4 score with df = covariance rank (the textbook Gaussian Mahalanobis probability). Detection identical to PACE by construction; only Brier can change.
  - `PLAIN-MD` (all four modules OFF) — raw values, whole-burst statistics, single end-of-burst check, chi-square probability. The "bare Mahalanobis" reference.
  - `ABL-INV` (supplementary, scoring core) — `np.linalg.inv` instead of the pseudo-inverse at every n.
- **Single change being tested:** one module per row vs PACE-FULL (PLAIN-MD switches all four off).
- **Data:** split manifest v1 unchanged. Fit normal 0–351; thresholds on validation 352–471; test normal 472–598 × 3 folds = 381 decisions; abnormal 21 bursts in rotation blocks A/B/C (7 each), report block per fold, calibration block per fold. Within-day controls (`kamp.exp010_robustness.WITHIN_DAY`): forward fit 0–131 / threshold 132–175 / report 176–351, backward fit 220–351 / threshold 176–219 / report 0–175, budgets floor(44·b/120) = 0 and 2.
- **Evidence class:** abnormal recording and normal test block = retrospective/report already consumed by design feedback; validation and within-day = development. One abnormal recording: "k/21 bursts". No synthetic data.
- **Synthetic role / synthetic-assisted training:** none / no.
- **Metrics:** per detector × budget (1/120, 6/120): TP/21, FP/381, FN, precision, recall, F1 (pooled §6.3 convention as EXP-003b); validation policy alarms /120 and degeneracy flag; first-alarm latency (median seconds over detected bursts; counts at 0.1/0.2/0.3 s; ABL-WHOLE uses burst length); within-day report alarms /176 forward and backward; Brier = mean over the 3 folds of the fold Brier on report bursts evaluable at the decision score (127 test normals + 7 report abnormal, minus abstentions; the evaluable count is printed per row).
- **Seeds:** none — every detector is closed-form and deterministic. Determinism is checked by a second full run (byte-identical outputs).
- **Stop rule (verification before any ablation number is read):** PACE-FULL must reproduce TP 18 / FP 0 at both budgets, F1 0.9231, Brier 0.008432 (|Δ| ≤ 1e-6), first-alarm counts 12/4/2 at n = 2/3/4, within-day forward 8 and 22, backward 2 and 5 (/176). Any mismatch → stop, report the mismatch, no ablation table.
- **Reading rule (fixed now):** a module is reported as **contributing** on an axis when switching it OFF makes that axis worse at both budgets (lower TP, higher FP, higher within-day alarms, later latency) or, for Brier, higher; **no effect** when equal; **trade-off** when OFF is better on one axis and worse on another. Every row is reported whatever it shows. No row can replace PACE-FULL: this is an ablation of a frozen model, not a selection.
- **Pre-registered expectations `[HYPOTHESIS]`:** ABL-RAW ≈ PACE (canonicalization moves values by < 0.5% of a channel sd; its job is leakage removal, measured at G1). ABL-WHOLE may detect as many or more bursts but decides seconds later. ABL-N4ONLY keeps detections at most 18 and moves every alarm to 0.3 s. ABL-INDEP exceeds the validation budget and raises false alarms. ABL-SHAREDQ is degenerate at 1/120 (0/120 validation alarms). ABL-CHI2 has a clearly higher Brier. ABL-INV changes n = 2 scores.
- **Success criterion:** the stop rule passes and every row is produced from the same code path. **Rejection criterion:** stop rule fails, or any row cannot be produced (then reported as NOT PRODUCED with the reason).
- **CPU / date / tier:** < 5 min CPU; 2026-10-07; RECOMMENDED (report evidence for R2/R5).

## Run record
(filled after the run)
