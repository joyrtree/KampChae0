# rules/EVALUATION.md — Frozen Protocol, Metrics, Probability

Owner of: evaluation numbers and procedures. The procedure for running comparisons is in `.claude/skills/kamp-evaluation/SKILL.md`.

## E0. Status of this file

Values marked **PROPOSED** are starting defaults written before the data contract.
- **Who decides:** at G1 the `data-engineer` keeps or changes each value from data evidence, using the criteria in this file, and writes the rationale in the data contract. The team then approves or overrides at the G1 gate; only then is a value **FROZEN** with the date.
- **When:** from data inspection only, before any model is trained or scored. A value chosen after seeing model results is invalid.
- After freezing, a change needs a gate decision and invalidates comparisons made under the old value.
- **G1 was decided on 2026-09-28** (`research/DECISIONS.md`): the team APPROVED `research/data_contract_v1.md` §16
  with one override (primary decision prefix n = 5 → **n = 4**). §E1–§E5 below are FROZEN as of that date.

## E1. Protocol table

| Item | Value | Status |
|---|---|---|
| Burst gap rule | `dt > 0.2 s` → **599 normal / 21 abnormal bursts**. Segmentation is identical for any threshold in 0.11–1.54 s (within-burst `dt` = 0.100 s exactly; smallest real gap 1.545 s normal / 1.780 s abnormal) | FROZEN 2026-09-28 (G1 row 1) |
| **Value-lattice canonicalization** (applies to every model, split, and generator, before any feature is computed) | `AI0_Vibration, AI1_Vibration := round(x, 4)`; `AI2_Current := round(x / 1.1920928955) * 1.1920928955`, applied identically to both files. Rule text: `rules/DATA.md` §D2 | FROZEN 2026-09-28 (G1 row 4, new) |
| Primary decision prefix | **n = 4 samples** (0.3 s after the first sample, measured from real timestamps). Team override of the data-engineer's recommended n = 5 | FROZEN 2026-09-28 (G1 row 5) |
| Reported prefixes | n ∈ {3, **4**, 5, 10}; sweep n = 2…10 as sensitivity | FROZEN 2026-09-28 (G1 row 6) |
| Common-comparison subset | bursts with length ≥ 10 for paired prefix comparisons; also report per-n evaluable fraction over all bursts | FROZEN 2026-09-28 (G1 row 7) |
| Lag-1 autocorrelation (if used) | `r1 = Σ_{t=2..n} (x_t − x̄)(x_{t−1} − x̄) / Σ_{t=1..n} (x_t − x̄)²`, x̄ = mean of the prefix; min n = 3; zero variance → undefined | FROZEN 2026-09-28 (G1 §10) |
| Any fitted per-prefix feature | Parameters estimated on the current prefix must number fewer than n; reference quantities (templates, frequencies, scalers) come from earlier accepted-normal data, never from the current prefix | FROZEN 2026-09-28 (G1 §10) |
| Normal-alarm budget | **≤ 1 alarming normal validation burst out of 120 = 0.83% (≤ 1%)** under the full sequential policy; resolution 1/120 = 0.83% printed with every threshold. **Secondary operating point ≤ 6/120 = 5%** reported alongside | FROZEN 2026-09-28 (G1 row 8) |
| Seeds | ≥ 3 for any stochastic model; report mean ± sd | FROZEN (lesson) |

**Abstention ceiling, stated before any model runs (`research/data_contract_v1.md` §10, `[VERIFIED]`).** An undefined
burst counts as "no alarm" and stays in the denominator (§E4), so the primary prefix caps attainable recall:

| n | normal evaluable | abnormal evaluable | max attainable recall |
|---:|---|---|---|
| 3 | 583 / 599 (97.3%) | 21 / 21 (100.0%) | 100.0% |
| **4 (primary)** | **575 / 599 (96.0%)** | **20 / 21 (95.2%)** | **95.2%** |
| 5 | 570 / 599 (95.2%) | 18 / 21 (85.7%) | 85.7% |
| 10 | 530 / 599 (88.5%) | 17 / 21 (81.0%) | 81.0% |

n = 4 dominates n = 5 on both evaluable fractions (the data contract §16 row 5 described this as a 0.8 pp
*cost* on normal bursts; the sign is wrong — it is a 0.8 pp gain, see `research/DECISIONS.md` 2026-09-28).
The real trade-off of n = 4 is **less signal per decision** (0.3 s instead of 0.4 s), whose effect on
discriminative power is a model result and is not known at G1.

## E2. Splits

