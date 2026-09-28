# G3 RE-AUDIT — independent check of whether GR-01 … GR-07 are actually resolved

**Review target and exact version/ID:** the uncommitted G3 **revision** working tree on branch `kampye`
at base commit `3aaeb3b113561fa0bf57cde45953268efe46520f` — specifically the new artifacts
`src/kamp/exp003b_r2_table_revised.py` (923 lines), `src/kamp/exp010_robustness.py` (999 lines),
`src/kamp/run_all_manifest.py` (235 lines), `research/experiments/EXP-003b/`, `research/experiments/EXP-010/`,
the modified `research/experiments/EXP-005/README.md`, `notebooks/RUN_ALL.ipynb`, and the 40 new/modified
files under `results/g3/`. Claims measured against `research/reviews/G3_audit.md` (GR-01 … GR-12),
`research/reviews/G3_revision_response.md`, `STATE.md`, `research/DECISIONS.md`, and
`rules/EVALUATION.md` / `rules/DATA.md` / `rules/CLAIMS.md` / `COMPETITION.md`.

Reviewed in a fresh context. I did not read the lead's scores or conclusions before checking the code and
the CSVs, and I re-executed or re-derived everything load-bearing. `research/reviews/G3_audit.md` was not
touched. The only file I wrote is this one.

**Verdict for the G3 re-gate: REVISE** — a narrow one. The revision is substantive, honest and
reproducible. Both of the original BLOCKERs are materially answered. What holds APPROVE-READY back is
**one §E11 requirement that is still unrun (RA-01)** plus three claims the new artifacts do not fully
carry (RA-02, RA-03, RA-04).

---

## 0. What I verified myself

| Check | How | Result |
|---|---|---|
| Full Run-All, clean kernel, my own execution | `jupyter nbconvert --to notebook --execute notebooks/RUN_ALL.ipynb`, 6 m 04 s, 2 cores | **exit 0**; of the 91 files under `results/g3/` + `EXP-*/results.csv`, **88 md5-identical** to the lead's tree. The 3 that differ are exactly `exp003_runtime.csv`, `exp010_runtime.csv` (both **declared** non-deterministic) and `run_all_manifest.csv` (which hashes them). **The 86/86 determinism claim holds, across two different operators, not just two runs by one.** |
| Manifest coverage is enforced, not assumed | code read of `build_manifest` | real: it asserts that every file under `results/g3/*` and `research/experiments/EXP-*/results.csv` is either matched by a producer pattern or in `META_EXCLUDED`. A new `results/g3` output **cannot** silently escape. See RA-13 for the one gap. |
| `fit_policy_amended` is validation-only | code read of every call site (`grep fit_policy`), plus `exp010_test_read_guard.csv` | **clean.** Every call is passed `scored[(recording=='normal') & (split=='val')]`, a within-day *train* sub-slice, or the sensitivity split's own val block. Guard log: 39 frames, **0 primary-test bursts**, `burst_max = 471`. Nothing from normal bursts 472–598 reaches a threshold in the primary analysis. |
| §E1–§E5 unchanged | `git diff` over `rules/` | **no rule file was edited.** `rules/EVALUATION.md`, `rules/DATA.md`, `rules/CLAIMS.md` are byte-unchanged. The amendment changes no frozen value. |
| Degeneracy really removed on validation | recomputed from `exp003b_pooled_contingency.csv` | **confirmed**: at n = 4, 1/120 — shared-`q` 11/13 arm-seed rows degenerate, val alarms 0/120; amended **0/13**, val alarms **1/120** for every arm. B's threshold 85.523520 → **82.968981**, which is *exactly* the value the previous critic constructed by hand in GR-02. |
| §E5 split preserved | code read of `probabilities`, `platt_table`, `calib_meta` | **clean.** LR/GB still return native `predict_proba` (`score IS predict_proba`); A/TS/B/B_MCD/B2_IF still go through `platt_table`. The uniform-Platt variant is confined to `exp003b_probability_sensitivity.csv` and is never read by a headline row. |
| Channel removal, independently recomputed | I re-implemented B's drop-one outside `feature_subset`, with an explicit column list, both rules, both budgets | **reproduces exactly**: shared-`q` @1/120 → 14/21, 0 FP; amended (and shared-`q` @**6/120**) → **16/21, 3 FP (1 distinct burst, id 575)**; missed set {3, 15, 18, 19, 20}. See §3.1 — this settles disagreement (a). |
| `feature_subset` really restricts the arms | code read: arm classes reference `e3.FEATURE_COLS` as a module global at call time; the context manager patches that name and asserts restoration | **sound.** A and TS are correctly excluded (they read `prefix_rms`, not `FEATURE_COLS`). |
| Permutation importance is selection-only | code read + guard log | **clean.** Eval set = 120 normal validation bursts + the fold's abnormal **selection** block. `assert_no_test_read` runs on each one. |
| Brier seed spread (not asked, checked anyway) | recomputed 3 seeds per stochastic arm | B 0.008432 · **B_MCD 0.011868 ± 0.000000** · B2_IF 0.020053 ± 0.000319 · GB 0.035830 ± 0.000000. The new R2c rationale survives; the table does not say it was checked (RA-08). |
| Greedy-order sensitivity of the amendment (not asked) | re-ran the rank descent with the prefix order reversed | B, A, LR unchanged at both budgets; **TS at 6/120 gives 6 FP descending vs 3 FP ascending** (RA-09). |
| GR-08 (duplicated markdown cell) | parsed the notebook JSON | **fixed.** No duplicated code-in-markdown cell remains; cell 12 is a real EXP-003b heading. |
| GR-10 (TS tied scores) | `exp003b_sanity_checks.csv` row 62 | **fixed and named**: 574 distinct of 575, tied burst ids **[129, 275]**. |

