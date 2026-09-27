# rules/EVALUATION.md — Frozen Protocol, Metrics, Probability

Owner of: evaluation numbers and procedures. The procedure for running comparisons is in `.claude/skills/kamp-evaluation/SKILL.md`.

## E0. Status of this file

Values marked **PROPOSED** are starting defaults written before the data contract.
- **Who decides:** at G1 the `data-engineer` keeps or changes each value from data evidence, using the criteria in this file, and writes the rationale in the data contract. The team then approves or overrides at the G1 gate; only then is a value **FROZEN** with the date.
- **When:** from data inspection only, before any model is trained or scored. A value chosen after seeing model results is invalid.
- After freezing, a change needs a gate decision and invalidates comparisons made under the old value.

## E1. Protocol table

| Item | Value | Status |
|---|---|---|
| Burst gap rule | `dt > 0.2 s`; report burst counts for 0.15 / 0.2 / 0.3 s | PROPOSED |
| Primary decision prefix | n = 5 samples (≈0.4 s after first sample, measured from real timestamps) | PROPOSED |
| Reported prefixes | n ∈ {3, 5, 10}; sweep n = 2…10 as sensitivity | PROPOSED |
| Common-comparison subset | bursts with length ≥ 10 for paired prefix comparisons; also report per-n evaluable fraction over all bursts | PROPOSED |
| Lag-1 autocorrelation (if used) | `r1 = Σ_{t=2..n} (x_t − x̄)(x_{t−1} − x̄) / Σ_{t=1..n} (x_t − x̄)²`, x̄ = mean of the prefix; min n = 3; zero variance → undefined | PROPOSED |
| Any fitted per-prefix feature | Parameters estimated on the current prefix must number fewer than n; reference quantities (templates, frequencies, scalers) come from earlier accepted-normal data, never from the current prefix | PROPOSED |
| Normal-alarm budget | ≤ 1% of validation normal bursts raise any alarm under the full sequential policy; report resolution 1/n_val | PROPOSED |
| Seeds | ≥ 3 for any stochastic model; report mean ± sd | FROZEN (lesson) |

## E2. Splits

**Normal recording (599 bursts, provisional):** chronological by burst ID — starting default train 60% / validation 20% / test 20%. PROPOSED.

The data-engineer sets the final boundaries with these criteria, in priority order:
1. **Chronology is kept.** Contiguous blocks in time order; no shuffling or interleaving of bursts.
2. **Blind to models.** Decided from the data contract only (time axis, operating regimes, burst lengths), before any model output exists.
3. **Budget resolution.** Validation has enough normal bursts for the alarm budget (at 1%, at least ~100 bursts so that one alarm ≈ 1%).
4. **Every operating regime is evaluable where it lands.** Each regime found in the contract (e.g. the low-amplitude period, ~61–71 min, [TRANSMITTED]) has enough bursts in the block that contains it to report false alarms with exposure (guide: ≥ 20 bursts).
5. **Trade-off stated explicitly.** If a regime falls only in test, the test becomes an honest *unseen operating-change* check (directly relevant to the task), but thresholds are calibrated without that regime. If boundaries are moved so validation contains it, thresholds see it but the test loses that stress case. The data-engineer picks one, gives the reason, and names the other as a sensitivity split to run once the main pipeline is done (RECOMMENDED, not ESSENTIAL).
6. Whatever is chosen, test results are always reported **per regime** as well as overall.

- Blocked cross-validation that trains on the future is a sensitivity check only; time-forward is the main analysis.

**Abnormal recording (21 bursts, provisional):** chronological blocks by burst ID. PROPOSED. The data-engineer may adjust block boundaries so that each block has bursts long enough for the decision prefix, using criteria 1–2 above.
- Bursts 1–7: training positives (only for models that use labels).
- Bursts 8–14: model selection and probability calibration.
- Bursts 15–21: report once.
- Small-count warning: a fixed 7/7/7 split leaves 7 abnormal bursts in the report block, so one burst moves recall by ~14 points. The data-engineer and lead may instead choose **rotation over the three chronological blocks** (train on one, select/calibrate on another, report on the third, rotate three times, normal split unchanged), so each abnormal burst is reported exactly once by a model that never saw it; headline = pooled k/21 plus per-fold results. The choice is made at G1, before any model runs, and stated in the report.
- Normal-only models never train on abnormal bursts.
- Honest framing: this is a **within-recording retrospective burst classification** on one abnormal event whose date differs from the normal data. It is not validation on new failures. The date/acquisition/fault confound stays in the limitations.
- A descriptive all-21-burst result may be shown only as `[exploratory]`, never as the headline.

## E3. Thresholds and sequential policy

- Thresholds are chosen on **normal validation bursts only**: the most sensitive threshold whose full-policy alarm fraction stays within the budget (E1). State search direction, tie rule, and resolution.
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