**Normal recording (599 bursts):** chronological by burst ID — **train 0–351 (352 bursts, 58.8%) / validation
352–471 (120, 20.0%) / test 472–598 (127, 21.2%)**. The validation/test boundary sits exactly on the R_LOW
regime edge. FROZEN 2026-09-28 (G1 row 2). Manifest: `data/processed/split_manifest_v1.csv`.

- The plain 60/20/20 default was rejected: its boundary falls *inside* R_LOW, leaving 7 regime bursts in
  validation, which fails criterion 4 below.
- **Sensitivity split B** (train 0–399 / val 400–519 / test 520–598, regime seen in validation) is
  pre-registered in the manifest column `split_sensitivity_B` and is run after the main pipeline.

The criteria below were applied by the data-engineer to reach those boundaries and stay binding for any
future change (which requires a new gate decision):
1. **Chronology is kept.** Contiguous blocks in time order; no shuffling or interleaving of bursts.
2. **Blind to models.** Decided from the data contract only (time axis, operating regimes, burst lengths), before any model output exists.
3. **Budget resolution.** Validation has enough normal bursts for the alarm budget (at 1%, at least ~100 bursts so that one alarm ≈ 1%).
4. **Every operating regime is evaluable where it lands.** Each regime found in the contract (e.g. the low-amplitude period, ~61–71 min, [TRANSMITTED]) has enough bursts in the block that contains it to report false alarms with exposure (guide: ≥ 20 bursts).
5. **Trade-off stated explicitly.** If a regime falls only in test, the test becomes an honest *unseen operating-change* check (directly relevant to the task), but thresholds are calibrated without that regime. If boundaries are moved so validation contains it, thresholds see it but the test loses that stress case. The data-engineer picks one, gives the reason, and names the other as a sensitivity split to run once the main pipeline is done (RECOMMENDED, not ESSENTIAL).
6. Whatever is chosen, test results are always reported **per regime** as well as overall.

- Blocked cross-validation that trains on the future is a sensitivity check only; time-forward is the main analysis.

**Abnormal recording (21 bursts):** chronological blocks by burst ID **A = 0–6, B = 7–13, C = 14–20**, used in
**3-fold rotation** — train on one block, select/calibrate on another, report on the third, rotate three times;
the normal split is unchanged. Each abnormal burst is therefore reported exactly once by a model that never saw
it. **Headline = pooled k/21, with per-fold results always printed alongside.** FROZEN 2026-09-28 (G1 row 3).

- A fixed 7/7/7 split was rejected: the blocks are not exchangeable (burst mean current drifts −142 → +272
  across the recording) and 2 of the 3 hard positives (ids 3, 19, 20) sit in block C, so a single-block
  headline would be a lottery over which third landed last.
- Cost of rotation, accepted at the gate: 3 fits per detector and mandatory per-fold reporting.
- Models that use labels take their training positives only from the fold's train block.
- Normal-only models never train on abnormal bursts.
- Honest framing: this is a **within-recording retrospective burst classification** on one abnormal event whose date differs from the normal data. It is not validation on new failures. The date/acquisition/fault confound stays in the limitations.
- A descriptive all-21-burst result may be shown only as `[exploratory]`, never as the headline.

## E3. Thresholds and sequential policy

- The G3-amended `fit_policy_amended` is the current headline procedure (team ratification 2026-09-30, RA-06). It starts from the shared-`q` validation-normal solution and descends each checked prefix's distinct empirical score grid in the deterministic order **N → N−1 → … → 2**, lowering a threshold one rank at a time while the **full-policy** validation alarm count remains at or below the §E1 budget. Upper-tail alarm uses strict `>`; a score tied at a threshold does not alarm. The resolution is one distinct evaluable validation score per prefix. It produces a deterministic, coordinate-wise locally maximal admissible vector under this declared order, **not** a unique or globally most-sensitive joint solution. Other orders can change B_MCD, TS, and GB outcomes; B was invariant across the six tested orders (`research/reviews/threshold_order_audit.md`).
- Only normal validation bursts compute thresholds. The decision to adopt the amendment followed test reads, so do not call the **decision** test-blind; G2 report/test consumption is documented in `research/reviews/G2_holdout_consumption_audit.md`. The G1-frozen split, prefix set, budgets, and §E5 probability paths remain unchanged.
- A burst is judged by a **sequential policy** (checks at successive prefix lengths up to the decision prefix; any check can alarm). The budget applies to the whole policy, not to each check: 1% per check is not 1% per policy.
- Overlapping prefix scores are not independent evidence; do not sum them as such.
- Channel-wise thresholds: if several channel scores are combined, compare a shared `max` threshold against per-channel thresholds with an allocated budget; a shared max can silently kill one channel's sensitivity.
- Test data never changes a threshold.

## E4. Metrics (all with unit, numerator, denominator)