---

## 1. GR-01 … GR-07 resolution table

| ID | Original objection | Verdict | The artifact and line that decides it |
|---|---|---|---|
| **GR-01** | §E11 channel removal + permutation importance never run; B's margin carried by `AI2_Current` never disclosed | **RESOLVED (for what GR-01 asked)** | `src/kamp/exp010_robustness.py::channel_removal` + `permutation_importance`; `results/g3/exp010_channel_removal_summary.csv` rows 0–63 and `exp010_permutation_importance.csv`. B's top five permutation features are **all five `AI2_Current` statistics** (`AI2_Current__max` 0.402 ± 0.040 AUROC points; first vibration feature `AI1_Vibration__sd` 0.083). The required R2c sentence is written verbatim in `G3_revision_response.md` §4, `DECISIONS.md` and `STATE.md`. **Note:** GR-01's *compliance consequence* (R3) is not cleared — §E11's interaction view is still missing, see RA-01. |
| **GR-02** | 1/120 operating point degenerate; `precision = 1.0000` uncaveated **in the table** | **PARTIALLY RESOLVED** | Degeneracy on the validation side is genuinely gone (`exp003b_threshold_amendment.csv`: 3/3 checks-at-val-max → 1/3 or 2/3; 0/120 → 1/120 spent; 11/13 → 0/13 flagged). Machine-readable `degenerate_operating_point`, `checks_at_validation_max`, `precision_interpretation` columns exist in `exp003b_r2_comparison_table.csv`. **But** for B at *both* amended operating points the threshold still sits **above the entire test block at every checked prefix** (`exp003b_sanity_checks.csv` rows 80, 81), so `precision = 1.0000` and `FP = 0` still measure margin, not exercised discrimination — and the row-level `precision_interpretation` now reads "**non-degenerate**", which reads as reassurance. See **RA-02**. |
| **GR-03** | "B is the only arm with 0 test FP at both operating points" — false | **RESOLVED** | `research/experiments/EXP-003b/README.md` line 165–169 states the correction explicitly and the table confirms it: B, B_MCD, B2_IF are all 0/381 at both points under both rules. Carried into `DECISIONS.md` and `STATE.md`. |
| **GR-04** | pooled F1 triples a fold-invariant arm's FPs; not like-for-like | **RESOLVED** | `exp003b_distinct_fp_bursts.csv` + four new columns in the R2 table (`distinct_FP_bursts_of_127`, `distinct_FP_burst_ids`, `fp_sets_identical_across_folds`, `fp_counting_note`). The fold-identity flag is **measured**, not assumed. A's 3/381 at 6/120 is shown as burst **[569], 1 distinct**; LR's 9 as 6 distinct. |
| **GR-05** | frozen §E1 sweep n = 2…10 not run; F1 = 1.0000 at n = 7–8 unexplained | **RESOLVED** | `exp003b_sensitivity_sweep_n2_10.csv` (252 aggregate rows over 468 pooled rows: 13 arm-seeds × 2 rules × 2 budgets × 9 prefixes). B reproduces the audit's sweep exactly (n=7,8 → 21/21, F1 1.0000). `exp003b_e9_f1_one_decomposition.csv` decomposes all 16 such rows: policy vs single-check (18/21 at n = 7 single-check, and only 18/21 abnormal bursts are evaluable at that length), first-alarm distribution `{2:12, 3:4, 4:2, 5:1, 6:1, 7:1}`, and the threshold-vs-test-max string per check. |
| **GR-06** | index-only rival, within-day control, sensitivity split B not run | **PARTIALLY RESOLVED** | All three are run (`exp010_index_only_control.csv`, `exp010_within_day_control.csv` + `_asymmetry.csv`, `exp010_sensitivity_split_B.csv` + `exp010_split_comparison.csv`). Two of the three, however, do not carry the weight the write-up puts on them: the index-only control is **structurally incapable of a true positive** (RA-04) and sensitivity split B **re-uses primary-test bursts** (RA-05). The within-day control is the one that genuinely pays off — and it produces a new limitation (RA-03). |
| **GR-07** | Brier ranking mixed two probability paths; `calib_prevalence` wrong on supervised rows | **RESOLVED (and §E5 correctly protected)** | `reliability_unified` is one Brier/reliability code path for every arm while `probabilities()` keeps the frozen §E5 split; `probability_source` names the method per row; supervised rows now carry a **measured per-fold** training prevalence (`6/340 = 1.8%`, `7/341 = 2.1%`, `7/341 = 2.1%`) instead of the Platt set's `7/127`. The lead's *first* response (Platt for everyone) would have changed a frozen protocol and was correctly abandoned. Residual: the **normal-only** rows still print a hardcoded nominal `7/127 = 5.5%` (RA-07). |
| (GR-08) | duplicated markdown cell in `RUN_ALL.ipynb` | **RESOLVED** | verified by parsing the notebook JSON. |
| (GR-09) | two factual slips | **PARTIALLY RESOLVED** | EXP-005's `A005` slip is fixed (now "`alarm = True` at n = 2"). `research/experiments/EXP-003/README.md` line 385 still says "49 checks" against 45 artifact rows (RA-11). |
| (GR-10) | TS tied scores unexplained | **RESOLVED** | tied bursts named: 129, 275. |
| (GR-11) | 2 rows with `alarm = True` and blank probability in the Z1 file | **NOT RESOLVED, correctly deferred** | still 14/804 NaN rows, 2 with `alarm = True`; patching would change the §E5 target and needs a gate decision. The ZIP-facing note is still unwritten (RA-14). |
| (GR-12) | latency = mean of per-fold medians | **RESOLVED** | one fixed formula, stated in `latency_formula`: median of the pooled 3-fold latency frame. (It also pools seeds for stochastic arms — stated formula, so §E7-compliant; worth one clause.) |

