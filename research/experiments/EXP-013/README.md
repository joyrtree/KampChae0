# EXP-013 — unchanged G3 B reproduction

[VERIFIED] Status **PASS**; 23/23 saved checks pass. Command: `PYTHONPATH=src python -m kamp.g4_baseline_check`. Run from the repository root. Config `22bcd90ff823c337d251238244e79e275364d152bd22ac2b75432aa28b54f771`; input HEAD `9961ff417096653c999993cc8a4f79b424296361`. Authorization: `research/g4/EXECUTION_SCOPE_2026-10-01.md`; card: `card.md`.

[VERIFIED] Planned and actually run: original `score_all()` and `ModelB`, original canonicalization and prefix features, original `fit_policy_amended` with its default N-to-2 order, both original normal-control recipes, and original fold-wise `platt_table`. No scientific change or nuisance tuning. Deterministic, seed0 identifier. Outputs: `results/g4/exp013/`; historical artifacts unchanged.

[VERIFIED] Raw byte sizes and hashes match `data/raw/README.md`; see `raw_hash_checks.csv`. The score reproduction retains 620 bursts (599 normal, 21 abnormal). Maximum saved score difference against `results/g3/exp004_scores.csv` is 0; all comparisons meet atol1e-7/rtol1e-8, including evaluability and NaNs. See `scores.csv` and `score_comparison.csv`.

[VERIFIED] Sequential policy, unit=burst. Real report blocks are retrospective; controls use only original G1 training parents.

| Run | Budget | Threshold alarms/exposure | Abnormal alarms/exposure | Normal alarms/exposure |
|---|---:|---:|---:|---:|
| primary_budget1 | 1 | 1/120 | 18/21 | 0/127 |
| primary_budget6 | 6 | 6/120 | 18/21 | 0/127 |
| forward_fit_early_report_late_budget1 | 1 | 0/44 | — | 8/176 |
| forward_fit_early_report_late_budget6 | 6 | 2/44 | — | 22/176 |
| backward_fit_late_report_early_budget1 | 1 | 0/44 | — | 2/176 |
| backward_fit_late_report_early_budget6 | 6 | 2/44 | — | 5/176 |

[VERIFIED] The first-alarm n2/n3/n4/no-alarm counts at each primary budget are [[12, 4, 2, 3], [12, 4, 2, 3]]. Miss IDs and first-alarm seconds: `policy_predictions.csv`. Thresholds/traces: `thresholds.csv`, `threshold_policies.json`. Each primary threshold exceeds its normal-report maximum. The 44-burst controls apply floor(budget/120*44): 0/44 and 2/44; the primary control is degenerate.

[VERIFIED] `predictions.csv` follows the common G4 per-case schema for the original retrospective report folds and original Platt probabilities. Normal cases repeat in three folds; 804 rows across budgets are not unique burst exposure. There are 14 rows with undefined n4 probability and 2 alarming rows with undefined n4 probability. `reliability.csv` keeps original nominal prevalence separately and measures actual evaluable calibration prevalence with the existing helper.

[VERIFIED] Runtime: Python3.12.14, NumPy2.3.5, pandas2.2.3, scikit-learn1.8.0, SciPy1.17.0; CPU, 3.27s. Historical pins: Python3.11.15, NumPy2.4.4, pandas3.0.2, scikit-learn1.8.0, SciPy1.17.1. This successful numerical reproduction does **not** certify the historical pinned environment. Sanity checks and supporting artifacts: `checks.csv`; exact hashes: `provenance.json`.

[VERIFIED] Claim boundary: one abnormal recording, retrospective burst discrimination, prefix decision latency; no independent real failures or real pre-failure lead time. Independent scientific review and team approval are separate from reproduction PASS.