- **F1 (R2 headline):** burst-level at the primary decision prefix on the test blocks; positives = abnormal test bursts, negatives = normal test bursts. Report TP/FP/FN/TN, precision, recall, and the class ratio (F1 depends on it). Undefined/abstained bursts count as "no alarm" and are also listed separately.
- **Secondary:** sample- or window-level F1 (labelled as such), AUROC/AUPRC per detector.
- **Decision latency:** first prefix length (samples and seconds) at which the policy alarms, per abnormal burst; distribution, not only the mean.
- **Normal-change false alarms:** alarm count / exposure in each operating slice (E11).
- **Probability quality:** Brier score, reliability table with counts per bin, prevalence of the calibration set (E5).
- **Runtime/complexity:** CPU time per burst decision.

## E5. Probability plan for R2 (mandatory)

FROZEN 2026-09-28 (G1). Calibration and selection happen on the fold's selection block (§E2); the
probability target is stated per model and never renamed.

Every compared model must output an **estimated anomaly probability** with a stated target:
- **Target:** P(burst belongs to the abnormal recording | features of its first n samples), estimated on this dataset. It is *not* a field failure probability and *not* a time-to-failure probability.
- **Supervised models** (e.g. logistic regression, gradient boosting): `predict_proba`, trained on train blocks, checked on the selection blocks.
- **Normal-only models** (e.g. reconstruction or forecasting models, statistical detectors): map the score to probability with Platt scaling (logistic on the score) fitted on the selection blocks. With few positives, do not use isotonic regression.
- **Prevalence:** state the positive fraction of the calibration data; field prevalence is unknown. A prior-shift adjustment may be shown as sensitivity only.
- **Check:** Brier score and a reliability table with bin counts. If calibration cannot be checked meaningfully, label the output "uncalibrated estimated probability" and write the limitation — never rename a score.
- Imbalance handling (class weights, resampling) used for supervised models is recorded, because it changes probability meaning and is a candidate R5 category.

## E6. Fair comparison

Same train/validation/test IDs, same input availability, same evaluation code, same normal-alarm budget, same decision prefix, same unit. Preprocessing that every model needs (e.g. prefix-length handling, normalization) is given to every model, not only the proposed one. A model trained with synthetic positives is a separate track (`rules/SYNTHETIC.md` §S6).

## E7. Table rules

- One row = one detector: model/feature, exact formula, split, threshold rule, prefix length, unit.
- Never pair one detector's AUC with another detector's alarm count in a row.
- Every ratio shows numerator/denominator and unit.
- Concentration claims ("FPs concentrate in X") show alarms and exposure inside and outside the slice, the rate ratio, the detector, and the threshold rule. A slice chosen after seeing alarms is marked exploratory.
- Abnormal results: "one recording, k/n bursts".
- No point-adjusted metrics unless separately labelled.

## E8. Statistics

- Do not bootstrap abnormal bursts into confidence intervals for new failures. Report k/n.
- Normal bursts from one day are not independent trials; describe variability as within-day.
- Seed variation is reported (E1) but is not uncertainty about new failures.

## E9. Sanity checks before interpreting

For 0%, 100%, zero alarms, identical scores, or impossible results: check threshold resolution (e.g. empirical p-value floor 1/(n+1)), search direction, feature computability at that prefix, leakage, and code. For threshold searches, state direction and objective. For short prefixes, handle empty feature sets explicitly.

## E10. Ablation

- OFF/ON for each added component, at the same budget and protocol: e.g. B, B+component1, B+component2, B+both.
- Include the unchanged baseline and a simple alternative that could explain the gain (threshold change, feature removal, normalization only).
- Test the component on its target condition **and** on a non-target condition where it should not help (e.g. vibration-only change for a current module). Adaptive components need an anomaly-absorption test.
- A gain that disappears at matched budget is not a gain.

## E11. Condition slices for R3

Derive "process conditions" from observable proxies and label them as proxies: current/amplitude level regime, burst length, position in the recording, apparent-frequency deviation, channel dominance. Predeclare slices where possible; report FN and FP per slice with exposure (E7).

**Key influencing variables (final model and at least one comparator):**
- Channel removal: rerun without AI0, without AI1, without AI2 at the same budget — the most model-agnostic evidence.
- Permutation importance of input features, computed on the selection blocks (never on test).
- SHAP only for models where it is exact or standard (e.g. trees), and only as an explanation of that model (`rules/CLAIMS.md` §C4).

**Interactions:** at least one two-variable view for the final model — FP and FN rates with exposure in a 2-D grid of proxies (e.g. current level × vibration level, burst length × regime); for tree models, SHAP interaction values or a 2-D partial-dependence plot may be added.
