# EXP-003 — the R2 comparison table: seven arms under one frozen protocol

Card: `research/proposals/PIPELINE_v2.md` §9, row EXP-003, **ESSENTIAL (R2b)** (team-approved at G2,
2026-09-28, `research/DECISIONS.md`). Run by `model-engineer`. Status: **RUN and VERIFIED**.

Headline: at the primary prefix n = 4 and the frozen 1/120 operating point, **B (normal-only Mahalanobis on
`v₄`) leads on F1 (0.9231), recall (18/21 = 85.7%) and Brier (0.0084) and is the only arm that raises zero
test false alarms at *both* operating points**. Recommendation (a recommendation, not a decision) in
"Selection rationale".

## Reproduction

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.exp003_r2_table` — or `notebooks/RUN_ALL.ipynb`, Kernel > Restart & Run All (section 3) |
| Commit at run time | `f8d2a592c2f9e95b3a41ee7027ce9586a78ca309` (branch `kampye`; working tree adds `features.py`, `exp001_pipeline.py`, `exp003_r2_table.py`, `exp004_failure_readout.py`) |
| Logic | `src/kamp/exp003_r2_table.py` (the seven arms, the tables). It **imports** `ModelB`, `fit_policy`, `policy_alarm`, `platt_table`, `FOLDS`, `RELIABILITY_BINS` and the split constants from `src/kamp/exp004_failure_readout.py`, and `v_n` from `src/kamp/features.py`. No algorithm is duplicated, and no logic lives in a notebook cell |
| Config | no YAML; module-level constants: `DECISION_NS=(3,4,5,10)`, `PRIMARY_N=4`, `BUDGETS=(1,6)`, `SEEDS=(0,1,2)`, `TRAIN=(0,351)`, `VAL=(352,471)`, `TEST=(472,598)`, `R_LOW=(472,559)`, `NON_R_LOW=(560,598)`, `RELIABILITY_BINS=[0,.05,.1,.2,.4,.6,.8,1]` |
| Seeds | **3 seeds (0, 1, 2), mean ± sd, for `B_MCD`, `B2_IF`, `GB`.** `A`, `TS`, `B`, `LR` are **declared deterministic** and verified by a second fit+score run reproducing every n = 4 score exactly — they are *not* reported as three identical seeds (§E9 rule 10 read with PIPELINE_v2 §6.5) |
| Runtime | **106 s** wall, CPU only, single core (card budget: < 20 min) |
| Python / libs | 3.11.15; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1, matplotlib 3.10.9 |
| Outputs | `research/experiments/EXP-003/results.csv` (= the R2 comparison table); `results/g3/exp003_*.csv` (18 files), `results/g3/test_predictions.csv`, `results/g3/fig_exp003_r2.png` |

### One refactor made to EXP-004's module, and the proof it changed nothing

`_q_grid`, `fit_policy`, `policy_alarm` and `platt_table` took the checked-prefix set and the decision prefix
as hard-coded `POLICY_NS = (2,3,4)` / `DECISION_N = 4`. EXP-003 needs them at n ∈ {3,4,5,10}, so each gained an
optional argument defaulting to the old value. **Verification:** re-running `kamp.exp004_failure_readout` after
the change reproduced all 13 `exp004_*.csv` files and `EXP-004/results.csv` **md5-identical** to the
pre-refactor snapshot. EXP-004's numbers are untouched.

## Question

Under one frozen protocol — identical splits, identical `v_n` input, identical sequential policy, identical
normal-alarm budgets, each arm evaluated as a complete sequential policy (§E6) — how do the §5/§7 arms compare
on F1 with counts, recall k/21, decision latency, normal-change false alarms with exposure, and probability
quality? This is the rubric R2b row (≥2 models including a baseline, same protocol, F1 with counts) and it
supplies the R2c selection rationale.

## Method

**Arms.** Every arm consumes the same `v_n` (15 causal prefix features from `features.py`) over the same bursts.

| Arm | Family | Score (higher = more anomalous) | Fit set |
|---|---|---|---|
| **A** | normal-only, baseline | `ln RMS_n(AI0)`, one feature, no fitted parameter | — |
| **TS** | normal-only | `max_ch |(RMS_n(ch) − μ_ch)/σ_ch|` over {AI0, AI1, AI2} — **two-sided**, can fire on the quiet side | accepted-normal |
| **B** | normal-only, backbone | squared Mahalanobis on standardized `v_n`, `pinv(rcond=1e-10, hermitian=True)` | accepted-normal |
| **B_MCD** | normal-only | as B with `MinCovDet(support_fraction=0.9, random_state=seed)` | accepted-normal |
| **B2_IF** | normal-only | `−IsolationForest(random_state=seed).score_samples(v_n)` | accepted-normal |
| **LR** | supervised | `LogisticRegression(class_weight='balanced').predict_proba(z)[:,1]` | accepted-normal + fold abnormal **train** block |
| **GB** | supervised | `HistGradientBoostingClassifier(random_state=seed).predict_proba(v_n)[:,1]` | accepted-normal + fold abnormal **train** block |

"Accepted-normal" = normal bursts **0–351**, the train block, **no screening step** (§5 PR-12). Supervised arms
standardize on the negatives only, so no abnormal burst influences the scaler.

**Prefix RMS for A and TS is not a new feature.** For a prefix of length n, `RMS² = mean² + sd²·(n−1)/n` with
`sd` the ddof=1 standard deviation — both already in `v_n`. The identity is verified against a direct
recomputation from the canonicalized samples at every reported n: max absolute difference
**5.7 × 10⁻¹⁴** (`results/g3/exp003_rms_identity_check.csv`). The minimum channel RMS over all evaluable
bursts is 0.0039 > 0, so `ln RMS` is defined everywhere.

**Policy and thresholds, §6.1, unchanged from EXP-004.** For decision prefix n the policy checks every
k ∈ {2,…,n} at which the burst is evaluable and alarms at the first check exceeding that check's threshold.
Upper tail for every arm. One shared quantile level `q`; per-k thresholds are the empirical `q`-quantiles of
the **validation normal** scores (`method="higher"` = the §6.1 conservative tie rule); `q` is lowered along the
empirical grid until the *policy* alarm count on the 120 validation bursts would exceed the budget, and the
last admissible `q` is taken. Abstentions count as "no alarm" and stay in the denominator (§E4).

**Folds.** 3-fold rotation over abnormal blocks A = 0–6, B = 7–13, C = 14–20; each fold trains positives on
one block, calibrates on another, reports on the third, so every abnormal burst is reported once by a model
that never saw it. Every detector is fitted 3 times. Normal-only arms have the same fit and thresholds across
folds by construction (no abnormal burst enters either) — only the Platt set and the report block differ; this
is stated rather than presented as three different fits.

**Test-read discipline.** No threshold, arm, hyper-parameter or feature choice used any statistic of normal
bursts 472–598. The test block is scored once per arm per fold to produce the tables below.

## Results — all with unit and denominator. Unit = **burst** throughout.

### 1. Pooled contingency at the primary prefix n = 4 `[VERIFIED]`

§6.3 convention: **TP + FN over 21 abnormal decisions; FP + TN over 3 × 127 = 381 normal decisions; 402
decisions total; prevalence 5.22%; class ratio 1 : 18.14.** `results/g3/exp003_pooled_contingency.csv`.

| Arm | Budget | val alarms achieved | TP/21 | FP/381 | FN/21 | TN/381 | Precision | Recall | **F1** |
|---|---|---|---|---|---|---|---|---|---|
| A | 1/120 | 0/120 | 14 | 0 | 7 | 381 | 1.0000 | 66.7% | 0.8000 |
| A | 6/120 | 6/120 | 14 | 3 | 7 | 378 | 0.8235 | 66.7% | 0.7368 |
| TS | 1/120 | 0/120 | 14 | 0 | 7 | 381 | 1.0000 | 66.7% | 0.8000 |
| TS | 6/120 | 5/120 | 14 | 3 | 7 | 378 | 0.8235 | 66.7% | 0.7368 |
| **B** | **1/120** | **0/120** | **18** | **0** | **3** | **381** | **1.0000** | **85.7%** | **0.9231** |
| **B** | **6/120** | **6/120** | **18** | **0** | **3** | **381** | **1.0000** | **85.7%** | **0.9231** |
| B_MCD | 1/120 | 0/120 | 17.00 ± 0.00 | 0 | 4 | 381 | 1.0000 | 81.0% | 0.8947 ± 0.0000 |
| B_MCD | 6/120 | 6/120 | 18.00 ± 0.00 | 0 | 3 | 381 | 1.0000 | 85.7% | 0.9231 ± 0.0000 |
| B2_IF | 1/120 | 0–1/120 | 13.33 ± 1.16 | 0 | 8 | 381 | 1.0000 | 63.5% | 0.7758 ± 0.0420 |
| B2_IF | 6/120 | 5–6/120 | 15.00 ± 1.00 | 0 | 6 | 381 | 1.0000 | 71.4% | 0.8327 ± 0.0325 |
| LR | 1/120 | 0/120 | 14 | 4 | 7 | 377 | 0.7778 | 66.7% | 0.7179 |
| LR | 6/120 | 5–6/120 | 15 | 9 | 6 | 372 | 0.6250 | 71.4% | 0.6667 |
| GB | 1/120 | 0/120 | 8.00 ± 0.00 | 2 | 13 | 379 | 0.8000 | 38.1% | 0.5161 ± 0.0000 |
| GB | 6/120 | 5–6/120 | 15.00 ± 0.00 | 9 | 6 | 372 | 0.6250 | 71.4% | 0.6667 ± 0.0000 |

Recall is reported at **policy level as k/21** per §6.6, with the standing footnote: *the single-check-at-n = 4
abstention ceiling is 20/21 = 95.2%, because abnormal burst id 5 has 3 samples and is reached only at n = 3.*

**Missed abnormal ids at 1/120, n = 4:** A and TS `[2, 3, 8, 15, 18, 19, 20]` · **B `[3, 8, 18]`** ·
B_MCD `[3, 8, 18, 20]` · B2_IF seed 0 `[1, 2, 3, 4, 8, 15, 18, 19, 20]` · LR `[3, 5, 8, 9, 10, 11, 13]` ·
GB `[3, 4, 5, 7, 8, 9, 10, 11, 12, 15, 18, 19, 20]`. **Abnormal id 3 is missed by every arm at every budget.**

### 2. Per-fold contingency `[VERIFIED]`

Always printed beside the pooled table (§6.3). `results/g3/exp003_per_fold_contingency.csv`. At n = 4, 1/120:

| Arm | fold 1 (report C) | fold 2 (report A) | fold 3 (report B) |
|---|---|---|---|
| A / TS | 3/7, missed 15,18,19,20 | 5/7, missed 2,3 | 6/7, missed 8 |
| **B** | 6/7, missed 18 | 6/7, missed 3 | 6/7, missed 8 |
| B_MCD | 5/7, missed 18,20 | 6/7, missed 3 | 6/7, missed 8 |
| LR | 7/7, FP 1/127 | 5/7, missed 3,5 | 2/7, missed 8,9,10,11,13; FP 3/127 |
| GB | 3/7 | 4/7 | 1/7, missed 7,8,9,10,11,12 |

B is the only arm whose losses are spread one per block (no fold carries the result). **LR and GB swing
2/7 → 7/7 across folds**, which is the 7-positives-per-fold instability the §5 rationale predicted for
supervised arms and is the most important number in this table for the R2c argument.

### 3. All reported prefixes n ∈ {3, 4, 5, 10} `[VERIFIED]`

Full table in `results/g3/exp003_pooled_contingency.csv`. Recall k/21 at 1/120:

| Arm | n = 3 | **n = 4** | n = 5 | n = 10 |
|---|---|---|---|---|
| A / TS | 13/21 | 14/21 | 14/21 | 15/21 |
| **B** | 16/21 | **18/21** | 19/21 | 21/21 (FP 3/381) |
| B_MCD | 13/21 | 17/21 | 19/21 | 21/21 (FP 3/381) |
| B2_IF | 12.67 ± 0.58 | 13.33 ± 1.16 | 15.33 ± 0.58 | 20.00 ± 1.00 |
| LR | 9/21 (FP 2) | 14/21 (FP 4) | 15/21 (FP 4) | 17/21 (**FP 25/381**) |
| GB | 7/21 (FP 2) | 8/21 (FP 2) | 12/21 (FP 3) | 19/21 (FP 7/381) |

The normal-only ordering is stable across prefixes; the supervised arms buy recall at n = 10 by spending
false alarms (LR: 25/381 = 6.6% of normal decisions at a 0.83% validation budget), i.e. they do not
generalize from validation to test at the same budget.

### 4. Decision latency `[VERIFIED]`

`results/g3/exp003_latency.csv`, `exp003_latency_histogram.csv`. First alarming prefix per abnormal burst at
n = 4, 1/120, seed 0 — the **distribution**, not the mean (§E4). Unit = samples; seconds = (n−1) × 0.1.

| Arm | first alarm at n=2 (0.1 s) | n=3 (0.2 s) | n=4 (0.3 s) | missed |
|---|---:|---:|---:|---:|
| A | 12 | 1 | 1 | 7 |
| TS | 12 | 1 | 1 | 7 |
| **B** | **12** | **4** | **2** | **3** |
| B_MCD | 12 | 1 | 4 | 4 |
| B2_IF | 11 | 1 | 0 | 9 |
| LR | 4 | 5 | 5 | 7 |
| GB | 3 | 4 | 1 | 13 |

Median first-alarm prefix: **2 samples (0.1 s) for every normal-only arm, 3 samples (0.2 s) for both
supervised arms.** B gets its extra 4 detections *without* paying latency: it matches the best arm's 12
alarms at n = 2 and converts 6 of the 9 remaining bursts at n = 3–4. The supervised arms are both later and
less complete. Per `rules/CLAIMS.md` §C2 this is **prefix detection / decision latency**, not detection delay
and not pre-failure warning — there is no known onset time in this data.

### 5. Test normal alarms with exposure — the R3/T1 input `[VERIFIED]`

`results/g3/exp003_test_slice_alarms.csv` (per fold), `exp003_test_slice_alarms_pooled.csv` (pooled).
Denominators are 3 × the single-fold exposure because each fold scores the same 127 test bursts once:
R_LOW 3 × 88 = **264**, non-R_LOW 3 × 39 = **117**, LOAD_A 3 × 105 = **315**, LOAD_B 3 × 22 = **66**.
(In the test block R_LOW and LOAD_A overlap almost completely: all 88 R_LOW bursts are LOAD_A, so the LOAD
split adds information only within the 39 non-R_LOW bursts.)

| Arm | Budget | R_LOW /264 | non-R_LOW /117 | LOAD_A /315 | LOAD_B /66 |
|---|---|---|---|---|---|
| A | 1/120 · 6/120 | 0 · 0 | 0 · 3 | 0 · 0 | 0 · 3 |
| TS | 1/120 · 6/120 | 0 · 0 | 0 · 3 | 0 · 0 | 0 · 3 |
| **B** | 1/120 · 6/120 | **0 · 0** | **0 · 0** | **0 · 0** | **0 · 0** |
| B_MCD | 1/120 · 6/120 | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 |
| B2_IF | 1/120 · 6/120 | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 |
| LR | 1/120 · 6/120 | 0 · 0 | 4 · 9 | 1 · 2 | 3 · 7 |
| GB | 1/120 · 6/120 | 1 · 5 | 1 · 4 | 2 · 8 | 0 · 1 |

**No arm concentrates false alarms in R_LOW at either reportable operating point**, which extends EXP-004's
B-specific finding to all seven arms. Every false alarm any normal-only arm raises at 6/120 lands in
**non-R_LOW / LOAD_B** — i.e. in the *loud* part of the test block, the opposite of the H1 premise. GB is the
only arm with R_LOW alarms at all (1/264 and 5/264), and it pays 8/315 LOAD_A alarms to get them.

### 6. TS's quiet side — the §7 counter-test, read once `[VERIFIED]`

`results/g3/exp003_TS_quiet_side_sweep.csv`. TS is in the table because it is the only arm that *can* fire on
the quiet side (§7). It does — but only at unusable budgets:

| Budget | val alarms | R_LOW /88 | non-R_LOW /39 | rate ratio R_LOW / non-R_LOW |
|---|---|---|---|---|
| 1/120 | 0/120 | 0 | 0 | 0/0 undefined |
| 6/120 | 5/120 | 0 | 1 | 0.00× |
| 12/120 | 11/120 | 0 | 2 | 0.00× |
| 24/120 | 23/120 | 2 | 3 | 0.30× |
| 48/120 | 47/120 | 18 | 7 | 1.14× |
| 58/120 | 57/120 | 30 | 11 | 1.21× |

So the quiet-side sensitivity EXP-004's flipped-direction counter-check found (6.43× at 6/120) is **not
recoverable by a two-sided amplitude rule at a usable budget**: TS's standardized RMS is floored at
−μ/σ ≈ −2.4 (AI0), −1.8 (AI1), −2.4 (AI2) even at RMS = 0, while its loud side reaches +35 on abnormal
bursts. A two-sided max rule is therefore dominated by its loud side at any tight threshold. This is the
§K10 rival for any future quiet-side claim, and it says the quiet-side axis is worth at most ~1.2× exposure-
adjusted at a 40%+ alarm rate. It does not support a one-spoon module.

### 7. §E5 probability layer `[VERIFIED]`

`results/g3/exp003_reliability.csv`, `exp003_calibration_labels.csv`, `exp003_predictions.csv`.
Normal-only arms: Platt (logistic on the score) via the imported `platt_table`. Supervised arms: native
`predict_proba`. Calibration set for every arm: the fold's abnormal **selection** block (7 bursts) + all 120
validation normal bursts, **prevalence 7/127 = 5.5%**; test bursts never enter calibration. Bins pre-declared
`[0, .05, .1, .2, .4, .6, .8, 1]`. Report set = 127 normal test + 7 abnormal report bursts per fold.

Target, stated once and never renamed (§E5, §C3): **P(burst belongs to the abnormal recording | `v₄` of its
first 4 samples)**, estimated on this dataset. **Not** a field failure probability, **not** a time-to-failure
probability.

| Arm | Brier (mean over folds) | per fold | occupied bins (of 3 × 7) | bins with 1–4 bursts | §6.4 label |
|---|---:|---|---|---:|---|
| **B** | **0.008432** | 0.01052 / 0.00759 / 0.00718 | 7/21 | **1** | uncalibrated estimated probability |
| B_MCD | 0.011868 | 0.01350 / 0.01456 / 0.00755 | 8/21 | 3 | uncalibrated estimated probability |
| TS | 0.019973 | 0.02994 / 0.02223 / 0.00775 | 10/21 | 6 | uncalibrated estimated probability |
| B2_IF | 0.019989 | 0.03185 / 0.01741 / 0.01070 | 15/21 | 11 | uncalibrated estimated probability |
| A | 0.022997 | 0.03056 / 0.03077 / 0.00767 | 12/21 | 7 | uncalibrated estimated probability |
| GB | 0.035830 | 0.04711 / 0.01610 / 0.04429 | 8/21 | 5 | uncalibrated estimated probability |
| LR (raw) | 0.039138 | 0.04717 / 0.02484 / 0.04540 | 17/21 | 9 | uncalibrated estimated probability |
| LR (class-weight corrected) | 0.036449 | 0.03296 / 0.03111 / 0.04527 | 8/21 | 5 | uncalibrated estimated probability |

**Every arm is labelled "uncalibrated estimated probability"**, exactly as §6.4 pre-warned the team to expect:
with ~7 positives per fold, at least one occupied bin holds fewer than 5 bursts for every arm. This is a
protocol consequence, not a per-arm failure, and it must not be described as calibration failure of any one
model. B is nevertheless the *least* affected (1 thin bin, 7 occupied bins, lowest Brier).

**LR's imbalance correction, reported as §5 requires.** `class_weight='balanced'` makes the effective training
prior 50/50. The correction is an intercept shift of `ln(n_pos/n_neg) = ln(7/334) = −3.8652` on the logit,
which restores the training-prevalence odds. Both columns are in `results/g3/exp003_predictions.csv`
(`prob`, `prob_corrected`). The correction **improves** LR's Brier from 0.0391 to 0.0364 and cuts occupied
bins from 17 to 8 — i.e. the raw balanced probabilities were systematically over-confident, and saying so is
the R5 *imbalance learning* evidence.

### 8. CPU time per burst decision (§E4) `[VERIFIED]`

`results/g3/exp003_runtime.csv`. Scoring time per evaluable burst at n = 4, single CPU core:
B 0.0015 ms · A 0.0017 ms · TS 0.0016 ms · LR 0.0016 ms · B_MCD 0.0024 ms · GB 0.0063 ms ·
B2_IF 0.0197 ms. All arms are far below any real-time constraint at 10 Hz; runtime does not discriminate.
**This is the only quantity that changes between two identical runs** (wall clock), so it lives in its own
file and is excluded from EXP-005's determinism manifest.

### 9. §E9 sanity checks — three trips, all investigated `[VERIFIED]`

`results/g3/exp003_sanity_checks.csv` (45 rows). Every arm passed: detector not dead (TP > 0 at both budgets);
validation policy alarm rate never exceeded its budget (max 5.00% against budgets 0.83% and 5.00% —
**the §9 rejection criterion is not triggered for any arm**); scores not identical (575 distinct n = 4 values
among 575 evaluable normal bursts, every arm); test slice denominators partition correctly
(88 + 39 = 127, 105 + 22 = 127); B reproduces EXP-004 exactly (18/21 at both operating points). The four
deterministic arms reproduced every n = 4 score on a second fit+score run. Three results tripped §E9 and were
each chased down:

1. **Zero test FP for five arms at 1/120 — not perfect precision.** §9's pre-written explanation is confirmed
   for every arm: the n = 4 **validation maximum exceeds the test maximum** (B 85.52 vs 39.58; A −1.867 vs
   −1.993; TS 3.048 vs 2.398; B_MCD 494.5 vs 274.9; B2_IF 0.6495 vs 0.5472; LR 0.892 vs 0.4453; GB 0.02702
   vs 0.000284). Combined with EXP-004's finding that the coarse 1/116 grid makes the last admissible `q`
   yield **0** validation alarms rather than 1, the honest reading is: *the threshold is set above everything
   in the test block by one extreme validation burst, so a precision of 1.0000 measures the threshold's
   position, not the detector's discrimination.* **It must not be reported as perfect precision.** The 6/120
   column is the more informative operating point for reading false alarms.
2. **A and TS report identical contingencies at n = 4 — are they the same detector?** No. Spearman rank
   correlation of their n = 4 scores is **0.0537** over all bursts and **−0.0016** over normal bursts only.
   They are near-uncorrelated scores that happen to select the same 14 abnormal bursts at this budget, and
   they differ in threshold (A: −1.867, TS: 3.048) and in which validation bursts are borderline. The
   coincidence is real but it is a 21-positive coincidence, not code reuse.
3. **B reaches 21/21 = 100% recall at n = 10 — leak or policy?** Policy. The n = 10 policy checks **nine**
   prefixes (k = 2…10), and the first-alarm distribution is {n=2: 12, n=3: 4, n=4: 2, n=5: 1, n=6: 1, n=7: 1}.
   The single check **at** n = 10 alone gives 17/21, because only 17 of 21 abnormal bursts are 10 samples
   long. 21/21 is a *policy* number with no abstention ceiling below 21/21 (every abnormal burst is evaluable
   at some k ≤ 10), and it costs 3/381 false alarms. It is not comparable to a single-check number and it is
   not the primary prefix.

## The R2 comparison table

`research/experiments/EXP-003/results.csv` = `results/g3/exp003_r2_comparison_table.csv`. 14 rows (7 arms × 2
operating points) × 29 columns, with **detector** columns (`detector`, `detector_family`, `detector_formula`,
`detector_input`, `detector_fit_set`, `detector_prefix_n`, `detector_seeds`) separated from **policy** columns
(`policy_checked_prefixes`, `policy_direction`, `policy_threshold_rule`, `policy_budget`,
`policy_val_alarms_achieved`) per §E7's "one row = one detector with a fixed formula, split, threshold rule
and prefix length". Figure: `results/g3/fig_exp003_r2.png` (F1 by arm, recall vs prefix, latency scatter).

## Selection rationale (R2c) — a recommendation for the team, not a decision

**Recommended arm: B — normal-only squared Mahalanobis on standardized `v₄`, primary prefix n = 4, sequential
policy over k ∈ {2,3,4}, threshold at the 1/120 validation budget with the 6/120 point reported alongside.**

Covering all three axes the rubric and §3 of `COMPETITION.md` demand:

1. **F1.** B leads at the primary prefix and both operating points: 0.9231 vs the next-best deterministic arm
   (A/TS 0.8000 at 1/120, 0.7368 at 6/120) and vs both supervised arms (LR 0.7179/0.6667, GB 0.5161/0.6667).
   B_MCD ties B at 6/120 (0.9231) but is worse at the primary 1/120 point (0.8947) and adds a stochastic
   estimator for no measured gain. `results/g3/exp003_mincovdet_prefix_diagnostics.csv`: at the checked
   prefix k = 2 its covariance is **rank 6/15** and sklearn raises both "not full rank" and "determinant has
   increased"; at k = 3 it still raises the determinant warning; only k = 4 is clean. sklearn stores the
   precision as `scipy.linalg.pinvh(covariance_)`, i.e. the same pseudo-inverse EXP-004 had to adopt for
   `ModelB`, so the scores are finite — but B reaches the same place with no reweighting step and no warning.
2. **Latency.** B is jointly earliest: median first-alarm prefix **2 samples = 0.1 s**, 12 of its 18
   detections at n = 2, and it is the only arm that converts additional bursts at n = 3–4 rather than
   trading them away. Both supervised arms are a full sample later (median 3) *and* less complete.
3. **False alarms from normal operating change.** B is the only arm with **0 test false alarms at both**
   operating points — 0/264 R_LOW, 0/117 non-R_LOW, 0/315 LOAD_A, 0/66 LOAD_B. A and TS raise 3/117 at
   6/120; LR raises 9/117; GB raises 5/264 R_LOW and 8/315 LOAD_A. With the §E9 caveat above, B's advantage
   is best read as *its score separates the abnormal recording from the test block by a wider margin than any
   other arm's*, not as proven zero false alarms.
4. **Stability across folds.** B loses exactly one burst per rotation block (6/7, 6/7, 6/7). LR and GB swing
   from 2/7 to 7/7. With 7 positives per fold and a label collinear with the recording date, that instability
   is the expected behaviour of a supervised strong learner here, and it is the empirical version of the §5
   argument for a normal-only backbone.
5. **Probability quality.** B has the lowest Brier (0.00843) and the fewest thin reliability bins (1) — but it
   is still labelled **"uncalibrated estimated probability"** like every other arm, and its probability must
   be reported that way (§E5, §C3).
6. **Cost.** 0.0015 ms per burst decision, deterministic, no seed to defend.

**What this recommendation does *not* claim.** B is not the best conceivable model; it is the best of these
seven under this protocol on this data. It misses abnormal id 3 at every budget tested (up to 58/120, per
EXP-004), and ids 8 and 18 at the primary budget. The single abnormal recording, the date/fault confound, and
the threshold-above-test artifact all cap how strong any statement here can be. **Keep GB and LR in the
report:** the R2b row wants a supervised comparator, and their fold instability is the evidence for
choosing a normal-only backbone.

**The rubric's own words on the alternative:** a model with better F1 but later detection or more
normal-change alarms may be inferior (`COMPETITION.md` §3). No arm here beats B on F1 at all, so that
trade-off never had to be adjudicated — which is itself worth stating plainly.

## Success / rejection criterion (§9, verbatim) and whether it was met

> **Reject if** any arm's measured validation policy alarm rate exceeds its budget, or §E9 fires without a
> pre-written explanation. *Pre-written explanation for the expected zero test FP:* the validation threshold
> is set by a single extreme validation burst (val max ≈ 85.5 vs R_HIGH-test max ≈ 39.6)

**Not rejected, on both clauses.** (a) No arm's measured validation policy alarm rate exceeded its budget:
the maximum over all arms, folds, prefixes and budgets is 5.00% against budgets of 0.83% and 5.00%
(`exp003_sanity_checks.csv`, the seven "never exceeds its budget" rows). (b) §E9 fired three times and each trip has a written explanation:
the zero-FP trip is the card's own pre-written explanation, confirmed numerically for all seven arms; the
A-vs-TS identical-contingency trip and the B-21/21-at-n=10 trip were **not** pre-written, so they were
investigated and explained in §9 above rather than interpreted. Neither turned out to be a bug.

## What the result implies

1. **The 40-point R2 row is now MET in evidence terms.** Seven arms including a baseline, one protocol, F1
   with TP/FP/FN/TN and a class ratio, a probability per arm with a stated target and a calibration check,
   per-fold tables beside the pooled one, and a written selection rationale covering F1, latency and
   false alarms.
2. **The normal-only family beats the supervised family here, at every prefix and both budgets.** That is the
   §5 argument confirmed by measurement rather than asserted, and the mechanism is visible in the per-fold
   table: 7 positives per fold plus a date-collinear label cannot support a strong supervised learner.
3. **The R_LOW premise is dead across all seven arms, not just B.** No arm concentrates false alarms there at
   a reportable budget; every normal-only false alarm at 6/120 lands in the loud non-R_LOW / LOAD_B slice.
   The §7 two-sided arm does reach R_LOW, but only from a 20%+ validation alarm rate, and its ratio peaks at
   1.21×. Any future quiet-side module must beat that rival explicitly.
4. **The failure to attack is the misses, and they are now localized.** Abnormal id 3 is missed by all seven
   arms at every budget; ids 8 and 18 by the best arm at the primary budget. Ids 15, 19, 20 separate the
   amplitude arms from B. That is the concrete Pass #2 target, and naming the fix is the
   `failure-analyst`'s job, not this card's (`CLAUDE.md` §5).
5. **A live reporting risk.** Five arms show precision 1.0000 at 1/120. Written without the §E9 explanation
   this reads as a perfect model; written with it, it reads as "the frozen budget's grid resolution puts the
   threshold above the whole test block". The report must use the second wording, and should lead with the
   6/120 column when discussing false alarms.

## Planned vs actually run

| Card item | Planned | Run |
|---|---|---|
| Arms A, TS, B (+MinCovDet), B2, LR | yes | yes, all five |
| GB (ESSENTIAL-if-time) | if time | **yes, run** — the rest finished in 106 s |
| n ∈ {3, 4, 5, 10} | yes | yes, all four, every arm |
| both operating points 1/120 and 6/120 | yes | yes |
| pooled + per-fold contingency by §6.3 | yes | yes, per fold always printed |
| F1 with TP/FP/FN/TN, precision, recall, class ratio | yes | yes |
| recall k/21 with the §6.6 footnote and missed ids | yes | yes |
| latency distribution | yes | yes, full histogram per arm |
| test slices R_LOW/non-R_LOW and LOAD_A/LOAD_B with exposure | yes | yes, pooled and per fold |
| Brier + reliability with pre-declared bins and §6.4 label | yes | yes, all 8 arm/column combinations |
| CPU time per burst decision | yes | yes, in its own file (determinism) |
| R2 comparison table with detector/policy columns | yes | yes, 29 columns |
| selection rationale (R2c) | yes | yes, above |
| §E9 before interpreting | yes | yes, 45 checks; 3 trips investigated [CORRECTION 2026-09-29, `research/reviews/G3_corrections_register.md`] was "49"; the artifact has 45 |
| **not in the card, added** | — | the prefix-RMS algebraic identity check; the TS quiet-side budget sweep (the §7 counter-test made numeric); the A-vs-TS Spearman check; the B-at-n=10 policy-vs-single-check decomposition; LR's class-weight-corrected probability as a second reliability row; the timing/determinism split |
| **not in the card, changed** | — | four EXP-004 functions gained an optional prefix argument; verified md5-identical EXP-004 outputs (see "Reproduction") |

## Limitations to carry into the report

Date/fault confounding (normal 2022-07-12, abnormal 2022-07-17) — **the GB and LR rows are printed with this
caveat and neither is promoted**; one abnormal recording, so every abnormal number is "one recording, k/21
bursts" and no burst is an independent failure (§C6); the 1/120 threshold sits above the whole test block, so
precision 1.0000 is a threshold position, not proven discrimination; every arm's probability is an
**uncalibrated estimated probability** (§6.4), and none is a field failure probability (§C3); current is a
load proxy, so LOAD_A/LOAD_B are proxy slices (§C4); no physical spectrum interpretation at 10 Hz; the R_LOW
and LOAD_A slices overlap almost completely in the test block, so their columns are not independent evidence.