---

## 2. The threshold amendment — my ruling

**Is it validation-only?** Yes. Verified three ways: every call site passes a `split == 'val'` frame (or a
within-day *train* sub-slice); `_val_arrays`/`_alarm_count` read only that frame; `assert_no_test_read`
logs 0 test bursts over 39 guarded frames with `burst_max = 471`. Nothing from normal bursts 472–598
touches a threshold in the primary analysis. **Clean.**

**Applied identically to every arm?** Yes — one `fit_policy_rule` dispatch, all 7 arms, both budgets, all
9 prefixes, and EXP-010 uses the same function for the final model, the comparator, the adversarial
control and the within-day control. It is not a rule tuned for B: it *costs* LR (9 → 13 FP at 6/120) and
TS (3 → 6 FP), and it *helps* GB (8 → 13 TP at 1/120) and B_MCD (17 → 18 TP at 1/120) more than it helps B
(unchanged, 18/21, 0 FP). An amendment that erases the final model's headline F1 lead is not a
self-serving amendment.

**Does it remove the degeneracy or move it?** It removes the **validation-side** degeneracy fully
(0/120 → 1/120 spent; 11/13 → 0/13 flagged). It does **not** remove the **test-side** one: at both
amended operating points B's thresholds remain above the maximum test score at every checked prefix
(`k=2: 22.18 vs 16.61 · k=3: 85.12 vs 52.32 · k=4: 82.97 vs 39.58` at 1/120; still above at 6/120). So
`precision = 1.0000` and `FP = 0/381` for B, B_MCD and B2_IF continue to be **margin** statements, and the
1/120 column still cannot order the arms on false alarms. The EXP-003b README says this in its
limitations; the **table row does not** (RA-02).

**Does it change a G1-frozen value?** **No.** `git diff` shows no edit to `rules/`. Split, prefix set,
budgets, canonicalization, causal-input rules, abstention convention, seeds — all unchanged. §E1–§E5 are
intact. **Not a BLOCKER.**

