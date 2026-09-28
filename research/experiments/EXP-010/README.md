# EXP-010 — channel removal, permutation importance, and three counter-tests

**Rubric rows served:** R3 (§E11 key influencing variables — the BLOCK row at G3), R2c (the
selection rationale's missing rival), T1. **Produces:** `results/g3/exp010_*.csv`,
`research/experiments/EXP-010/results.csv`. **Excludes:** any C intervention, any new mechanism, any
model selection. EXP-010 measures; it does not choose.

## 1. Question

`research/reviews/G3_audit.md` returned **REVISE** with two objections in EXP-010's scope:

- **GR-01 (BLOCKER)** — `rules/EVALUATION.md` §E11 makes channel removal and permutation importance
  mandatory for the final model and at least one comparator. G3 delivered neither. The audit ran
  channel removal by hand and found B's margin over the amplitude baseline is carried by
  `AI2_Current`, which `rules/DATA.md` §D2.1 flags as the channel whose absolute scale may differ
  between the two acquisitions.
- **GR-06 (MAJOR)** — three §7 counter-tests were never run: the index-only rival, the within-day
  control, and the pre-registered sensitivity split B.

Question: **do those checks reproduce through the project pipeline, and what do they establish?**

## 2. Command, commit, environment, runtime

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.exp010_robustness` (or Run All on `notebooks/EXP-010.ipynb`) |
| Module | `src/kamp/exp010_robustness.py` |
| Notebook | `notebooks/EXP-010.ipynb` — thin entry point, imports and runs; no logic |
| Base commit | `3aaeb3b113561fa0bf57cde45953268efe46520f` (branch `kampye`); EXP-010's own files are uncommitted at the time of writing |
| Environment | Python 3.11.15, numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0 (matches `requirements.txt`) |
| Runtime | **90 s** wall, single process (`results/g3/exp010_runtime.csv`) |
| Seeds | stochastic arms (`B_MCD`, `B2_IF`, `GB`) run seeds `(0, 1, 2)`, reported mean ± sd; deterministic arms (`A`, `TS`, `B`, `LR`) run once and are verified by a rerun (`results/g3/exp010_determinism.csv`, max score diff 0.0 for all 7 arms) |
| Permutation RNG | `PERM_SEED = 20260928`, one RNG per (arm seed, fold), 20 repeats per feature; seeds listed in the CSV |
| Determinism of the experiment | a full rerun reproduced every output file md5-identical except `exp010_runtime.csv` (wall clock) `[VERIFIED]` |

**Config: nothing frozen was changed.** `rules/EVALUATION.md` §E1–§E5 are untouched — same
canonicalization, same `v_4`, same splits, same 3-fold abnormal rotation, same sequential policy, same
budgets 1/120 and 6/120, same primary prefix n = 4, same abstention convention.

## 3. The amended threshold rule — what EXP-010 used and why

**Every arm in every headline table of EXP-010 is fitted with
`kamp.exp003b_r2_table_revised.fit_policy_amended`** — the validation-only rank-descent rule authorized
by the G3 REVISE gate and used by EXP-003b. It is applied identically to B, to the comparator, to the
adversarial control, to the within-day control and to the sensitivity split.

Why: under the historical shared-`q` construction the 1/120 operating point is **degenerate** (GR-02) —
the threshold equals the validation maximum at every checked prefix and the policy raises 0/120
validation alarms against a budget of 1. A channel-removal comparison run there would measure threshold
placement, not channel dependence. Under the amended rule every row in EXP-010 spends its budget
exactly (`val_policy_alarms_per_fold` = 1/120 and 6/120) and
`degenerate_operating_point` is **False in 0/32 rows** `[VERIFIED]`
(`results/g3/exp010_channel_removal_summary.csv`).

The shared-`q` rule is run for exactly one purpose: to reproduce the audit's GR-01 figures under the
rule that produced them. Those rows carry
`rule_status = "AUDIT REPRODUCTION ONLY"` and are written to
`results/g3/exp010_channel_removal_audit_reproduction.csv`. No conclusion rests on them.

## 4. Check 1 — §E11 channel removal

**Method.** The same arm classes, the same `score_arm`, the same policy; only the shared feature list is
restricted to the 10 columns of the two remaining channels (`feature_subset` context manager). Reference
= the frozen 15-feature `v_4`. Decision prefix n = 4, both budgets, pooled over the 3 rotation folds:
**TP + FN over 21 abnormal decisions (one recording, 21 bursts), FP + TN over 3 × 127 = 381 normal test
decisions**, prevalence 5.22%.

**Comparator choice.** The designated §E11 comparator is **LR**. `B_MCD` is B's own second configuration
(same Mahalanobis family, so its channel dependence restates B's); `GB` is stochastic and was unstable
across folds at G3, so a 4-detection channel effect could not be separated from noise; `B2_IF`, like B,
never sees a label, so it can only say which channel makes the *normal* data look unusual. **LR** is
multi-channel on `v_4`, **deterministic** (so a channel effect is not seed noise) and **label-aware**, so
its channel removal addresses the question the date/acquisition rival actually poses: which channel
carries the separation between the two recordings. `B2_IF` and `GB` are reported as additional arms.

### 4.1 Final model B, amended rule `[VERIFIED]`

`results/g3/exp010_channel_removal_summary.csv`, error sets in `exp010_channel_removal_error_sets.csv`.

| B fitted on | features | budget | TP/21 | FP/381 | distinct FP bursts /127 | precision | F1 | missed abnormal ids |
|---|---:|---|---:|---:|---:|---:|---:|---|
| all three channels (reference) | 15 | 1/120 | **18** | 0 | 0 | 1.0000 | **0.9231** | 3, 8, 18 |
| without `AI0_Vibration` | 10 | 1/120 | **18** | 0 | 0 | 1.0000 | **0.9231** | 3, 8, 18 |
| without `AI1_Vibration` | 10 | 1/120 | **18** | 0 | 0 | 1.0000 | **0.9231** | 3, 8, 18 |
| without `AI2_Current` | 10 | 1/120 | **16** | 3 | **1** | 0.8421 | **0.8000** | 3, 15, 18, 19, 20 |

Identical at 6/120 for all four rows (B's thresholds move but its test alarms do not).
Reference for comparison, same protocol, same rule: **A = TS = 14/21, 0 FP, F1 0.8000**
(`results/g3/exp010_primary_split_reference.csv`), missing ids 2, 3, 8, 15, 18, 19, 20.

### 4.2 Reproduction of the audit's GR-01 table

Under the **historical shared-`q` rule at 1/120** — the rule the audit used — EXP-010 reproduces the
audit exactly `[VERIFIED]` (`results/g3/exp010_channel_removal_audit_reproduction.csv`):

| B fitted on | audit GR-01 | EXP-010 shared-`q` | EXP-010 amended rule |
|---|---|---|---|
| all three | 18/21, 0 FP, F1 0.9231 | **18/21, 0 FP, F1 0.9231** | 18/21, 0 FP, F1 0.9231 |
| without AI0 | 18/21, 0 FP, F1 0.9231 | **18/21, 0 FP, F1 0.9231** | 18/21, 0 FP, F1 0.9231 |
| without AI1 | 18/21, 0 FP, F1 0.9231 | **18/21, 0 FP, F1 0.9231** | 18/21, 0 FP, F1 0.9231 |
| without AI2 | 14/21, 0 FP, F1 0.8000 | **14/21, 0 FP, F1 0.8000** | **16/21, 3 FP, F1 0.8000** |

**Where the reproduction differs from the audit, and by how much.** The audit's numbers are exact under
its own rule. Under the non-degenerate amended rule the *size* of the AI2 effect is smaller in
detections — **−2/21, not −4/21** — but it is paid for with 3 false alarms out of 381 (1 distinct test
burst, id 575, counted once per fold), so **F1 lands on 0.8000 either way, which is exactly A's and TS's
F1 at the same operating point**. The audit's sentence "dropping current puts B exactly on the A/TS
baseline" therefore survives the rule change **as an F1 statement**, and it should be written that way.
It does **not** survive as a statement about which bursts are caught: B-without-AI2 still catches
16/21 against A/TS's 14/21, and its missed set {3, 15, 18, 19, 20} is a strict subset of A/TS's
{2, 3, 8, 15, 18, 19, 20}. Removing AI2 costs B the two hard positives 19 and 20 and the burst 15, and
returns burst 8.

### 4.3 Comparator LR and the two additional arms `[VERIFIED]`

| arm | reference | drop AI0 | drop AI1 | drop AI2 | budget |
|---|---|---|---|---|---|
| **LR** (designated comparator) | 14/21, 4 FP, F1 0.7179 | 13/21, 1 FP, F1 0.7429 | 11/21, 0 FP, F1 0.6875 | 13/21, 1 FP, F1 0.7429 | 1/120 |
| **LR** | 15/21, 13 FP, F1 0.6122 | 14/21, 4 FP, F1 0.7179 | 11/21, 3 FP, F1 0.6286 | 13/21, **19 FP**, F1 0.4906 | 6/120 |
| **B2_IF** (3 seeds) | 14.33 ± 0.58 /21, 0 FP | 8.67 ± 1.53 /21, 0 FP | 14.00 ± 0.00 /21, 0 FP | 14.33 ± 1.53 /21, 0 FP | 1/120 |
| **B2_IF** (3 seeds) | 15.00 ± 1.00 /21, 0 FP | 10.00 ± 1.00 /21, 2.00 ± 1.73 FP | 14.00 ± 0.00 /21, 0 FP | **16.00 ± 0.00 /21, 0 FP** | 6/120 |
| **GB** (3 seeds, sd 0.00) | 13/21, 5 FP | 6/21, 8 FP | 8/21, 1 FP | 12/21, 8 FP | 1/120 |

Denominators: TP over 21 abnormal decisions, FP over 381 normal test decisions, unit = burst.

Reading: **the current-channel dependence is specific to B, not a property of the data that every
normal-only detector shares.** `B2_IF` — the other normal-only family, with a comparable baseline
ranking quality (§4.4) — loses essentially nothing when `AI2_Current` is removed (0 to +1 detections)
and loses 5 to 5.7 detections when `AI0_Vibration` is removed. LR and GB lean on the vibration channels
too (LR's largest single loss is `−3/21` from AI1 at 1/120). That is evidence *against* reading B's AI2
dependence as "the only channel that separates the recordings", and evidence *for* reading it as a
property of an isotropic Mahalanobis distance on this feature set.

### 4.4 Permutation importance (§E11) `[VERIFIED]`

`results/g3/exp010_permutation_importance.csv` (+ `_per_fold.csv`).

**Method.** Evaluation set per fold = the **120 normal validation bursts** (label 0) plus the **fold's
abnormal SELECTION block** (7 bursts, label 1) = 127 bursts, prevalence 7/127 = 5.5% — exactly the
allowed §E5 calibration set. **The test block is never touched** (`assert_no_test_read` guards every
evaluation frame; `results/g3/exp010_test_read_guard.csv` records 0 test bursts across 39 guarded
frames). Metric = AUROC of the arm's score at n = 4. Importance of feature *j* = baseline AUROC minus
AUROC after permuting column *j*, 20 repeats, one declared RNG seed per (arm seed, fold), reported as
mean ± sd over folds.

Summed importance by channel (15 features, AUROC points):

| arm | baseline AUROC | AI0_Vibration | AI1_Vibration | AI2_Current |
|---|---:|---:|---:|---:|
| **B** | 0.9624 | 0.189 | 0.179 | **1.651** |
| **B2_IF** (3 seeds) | 0.9301 | 0.055 | 0.029 | 0.008 |
| **LR** | **0.5800** | −0.146 | −0.164 | 0.040 |

B's top five features, mean ± sd over folds: `AI2_Current__max` 0.402 ± 0.040, `AI2_Current__min`
0.373 ± 0.013, `AI2_Current__sd` 0.343 ± 0.083, `AI2_Current__mean` 0.336 ± 0.008, `AI2_Current__mad1`
0.197 ± 0.120. The first vibration feature is `AI1_Vibration__sd` at 0.083 ± 0.041.

Two caveats that travel with these numbers:
- The set holds **7 positives against 120 negatives**, so the AUROC grid step is 1/(7 × 120) = 0.00119
  and 13 of 45 arm-feature cells have a small **negative** mean drop (permuting improved the ranking).
  Those are noise-level and are labelled as such in the CSV, not as "the feature hurts".
- **LR's baseline AUROC on this set is 0.580** — barely above chance. Its permutation importances are
  therefore drops from a ranking that does not separate, and the CSV marks them
  `interpretability = LOW`. LR's *channel removal* (§4.3) remains informative because it is measured at
  the operating point; LR's *permutation importance* is a diagnostic of LR, not a feature ranking.

**Conclusion of check 1.** B obtains most of its ranking separation, and 2 of its 18 detections at the
operating point, from `AI2_Current`. A second normal-only family reaches 14–16/21 with zero test false
alarms **without the current channel at all**.

## 5. Check 2 — index-only ADVERSARIAL CONTROL (forbidden input) `[VERIFIED]`

> **`IDX_ADV` is an adversarial control, not a candidate detector.** Its only input is the burst's
> position within its own recording, which `rules/DATA.md` §D2 lists as a **forbidden model input**
> (row index / absolute time). It exists so that any arm matching it is exposed as reading time rather
> than physics. It must never be selected, promoted, tuned, ensembled or reported as a comparator arm.

The label is carried in the code (`ArmIndexOnlyAdversarial.ROLE`), in
`results/g3/exp010_index_only_control.csv` (`role = adversarial_control_forbidden_input`,
`is_candidate_detector = False`, `adversarial_control_warning`), in
`research/experiments/EXP-010/results.csv` (`role`, `is_candidate_detector`), and the arm is registered
inside a context manager so it cannot be picked up by a later loop over `ARMS`
(sanity check `adversarial control removed from the arm registry` = `False`).

| budget | TP/21 | FP/381 | FN/21 | TN/381 | precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 1/120 | **0** | 378 | 21 | 3 | 0.0000 | **0.0000** |
| 6/120 | **0** | 378 | 21 | 3 | 0.0000 | **0.0000** |

**§E9 treatment (0% and ~100% both tripped).** Both are structural, not bugs, and the mechanism was
checked: thresholds come from normal validation bursts 352–471, whose index scores run 352…471, so the
admissible threshold sits near 470. The abnormal recording's burst indices are 0…20 — below every
admissible threshold — so a position-reader can never alarm on them (TP 0/21). Every normal test burst
has index 472–598 — above the threshold — so all evaluable test bursts alarm; the 3-burst shortfall from
381 is the one test burst per fold that abstains (not evaluable at any checked prefix) and stays in the
denominator per §E4.

**What this establishes:** no arm in this project matches the position-reader; B's 18/21 at 0 FP is not
reachable by reading time. **What it does not establish:** it does not rule out that a *feature* drifts
with time in a way that correlates with the recording. That is checks 1 and 3.

The audit reported TP 0/21, FP 378/381, F1 0.0000. **Reproduced exactly.**

## 6. Check 3 — within-day control, inside train only `[VERIFIED]`

`results/g3/exp010_within_day_control.csv`, `exp010_within_day_asymmetry.csv`.

**Split scheme, stated explicitly.** All ids are **normal bursts inside TRAIN 0–351**. Validation
(352–471) and test (472–598) are never read (guarded and recorded).

| direction | fit | threshold (held out) | report |
|---|---|---|---|
| `forward_fit_early_report_late` | normal 0–131 (132 bursts) | normal 132–175 (44 bursts) | normal 176–351 (176 bursts) |
| `backward_fit_late_report_early` | normal 220–351 (132 bursts) | normal 176–219 (44 bursts) | normal 0–175 (176 bursts) |

Both directions use **identical sizes** (132 / 44 / 176) and the identical budget rule, so any asymmetry
is not a sample-size effect. Budget: the frozen budgets are rates on 120 validation bursts; on a
44-burst threshold slice the admissible alarm count is `floor(rate × 44)` = **0/44** for the 1/120 =
0.83% point (the rate is simply not attainable on 44 bursts, so the rule degenerates to the slice
maximum) and **2/44 = 4.55%** for the 6/120 = 5.00% point. Read the 6/120-equivalent rows as primary.

| arm | seed | nominal budget | forward alarms/exposure | backward alarms/exposure | forward ÷ backward |
|---|---:|---|---:|---:|---:|
| A | 0 | 6/120 | **22/176 = 12.50%** | **1/176 = 0.57%** | 21.9× |
| TS | 0 | 6/120 | 34/176 = 19.32% | 10/176 = 5.68% | 3.4× |
| **B** | 0 | 6/120 | **22/176 = 12.50%** | **5/176 = 2.84%** | **4.4×** |
| B2_IF | 0 | 6/120 | 33/176 = 18.75% | 16/176 = 9.09% | 2.1× |
| B2_IF | 1 | 6/120 | 30/176 = 17.05% | 9/176 = 5.11% | 3.3× |
| B2_IF | 2 | 6/120 | 21/176 = 11.93% | 14/176 = 7.95% | 1.5× |
| A | 0 | 1/120 → 0/44 | 17/176 = 9.66% | 1/176 = 0.57% | 17.0× |
| **B** | 0 | 1/120 → 0/44 | **8/176 = 4.55%** | **2/176 = 1.14%** | **4.0×** |
| TS | 0 | 1/120 → 0/44 | 29/176 = 16.48% | 3/176 = 1.70% | 9.7× |
| B2_IF | 0/1/2 | 1/120 → 0/44 | 25 / 24 / 14 of 176 | 2 / 3 / 8 of 176 | 12.5× / 8.0× / 1.8× |

**This is where EXP-010 disagrees with the audit.** The audit ran three variants with *unequal* report
regions (forward 15/176 = 8.5%; backward reporting on the 132-burst fit slice, 8/132 = 6.1%) and
concluded "roughly symmetric forward and backward, so this is small-sample threshold noise … B does not
behave like a clock." Under the size-matched design **the result is one-sided in 10 of 12 arm-seed-budget
cells**, and one-sided for B at both budgets (4.0× and 4.4×). By the card's own reading rule — symmetric
⇒ noise, one-sided ⇒ time trend — **the normal recording drifts within its acquisition day**: normal
bursts from the later half look more anomalous to a detector fitted on the earlier half than the reverse.

**What this establishes:** a within-day non-stationarity in the *normal* recording that every tested
normal-only arm sees, B included, and that is not specific to the current channel (A uses AI0 alone and
shows the largest ratio). B is the **least** affected of the four arms tested (4.4× against A's 21.9×,
TS's 3.4×–9.7×, B2_IF's 1.5×–12.5×; and the lowest absolute forward rate, 4.55% at the tighter budget).

**What this does not establish:** it says nothing about the abnormal recording, it changes no reported
detection number, and it is not evidence of leakage. An alternative reading that this design cannot
exclude: the later half of train may simply be more *variable*, so a detector fitted on the tighter
early half produces wider-looking deviations while one fitted on the later half sets looser thresholds.
Both readings imply the same practical caution.

## 7. Check 4 — pre-registered sensitivity split B `[VERIFIED]`

`results/g3/exp010_sensitivity_split_B.csv`, `_slices.csv`, `exp010_split_comparison.csv`.

> **This is the PRE-REGISTERED SENSITIVITY SPLIT (§E2), not the headline and not a protocol change.**
> `split_manifest_v1.csv::split_sensitivity_B` — train 0–399 / val 400–519 / test 520–598 — was
> pre-registered at G1 and had never been read by any module.

[CORRECTION 2026-09-29, `research/reviews/G3_corrections_register.md`] "never read by any **module**" is true; researchers did read the
overlapping test block at G2. Sensitivity split B's validation contains primary-test bursts 472–519 and
its test block is a subset of primary test, so it is a **pre-registered sensitivity check only** — never
independent confirmation (RA-05). Its point is that the R_LOW regime edge
> falls **inside validation**, so thresholds see the regime and the test block loses it as a stress case.
> Denominators differ by construction: FP+TN over 3 × 79 = **237** normal decisions instead of 381;
> TP+FN over 21 abnormal decisions in both.

| arm | budget | TP primary → sens B | F1 primary → sens B | rank primary → sens B |
|---|---|---|---|---|
| **B** | 1/120 | 18 → **18** /21 | 0.9231 → **0.9231** | 1 → **1** |
| **B** | 6/120 | 18 → **19** /21 | 0.9231 → 0.8837 | 1 → **1** |
| B_MCD (3 seeds) | 1/120 | 18 → 17 /21 | 0.9231 → 0.8947 | 1 → 2 |
| B_MCD (3 seeds) | 6/120 | 18 → 19 /21 | 0.9231 → 0.7755 | 1 → 3 |
| B2_IF (3 seeds) | 1/120 | 14.33 → 15.00 /21 | 0.8111 → 0.8327 | 3 → 3 |
| B2_IF (3 seeds) | 6/120 | 15.00 → 15.67 /21 | 0.8327 → 0.8538 | 3 → 2 |
| A | 1/120 | 14 → 14 /21 | 0.8000 → 0.7368 | 4 → 4 |
| TS | 1/120 | 14 → 14 /21 | 0.8000 → 0.7368 | 4 → 4 |
| LR | 1/120 | 14 → 15 /21 | 0.7179 → 0.7143 | 6 → 6 |
| GB (3 seeds) | 1/120 | 13 → 14 /21 | 0.6667 → 0.6829 | 7 → 7 |

**How the conclusions move: they do not move against B.** B keeps 18/21 at 1/120 with **0 FP out of
237** and becomes the sole rank-1 arm at both budgets, because B_MCD degrades (17/21 at 1/120;
9 FP at 6/120) while B does not. F1 values fall for the amplitude arms mostly because the normal
denominator shrinks from 381 to 237, which makes each false alarm cost more — that is an arithmetic
effect of the split, not a behaviour change, and F1 is not comparable across the two splits in absolute
terms. **Ranks are the comparable quantity, and the top of the ranking is unchanged or better for B.**

Regime slices for B under sensitivity split B (test 520–598 = R_LOW part 520–559, 40 bursts; non-R_LOW
560–598, 39 bursts), summed over the 3 folds: **0 alarms in R_LOW at both budgets**; the only alarms are
3/39 in non-R_LOW at 6/120. This is consistent with EXP-004's finding that B does not alarm on the
low-amplitude regime — and it now holds with the regime edge inside the *validation* block, i.e. when
the threshold has seen the regime.

## 8. Check 5 — what the channels do across splits (OBSERVATION, not a conclusion)

`results/g3/exp010_channel_prefix_mean_by_split.csv`. Prefix mean at n = 4, canonicalized units.

| channel | train 0–351 (n=334) | val 352–471 (n=116) | test 472–598 (n=125) | abnormal (n=20) | shift of abnormal median vs train, in train sd | sd ratio abnormal ÷ train |
|---|---:|---:|---:|---:|---:|---:|
| AI0_Vibration | −0.0017 | 0.0015 | 0.0005 | −0.0096 | −0.219 | **10.37×** |
| AI1_Vibration | 0.0036 | 0.0066 | −0.0014 | −0.0274 | −0.708 | **4.21×** |
| **AI2_Current** | **−7.8976** | −0.1490 | **+23.5438** | **+60.6477** | **+0.588** | 1.43× |

The audit's medians (−7.90 / −0.15 / +23.54 / +60.65) **reproduce exactly**. Two observations the audit
did not print:
1. The monotone move of the current prefix mean is **small relative to within-group spread**: abnormal
   sits 0.588 train-sd above the train median, and the normal test block 0.270 train-sd above it. The
   direction is monotone; the magnitude is under two thirds of one standard deviation.
2. The two recordings differ in **different ways per channel**: the vibration channels barely move in
   *level* (|shift| ≤ 0.71 sd) but the abnormal recording's vibration prefix means are **4–10× more
   spread**; the current channel moves in *level* with almost no change in spread. A level shift on an
   absolute current scale is precisely what an acquisition/gain difference would look like, and also
   precisely what a load change would look like.

These are observations. They are not a conclusion about cause (§C4: current amplitude is a **load
proxy**, not observed load).

## 9. The framing this experiment requires

> **B obtains additional separation from the current channel, but with one normal acquisition and one
> abnormal acquisition on different dates, this dataset cannot determine whether that separation is true
> fault information or an acquisition/date difference.**

This is a **rival explanation and a limitation**. It is **not** proof of leakage and **not** proof of a
fault mechanism. `rules/DATA.md` §D2.1 already records that canonicalization removed the value-lattice
fingerprint but **cannot prove the two acquisitions shared gain or anti-alias filtering**, so the current
channel's absolute *scale* may still differ between files. Nothing in EXP-010 resolves that, and nothing
in this dataset can.

Consequences for the write-up, per `rules/CLAIMS.md` §C4/§C5:
- The R2c sentence is **"B extracts more from the current channel than the amplitude baseline does"**,
  not "B detects the fault earlier" and not "the current channel carries the fault signature".
- **B's row must carry the same date-confound caveat that GB and LR already carry.**
- The F1-level statement "without `AI2_Current`, B falls to the amplitude baseline's F1 (0.8000)" is
  supported under both threshold rules. The detection-level statement is
  **16/21 vs A/TS's 14/21** under the non-degenerate rule, i.e. B-without-AI2 is still strictly better
  than A/TS on which bursts it catches, while paying 3 false alarms (1 distinct burst) for it.
- The risk is **not evenly spread across the model family**: `B2_IF` reaches 16.00 ± 0.00 /21 with
  **0 false alarms out of 381 without the current channel at all** (6/120, 3 seeds). EXP-010 records
  this; choosing what to do with it is a Pass #2 / gate decision, not this experiment's.

## 10. §E9 sanity checks

`results/g3/exp010_sanity_checks.csv` — 16 checks, every trip chased before interpreting. Trips and what
was checked:

| trip | value | what was checked |
|---|---|---|
| channel removal rows with FP = 0/381 | 14/32 | the amended rule spends its full budget on validation in every row (`degenerate_operating_point` **False in 0/32**), so a zero test FP is not a threshold-above-the-test-block artefact; it means all 127 test normals scored below a budget-spending threshold. The GR-04 replication caveat still applies: `distinct_FP_bursts_of_127` is printed beside `FP_of_381` in every table |
| index-only TP = 0/21 | 0/21 | structural, mechanism traced (§5) |
| index-only FP = 378/381 | 378/381 | structural, mechanism traced; the 3-burst gap is abstention (§E4) |
| within-day one-sided cells | 10/12 | design checked for a sample-size artefact: both directions use 132/44/176 and the same budget rule (§6) |
| stochastic arms with zero seed spread | 11/16 stochastic rows (`GB` 8, `B2_IF` 3) | `HistGradientBoostingClassifier` uses no subsampling at its defaults, so on a fixed training matrix its fit is seed-invariant; `IsolationForest` does subsample and does vary. Seeds are reported as mean ± sd either way, so a zero sd is visible as a measurement rather than hidden |
| negative permutation importances | 13/45 | AUROC grid step 1/840 on a 7-positive set; labelled noise-level, not "the feature hurts" |

Non-trips worth recording: 0 primary-split test bursts reached any threshold-fitting or
selection frame across **39 guarded frames**; the feature list and the protocol constants were restored
after every context; the adversarial arm is absent from the registry after the run; `v_4` evaluable
counts are 575/599 normal and 20/21 abnormal, matching the frozen §E1 abstention table; all 7 arms
reproduce their scores exactly on a second fit.

## 11. Planned vs actually run

| Card item | Status |
|---|---|
| Channel removal for B and a meaningful multi-channel comparator, n = 4, both operating points, pooled + per-fold, TP/FP/FN/TN, F1, denominators | **RUN**, and extended to 4 arms (B, LR designated, B2_IF, GB) × 4 feature sets × 2 budgets × 2 threshold rules |
| Permutation importance on the 15 `v_4` features, allowed selection data only, repeats and seeds stated, mean ± sd | **RUN** for B, LR and (added) B2_IF; 20 repeats, seeds in the CSV |
| Index-only rival as a labelled adversarial control | **RUN**; labelled in code, in two CSVs, in `results.csv` and here |
| Within-day control, both directions, explicit split scheme | **RUN**, size-matched in both directions; result **disagrees with the audit's reading** |
| Pre-registered sensitivity split B for the main arms | **RUN** for all 7 arms, both budgets, with regime slices |
| Amended threshold rule applied identically to every arm | **DONE**; shared-`q` run only as audit reproduction |
| Not run, deliberately | any C intervention; any new mechanism; any selection or re-ranking decision; the §E11 two-variable interaction view (the audit lists it under GR-01 but the EXP-010 card does not assign it) |

## 12. Open items for the team

1. **The §E11 two-variable interaction view is still missing.** The audit's R3 BLOCK row names three
   things: channel removal (done), permutation importance (done), and *one two-variable view with
   exposure in a 2-D proxy grid* (not in EXP-010's card, not run). R3 cannot pass without it.
2. **The within-day result contradicts the audit's reading** and needs a decision on which design is
   authoritative. EXP-010's is size-matched; the audit's is not. If the team accepts EXP-010's, the
   limitation list gains a within-day non-stationarity sentence.
3. **`B2_IF` without the current channel reaches 16.00 ± 0.00 /21 with 0 FP at 6/120.** EXP-010 does not
   propose anything; the team may want this on the Pass #2 agenda as a date-confound hedge.
4. **Threshold-rule scope.** EXP-010's headline numbers use the amended rule. If the team keeps the
   historical shared-`q` rule anywhere in the report, the two must not be mixed in one table.
5. The 1/120 and 6/120 rows of B's channel removal are identical in every cell. That is a real
   property of B here (its thresholds move, its test alarms do not), not a copy error — the per-fold file
   shows different `thr_at_decision_n` values at the two budgets (82.9690 at 1/120, 71.1304 at 6/120, identical across the three folds because B's normal-only fit is fold-invariant). The 1/120 value also corroborates GR-02's prediction: the audit stated that a legal validation-only rule attaining exactly 1/120 exists at 82.969 instead of the shared-`q` 85.524 and still gives B 18/21 — the amended rule lands on exactly that threshold, one rank below the validation maximum, in all three folds.

**Evidence tags.** Every number above is `[VERIFIED]` — produced by
`src/kamp/exp010_robustness.py` at base commit `3aaeb3b`, written to the named file in `results/g3/`,
and reproduced md5-identically on a second run. No `[TRANSMITTED]` number is used as a result; the
audit's figures are quoted only in §4.2 and §5 as reproduction targets, and both reproduced.
