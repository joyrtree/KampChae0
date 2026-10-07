# EXP-011 — selection-safe backbone decision audit (B vs B_MCD vs B2_IF)

**Status:** run and verified on 2026-09-28. **Not committed** (per the task instruction).
**This is not G4 and not Pass #2.** No C intervention was designed, implemented or proposed.

---

## 0. Card sections (command, commit, config, seeds, runtime)

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.exp011_backbone_decision` (or Run-All `notebooks/EXP-011.ipynb`) |
| Code | `src/kamp/exp011_backbone_decision.py` (logic) · `notebooks/EXP-011.ipynb` (thin entry point, no duplicated logic) |
| Repository state | branch `kampye`, HEAD `82f5614` at the time of the run; working tree carried the untracked `research/reviews/G2_holdout_consumption_audit.md` plus the new EXP-011 files |
| Frozen config used | n = 4 primary prefix · reported prefixes {3,4,5,10} and sweep n = 2…10 · normal split train 0–351 / val 352–471 / test 472–598 · abnormal rotation A = 0–6, B = 7–13, C = 14–20 · budgets 1/120 = 0.83% and 6/120 = 5.00% · canonicalization and causal `v_n` from `kamp.features` · §E5 probability paths unchanged. **No frozen value was changed.** |
| Threshold rule | `fit_policy_amended` (`kamp.exp003b_r2_table_revised`) — the current working rule authorized by the G3 REVISE gate. Upper tail, ties → the higher threshold, thresholds from the **120 normal validation bursts only**. |
| Seeds | B deterministic (declared + rerun-verified). B_MCD, B2_IF stochastic → seeds **0, 1, 2**, mean ± sd everywhere. |
| Runtime | **87.7 s** total, CPU only, single process. Per-detector cost at n = 4: B 0.0015 ms, B_MCD 0.0020 ms, B2_IF 0.0172 ms per burst decision — wall clock, so these vary run to run; they live only in `results/g3/exp011_runtime_determinism.csv`, which is declared non-deterministic. |
| Determinism | **Updated by EXP-005 (2026-09-28).** As first delivered, `results.csv` was NOT reproducible: it carried a wall-clock `cpu_ms_per_burst_decision` value, so two clean runs gave 19 of 21 byte-identical files with `results.csv` among the 2 that differed. EXP-005 fixed this **in code** — the timing was removed from the table and replaced by the constant pointer column `cpu_ms_per_burst_decision_source`, the same split EXP-003 made — and re-ran everything from scratch. Current, measured over two clean-kernel Run Alls: **22 of EXP-011's 23 output files byte-identical**; the only file that differs is `exp011_runtime_determinism.csv`, declared non-deterministic (wall clock) in `results/g3/run_all_manifest.csv`. **No detection, earliness, false-alarm, probability, Pareto or grid value changed**; every EXP-011 file except `results.csv` is md5-identical to the original run. |
| Inputs read | `data/raw/` (via the shared loading path), `data/processed/split_manifest_v1.csv`, `results/g3/exp003b_pooled_contingency.csv` and `results/g3/exp010_within_day_control.csv` (both for reproduction checks only). |
| Wired into Run-All | Yes, by EXP-005: `notebooks/RUN_ALL.ipynb` section 7, after EXP-010 (EXP-011 imports `fit_policy_amended` from `kamp.exp003b_r2_table_revised` and `WITHIN_DAY` from `kamp.exp010_robustness`). `revision_status = retrospective_development_audit`. |
| Historical artifacts | EXP-003, EXP-003b, EXP-004, EXP-010 files were **not modified** by EXP-011 (EXP-005 separately added two reporting columns to the EXP-003b table under RA-02). EXP-011 writes only `results/g3/exp011_*`, `results/g3/early_detection_frontier.csv`, `results/g3/fig_exp011_*` and this directory. |

---

## 1. Question

`research/reviews/G2_holdout_consumption_audit.md` confirmed that the normal test block 472–598 **and
all three abnormal rotation blocks** were read at G2, and that those reads changed design. **No block in
this dataset is `untouched`.** The backbone therefore may not be chosen because "it won on the
report/test numbers".

> **Does the choice of backbone survive when it is made on train / validation / selection evidence only,
> under the team's objective — detect as early as the data allows, reduce misses, keep false alarms low
> under normal operating change, keep the R2 probability requirement and reproducibility?**

Secondary: close RA-01 (the §E11 two-variable interaction view, the last R3 blocker).

Out of scope, deliberately: any novelty claim, any C mechanism, any change to a frozen value, any new
primary prefix.

---

## 2. Evidence-status labelling (the core method of this experiment)

Every row of every EXP-011 CSV carries `evidence_status`:

| Label | Abnormal side | Normal side | May it decide the backbone? |
|---|---|---|---|
| `selection/development` | the fold's **selection (calib)** block; pooled over the rotation this is **all 21 abnormal bursts, each exactly once**, scored by a detector that never trained on it | the **120 validation bursts 352–471** (+ the train-only within-day control, axis 3b) | **Yes** |
| `retrospective/report` | the fold's **report** block (pooled 21) | the **127 test bursts 472–598** | **No** — consumed at G2; reported for completeness |

Why a development view of the abnormal side exists at no protocol cost: `FOLDS` assign
`calib = B, C, A` for folds 1, 2, 3, so the three **selection** blocks cover all 21 abnormal bursts
exactly once, exactly as the three report blocks do. Normal-only arms never train on any abnormal burst;
supervised arms take positives from the fold's `pos_train` block, which is disjoint from its `calib`
block.

**Measured consequence (§E9 check, `exp011_sanity_checks.csv`).** For every **fold-invariant** arm
(B 42/42, B_MCD 126/126, B2_IF 126/126, A 42/42, TS 42/42 burst-decisions) the selection-block view and
the report-block view give the **identical per-burst alarm decision and identical first-alarm prefix**.
For the fold-dependent supervised arm LR only **12/42** decisions agree. Reading: for the normal-only
arms the G2 read of the abnormal report blocks leaked no number that the legal selection blocks did not
already carry — the detection and earliness axes below are fully reconstructable from allowed evidence.
This is a *measurement*, not an excuse for the G2 reads.

---

## 3. Deliverable 1 — the backbone decision, four axes, no composite score

All numbers at the frozen primary prefix **n = 4**, amended threshold rule, unit = **burst**.

### Axis 1 — detection / miss (`exp011_axis1_detection.csv`) — `selection/development`

| Detector | budget | TP / 21 | FN / 21 | recall | missed ids (per seed) |
|---|---|---|---|---|---|
| **B** | 1/120 and 6/120 | **18** | **3** | 85.71% | `[3, 8, 18]` |
| **B_MCD** | 1/120 and 6/120 | **18.00 ± 0.00** | **3.00 ± 0.00** | 85.71% | `[3, 8, 18]` × 3 seeds |
| **B2_IF** | 1/120 | 14.33 ± 0.58 | 6.67 ± 0.58 | 68.26% | `[3,8,15,18,19,20]`, `[2,3,8,15,18,19,20]` ×2 |
| **B2_IF** | 6/120 | 15.00 ± 1.00 | 6.00 ± 1.00 | 71.43% | seed-dependent, see the CSV |

Denominators: 21 abnormal burst decisions (**one recording, k/21 bursts**), pooled over the 3 rotation
folds, 7 per fold. Abstentions count as "no alarm" and stay in: abnormal burst id 5 (3 samples) is not
evaluable at n = 4 but is evaluable at n = 2–3, which is inside the n = 4 policy.

**B and B_MCD tie exactly on this axis, including the miss set.** B2_IF is strictly worse and
seed-unstable.

### Axis 2 — earliness (`exp011_axis2_earliness.csv`) — full distribution, `selection/development`

Seconds are the real elapsed time from the burst's first sample; within-burst `dt` = 0.100 s exactly
(§E9 check: `620/620` bursts satisfy `duration_s = (n_samples − 1) × 0.1 s`). This is **decision latency
inside a burst** — not a pre-failure warning, not a failure lead time.

| first alarm at | seconds | **B** | **B_MCD** | **B2_IF** (seed 0) |
|---|---|---|---|---|
| n = 2 | 0.1 s | 12 / 21 (57.1%) | 12 / 21 (57.1%) | 11 / 21 (52.4%) |
| n = 3 | 0.2 s | **4 / 21 (19.0%)** | 1 / 21 (4.8%) | 2 / 21 (9.5%) |
| n = 4 | 0.3 s | 2 / 21 (9.5%) | **5 / 21 (23.8%)** | 2 / 21 (9.5%) |
| no alarm through n = 4 | — | 3 / 21 (14.3%) | 3 / 21 (14.3%) | 6 / 21 (28.6%) |
| median over alarming bursts | | 2.0 | 2.0 | 2.0 |

**The median hides the whole difference.** B and B_MCD have the same median (2.0) and the same total
(18/21), but B has **4 bursts first alarming at n = 3 against B_MCD's 1**: B moves three abnormal bursts
one prefix (0.1 s) earlier. Expressed as the cumulative "not yet alarmed" counts that the Pareto view
uses: B (9, 5, 3) vs B_MCD (9, 8, 3) at n = 2, 3, 4 — B stochastically dominates B_MCD in earliness.

### Axis 3 — normal false alarms (`exp011_axis3_normal_false_alarms.csv`, `exp011_axis3_slice_exposure.csv`)

`selection/development`, validation block:

| Detector | budget | distinct validation bursts alarmed / 120 | pooled decisions / 360 | which bursts |
|---|---|---|---|---|
| B | 1/120 | 1 / 120 | 3 / 360 | `[422]` |
| B | 6/120 | 6 / 120 | 18 / 360 | `[359, 367, 403, 420, 422, 453]` |
| B_MCD | 1/120 | 1.00 ± 0.00 | 3.00 ± 0.00 | `[420]` (all seeds) |
| B_MCD | 6/120 | 6.00 ± 0.00 | 18.00 ± 0.00 | `[367, 369, 403, 405, 420, 422]` (all seeds) |
| B2_IF | 1/120 | 1.00 ± 0.00 | 3.00 ± 0.00 | `[386]` (all seeds) |
| B2_IF | 6/120 | 6.00 ± 0.00 | 18.00 ± 0.00 | seed-dependent set |

**This axis is almost information-free by construction and must not be read as a ranking.** The
threshold is fitted on these same 120 bursts to the budget, so every arm spends exactly its budget
(1 and 6 distinct bursts). Pooled decisions = 3 × distinct, because the three rotation folds share one
fit and one threshold for a normal-only arm (RA-10: never quote `18/360` as if it were 18 bursts).
Within-validation slices (`exp011_axis3_slice_exposure.csv`, 6/120, pooled decisions): **LOAD_A 0/120,
LOAD_B 18/240 = 7.5%** for all three arms; regime is uninformative here because validation is 100%
`R_HIGH` — **`R_LOW` lies entirely in the test block, so no development evidence at all exists about how
these three detectors behave on that operating change.** That is a structural limitation of the frozen
split (§E2 criterion 5), not a fixable oversight.

### Axis 3b — the one *independent* development false-alarm number (`exp011_axis3b_within_day_backbones.csv`)

Train-only within-day control (fit / threshold / report all inside normal 0–351; validation and test
never read). Logic identical to `kamp.exp010_robustness.within_day_control`, whose scoring driver is
imported rather than re-implemented; the §E9 check confirms **16/16 overlapping rows identical** to
EXP-010. **B_MCD is new here — EXP-010 never ran it, so the backbone comparison was previously missing
its only independent development false-alarm evidence.**

Forward direction (fit on 0–131, threshold on held-out 132–175, report on 176–351, exposure 176 bursts):

| Detector | 1/120-equivalent | 6/120-equivalent |
|---|---|---|
| **B** | 8/176 = **4.55%** | 22/176 = **12.50%** |
| **B_MCD** | **2.08% ± 0.66** (3/176, 3/176, 5/176) | **7.76% ± 1.31** (15/176, 15/176, 11/176) |
| **B2_IF** | 11.93% ± 3.46 | 15.91% ± 3.55 |

Backward direction (mean over seeds): B 1.14% / 2.84%, B_MCD 2.84% / 7.39%, B2_IF 2.46% / 7.38%.

Reading: **B_MCD raises roughly 38% fewer within-day normal false alarms than B at the 6/120 point**
(7.76% vs 12.50% of 176 bursts) and less than half as many at 1/120. B's forward/backward asymmetry is
larger (12.50% vs 2.84%) than B_MCD's (7.76% vs 7.39%), i.e. B is the more drift-sensitive of the two
against a within-day change. Call this **within-day non-stationarity**, not a time trend.

### Axis 4 — probability / model quality (`exp011_axis4_probability.csv`, `..._per_fold.csv`)

| Detector | probability source (unchanged §E5) | **dev held-out Brier** (`selection/development`) | frozen-path Brier on the report set (`retrospective/report`) | label |
|---|---|---|---|---|
| **B** | Platt on the score (normal-only path) | **0.0121** (deterministic, 1 run) | 0.0084 (deterministic) | uncalibrated estimated probability |
| **B_MCD** | Platt on the score | **0.0145 ± 0.0000** (3 seeds) | 0.0119 ± 0.0000 (3 seeds) | uncalibrated estimated probability |
| **B2_IF** | Platt on the score | **0.0267 ± 0.0013** (3 seeds) | 0.0201 ± 0.0003 (3 seeds) | uncalibrated estimated probability |

- **RA-08 closed:** every Brier is now mean ± sd across the **declared seeds**, for both evidence
  statuses. The ordering B < B_MCD < B2_IF is the same on development and on report evidence.
- **RA-07 closed:** `calib_prevalence` is **measured per fold from the evaluable calibration set**, not
  hardcoded: at n = 4 the frozen §E5 Platt sets are **7/123 = 5.69%, 7/123 = 5.69%, 6/122 = 4.92%** for
  folds 1, 2, 3 — not `7/127 = 5.5%` in all three. The nominal string is wrong in all three folds.
- **The dev held-out Brier is a mirror, not a protocol change.** §E5's split is preserved exactly
  (supervised → `predict_proba`, normal-only → Platt); only the block roles move one step back in the
  rotation: Platt fitted on normal train 0–351 + the fold's `pos_train` abnormal block, evaluated on
  normal validation 352–471 + the fold's `calib` abnormal block (measured eval prevalence per fold is in
  the CSV). **Known bias, stated:** the detector's scores on normal train are in-sample, so the dev Platt
  layer sees a slightly optimistic negative distribution. It is a development ranking aid, not a
  calibration certificate.
- Reliability remains unusable in both views: with 6–7 positives per fold the occupied bins above 0.05
  hold single digits, so every arm keeps the §E5 label **"uncalibrated estimated probability"**.
- Complexity / determinism (`exp011_runtime_determinism.csv`): B closed-form `pinv`, **deterministic and
  rerun-verified**, 0.0015 ms/burst, no rank warnings at n ≥ 3. B_MCD robust covariance, stochastic by
  API, 0.0020 ms/burst, raises rank-deficiency/determinant warnings at short prefixes. B2_IF 100-tree
  ensemble, stochastic with a seed-dependent detection set, 0.0172 ms/burst.

### Pareto-style decision view (`exp011_pareto_criteria.csv`, `exp011_pareto_verdict.csv`)

Six criteria, all "lower is better", **all from development evidence**, no composite score. Earliness is
expressed as the stochastic-dominance counters "abnormal bursts not yet alarmed at prefix k" (the k = 4
counter *is* FN, so the detection axis is contained in it).

At **6/120** (mean over the declared seeds):

| criterion (unit) | **B** | **B_MCD** | **B2_IF** |
|---|---|---|---|
| not alarmed by n = 2 (of 21) | 9 | 9 | 9 |
| not alarmed by n = 3 (of 21) | **5** | 8 | 8 |
| not alarmed by n = 4 = FN (of 21) | **3** | **3** | 6 ± 1 |
| within-day forward FP rate (% of 176) | 12.50 | **7.76 ± 1.31** | 15.91 ± 3.55 |
| dev held-out Brier | **0.0121** | 0.0145 | 0.0267 ± 0.0013 |
| complexity rank (1 = simplest, deterministic) | **1** | 2 | 3 |

At **1/120** the ordering is unchanged: B (9, 5, 3), B_MCD (9, 8, 3), B2_IF (10, 8, 6.67 ± 0.58) on the
three earliness counters, and within-day forward rates B 4.55 / B_MCD 2.08 ± 0.66 / B2_IF 11.93 ± 3.46
(% of 176 bursts). Brier and complexity do not depend on the budget.

**Verdicts (both budgets, identical):**

- **B DOMINATES B2_IF** — better or equal on every criterion (at 1/120: strictly better on all six).
- **B_MCD DOMINATES B2_IF** — better on FN, within-day FP, Brier and complexity; never worse.
- **B and B_MCD TRADE OFF.** B is better on earliness (`not_alarmed_by_n3`: 5 vs 8), dev Brier
  (0.0121 vs 0.0145) and complexity/determinism. B_MCD is better on the only independent development
  false-alarm number (within-day forward 7.76% vs 12.50% of 176; 2.08% vs 4.55% at 1/120). They tie on
  TP/FN (18/21, misses `[3, 8, 18]`) and on `not_alarmed_by_n2`.

Dominance is computed on the **mean over 3 seeds**; with 3 seeds this is a ranking aid, not a guarantee.

---

## 4. Deliverable 2 — `results/g3/early_detection_frontier.csv`

Six detectors (B, B_MCD, B2_IF, A, TS, LR) × both frozen budgets × both evidence statuses, at n = 4
under the amended rule. Columns: TP/FN/recall · distinct FP and its exposure · pooled FP decisions and
their exposure · first-alarm counts at n = 2, 3, 4 · no-alarm count through n = 4 · a latency
distribution summary (pointing at the full distribution in `exp011_axis2_earliness.csv`) · a
probability-quality reference · abstention counts and the §E4 abstention rule · `evidence_status`.

`selection/development`, both budgets (distinct normal exposure = 120 bursts):

| detector | TP/21 | FN/21 | first alarm n=2 / n=3 / n=4 | no alarm ≤ n=4 | distinct val bursts alarmed (1/120 · 6/120) |
|---|---|---|---|---|---|
| **B** | 18 | 3 | 12 / 4 / 2 | 3 | 1 · 6 |
| **B_MCD** | 18.00 ± 0.00 | 3.00 ± 0.00 | 12 / 1 / 5 | 3 | 1 · 6 |
| **B2_IF** (1/120) | 14.33 ± 0.58 | 6.67 ± 0.58 | 11 ± 1 / 2 ± 1 / 1.33 ± 0.58 | 6.67 ± 0.58 | 1 · 6 |
| **A** | 14 | 7 | 12 / 1 / 1 | 7 | 1 · 6 |
| **TS** | 14 | 7 | 12 / 1 / 1 | 7 | 1 · 6 |
| **LR** | 11 | 10 | 6 / 3 / 2 | 10 | 3 · 13 |

LR is the only arm whose development and retrospective rows differ (it is fold-dependent): its
`retrospective/report` TP is 14 at 1/120 and 15 at 6/120, against 11 on selection evidence at both. **A
supervised arm's report-block number is therefore the one that most overstates what development evidence
supports** — a caution for any future supervised candidate.

### The n = 2…10 sweep, decomposed (`exp011_sweep_earliness_decomposition.csv`)

The frozen sweep is a sensitivity, not a prefix search — **n = 4 stays the primary prefix.** The table
splits every sweep row in two:

| decision_n (B, 6/120, dev) | TP/21 | detected **within** the frozen policy (first alarm ≤ n = 4) | detected **only after** n = 4 |
|---|---|---|---|
| 2 | 15 | 15 | 0 |
| 3 | 16 | 16 | 0 |
| **4 (frozen)** | **18** | **18** | 0 |
| 5 | 19 | 18 | 1 |
| 6 | 20 | 18 | 2 |
| **7–10** | **21** | **18** | **3** |

**Note explicitly required by the card:** B's `F1 = 1.0000` at n = 7 and n = 8 is **not** evidence of
better early detection. The count of bursts detected within the frozen 0.3 s policy is **18/21 at every
decision prefix from 4 to 10** — every extra detection past n = 4 comes from *waiting longer* (0.6 s or
more of signal), i.e. later detection of the same three bursts (`[3, 8, 18]`), not earlier detection of
anything. EXP-003b's own §E9 decomposition of those rows says the same thing from the threshold side.

---

## 5. Deliverable 3 — the §E11 two-variable interaction view (closes RA-01)

### The predeclared grid (declared before any EXP-011 result was read)

`GRID_PRIMARY` in `src/kamp/exp011_backbone_decision.py`, boundaries in
`results/g3/exp011_grid_boundaries.csv`:

- **x = current level** = `RMS_4(AI2_Current)` — proxy for load / current level
- **y = vibration level** = `max(RMS_4(AI0_Vibration), RMS_4(AI1_Vibration))` — proxy for vibration amplitude
- Both are **causal prefix quantities** computed from samples 1…4 of the burst itself, so a cell is
  knowable at decision time.
- Bin edges = the **1/3 and 2/3 empirical quantiles of the normal TRAIN block 0–351** (334 bursts
  evaluable at n = 4) and of nothing else — no validation, no test, no abnormal data:
  **current_level 89.210055 / 131.124800**, **vibration_level 0.076301 / 0.137429**.
  Rule: `<= edge_lo → LOW`, `<= edge_hi → MID`, else `HIGH`.
- Bursts **not evaluable at n = 4** have no grid coordinate and are reported in their own declared row
  `unevaluable_at_n4` (they stay in every denominator and count as "no alarm", §E4).
- Cells with exposure `< 10` bursts are flagged `low_exposure`; cells with 0 exposure are emitted as
  `empty`.
- **One sensitivity grid only**, also predeclared: `burst_length × current_level` (cell string is
  `<current bin> x <burst-length bin>`; burst length is a §E11 *reporting* slice, never a model input).
  No other grid was computed; no grid was selected after seeing results.

### Results — B and B_MCD, n = 4, both budgets, both evidence statuses

`results/g3/exp011_interaction_2d.csv` · concentration rows in
`results/g3/exp011_interaction_concentration.csv` · figures
`results/g3/fig_exp011_interaction_2d_development.png` and `..._report.png`.

**Normal side, FP count / exposure in bursts, `selection/development` (validation, 6/120):**

| vibration ↓ \ current → | LOW | MID | HIGH |
|---|---|---|---|
| HIGH | 0/1 *(low n)* | 0/14 | **6/38 = 15.79%** |
| MID | 0/11 | 0/12 | 0/8 *(low n)* |
| LOW | 0/18 | 0/14 | *empty* 0/0 |

Identical cell counts for **B and B_MCD** (their alarming burst ids differ — B `[359,367,403,420,422,453]`,
B_MCD `[367,369,403,405,420,422]` — but all six of each fall in the same cell). At 1/120 the single
alarm of each arm is also in `HIGH × HIGH`.

**§E7 concentration row (exploratory — the grid is predeclared, the focus cell was chosen after seeing
the alarms):** inside `HIGH current × HIGH vibration` **6/38 = 15.79%**, outside **0/78 = 0.00%**, rate
ratio **undefined (outside rate is 0)**, detector B (and identically B_MCD), amended rule, 6/120,
`selection/development`. The sensitivity grid agrees on the driving axis: all 6 development FPs sit at
**HIGH current** (3/13 short bursts + 3/33 mid-length bursts), 0/103 elsewhere, ratio 7.92×.

**Normal side, `retrospective/report` (test block):** 0 alarms in every cell, 0/125 evaluable + 0/2
unevaluable. This is the already-known artifact that the amended threshold still sits above the whole
test block for the Mahalanobis arms (RA-02), and the grid does not change it.

**Abnormal side, FN count / exposure in bursts (identical for B and B_MCD, identical in both evidence
views):**

| vibration ↓ \ current → | LOW | MID | HIGH |
|---|---|---|---|
| HIGH | 1/5 *(low n)* — burst 8 | 0/4 *(low n)* | 0/6 *(low n)* |
| MID | *empty* 0/0 | **1/1** *(low n)* — burst 3 | 0/1 *(low n)* |
| LOW | 0/1 *(low n)* | *empty* 0/0 | 1/2 *(low n)* — burst 18 |

plus `unevaluable_at_n4` 0/1 (abnormal burst id 5, 3 samples).

**What the abnormal side establishes: nothing about concentration.** All three misses `[3, 8, 18]` land
in **three different cells**, and **no abnormal cell reaches the 10-burst exposure floor** (21 bursts
spread over 8 occupied cells). The concentration file therefore reports `focus_cell = none (no event in
any eligible cell)` for every FN row — that is the honest §E11 answer for this dataset, not a missing
computation.

**No physical causal claim is made.** Both axes are proxies. "Current level" is a load proxy; the grid
says where alarms and misses *land*, not why.

---

## 6. What each axis does and does not establish

| Axis | Establishes | Does **not** establish |
|---|---|---|
| 1 Detection/miss | B and B_MCD tie exactly (18/21, misses `[3,8,18]`); B2_IF is worse and seed-unstable | anything about new failures — this is **one recording, 21 bursts**, within-recording retrospective burst classification with a date/acquisition confound |
| 2 Earliness | B moves 3 bursts from n = 4 to n = 3 (0.1 s earlier) relative to B_MCD; medians are equal, so the median alone would have hidden the difference | a pre-failure warning time or failure lead time — this is decision latency *inside a burst* |
| 3 Normal FP (validation) | which specific bursts each arm burns its budget on, and that all of them are `LOAD_B` / `R_HIGH` | a ranking — the count equals the budget by construction; and **nothing about `R_LOW`**, which is entirely in test |
| 3b Within-day FP | the only independent development false-alarm comparison: B_MCD < B < B2_IF, and B is the more drift-sensitive of the two Mahalanobis arms | a field false-alarm rate; a 176-burst half-day is one acquisition, not independent trials (§E8) |
| 4 Probability | B < B_MCD < B2_IF on Brier in both evidence views, with seeds; the measured per-fold calibration prevalence | calibration quality — every arm stays "uncalibrated estimated probability" with 6–7 positives per fold |
| Pareto | B dominates B2_IF; B_MCD dominates B2_IF; **B vs B_MCD is a genuine trade-off** | a winner by arithmetic; no composite score was formed, and none should be |
| §E11 grid | B's and B_MCD's development false alarms concentrate entirely in high current × high vibration (6/38 vs 0/78) | any FN concentration (no eligible cell), and any physical mechanism |

---

## 7. Does the evidence support keeping B as the backbone?

**Yes, but the rationale has to change, and it is no longer a clean win.**

Supported by development evidence: B ties B_MCD on detection (18/21, same misses), **beats it on
earliness** (4 vs 1 bursts first alarming at n = 3; dominance on the (9,5,3) vs (9,8,3) counters),
**beats it on probability quality** (dev Brier 0.0121 vs 0.0145, same ordering as the report view), and
**beats it on complexity and determinism** (closed form, rerun-verified, no rank warnings, 0.0015 ms per
burst decision). Both dominate B2_IF.

Against B, and this is new: on the **only independent development false-alarm measurement available**,
B_MCD raises **7.76% ± 1.31 against B's 12.50%** of 176 bursts at 6/120 (2.08% ± 0.66 vs 4.55% at 1/120),
and B's forward/backward asymmetry is the larger. Since the team's objective explicitly includes "keep
false alarms low under normal operating changes", this is not a detail: **a defensible alternative
reading is that B_MCD is the better backbone for the false-alarm half of the objective, at the cost of
0.1 s of earliness on 3 of 21 bursts and a slightly worse Brier.**

What the evidence cannot decide: neither arm has any development evidence about `R_LOW`, the one large
operating change in this dataset, because that regime lies entirely in the test block.

**Recommendation to the team (a recommendation, not a decision):** keep **B** as the backbone, and state
the rationale as *earliness + probability quality + determinism, at a measured within-day false-alarm
cost against B_MCD*. Do not write "B won on F1" and do not write "B has zero false alarms".

---

## 8. Open items

1. **B_MCD's within-day advantage is a live counter-argument to the current R2c sentence.** It is
   measured on legal evidence and is not yet reflected anywhere in the R2 table or in `STATE.md`. The
   team should decide whether it changes the backbone or only the rationale text.
2. The `selection/development` false-alarm axis on validation is budget-constrained and therefore nearly
   information-free. If the team wants a second independent development false-alarm number before the
   freeze, the within-day control is the only mechanism currently in the repository that supplies one.
3. `R_LOW` remains unmeasurable from development evidence under the frozen split. Any statement about
   detector behaviour on that operating change is `retrospective/report` by construction.
4. RA-02 is untouched here: on the test block the amended thresholds still sit above every test score for
   the Mahalanobis arms, so the retrospective panel of the interaction figure is all-zero by
   construction. EXP-011 reports it; it does not fix it.
5. RA-07 and RA-08 are closed *inside EXP-011's own files*. Carrying the measured prevalence string and
   the seeded Brier into `results/g3/exp003b_r2_comparison_table.csv` is a separate column-copy task.
6. Not attempted, by instruction: G4, Pass #2, any C mechanism, any change to a frozen value, any new
   primary prefix.

---

## 9. Planned vs actually run

| Planned in the card | Actually run |
|---|---|
| D1 backbone decision, four axes + Pareto | **Run in full.** Axis 3 was additionally split into 3 (validation, budget-constrained) and **3b (train-only within-day control)**, because axis 3 alone cannot rank arms — and B_MCD had never been run through the within-day control, so it was added. |
| D2 frontier for B, B_MCD, B2_IF, A, TS, LR at both budgets + sweep note | **Run in full**, with both evidence statuses per row (24 rows). The sweep decomposition was run for the three backbones only (not A/TS/LR) to keep the runtime at ~88 s; that is a scope reduction of the sweep table, stated here. |
| D3 interaction grid for B and B_MCD, one primary + at most one sensitivity grid | **Run in full**, one primary grid + one sensitivity grid, both predeclared, plus a §E7 concentration file and two figures. |
| §E9 checks | **Run**, 23 rows in `exp011_sanity_checks.csv`, three of them assertions that stop the run (reproduction of EXP-003b's amended rows 20/20; reproduction of EXP-010's within-day rows 16/16; budget compliance inside `fit_policy_amended`). |
| Not run | GB (outside the card's arm list), any C mechanism, any re-run of EXP-003/003b/004/010 outputs. |

## 10. File index

| File | Contents |
|---|---|
| `research/experiments/EXP-011/results.csv` | one row per detector × budget × evidence status (12 rows), all four axes joined |
| `results/g3/exp011_pooled_per_seed.csv`, `exp011_per_fold.csv`, `exp011_latency_per_burst.csv` | raw per-seed / per-fold / per-burst evidence |
| `results/g3/exp011_axis1_detection.csv` … `exp011_axis4_probability*.csv` | the four axis tables (+ `exp011_axis3_slice_exposure.csv`, `exp011_axis3b_within_day_backbones.csv`) |
| `results/g3/exp011_pareto_criteria.csv`, `exp011_pareto_verdict.csv` | the Pareto view and the pairwise verdicts |
| `results/g3/early_detection_frontier.csv` | **D2** |
| `results/g3/exp011_sweep_earliness_decomposition.csv` | n = 2…10, "earlier" vs "waited longer" |
| `results/g3/exp011_interaction_2d.csv`, `exp011_interaction_2d_sensitivity.csv`, `exp011_interaction_concentration.csv`, `exp011_grid_boundaries.csv` | **D3** |
| `results/g3/fig_exp011_interaction_2d_development.png`, `..._report.png` | R3 chapter figures |
| `results/g3/exp011_sanity_checks.csv`, `exp011_runtime_determinism.csv` | §E9 and reproducibility |

---

## 11. Addendum (2026-09-29) — the earliness / within-day false-alarm frontier (FA-11)

**Status of this section: the ladder and the reading rule below were written into this
file and into `src/kamp/exp011_backbone_decision.py` BEFORE the frontier was executed.
The results section (§11.3) was appended afterwards and the ladder was not changed.**

### 11.1 Why

`research/reviews/G3_final_reaudit.md` FA-01/FA-11: B and B_MCD have only ever been
compared at the two frozen budget **labels** (1/120 and 6/120). B's earliness counters
are *identical* at both labels while its within-day forward false-alarm rate moves
4.55% → 12.50% of 176 bursts. Two points at two different false-alarm rates cannot
settle a trade-off, and read as a frontier the two existing points already suggest that
**B at 1/120 (4.55%, counters 9/5/3) beats B_MCD at 6/120 (7.76%, counters 9/8/3) on
both axes at once**. The question this addendum answers is therefore exactly:

> **At a matched within-day false-alarm rate, which arm is earlier?**

### 11.2 Pre-registration

| Item | Declared value |
|---|---|
| Arms | **B and B_MCD only** — the two live candidates. B2_IF is dominated by both on every Pareto criterion and is off the frontier. |
| Seeds | B deterministic (1 run, declared + rerun-verified); **B_MCD seeds 0, 1, 2**, mean ± sd. |
| **Pre-registered budget ladder** | **1, 2, 3, 4, 6, 9, 12, 18, 24 per 120 validation bursts** = 0.83, 1.67, 2.50, 3.33, 5.00, 7.50, 10.00, 15.00, 20.00 %. Contains **both frozen operating points** (1/120 primary, 6/120 secondary); the other seven rungs are diagnostic and roughly geometric so the *shape* of each curve is visible. `FRONTIER_BUDGETS` in `src/kamp/exp011_backbone_decision.py`. **Not adjusted after seeing any result.** |
| x axis | train-only **within-day FORWARD** false-alarm rate, denominator **176 normal bursts** (fit on normal 0–131, threshold on held-out normal 132–175, report on normal 176–351). Produced by `within_day_backbones`, i.e. EXP-010's own `_score_region` + `WITHIN_DAY` regions, swept over the ladder — **not a second implementation**. |
| y axis | the three earliness counters *"abnormal bursts **not yet alarmed** at prefix k"*, k = 2, 3, 4, denominator **21 abnormal bursts (one recording)**, from the fold's **SELECTION** blocks pooled over the rotation. `not_alarmed_by_n4` **is** FN, so TP/FN are contained in the counters and are also printed. |
| Evidence | **`selection/development` only.** Earliness thresholds come from the 120 normal validation bursts; within-day thresholds come from the held-out train slice 132–175. **No normal burst 472–598 and no abnormal report block is read by any threshold or by any selection in this section.** Every row carries `evidence_status`. |
| Frozen values | **unchanged.** n = 4 stays the primary decision prefix; 1/120 and 6/120 stay the only operating points; the ladder is a §E1-style sensitivity sweep and may not be adopted as an operating point without a gate decision. |
| Abstentions | count as **no alarm** and stay in the denominator (§E4). |
| **Reading rule, declared in advance** | A point is **dominated at a matched-or-better false-alarm rate** if the *other* arm has a rung whose within-day forward rate is **≤** this point's rate **and** whose three earliness counters are all **≤** this point's, with at least one strictly lower. Verdicts: (a) if every B_MCD rung is dominated and no B rung is → **B dominates, keep B and say why**; (b) if the reverse → **B_MCD dominates**; (c) if each arm dominates the other somewhere → **the curves cross**, and the team has a real choice at a **named** operating point, not a slogan. Dominance is computed on the **mean over the declared seeds**; with 3 seeds it is a ranking aid, not a guarantee. |
| Outputs | `results/g3/exp011_earliness_fp_frontier.csv`, `results/g3/fig_exp011_earliness_fp_frontier.png`, four new rows in `results/g3/exp011_sanity_checks.csv`. |
| §E9 checks declared in advance | (i) the two frozen rungs must reproduce `exp011_axis3b_within_day_backbones.csv` exactly (assertion, stops the run); (ii) identical-value trip — rungs that share an applied within-day budget must be explained; (iii) monotonicity — loosening the budget may not make an arm both later and quieter. |