**Is "the shared-`q` rule was already non-compliant with §E3" a convenient reading?** **No — I find it
correct.** §E3's text is "the most sensitive threshold whose full-policy alarm fraction stays within the
budget". It does not restrict the search to a one-parameter family, and a configuration that spends
**0 of 1** admissible validation alarms while a legal, more sensitive configuration exists (B at 82.968981
spends exactly 1/120 and gives the same 18/21) is demonstrably not the most sensitive admissible
threshold. §E3 also explicitly contemplates the shared-vs-per-component comparison ("compare a shared
`max` threshold against per-channel thresholds with an allocated budget"), which is what EXP-003b now
does across prefixes. The amendment moves toward §E3, not away from it.

**One procedural gap stands:** the amended rule is now the headline construction, but it is recorded only
in code, the EXP-003b README and `DECISIONS.md`. `research/proposals/PIPELINE_v2.md` §6.1 still describes
shared-`q` as the rule. See **RA-06**.

---

## 3. The two disagreements — my rulings

### 3.1 The AI2 channel-removal effect: −4/21 or −2/21? — **the revision is right, and the reason is sharper than either side states**

I recomputed B's channel removal from scratch, outside the revision's context manager, with an explicit
column list, under both rules and both budgets:

| rule / budget | B, all 15 features | B, without `AI2_Current` |
|---|---|---|
| shared-`q`, **1/120** (the audit's own point) | 18/21, 0 FP | **14/21, 0 FP** — the audit's number, reproduced exactly |
| shared-`q`, **6/120** | 18/21, 0 FP | **16/21, 3 FP (1 distinct: 575)** |
| amended, 1/120 | 18/21, 0 FP | **16/21, 3 FP (1 distinct: 575)** |
| amended, 6/120 | 18/21, 0 FP | **16/21, 3 FP (1 distinct: 575)** |

**Ruling: the AI2 effect is −2/21, paid for with one distinct false-alarm burst. The audit's −4/21 is
specific to the degenerate 1/120 shared-`q` point.** The decisive detail neither document states: the
**old** rule already gives −2/21 at 6/120. So the disagreement is not "old rule vs amended rule" — it is
"degenerate operating point vs any non-degenerate one", which makes the revision's reading the correct one
on the audit's own GR-02 logic.

Two riders for the write-up:
- **The F1 equality is real and same-point:** at the amended 1/120, B-without-AI2 = 16/21 with 3 FP →
  F1 0.8000, and A = TS = 14/21 with 0 FP → F1 0.8000. Equal F1, different error structure. The revision's
  sentence ("an F1 statement only") is precisely right and must not be shortened back to "falls to the
  baseline".
- **B-without-AI2's missed set {3, 15, 18, 19, 20} is a strict subset of A/TS's {2, 3, 8, 15, 18, 19, 20}**
  — I confirmed this directly. So the vibration-only Mahalanobis is genuinely a better detector than the
  amplitude baseline; it simply trades 2 detections for 1 false-alarm burst. That strengthens, not weakens,
  the "B is not just an amplitude rule" argument, and it belongs in R2c.

### 3.2 The within-day control: symmetric noise or one-sided? — **the revision is right; the label should be "non-stationarity", not "time trend"**

The audit's backward direction **reported on its own 132-burst fit slice** — an in-sample report region,
which is guaranteed to look normal and therefore cannot be compared with an out-of-sample forward region.
That design cannot detect asymmetry. The revision's design is size-matched and structurally symmetric
(fit 132 / threshold 44 / report 176 in both directions; the threshold slice sits between fit and report
in both; fit-to-report centre distance ≈ 199 forward and ≈ 197 backward). **Ruling: the revision's design
is the authoritative one, and the result — 10 of 12 arm-seed-budget cells one-sided — stands.**

Two qualifications I add on my own authority:

1. **Call it within-day non-stationarity, not a time trend.** The alternative the lead names (the later
   half is simply more *variable*) is not excluded and produces the same asymmetry through dispersion
   rather than location. `rules/CLAIMS.md` §C4 wants the weaker word.
2. **The absolute forward rate is not comparable to the main pipeline's 0/127.** The within-day fit uses
   132 bursts against the pipeline's 352, so a looser covariance estimate inflates the rate. The
   **asymmetry** is clean (both directions use 132); the **12.50%** is not a prediction of B's field false-
   alarm rate. Whoever writes the limitation must say so, or the sentence will be an overclaim in the
   other direction.

What survives both qualifications, and is the most important new fact in this revision: **B's 0/381 test
false alarms is a property of this particular normal test block.** On a normal block outside its fit
region, at the 6/120-equivalent budget, B alarms on 22/176 = 12.50% of bursts. That must reach T1 and R2c.
See RA-03.

---

## 4. Findings

### RA-01 — **BLOCKER** (for R3 only) — §E11's two-variable interaction view is still not run, so R3 cannot pass

**Affected claim:** `COMPETITION.md` R3; `STATE.md` "R3 still BLOCK"; the audit's GR-01 compliance
consequence.

§E11's last paragraph is mandatory for the final model: "at least one two-variable view for the final
model — FP and FN rates with exposure in a 2-D grid of proxies". I searched the tree: there is no such
artifact. Channel removal and permutation importance are now delivered and are good; the interaction view
is the remaining §E11 item, and the lead states this openly (`G3_revision_response.md` §6.1). I keep it at
BLOCKER because that is the severity the first audit assigned to an unrun mandatory §E11 test, and the
same standard has to apply after the revision.

**Smallest decisive check:** one table for B at n = 4, both budgets: FP and FN counts **with exposure** in
a 2 × 2 or 3 × 3 grid of two predeclared proxies (e.g. current level × vibration level, or burst length ×
regime), plus the same grid for one comparator. Every input already exists in `exp003b_predictions.csv`
and `v_4`. Runtime: minutes.

### RA-02 — **MAJOR** — the amended 1/120 and 6/120 rows still report `precision = 1.0000` while the threshold sits above the whole test block, and the row-level caveat column now says "non-degenerate"

**Affected claim:** every `precision`/`FP_of_381` cell for B, B_MCD and B2_IF in
`results/g3/exp003b_r2_comparison_table.csv`; the T1 false-alarm axis.

The amendment fixed the *validation* degeneracy. It did not change the test-side fact:
`exp003b_sanity_checks.csv` rows 80–81 record that B's amended thresholds are above the maximum test score
at **all three checked prefixes at both operating points**. The R2 table's `precision_interpretation` for
those rows reads "non-degenerate: … the full policy uses 1/120 of its 1/120 budget" — true, and easily
read as "therefore precision 1.0000 is discrimination". The correct fact for the row is both statements at
once. Related scale: `exp003b_sanity_checks.csv` row 60 records **`FP = 0` in 232 of 468 sweep rows** —
half the sweep is on the zero-false-alarm side of the data.

**Smallest decisive check:** carry the existing `thr_vs_test_max` string (already computed, already in the
decomposition file as `threshold_vs_test_max_per_check`) into `exp003b_r2_comparison_table.csv` as one
column, and append one clause to `precision_interpretation` for any row with `FP = 0`. No re-run of the
protocol; it is a column copy.

### RA-03 — **MAJOR** — B's within-day forward alarm rate (22/176 = 12.50%) is the strongest new limitation in this package, and it has not reached the R2 table, R2c or T1

**Affected claim:** "B stays 18/21 with 0/381 at both points" (`G3_revision_response.md` §2);
`STATE.md` compliance line; every T1 false-alarm statement.

`exp010_within_day_control.csv` rows 4–5 and 16–17: B, fitted on normal 0–131, thresholded on held-out
normal 132–175 at the 6/120-equivalent budget, alarms on **22/176 = 12.50%** of normal bursts 176–351;
backward 5/176 = 2.84%. The write-up treats this as a property of the *recording*; it is equally a
property of *B's false-alarm behaviour outside its fit region*, which is exactly what §3 of
`COMPETITION.md` ("reducing false alarms caused by normal operating changes") asks about. With the
132-burst-fit caveat attached (§3.2 above), this is a limitation sentence and a field-use caution, not a
new experiment.

**Smallest decisive check:** one sentence in R2c/T1 and one row in the limitations list: "B's 0/381 test
false alarms is measured on normal bursts 472–598; on an out-of-fit normal block inside train, with a
132-burst fit, B alarms on 22/176 = 12.50% at the 6/120-equivalent budget (`exp010_within_day_control.csv`)."

### RA-04 — **MAJOR** — the index-only adversarial control is structurally incapable of a true positive, so "B's 18/21 at 0 FP is not reachable by reading time" is not established by it

**Affected claim:** `research/experiments/EXP-010/README.md` §5 "What this establishes: no arm in this
project matches the position-reader; B's 18/21 at 0 FP is not reachable by reading time";
`PIPELINE_v2.md` §7's rival matrix; `rules/CREATIVITY.md` §K7.

The control scores a burst by its index **within its own recording**. The normal recording indexes 0–598
and the abnormal recording restarts at 0–20. Thresholds are fitted on validation indices 352–471, so the
admissible threshold sits near 470 and **no abnormal burst can ever exceed it**. TP = 0/21 is forced by the
construction, not earned by the data. The README's §E9 paragraph diagnoses the mechanism correctly and
then still draws a conclusion the design cannot support. A control that cannot succeed does not exonerate
anything; `rules/CLAIMS.md` §C5 applies.

**Smallest decisive check:** either (a) put the control on a scale the two recordings share — relative
position `burst_index / n_bursts_in_that_recording` — and rerun it (one line, seconds), or (b) delete the
"what this establishes" sentence and label the control **uninformative under this design**, pointing at
the within-day control as the rival test that actually has teeth. (a) is preferable; §K7's rival matrix
wants a rival that could in principle win.

### RA-05 — **MAJOR** — sensitivity split B re-uses the primary test block, so its ranking is a stability check, not independent confirmation, and must not support the final-model choice

**Affected claim:** `EXP-010/README.md` §7 "How the conclusions move: they do not move against B … B
becomes the sole rank-1 arm at both budgets"; `STATE.md` "It survives the pre-registered sensitivity split
B too".

Split B is train 0–399 / val 400–519 / test 520–598. The primary test block is 472–598. Therefore split
B's **threshold-fitting validation block contains primary-test bursts 472–519**, and its test block
520–598 is a **subset of the already-reported primary test block**. §E2 pre-registered this split, so
running it is legal and was required by GR-06 — but it is run *after* the primary test results are known,
so it cannot be described as confirmation, and `rules/DATA.md` §D5 ("test is touched once for reporting")
is stretched by using its ranking as support for B.

**Smallest decisive check:** add one sentence and one column value to `exp010_split_comparison.csv`
(`status = "re-uses primary-test bursts 472-598; stability check only, not independent confirmation"`),
and remove the split-B ranking from any R2c selection argument. No re-run.

### RA-06 — **MAJOR (procedural)** — the amended rule is the headline threshold construction but is not recorded in the file that owns the procedure; `PIPELINE_v2.md` §6.1 still says shared-`q`

**Affected claim:** reproducibility of the *procedure* (R6 is about code; this is about the written rule),
and `CLAUDE.md` §6 "one rule lives in exactly one file".

`rules/EVALUATION.md` §E3 is unedited (correct — the team owns it), but the only prose record of the
amended rule is `EXP-003b/README.md`, `DECISIONS.md` and the module docstring, while
`research/proposals/PIPELINE_v2.md` §6.1 — the document a future agent would build from — still describes
the shared-`q` rule as the pipeline's threshold construction. The lead flagged the conflict, which is what
§0 of `CLAUDE.md` requires, but the fix is not made.

**Smallest decisive check:** the team ratifies (or rejects) the amendment explicitly at this re-gate; on
ratification, one edit in exactly one place — a clause in §E3 naming the rank-descent rule and its date —
and a one-line pointer from `PIPELINE_v2.md` §6.1.

### RA-07 — **MINOR** — normal-only arms' `calib_prevalence` is still the hardcoded nominal `7/127 = 5.5%`; the measured evaluable Platt set differs and varies by fold

GR-07's sub-defect was fixed for supervised rows (measured per fold) and left inherited for normal-only
rows. Measured by me at n = 4: the validation block has **116 of 120** evaluable bursts, and the abnormal
selection block has 7, 7 and **6** evaluable bursts in folds 1, 2 and 3. So the real Platt calibration sets
are 7/123 = 5.69%, 7/123 = 5.69% and 6/122 = 4.92%, not 7/127 = 5.5% in all three. §E5 asks for "the
positive fraction of the calibration data".

**Smallest decisive check:** compute the string from `cal_ok` inside `platt_table`/`calib_meta` instead of
hardcoding it. Three lines.

### RA-08 — **MINOR** — the Brier column, on which the new R2c rationale now rests, is a single-seed number for stochastic arms, printed without ±sd

TP and F1 carry `± sd` for B_MCD/B2_IF/GB; `brier_mean` is computed from `probabilities(arm, n, 0, vs)` —
seed 0 only. Since the amended rule makes B and B_MCD tie on F1, **Brier is now the deciding quantity**,
and §E1 requires ≥3 seeds with mean ± sd for a stochastic arm. I ran it: **B_MCD 0.011868 ± 0.000000**
(seed-invariant), **B2_IF 0.020053 ± 0.000319**, GB 0.035830 ± 0.000000, B 0.008432. **The rationale
survives untouched** — but the table should say it was checked rather than leave a decisive number
unqualified.

**Smallest decisive check:** loop `probabilities` over `SEEDS` for stochastic arms and print
`brier_mean ± sd`. The numbers above are already the answer.

### RA-09 — **MINOR** — the amended rank descent is greedy in a declared but arbitrary prefix order; one reported number depends on it

The descent order (`k = N, N−1, …, 2`) is declared in `RULE_TEXT` and the docstring, and the end state is
locally maximal, so this is not a hidden degree of freedom. But I re-ran the descent in ascending order:
B, A and LR are unchanged at both budgets, while **TS at 6/120 gives 3 FP ascending vs 6 FP descending**.
The revision's supporting claim "the amendment costs the loud arms (TS 3 → 6 FP)" is therefore partly an
artifact of the chosen order.

**Smallest decisive check:** drop TS from the "the amendment costs the loud arms" sentence, or add one
line to `exp003b_sanity_checks.csv` recording the order sensitivity (the numbers are above).

### RA-10 — **MINOR** — denominator slips in the new prose, of exactly the kind GR-04 was about

`EXP-010/README.md` §7 says "3/39 in non-R_LOW at 6/120" and `STATE.md` says "0/40 in R_LOW" for
sensitivity split B. `exp010_sensitivity_split_B_slices.csv` gives the pooled exposures as **117** and
**120** (3 folds × 39 and 3 × 40), with 3 alarms from **1 distinct burst**. §E7 requires the numerator and
the denominator the project actually uses.

**Smallest decisive check:** write 0/120 and 3/117 (1 distinct burst), or say "per fold" explicitly. Also
note in one clause that the slice column is still named `test_R_LOW_472_559` under a split whose test block
is 520–598.

### RA-11 — **MINOR** — GR-09 item 1 is not fixed

`research/experiments/EXP-003/README.md` line 385 still says "49 checks" while line 253 of the same file
and the artifact both say 45. Keeping a historical README unrewritten is defensible; leaving a number in it
that contradicts its own artifact is not.

### RA-12 — **MINOR** — two statements inside `EXP-003b/README.md` "Open items" are stale relative to the delivered package

Item 5 says "`notebooks/RUN_ALL.ipynb` was not modified" and "the existing manifest globs `exp00*`". Both
are untrue of the tree I audited: the notebook was rewired in dependency order and the manifest is now
`src/kamp/run_all_manifest.py` with explicit producer groups. Harmless in isolation, but `STATE.md` and
the READMEs are what a later agent reads as ground truth.

### RA-13 — **MINOR** — manifest coverage is real but bounded, and the manifest file itself is non-deterministic for a reason other than the one given

`COVERAGE_GLOBS` enforces coverage over `results/g3/*` and `research/experiments/EXP-*/results.csv` only.
An output written to any other location (`results/g4/`, `data/processed/`, a figure outside `results/g3`)
escapes the check silently. Separately, `run_all_manifest.csv` is excluded with the reason "it cannot
contain its own hash" — true, but it is *also* not byte-stable across runs because it hashes the two
declared wall-clock files; my rerun confirms it changes. Worth one honest clause.

**Smallest decisive check:** add `results/*/*` to `COVERAGE_GLOBS` (or assert the output root), and extend
the `META_EXCLUDED` reason for the manifest.

### RA-14 — **MINOR** — GR-11 unchanged and still correctly deferred, but the ZIP-facing note is unwritten

14/804 rows of `results/g3/test_predictions.csv` have no probability; 2 carry `alarm = True` (both
`A005`). Refusing to patch it is right — moving the probability to the first evaluable prefix changes the
§E5 target. The one-line reader-facing explanation that Z1 needs still does not exist.

### RA-15 — **MINOR (disclosure about this audit)** — my Run-All execution rewrote the output tree

To verify determinism I executed the notebook in place. 88 of 91 files came back byte-identical; the three
that now carry my run's values are `results/g3/exp003_runtime.csv`, `results/g3/exp010_runtime.csv` (both
declared non-deterministic wall-clock files) and `results/g3/run_all_manifest.csv` (which hashes them).
No substantive table changed. I record it so the diff is not mistaken for a result change.

---

## 5. Leakage and test-blindness on the NEW code — clean

| Vector | Finding |
|---|---|
| Future samples inside a burst | `v_n` is unchanged and was `[VERIFIED]` causal at G3; EXP-003b and EXP-010 reuse `build_v_n` untouched. No new feature path exists. |
| Another split's data in a threshold | **none.** Every `fit_policy_amended` call site is a validation frame or a within-day train sub-slice; the guard log records `burst_max = 471`, 0 primary-test bursts over 39 frames. |
| Normal bursts 472–598 used for tuning or selection | **none in the primary analysis.** The single qualification is RA-05: the *pre-registered sensitivity split* uses 472–519 as its validation block by construction, which is legal under §E2 but is not independent confirmation. |
| Raw (pre-canonicalization) values, grid residuals, `x mod q` | none. `canonicalize()` is still the only load path; no new module touches raw values. |
| Timestamps, row index, file name, `Equipment_state`, burst length | `Equipment_state` and `n_samples` never enter `FEATURE_COLS`. The burst index appears **only** inside `ArmIndexOnlyAdversarial`, which is registered in a context manager and removed afterwards; `exp010_sanity_checks.csv` asserts `IDX_ADV in ARMS == False` at the end. The CSVs carry `is_candidate_detector = False` and a warning string. **The fencing is adequate** — my objection to that control (RA-04) is about what it proves, not about containment. |
| Permutation importance on test data | **no.** Eval set = 120 normal validation bursts + the fold's abnormal **selection** block, guarded per fold. |
| Test read for reporting only | `thr_vs_test_max` and `_slices` read the test block, but only to produce §E9 explanation strings and slice counts; neither feeds a threshold, a calibrator or a selection. Verified by call-site read. |
| §E5 protection | verified: LR and GB still return `predict_proba`; A/TS/B/B_MCD/B2_IF still Platt; the uniform-Platt variant lives in a separate file labelled sensitivity-only. `probability_source` is honest per row. |

---

## 6. Reproducibility — the determinism claim holds

**I executed `notebooks/RUN_ALL.ipynb` myself from a clean kernel** (6 m 04 s, 2 cores, exit 0) and diffed
md5s against the lead's tree: **88 of 91 files byte-identical**, the three exceptions being the two
declared wall-clock files and the manifest that hashes them. The lead's "86/86 required identical" is
therefore not just self-consistent across two of its own runs — it reproduces **across operators**.

- **Coverage:** genuinely enforced (`build_manifest` asserts on any uncovered file under the two coverage
  globs). A new `results/g3` output cannot silently escape. Bounded as described in RA-13.
- **The two declared non-deterministic files** are correctly chosen: both are wall-clock only. Nothing
  stochastic is on that list, and I confirmed the seeded arms and the permutation importance reproduce
  byte-for-byte.
- **Historical-vs-current labelling is accurate:** 21 files `historical_pre_revision` (EXP-003 +
  `test_predictions.csv` + the figure), 38 `current_post_revision` (EXP-003b + EXP-010), 29
  `shared_unrevised` (EXP-001 + EXP-004) — I checked the counts against the manifest
  (20 + 1 ND, 37 + 1 ND, 29). EXP-003's artifacts came back md5-identical in my run, so the claim that the
  historical record is preserved rather than overwritten is true.
- **Feasibility before the 2026-10-02 freeze:** comfortable. Full Run-All is ~6 min; every fix in
  RA-01 … RA-14 is a column copy, a sentence, or a sub-5-minute computation, and I have supplied the
  numbers for RA-08 and RA-09.

---

## 7. `COMPETITION.md` §5 compliance table (post-revision)

Status values: **PASS / REVISE / BLOCK / NOT YET DUE.**

| ID | Requirement | Status | Evidence path | Smallest step if not PASS |
|---|---|---|---|---|
| R1 | Data understanding & validation strategy | **REVISE** | `research/data_contract_v1.md`, `results/g1/*`, `results/g3/exp001_*.csv` | Unchanged by the revision: evidence complete and G1-approved, report chapter unwritten. `reporter` task, no measurement. |
| R2a | Anomaly-probability model, defined target + calibration check | **PASS** | `results/g3/exp003b_reliability.csv`, `exp003b_calibration_labels.csv`, `exp003b_predictions.csv`, `exp003b_probability_sensitivity.csv` | Strengthened: one evaluation path, `probability_source` per arm, measured per-fold supervised prevalence, §E5 split preserved. RA-07 is a three-line polish, not a blocker. |
| R2b | ≥2 models incl. baseline, same protocol, F1 with counts/unit | **PASS** | `results/g3/exp003b_r2_comparison_table.csv` (28 rows), `exp003b_pooled_contingency.csv` (468 rows), `exp003b_per_fold_contingency.csv`, `exp003b_distinct_fp_bursts.csv`, `exp003b_sensitivity_sweep_n2_10.csv` | GR-02's validation degeneracy and GR-04's FP replication are both fixed **in the table**. RA-02 is a caveat-column copy that should be done before the report, but the row's content now satisfies §E7. |
| R2c | Final-model selection rationale (F1 + delay + false alarms) | **REVISE** | `research/experiments/EXP-003b/README.md` "GR-03 correction" + `G3_revision_response.md` §2/§4 | The rationale is honestly rewritten (B chosen among three zero-FP arms on Brier/determinism, not on F1 or "earlier"). Still to fold in: RA-03 (within-day 12.50%), RA-05 (do not cite split B as confirmation), the §3.1 rider that B-without-AI2's misses are a strict subset of A/TS's. |
| R3 | Influencing variables, interactions, FN/FP concentration with exposure | **BLOCK** | `results/g3/exp010_channel_removal_summary.csv`, `exp010_permutation_importance.csv`, `exp004_slice_alarms_sweep.csv`, `exp003b_test_slice_alarms_pooled.csv` | Channel removal ✔ and permutation importance ✔ are now delivered to §E11's standard. **The two-variable interaction view with exposure is still missing (RA-01)** — that single table is the whole gap. |
| R4 | Field use: pre-alarm / inspection priority / process check / operator decision | **NOT YET DUE** | — | Now has more to work with (the within-day rate is a real operational caution). Writing task at G5/G6. |
| R5 | Differentiated method mapped to a named category, with ablation | **NOT YET DUE** | `exp003b_predictions.csv` (`prob`, `prob_corrected`) | C slot deliberately empty; correct at this gate. |
| R6 | Run-All reproduces preprocessing → training → inference → results | **PASS** | `notebooks/RUN_ALL.ipynb`, `results/g3/run_all_manifest.csv`, `exp005_determinism_rerun.csv`, `research/experiments/EXP-005/README.md` §B | **Independently re-executed by me: exit 0, 6 m 04 s, 88/91 files md5-identical to the lead's tree, raw SHA-256 gate asserted, all logic in `src/kamp/`, GR-08 fixed.** Strongest row in the package. |
| T1 | Early detection and normal-change false alarms reported | **REVISE** | `exp003b_latency.csv`, `exp003b_test_slice_alarms_pooled.csv`, `exp010_within_day_control.csv` | §C2 wording is clean throughout. Blocked from PASS by RA-02 (FP = 0 is still a margin statement at both points) and RA-03 (the 12.50% out-of-fit normal rate is not in any T1 statement). |
| Z1 | ZIP: code, env file, training data, README, test prediction file | **REVISE** | `research/reviews/HOUSEKEEPING.md` H-02/H-03/H-04 | Root `README.md` is still one line; no ZIP; packaging of training data undecided; RA-14's reader note unwritten. Correctly tracked, not yet done. |

---

## 8. Verdict

### Per claim

| Claim | Verdict |
|---|---|
| The threshold amendment is validation-only, identical across arms, and changes no frozen value | **SUPPORTED** |
| "The shared-`q` rule was already non-compliant with §E3" | **SUPPORTED** — correct reading, not a convenient one |
| "Degenerate arm-seed rows at 1/120: 11/13 → 0/13" | **SUPPORTED** — reproduced exactly |
| "The amendment removes the degeneracy" | **PARTIALLY SUPPORTED** — validation side yes; the test-side margin (thresholds above the whole test block) remains and the row-level caveat now says "non-degenerate" (RA-02) |
| "B's F1 lead at the primary point was an artifact; B_MCD ties at 0.9231" | **SUPPORTED** |
| "Three arms have zero test FP at both operating points" (GR-03 correction) | **SUPPORTED** |
| "The AI2 effect is −2/21, not −4/21" | **SUPPORTED** — and the real cause is the degenerate operating point, not the rule change (§3.1) |
| "Without AI2, B falls to the A/TS baseline **on F1**" | **SUPPORTED** at the same operating point; **NOT SUPPORTED** as a statement about which bursts are caught |
| "The current dependence is specific to B, not to the data" | **SUPPORTED** — B2_IF loses 5–5.7 detections to AI0 and nothing to AI2; LR's largest loss is AI1 |
| "The within-day control is one-sided, not symmetric" | **SUPPORTED** — the audit's backward direction reported in-sample; the size-matched design is correct. Label it non-stationarity, not a time trend (§3.2) |
| "No arm matches the position-reader; B's 18/21 is not reachable by reading time" | **NOT SUPPORTED** — the control cannot produce a true positive by construction (RA-04) |
| "Sensitivity split B: the conclusions do not move against B" | **INVALID COMPARISON as confirmation** — split B's val and test blocks are drawn from the already-reported primary test block (RA-05); valid as a stability check only |
| "§E5 was protected; only the evaluation path was unified" | **SUPPORTED** — verified in code |
| "86/86 deterministic outputs identical across two clean-kernel runs" | **SUPPORTED** — and reproduced across operators (88/91 identical in my own run; the 3 are the declared wall-clock files plus the manifest) |
| "R3 is not yet cleared" | **SUPPORTED** — the lead's own statement is correct (RA-01) |

### Recommendation for the G3 re-gate: **REVISE**

Not APPROVE-READY, and nowhere near BLOCK. There is **no leakage, no fabricated number, no test-set
tuning, no unreproducible result, and no frozen value was changed** — I looked hard at all five, on new
code this time. The amendment is the rare case of a methodological change that *costs* the favoured model
its headline advantage and was implemented and reported that way. The revision is a genuine improvement
over the audited package.

Minimum set to clear this REVISE, in priority order:

1. **RA-01** — the §E11 two-variable interaction view for B and one comparator. This alone is what keeps
   R3 at BLOCK. Minutes of CPU.
2. **RA-04** — either put the index-only control on a shared relative-position scale, or delete its
   "what this establishes" sentence and call it uninformative.
3. **RA-02** — copy the existing threshold-vs-test-max string into the R2 table row; amend
   `precision_interpretation` for any `FP = 0` row.
4. **RA-03** — the within-day 12.50% enters T1/R2c and the limitations, with the 132-burst-fit caveat.
5. **RA-05** — label sensitivity split B as a stability check that reuses primary-test bursts; remove it
   from the R2c argument.
6. **RA-06** — the team ratifies the amendment explicitly, then one edit in exactly one place.
7. **RA-07 … RA-14** — column, sentence and number fixes; RA-08's and RA-09's numbers are already in §0.

Items that belong in **limitations, not new experiment branches**: the date/fault confound and §D2.1's
unresolved current-scale risk; one abnormal recording; `A005`'s blank probability; the R_LOW/LOAD_A
overlap; the fold-invariance of normal-only fits; the amended rule's descent-order sensitivity; the
within-day non-stationarity of the normal recording; cross-platform determinism.

*The critic recommends; the team decides.*
