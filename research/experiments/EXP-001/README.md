# EXP-001 — Shared pipeline: canonicalize → bursts → `v_n` → split manifest

Card: `research/proposals/PIPELINE_v2.md` §9, row EXP-001 (team-approved at G2, 2026-09-28,
`research/DECISIONS.md`). Run by `model-engineer`. Status: **RUN and VERIFIED**.

## Reproduction

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.exp001_pipeline` — or `notebooks/EXP-001.ipynb`, Run All |
| Commit at run time | `f8d2a592c2f9e95b3a41ee7027ce9586a78ca309` (branch `kampye`, working tree adds the two new modules) |
| Logic | `src/kamp/features.py` (pipeline), `src/kamp/exp001_pipeline.py` (this experiment); both import `src/kamp/data_audit.py::canonicalize / drop_exact_duplicate_rows / assign_bursts` — nothing is reimplemented inline |
| Config | no YAML; every constant is a named module-level constant, reproduced in this file |
| Seeds | **none needed — the whole card is deterministic.** No sampling, no randomized estimator. Verified by rerun in EXP-004 §7 on the same feature path |
| Runtime | **2.2 s** wall, CPU only (card budget: < 5 min) |
| Python / libs | 3.11.15; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1 |
| Headless check | `jupyter nbconvert --to notebook --execute notebooks/EXP-001.ipynb` completes without error |
| Outputs | `results/g3/exp001_*.csv` (13 files) |

## Question

Does the shared pipeline every later arm will use satisfy the frozen protocol — canonicalization before any
feature, strictly causal prefixes, burst counts and evaluable counts matching the data contract — and what
are the three quantities the proposal needs frozen before EXP-004 (E3a slopes, the unevaluable abnormal
bursts, the legal low-amplitude run)?

## Method

1. **Loading path** (`features.load_canonical_bursts`): raw CSV → `data_audit.canonicalize()` →
   `drop_exact_duplicate_rows()` → `assign_bursts(dt > 0.2 s)`. Identical order to
   `data_audit.py::main`, so burst ids match `data/processed/split_manifest_v1.csv` exactly; the module
   asserts that every burst length agrees with the manifest.
2. **`v_n`** (`features.v_n_for_recording`): per channel ∈ {AI0_Vibration, AI1_Vibration, AI2_Current},
   {mean, sd (ddof=1), min, max, mean |first difference|} over samples 1…n → 15 features. Defined for
   n ≥ 2. Bursts shorter than n get NaN features and `evaluable=False`; they stay in the frame so they stay
   in every denominator (§E4). `n_samples` is carried for bookkeeping and is **never** a model input.
3. **Causality probe** (new, not in the card, added to make the §9 rejection criterion testable rather than
   asserted): recompute `v_4` on a copy of the samples in which every row at within-burst position > 4 is
   replaced by NaN. If any feature read the future the values would change.
4. **Protocol used:** `rules/EVALUATION.md` §E1–§E2 FROZEN 2026-09-28; `rules/DATA.md` §D2.1
   canonicalization; §D6 causal prefix availability.

## Results

All counts carry a unit and a denominator (`rules/CLAIMS.md` §C1, §E7).

### 1. Leakage probes (unit = row; denominators 20,000 normal / 600 abnormal) `[VERIFIED]`

`results/g3/exp001_leakage_probe.csv`, byte-identical at 2 dp to `results/g1/03_leakage_probe.csv`.

| Stage | Probe | normal % rows | abnormal % rows |
|---|---|---:|---:|
| raw | L1: AI2_Current on 1e7/2²³ grid | 0.18 | 100.00 |
| raw | L2: AI0_Vibration on 1e-6 grid | 100.00 | 1.50 |
| raw | L2: AI1_Vibration on 1e-6 grid | 100.00 | 0.83 |
| **canonicalized** | **L1** | **100.00** | **100.00** |
| **canonicalized** | **L2 (AI0)** | **100.00** | **100.00** |
| **canonicalized** | **L2 (AI1)** | **100.00** | **100.00** |

All three probes read exactly 100.00% for **both** files after canonicalization. The single-sample
file-identification fingerprint is gone.

Duplicate-row drop, for the record (unit = row): normal 1 of 20,000 dropped → 19,999 kept; abnormal 0 of 600.

### 2. Evaluable counts vs `research/data_contract_v1.md` §10 `[VERIFIED]`

`results/g3/exp001_evaluable_counts.csv`. Unit = burst; denominators 599 normal / 21 abnormal.

| n | seconds | normal evaluable | abnormal evaluable | matches contract |
|---:|---:|---|---|---|
| 2 | 0.1 | 590/599 (98.5%) | 21/21 (100.0%) | yes |
| 3 | 0.2 | 583/599 (97.3%) | 21/21 (100.0%) | yes |
| **4** | **0.3** | **575/599 (96.0%)** | **20/21 (95.2%)** | **yes** |
| 5 | 0.4 | 570/599 (95.2%) | 18/21 (85.7%) | yes |
| 10 | 0.9 | 530/599 (88.5%) | 17/21 (81.0%) | yes |

n = 4 gives 575/599 and 20/21 as the contract requires. Bursts: 599 normal / 21 abnormal, unchanged.

### 3. Abnormal bursts unevaluable at n = 4 (unit = burst; denominator 21) `[VERIFIED]`

`results/g3/exp001_unevaluable_abnormal_n4.csv`.

| burst id | n_samples | evaluable at n = 4 |
|---:|---:|---|
| 5 | 3 | no |

Exactly one. **The proposal's §6.6 assertion "abnormal burst id 5 has 3 samples" is CONFIRMED.**

All 21 abnormal burst lengths, sorted: `[3, 4, 4, 8, 10, 15, 15, 18, 24, 25, 28, 31, 36, 40, 42, 47, 50, 50,
50, 50, 50]`. The bursts with length < 5 (lost at n = 5) are ids 0 (4), 5 (3), 10 (4) — which is why the
abnormal evaluable count drops 20 → 18 between n = 4 and n = 5.

Also confirmed, for EXP-004's threshold resolution: the validation normal bursts shorter than 4 samples are
ids **370, 382, 394, 416**, each of length **1** — exactly the four the proposal §6.1 names. Effective
resolution **1/116 = 0.86%** alongside the nominal 1/120 = 0.83%.

### 4. E3a — burst-RMS log–log regression, `ln RMS AI0` on `ln RMS AI2` `[VERIFIED]`

`results/g3/exp001_e3a_loglog_slopes.csv`. OLS; unit = burst; slope is a dimensionless power-law exponent.
Whole-burst RMS is used **only** to define regimes and reproduce this relation; it is never a model input
(§D6). The per-burst RMS agrees with `split_manifest_v1.csv` to 1e-6.

| Slice | n bursts | slope | Pearson r |
|---|---:|---:|---:|
| (a) all normal 0–598 | 599 | **0.6873** | 0.6187 |
| (b) train 0–351 | 352 | **0.4831** | 0.5842 |
| (c) train half 1, 0–175 | 176 | 0.4921 | 0.5748 |
| (d) train half 2, 176–351 | 176 | 0.4717 | 0.5921 |
| (e) validation 352–471 | 120 | 0.6505 | 0.6202 |
| (f) R_LOW 472–559 | 88 | 1.9257 | 0.7933 |
| (g) test non-R_LOW 560–598 | 39 | 0.2698 | 0.3791 |
| abnormal 0–20 `[exploratory]` | 21 | −0.3031 | −0.1506 |

**The proposal's claims are CONFIRMED to 3 dp: ~0.687 all (0.6873) and ~0.483 train (0.4831).** The three
legal within-day refits (c, d, e) are 0.4921 / 0.4717 / 0.6505, mean 0.5381, deviations 0.046 / 0.066 /
0.112 — all inside ±0.15 and all excluding 0, so the §4c stability criterion would be met on this
whole-burst fit. That is **not** the EXP-002 gate, which requires the same at n = 4 with a bootstrap CI, and
EXP-002 does not run (see the implication below).

### 5. FROZEN legal low-amplitude run `[VERIFIED]`

§7 definition, applied with no judgement calls: sliding windows of exactly 20 consecutive burst ids within
0–351; statistic = median of per-burst RMS AI0 (canonicalized, whole burst); lowest statistic wins; ties →
lowest starting id. `results/g3/exp001_legal_low_run.csv`, full auditable scan in
`exp001_low_run_window_scan.csv` (333 windows).

| Quantity | Legal low run | R_LOW 472–559 |
|---|---|---|
| Burst ids | **131–150** | 472–559 |
| Exposure | 20 bursts of 352 train bursts | 88 bursts of 599 normal bursts |
| Median burst RMS AI0 (channel units) | **0.061671** | **0.037709** |
| Fraction below the training 5th percentile of burst RMS AI0 (= 0.036343) | **20.0% = 4/20 bursts** | **42.0% = 37/88 bursts** |

Train median burst RMS AI0 is 0.072341 (352 bursts). So the legal run is 15% quieter than train median;
R_LOW is 48% quieter. The runner-up window (132–151) has an identical median to 6 dp, and the tie rule
selected the lower start id, as specified.

**Stated plainly, as §7 requires: the legal run is not a proxy for R_LOW.** Its median RMS AI0 is 1.64× that
of R_LOW, and it holds half the sub-p5 fraction. It can only characterize how a detector behaves as amplitude
falls somewhat; it cannot stand in for the sustained regime.

### 6. Causality probe `[VERIFIED]`

`results/g3/exp001_causality_probe.csv`. Erasing every sample after position 4 inside every burst leaves
`v_4` bit-identical for both recordings (599 and 21 bursts, max abs diff 0.0). No feature reads the future.

## Success / rejection criterion (§9, verbatim) and whether it was met

> **Reject if** a probe deviates from ~100%, if any feature is computable from data outside samples 1…n, or
> if burst/evaluable counts disagree with the contract.

| Criterion | Measured | Verdict |
|---|---|---|
| a probe deviates from ~100% | all 6 canonicalized probe cells read 100.00% | not triggered — **PASS** |
| a feature computable from outside samples 1…n | future-erasure probe: max abs diff 0.0 on 620 bursts | not triggered — **PASS** |
| burst/evaluable counts disagree with the contract | 5 of 5 prefixes match; 599/21 bursts | not triggered — **PASS** |

**Verdict: PASS.** The pipeline is accepted as the shared path for every later arm.

## What the result implies

1. Every arm in the R2 table can be built on `features.build_v_n(n)` without re-deriving canonicalization,
   bursting or causality. EXP-004 already does.
2. Two proposal assertions previously carried as prototype-grade are now `[VERIFIED]` in this repo: abnormal
   burst id 5 has 3 samples, and the four 1-sample validation bursts are 370/382/394/416. The §6.1
   "effective 1/116" and the §6.6 recall footnote are both correct as written.
3. **E3a is confirmed, and the correction it encodes matters.** The all-burst slope 0.6873 is inflated
   relative to the train-only 0.4831 by the very R_LOW regime the vacated C candidate targeted (R_LOW's own
   slope is 1.9257). Any future claim about the load law must quote the train-only figure.
4. The frozen legal low-amplitude run is 131–150, and it is a **weak** proxy by its own numbers. Any
   statement about detector behaviour under a quiet regime that relies on it must carry both distance
   numbers above.
5. Nothing here reads the test block for any tuning or selection purpose. Slices (f) and (g) of the E3a table
   and the R_LOW column of §5 are **reporting** reads under the §7 restatement of the test-read budget, not
   selection reads; no threshold, feature or arm choice in EXP-004 uses them.

## Deviation from the card

The card lists five outputs. This run produced all five, plus one addition and one clarification:
- **Added:** the causality probe (§6 above). Without it, "no feature is computable from data outside samples
  1…n" would be an assertion about the code rather than a measurement.
- **Clarified:** the card does not say whether whole-burst RMS may be computed at all. It is computed here
  only for the E3a relation and the regime definitions, both of which the card itself requires, and it is
  physically separated from `FEATURE_COLS` so no model can consume it.
