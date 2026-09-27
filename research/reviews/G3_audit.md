# G3 Audit — `/critique` of the G3 results + `/submit-check skeleton`

**Review target and exact version/ID:** the uncommitted G3 working tree on branch `kampye` at base commit
`f8d2a592c2f9e95b3a41ee7027ce9586a78ca309` — specifically `research/experiments/EXP-001/`, `EXP-003/`,
`EXP-004/`, `EXP-005/`; `src/kamp/features.py`, `exp001_pipeline.py`, `exp003_r2_table.py`,
`exp004_failure_readout.py`; `results/g3/` (49 files); `notebooks/RUN_ALL.ipynb`; `environment.yml`;
`requirements.txt`. Promises measured against `research/proposals/PIPELINE_v2.md` §5–§9.

Reviewed independently in a fresh context. I did not read the lead's or model-engineer's reasoning beyond the
four experiment READMEs, and I re-executed everything load-bearing myself. Nothing in the repository was
edited except this file.

**Verdict for the G3 gate: REVISE.**

The measured artefacts are, to an unusual degree, honest and reproducible. Run-All passed my independent
clean-kernel rerun byte-for-byte (47/47 comparable files). Every number I spot-checked reproduced. There are
**no leakage BLOCKERs and no fabricated numbers.** The two BLOCKERs below are both about *claims that the
evidence does not carry* and about a **required R3 counter-test that was never run and that, when I ran it,
materially changes the reading of the final model**. Both are fixable in hours, not days, and neither requires
re-running the protocol.

---

## 0. What I verified independently (so the rest of this file is auditable)

| Check | How | Result |
|---|---|---|
| Run-All clean-kernel rerun | `jupyter nbconvert --to notebook --execute notebooks/RUN_ALL.ipynb`, 1 m 56 s, 2 cores | **exit 0**; 47/47 `results/g3` files md5-identical to the pre-run snapshot; `exp003_runtime.csv` identical too (by luck, it is correctly declared excluded) |
| Raw-data integrity gate | notebook cell 2 | both SHA-256 asserted and matched |
| Installed env vs `requirements.txt` | direct import | every pinned version matches exactly; `notebook`/`jupyterlab` genuinely absent, exactly as EXP-005 §4 states |
| `pinv` vs `inv` claim (EXP-004) | re-implemented `ModelB` with `np.linalg.inv` and re-ran the sweep | **confirmed exactly**: `inv` gives R_LOW 3/88, 8/88, 14/88 at budgets 24/48/58, `pinv` gives 0/88; all of those spurious alarms come from the `n = 2` check, whose covariance is rank 6/15 |
| No other `inv` in the codebase | grep over `src/`, `notebooks/` | only `np.linalg.pinv` (line 85 of `exp004_failure_readout.py`); sklearn's `MinCovDet` uses `pinvh` internally. **Clean.** |
| 6.43× lower-tail ratio (EXP-004) | recomputed | **exact**: R_LOW 29/88 = 32.95%, non-R_LOW 2/39 = 5.13%, ratio 6.426× at 6/120 |
| "threshold sits above the whole test block" | recomputed per arm at `n = 4` | **confirmed for all 7 arms**, and stronger than written: at 1/120 the shared-`q` threshold **equals the validation maximum exactly** at every checked prefix `k ∈ {2,3,4}` for every arm |
| B's 21/21 at `n = 10` is a 9-check policy | recomputed | **confirmed**: policy 21/21; single check at `n = 10` gives 17/21 because only 17/21 abnormal bursts reach 10 samples; first-alarm distribution `{2:12, 3:4, 4:2, 5:1, 6:1, 7:1}`; costs 1/127 test FP per fold |
| Causality of `v_n` | `exp001_causality_probe.csv` + code read | erasing samples after position `n` changes nothing, max abs diff 0.0, both recordings. `n_samples` is carried but never in `FEATURE_COLS`; `Equipment_state` never reaches a feature path |
| Prefix-RMS algebraic identity | `exp003_rms_identity_check.csv` | max abs diff 5.7e-14, min RMS 0.0039 > 0. Sound |
| Test-read discipline | code read of `fit_policy` call sites | every `fit_policy` call is passed a `split == "val"` frame. No threshold, scaler or calibrator touches bursts 472–598. **Clean** |
| Platt calibration set | `platt_table` code read | val normals + fold **selection** block only; report set = test normals + fold **report** block. No overlap. **Clean** |
| Supervised positives | `_pos_slice` code read | fold `pos_train` block only; LR/GB scalers fitted on negatives only. **Clean** |

---

## 1. Objections

### GR-01 — BLOCKER — the required §E11 channel-removal test was never run, and it contradicts the report's framing of the final model

**Affected claim:** EXP-003 "Selection rationale" (R2c) and the R3 story; `PIPELINE_v2.md` §8's R3 row.

`rules/EVALUATION.md` §E11 makes channel removal mandatory for the final model and at least one comparator,
and calls it "the most model-agnostic evidence". G3 delivers **none of it** — no channel-removal, no
permutation importance, no two-variable interaction view. I ran channel removal for B at 1/120 myself:

| B fitted on | features | TP/21 | FP/381 | F1 |
|---|---:|---:|---:|---:|
| all three channels | 15 | 18 | 0 | 0.9231 |
| **without AI0_Vibration** | 10 | **18** | 0 | **0.9231** |
| **without AI1_Vibration** | 10 | **18** | 0 | **0.9231** |
| **without AI2_Current** | 10 | **14** | 0 | **0.8000** |

Dropping *either* vibration channel costs nothing. Dropping current costs 4 of 18 detections and puts B
exactly on the A/TS baseline. A drop-one-feature-block probe narrows it further: removing only
`AI2_Current__mean` costs 1 detection (18 → 17); removing all nine absolute-level features (mean/min/max on
all three channels) also costs only 1. So B's margin over the amplitude baseline is carried substantially by
the **current channel**, and `rules/CLAIMS.md` §C4 plus `rules/DATA.md` §D2.1's stated residual risk say
exactly why that is dangerous: current is a load proxy, and canonicalization removed the *grid* fingerprint
but explicitly **did not** prove the two acquisitions shared gain. The measured prefix-mean `AI2_Current`
medians are train −7.90 / val −0.15 / test +23.54 / abnormal +60.65 — a monotone drift in the direction of
the label.

This is not a proven leak. It is a rival explanation of the headline that the rubric's own §E11 test would
have surfaced and that the write-up, which spends considerable care on the date confound for GB and LR,
never raises for B. Presenting B as the final model without it is an R3 gap and an R2c overclaim.

**Smallest decisive check:** run channel removal (3 arms × drop-one) and permutation importance on the
**selection blocks** for B and for one comparator, at 1/120, and print them beside the R2 table. Then state
in the selection rationale whether B's advantage over A/TS survives without AI2. Runtime: under 2 minutes; I
already have the drop-one numbers above, so this is a reporting-and-confirmation task, not a research task.

---

### GR-02 — BLOCKER — the primary 1/120 operating point is degenerate: the threshold *is* the validation maximum, so at the headline point every arm's precision and the whole slice table measure threshold placement, not discrimination

**Affected claim:** every 1/120 row in `EXP-003/results.csv` and
`results/g3/exp003_r2_comparison_table.csv` — precision 1.0000 for five arms, F1 0.9231 for B, and all four
`test_*_alarms` columns; EXP-004 §2 and §6; the compliance framing "R2 is now MET in evidence terms".

The write-ups say this, and say it well, in prose (EXP-003 §9 item 1, EXP-004 "implies" item 6). I verified
the mechanism and found it is **worse than stated in two respects**:

1. The diagnosis given is "grid resolution 1/116 makes the last admissible `q` yield 0 alarms rather than 1".
   That is incomplete. The real cause is that the **shared-`q`** rule forces one quantile level across all
   three checked prefixes, and the alarm count jumps 0 → 3 in one grid step. I confirmed the chosen threshold
   equals the validation **maximum** at `k = 2, 3, 4` for **all seven arms**. So at the headline operating
   point, the policy is literally "alarm only if you exceed the single most extreme normal validation burst
   ever seen". It is not resolution coarseness alone: I built a legal validation-only rule that achieves
   **exactly 1** validation alarm (drop the `n = 4` threshold by one rank, `82.969` instead of `85.524`) and
   it still gives B 18/21 with 0 FP. The degeneracy is in the *coupling*, and it is repairable inside the
   frozen budget.
2. `rules/EVALUATION.md` §E9 and `CLAUDE.md` hard rule 9 require this treatment **before interpreting**. The
   prose does it. The **artefacts do not.** `exp003_r2_comparison_table.csv` — the file that becomes the R2
   table in the report, and the one a judge or a downstream agent reads without the README — carries
   `precision = 1.0000` in five rows with no caveat in any column. Its `note` column contains only the arm's
   role ("baseline; the rival for any loud-side claim"). §E7 says one row = one detector with its threshold
   rule; a row asserting perfect precision from a threshold placed above the entire test block is not
   §E7-compliant without that qualifier in the row.

A third, smaller consequence: because five arms are pinned at FP = 0 at 1/120, the 1/120 column cannot order
the arms on false alarms at all. B's headline F1 advantage over B_MCD (0.9231 vs 0.8947) rests entirely on
one abnormal burst at a threshold equal to the validation max.

**Smallest decisive check:** (a) add a `caveat` or `precision_interpretation` column to
`exp003_r2_comparison_table.csv` stating for every 1/120 row that the threshold equals the validation maximum
at every checked prefix, so precision measures threshold position; (b) report the 6/120 point as the primary
column for every false-alarm statement, as EXP-003 §9 item 5 already recommends but the table does not
enforce; (c) print the measured fact that a legal validation-only rule attaining exactly 1/120 exists and
gives B the same 18/21 — this converts the caveat from "the grid was too coarse" to "the shared-`q` coupling,
not the budget, produced the degeneracy", which is the true and more useful statement. No protocol change and
no re-freeze is needed for (a)–(c).

---

### GR-03 — MAJOR — "B is the only arm with 0 test false alarms at both operating points" is false as written; B_MCD and B2_IF also have 0/0

**Affected claim:** EXP-003 README headline sentence, and "Selection rationale" item 3.

From `results/g3/exp003_test_slice_alarms_pooled.csv`, summing alarms over all slices at `n = 4`:

| arm | 1/120 | 6/120 |
|---|---:|---:|
| A | 0 | 6 |
| TS | 0 | 6 |
| **B** | **0** | **0** |
| **B_MCD** | **0** | **0** |
| **B2_IF** | **0** | **0** |
| LR | 8 | 18 |
| GB | 4 | 18 |

Three arms share the property, not one. (The pooled slice sums double-count because R_LOW/non-R_LOW and
LOAD_A/LOAD_B are two partitions of the same 127 bursts; the FP column in the contingency table confirms
B = 0/0, B_MCD = 0/0, B2_IF = 0/0.) The selection rationale's item 3 is the third of five pillars for
choosing B, and as stated it credits B with something two other arms also have. The honest version — B leads
on F1 and Brier among the three zero-FP arms — is still a valid argument, just weaker.

**Smallest decisive check:** replace "the only arm" with "one of three arms (B, B_MCD, B2_IF)" in the
headline and in item 3, and move the discriminating argument to F1/recall/Brier where it actually holds.

---

### GR-04 — MAJOR — pooled F1 triples each normal-only arm's false alarms while its FP set is identical across folds, so the F1 column is not comparable between normal-only and supervised arms

**Affected claim:** the pooled F1 column of `exp003_r2_comparison_table.csv`; the R2c ranking; §E6 fairness.

§6.3/PR-07 defines FP+TN over 3 × 127 = 381 normal decisions. For **normal-only** arms the fit and the
thresholds are provably identical across the three folds (EXP-004 says so explicitly, and I confirmed it), so
the same 127 test bursts are scored three times by the same detector and the *same* burst is counted as a FP
three times. For **supervised** arms the thresholds differ per fold and the FP sets genuinely differ. I
measured the FP burst identities:

| arm | 6/120 per-fold FP bursts | total | distinct |
|---|---|---:|---:|
| A | [569], [569], [569] | 3 | **1** |
| TS | [569], [569], [569] | 3 | **1** |
| LR | [575,583], [560,576,581,592], [560,576,581] | 9 | **6** |
| GB | [519,566], [566], [494,501,511,525,575,581] | 9 | **8** |

So A's "3 false alarms out of 381" is **one burst counted three times**, while LR's 9 is 6 distinct bursts.
The replication is a convention, not an error, and it was approved at G2 — but it is an asymmetric
multiplier: it inflates the penalty on a deterministic normal-only arm by exactly 3× and on a supervised arm
by less. It happens to hurt A/TS and help nobody here (B has 0 FP either way), so the *ranking* survives —
A/TS F1 would be 0.7778 instead of 0.7368 at 6/120, still below B. But the column cannot be described as a
like-for-like F1, and §E7's "every ratio shows numerator/denominator" is satisfied only in the letter.

**Smallest decisive check:** add one column reporting distinct-FP-burst counts out of 127 beside `FP_of_381`,
and one sentence in the README stating that normal-only arms' FP counts are the same bursts replicated three
times. No re-run.

---

### GR-05 — MAJOR — `rules/EVALUATION.md` §E1's sensitivity sweep `n = 2…10` was promised and frozen, and was not run; when I ran it, B reaches F1 = 1.0000 at `n = 7–8`, which the report must be able to explain before anyone reads the `n = 10` row

**Affected claim:** EXP-003 §3 ("All reported prefixes"), the §E1 "sweep n = 2…10 as sensitivity" row,
`PIPELINE_v2.md` §6 ("sweep 2…10").

`exp003_pooled_contingency.csv` contains only `decision_n ∈ {3,4,5,10}`. The frozen protocol asks for the
full 2…10 sweep as sensitivity. I ran it for B at 1/120:

| n | val alarms | TP/21 | FP/381 | F1 |
|---:|---:|---:|---:|---:|
| 2 | 1 | 12 | 0 | 0.7273 |
| 3 | 0 | 16 | 0 | 0.8649 |
| **4** | 0 | **18** | 0 | **0.9231** |
| 5 | 0 | 19 | 0 | 0.9500 |
| 6 | 0 | 20 | 0 | 0.9756 |
| **7** | 0 | **21** | **0** | **1.0000** |
| 8 | 0 | 21 | 0 | 1.0000 |
| 9 | 0 | 21 | 3 | 0.9333 |
| 10 | 0 | 21 | 3 | 0.9333 |

F1 = 1.0000 with zero false alarms at `n = 7` and `n = 8` is exactly the class of result hard rule 9 exists
for, and it is monotone accumulation of the sequential policy plus the same threshold-at-validation-max
degeneracy of GR-02 — but it is not in any artefact, so nobody has written that down. Note also `n = 2`
produces 1 validation alarm, i.e. the budget *is* attainable at that prefix; that is independent evidence
for GR-02's diagnosis that the degeneracy is in the shared-`q` coupling at longer prefix sets, not in the
1/116 resolution.

**Smallest decisive check:** add `decision_n = 2,6,7,8,9` to `DECISION_NS` for the sensitivity table only
(keep the reported set at {3,4,5,10} for the headline), and attach the §E9 explanation to the F1 = 1.0000
rows. Cost: a few minutes of CPU.

---

### GR-06 — MAJOR — three §7 counter-tests the proposal listed as part of the ablation were not run; two of them are cheap and one of them is the only defence B has against the date/index rival

**Affected claim:** `PIPELINE_v2.md` §7 ablation table; `rules/CREATIVITY.md` §K7 rival matrix; §E10.

Not delivered, and absent from both code and `results/g3`:

1. **Index-only rival** ("if it matches any arm, that arm reads time, not physics"). I ran it: score = burst
   index within its own recording, same policy, 1/120 → **TP 0/21, FP 378/381, F1 0.0000**. It fails
   completely, which is the good outcome, and it is a one-line result that should be in the table.
2. **Within-day control** (relabel normal 0–175 vs 176–351, both inside train). I ran three variants, fitting
   B on an early train slice, thresholding on a held-out train slice, reporting on a later train slice:
   forward 15/176 = 8.5%; backward (report the fit slice) 8/132 = 6.1%; later-fit forward 9/88 = 10.2%.
   Read correctly: the rate is roughly symmetric forward and backward, so this is **small-sample threshold
   noise from a 44-burst threshold slice, not a time trend** — B does not behave like a clock. That is a
   defensible negative result and it belongs in the report; but it was not run, so nobody established it.
3. **Sensitivity split B** (`split_sensitivity_B`, pre-registered in the manifest at §E2 and present as a
   column: train 400 / val 120 / test 79) is never read by any module. §E2 says it "is run after the main
   pipeline". It was not.

None of these is a BLOCKER on its own — but §E10 and §K7 make the rival matrix a requirement, and the
date/acquisition rival is the single most serious threat to every abnormal number in this project. Leaving
its two cheap tests unrun while claiming R2 is "MET in evidence terms" is not defensible.

**Smallest decisive check:** add the index-only rival and the within-day control as two rows of the R2 table
(I have both numbers above; total runtime under 1 minute), and run split-sensitivity B for B and A only.

---

### GR-07 — MAJOR — the Brier ranking is not computed on a level playing field: normal-only arms get a fold-fitted Platt layer, supervised arms get raw `predict_proba`, and the difference is worth up to 0.011 Brier

**Affected claim:** EXP-003 §7 Brier column; "B has the lowest Brier (0.00843)"; selection-rationale item 5.

`probabilities()` routes normal-only arms through `platt_table` — a logistic recalibration fitted on the
fold's selection block + 120 validation normals — and supervised arms through native `predict_proba` with no
recalibration. §E5 does authorise exactly this split, so it is not a protocol violation. But the Brier column
is then used as a *comparison* between arms, and §E6 requires "same evaluation code". I re-ran every arm's
score through the **identical** Platt path with the identical calibration set:

| arm | Brier as reported | Brier with uniform Platt |
|---|---:|---:|
| A / TS / B / B_MCD / B2_IF | unchanged | identical (they already use it) |
| **LR** | 0.039138 | **0.030199** |
| **GB** | 0.035830 | **0.024665** |

The ordering is unchanged and B still wins by a wide margin, so **the conclusion survives** — this is a
fairness/labelling defect, not a wrong result. Related smaller defect: `exp003_reliability.csv` stamps
`calib_prevalence = "7/127 = 5.5%"` on the **supervised** rows too, where no such calibration set was used;
that string is simply wrong for LR and GB.

**Smallest decisive check:** print both Brier columns (native and uniform-Platt) for the supervised arms, and
fix the `calib_prevalence` cell for supervised rows to name the actual training prevalence (7/341 = 2.1%) or
`n/a`.

---

### GR-08 — MINOR — `notebooks/RUN_ALL.ipynb` cell 12 is a **markdown** cell containing a verbatim copy of cell 13's Python code

Verified by parsing the notebook JSON: cell 12 `cell_type == "markdown"`, source identical to cell 13's code.
It renders as a wall of code in the R6 deliverable — the one notebook a judge is told to open. It does not
affect execution (my rerun passed), and it is not logic-in-a-notebook, but it is a visible defect in the
rubric-R6 artefact.

**Smallest decisive check:** delete cell 12.

---

### GR-09 — MINOR — two factual slips in the write-ups

1. `EXP-003/README.md` line 253 says `exp003_sanity_checks.csv` has 45 rows (**correct**, I counted 45); the
   "Planned vs actually run" table on line 385 says "49 checks". One of the two is wrong; it is 45.
2. `EXP-005/README.md` line 82 says burst `A005` "is detected, at n = 3 under the policy". The artefact
   disagrees: `test_predictions.csv` and `exp003_latency.csv` both record `first_alarm_prefix_n = 2.0`
   (0.1 s). Line 80 of the same README says "`alarm = True` at n = 2" — so the file contradicts itself, and
   the correct value is 2. Same slip appears in EXP-004's recall table framing ("reached at n = 3"): burst 5
   has 3 samples so it is *evaluable* from n = 2, and it alarms at n = 2.

**Smallest decisive check:** correct both to the artefact values.

---

### GR-10 — MINOR — `TS` scores are not all distinct and the §E9 row does not notice

`exp003_sanity_checks.csv` reports "574 distinct" for TS against 575 evaluable normal bursts, while every
other arm reports 575. §E9 lists "identical scores" as a trip condition. One tied pair in a max-of-absolute-
values statistic is almost certainly benign (two bursts with the same dominant standardized RMS at 4-decimal
canonicalized resolution), but the check printed the number and nobody read it.

**Smallest decisive check:** name the two tied bursts in one line and state it is a canonicalization tie, or
drop the claim that all arms passed the distinctness check.

---

### GR-11 — MINOR — `test_predictions.csv` carries 2 rows with `alarm = True` and a blank probability

EXP-005 declares this openly (14/804 NaN rows, `A005` among them) and correctly refuses to patch it, since
moving the probability to the first evaluable prefix would change the §E5 target and needs a gate decision.
I verified: 14 NaN rows, of which 2 have `alarm = True`. **This is handled correctly** and I raise it only
because the Z1 deliverable is a file a judge reads standalone.

**Smallest decisive check:** none required. Add a `probability_undefined_reason` column with one sentence, or
a header note in the README shipped with the ZIP.

---

### GR-12 — MINOR — `latency_median_prefix` in the R2 table is a mean over folds of per-fold medians

`evaluate()` computes `latency_median_n` from the pooled latency frame, then the R2 table takes
`sub.latency_median_n.mean()`. For deterministic single-seed arms this is the value itself, so the published
numbers are fine. For the three stochastic arms it is a mean of medians across seeds — a quantity with no
clean definition. Cosmetic, but §E7 asks for a fixed formula per row.

---

## 2. Claim-discipline read (`rules/CLAIMS.md`)

Better than I expected, and I want that on the record because it affects the verdict.

| Rule | Status |
|---|---|
| §C1 evidence tags | Correct throughout. `[VERIFIED]` claims all have artefact paths; the `[TRANSMITTED]` 7.2% H1 figure is never used as a result — it is explicitly replaced by the measured 6.43%. `[exploratory]` used correctly on the all-21-burst row |
| §C2 early-detection terms | **Clean.** EXP-003 §4 explicitly says "prefix detection / decision latency, not detection delay and not pre-failure warning — there is no known onset time". Exactly right |
| §C3 probability wording | **Clean.** Every arm labelled "uncalibrated estimated probability"; the target sentence is stated identically in the README, the module docstring and the prediction file's own column; "not a field failure probability" carried everywhere |
| §C4 causal wording | Mostly clean — LOAD_A/LOAD_B labelled proxies, no physical spectrum claims. **But** see GR-01: the current channel's load-proxy status is flagged in the slice labels and never applied to the fact that the current channel carries B's advantage |
| §C5 strong words | No "guarantee"/"proven"/"novel" misuse found. "R_LOW premise is dead" is a strong phrase but is backed by 7 arms × 6 budgets |
| §C6 one recording, k/n | **Clean.** "one recording, k/21 bursts" used consistently; per-fold blocks always printed beside pooled |
| §E9 zeros/100%/identical | Prose treatment is thorough (3 trips chased). **Artefact treatment is missing** (GR-02) and one trip was missed (GR-05, GR-10) |
| Units and denominators | Present on essentially every number; `unit = burst` carried as a column. Good |

Overclaims found: GR-03 ("the only arm"), GR-02 (precision 1.0000 unqualified *in the table*), and the
"R2 row is now MET in evidence terms" statement in EXP-003 "What the result implies" item 1 — which is a
compliance judgement the critic and the team make, not the experiment (§CLAUDE.md §4: Claude never approves
its own proposal). R3's §E11 requirements are not met (GR-01), so that sentence is premature even for R2's
own neighbours.

---

## 3. `PIPELINE_v2.md` §9 promised vs delivered

| Promised (§9 / §7 / §6) | Delivered? |
|---|---|
| EXP-001: probes ~100%, evaluable counts, causality, E3a, frozen legal low run | **Yes**, all, and the rejection criteria are evaluated in code |
| EXP-004: B readout, 6 budgets, R_LOW/non-R_LOW with exposure, missed ids | **Yes**, plus q-ladder, prefix maxima, flipped-direction counter-check, Platt layer |
| EXP-003: 7 arms × 4 prefixes × 2 budgets × 3 folds, pooled + per-fold, F1 w/ counts, Brier, reliability, latency, slices | **Yes** |
| EXP-005: Run-All, env files, determinism rerun, test prediction file | **Yes**, and it passed my independent rerun |
| §E1 sweep `n = 2…10` | **NO** — GR-05 |
| §E11 channel removal | **NO** — GR-01 |
| §E11 permutation importance on selection blocks | **NO** |
| §E11 two-variable interaction view | **NO** |
| §7 index-only rival | **NO** — GR-06 |
| §7 within-day control (0–175 vs 176–351) | **NO** — GR-06 |
| §E2 sensitivity split B | **NO** — GR-06 |
| §7 non-target counter-test (vibration-only, current held) | Not applicable — C slot empty, correctly reasoned |
| §7 absorption test | Not applicable — no adaptive component. Correct |
| EXP-002 (C pilot) | Correctly **not run**; EXP-004 emptied the slot. The reasoning is sound and the negative result is recorded |
| §6.6 recall convention team confirmation | Still open, and both numbers are printed as promised. Correct handling |

The four §E11 / §7 omissions are the substance of GR-01 and GR-06. Everything in the EXP-001/003/004/005
cards themselves was delivered, and several things beyond them.

---

## 4. Fairness audit (§E6) — arm by arm

Same split IDs, same `v_n`, same canonicalization, same 3-fold rotation, same policy function, same two
budgets, same prefix sets: **verified by code read and by re-execution.** Every arm is constructed through
one `ARM_CLASS` dispatch and scored through one `score_arm`; thresholds through one `fit_policy`; alarms
through one `policy_alarm`. No arm gets a private threshold search — I confirmed the shared-`q` grid and the
"last admissible `q`" rule are identical for all seven, and that replacing it with a shared-rank rule
reproduces all 14 rows exactly.

Two genuine asymmetries, both already raised: the Brier path (GR-07) and the FP replication (GR-04). Neither
changes the ranking. Two asymmetries that are **legitimate and correctly handled**: supervised arms see
abnormal training positives (that is what makes them supervised, and the positives come only from the fold's
train block), and normal-only arms have fold-invariant fits (stated plainly rather than dressed up as three
fits — this is exactly the honesty §E7 wants).

No arm is advantaged by its calibration set: every arm's Platt/report split is produced by the same
`platt_table`, and test bursts never enter calibration for any arm.

---

## 5. Compliance table (`COMPETITION.md` §5) — `/submit-check skeleton`

Status values used as instructed: **PASS / REVISE / BLOCK / NOT VERIFIED.**

| ID | Requirement | Status | Evidence path | Smallest fix if not PASS |
|---|---|---|---|---|
| R1 | Data understanding & validation strategy | **REVISE** | `research/data_contract_v1.md`, `results/g1/*`, `results/g3/exp001_*.csv` | Evidence is complete and G1-approved; the report chapter is unwritten. No new measurement needed — `reporter` task |
| R2a | Anomaly-probability model, defined target + calibration check | **PASS** | `results/g3/exp003_reliability.csv`, `exp003_calibration_labels.csv`, `exp003_predictions.csv` | — (target stated once, never renamed; every arm labelled "uncalibrated estimated probability" with bin counts; prevalence printed) |
| R2b | ≥2 models incl. baseline, same protocol, F1 with counts/unit | **REVISE** | `results/g3/exp003_r2_comparison_table.csv`, `exp003_pooled_contingency.csv`, `exp003_per_fold_contingency.csv` | 7 arms, one protocol, TP/FP/FN/TN + precision + recall + class ratio + unit are all present. Blocked from PASS only by GR-02 (precision 1.0000 uncaveated *in the table*) and GR-04 (FP replication undisclosed). Both are column additions |
| R2c | Final-model selection rationale (F1 + delay + false alarms) | **REVISE** | `research/experiments/EXP-003/README.md` "Selection rationale" | Fix GR-03 ("only arm" → one of three) and add GR-01's channel-removal result so the rationale addresses the current-channel rival |
| R3 | Influencing variables, interactions, FN/FP concentration with exposure | **BLOCK** | `results/g3/exp004_feature_shift.csv`, `exp003_test_slice_alarms_pooled.csv`, `exp004_slice_alarms_sweep.csv` | FN/FP concentration **is** delivered with exposure on both sides and is genuinely good. But §E11's channel removal, permutation importance and the two-variable interaction view are all absent (GR-01). Run channel removal + permutation importance on selection blocks + one 2-D proxy grid |
| R4 | Field use: pre-alarm / inspection priority / process check / operator decision | **NOT VERIFIED** | — | Nothing written yet. §5's no-new-mechanism fallback (two-level ladder off B's probability at 1/120 and 6/120 + per-channel pointer) is fully available from `exp003_predictions.csv`; it is a writing task, not an experiment. Not yet due before G5/G6 |
| R5 | Differentiated method mapped to a named category, with ablation | **NOT VERIFIED** | `results/g3/exp003_predictions.csv` (`prob`, `prob_corrected`), `exp003_reliability.csv` | The C slot is deliberately and correctly EMPTY. LR's class-weight correction is a real *imbalance-learning* datapoint with before/after Brier (0.0391 → 0.0364) — but LR is not the final model, so it is not yet a differentiator of the submitted pipeline. Needs a Pass #2 decision; not due before G5 |
| R6 | Run-All reproduces preprocessing → training → inference → results | **PASS** | `notebooks/RUN_ALL.ipynb`, `results/g3/run_all_manifest.csv`, `results/g3/exp005_determinism_rerun.csv` | **I re-executed it myself from a clean kernel: exit 0, 1 m 56 s, 47/47 comparable outputs md5-identical, raw SHA-256 gate asserted, zero manual steps, all logic in `src/kamp/`.** GR-08 (duplicated markdown cell) is cosmetic and does not hold back PASS |
| T1 | Early detection and normal-change false alarms reported | **REVISE** | `results/g3/exp003_latency.csv`, `exp003_latency_histogram.csv`, `exp003_test_slice_alarms_pooled.csv` | Both are reported with correct §C2 wording and exposure denominators. Blocked from PASS by GR-02: at the headline 1/120 point five arms are pinned at 0 FP, so the false-alarm axis is uninformative there. Lead with 6/120 |
| Z1 | ZIP: code, env file, training data, README, test prediction file | **REVISE** | see inventory below | Write a real root `README.md`; decide and document the training-data packaging |

### Z1 inventory against `COMPETITION.md` §4

| Required item | Exists? | Path / note |
|---|---|---|
| Source code | **Yes** | `src/kamp/*.py` (7 modules), `notebooks/RUN_ALL.ipynb`, `notebooks/EXP-001.ipynb`, `notebooks/EXP-004.ipynb` |
| `requirements.txt` **or** `environment.yml` | **Yes, both** | Both pin the exact installed versions — I verified every pin against the live interpreter. `environment.yml` adds `notebook>=7.0`, which is honestly flagged as the one line not exercised |
| Training data | **Yes, present but packaging undecided** | `data/raw/press_data_normal.csv` (1.21 MB), `data/raw/outlier_data.csv` (38.8 KB), `data/processed/split_manifest_v1.csv`. Total ~1.3 MB, so shipping the raw CSVs is trivially feasible; but no packaging step exists and `.claude/settings.json` denies Claude write access to `data/raw/` |
| README | **NO** | Root `README.md` is one line: `# KampChae0`. This is a hard Z1 miss |
| Prediction-result file for test data | **Yes** | `results/g3/test_predictions.csv`, 804 rows, 148 distinct bursts, regenerated by Run-All. Carries probability, alarm, first-alarm prefix, target and status columns. 2 rows have `alarm = True` with blank probability (GR-11, disclosed) |
| The ZIP itself | **NO** | No packaging script and no ZIP anywhere in the tree. Not yet due (G6), but nothing exists to audit |

**Feasibility before the 2026-10-02 freeze:** comfortable. Full Run-All is 1 m 56 s on 2 cores. Every fix in
GR-01…GR-12 is either a text/column edit or a sub-5-minute computation, and I have already produced the
numbers for GR-01, GR-05 and GR-06 in this review.

---

## 6. Verdict

### `/critique` of the G3 results — per claim

| Claim | Verdict |
|---|---|
| EXP-001: pipeline is causal, canonicalized, counts match the contract | **SUPPORTED** |
| EXP-004: B does **not** concentrate false alarms in the low-amplitude regime | **SUPPORTED** — 0/88 up to a 48% budget, first R_LOW alarm only at 54.2%, and the structural reason (R_LOW max below non-R_LOW max at every prefix) holds |
| EXP-004: the effect is real but on the quiet side, 33.0% vs 5.1%, 6.43× | **SUPPORTED** — arithmetic and direction both reproduce exactly (29/88 vs 2/39, 6.426×) |
| EXP-004: the `pinv` fix removed spurious R_LOW alarms from a rank-6 `v_2` covariance | **SUPPORTED** — I reproduced the pre-fix 3/88, 8/88, 14/88 with `np.linalg.inv` and confirmed every one came from the `n = 2` check. No `inv` remains anywhere in the codebase |
| EXP-003: five arms' precision 1.0000 at 1/120 is a threshold above the test block, not discrimination | **SUPPORTED in the prose, NOT SUPPORTED in the artefacts** — and the mechanism is the shared-`q` coupling, not resolution alone (GR-02) |
| EXP-003: B's 21/21 at `n = 10` is a 9-check policy number | **SUPPORTED** — policy 21/21, single check 17/21, exactly as written |
| EXP-003: B leads on F1, recall and Brier at `n = 4` | **SUPPORTED** at this protocol, with GR-04 and GR-07 as caveats that do not change the ranking |
| EXP-003: B is the **only** arm with zero test FP at both operating points | **NOT SUPPORTED** — B_MCD and B2_IF also have 0/0 (GR-03) |
| EXP-003: the seven-arm comparison is fair under §E6 | **PARTIALLY SUPPORTED** — identical splits/features/policy/budget/prefix confirmed; two labelling asymmetries (GR-04, GR-07) |
| EXP-003: "the R2 row is now MET in evidence terms" | **NOT SUPPORTED** as a compliance statement — R2b/R2c are REVISE and R3 is BLOCK |
| EXP-005: Run-All regenerates everything deterministically from `data/raw/` | **SUPPORTED** — independently re-executed, 47/47 md5-identical |

### `/submit-check skeleton` (R6, Z1)

**Run-All rerun: PASS.** R6 is the strongest row in this gate package. Z1 is REVISE on two concrete
deliverables: the root README and the training-data packaging.

### Recommendation for the G3 gate: **REVISE**

Not BLOCK. There is no leakage, no fabricated number, no test-set tuning, and no unreproducible result — I
looked hard for all four. The safety net is real and the project is submittable today. The reason this is not
APPROVE-READY is that **R3 cannot pass without §E11 channel removal (GR-01), and when I ran that test it
surfaced a rival explanation of the headline model that the write-up never considers**, plus the headline
operating point is degenerate in a way the tables do not disclose (GR-02).

Minimum set to clear REVISE, in priority order:

1. **GR-01** — channel removal + permutation importance for B and one comparator; state in R2c whether B's
   advantage over A/TS survives without AI2_Current. (numbers already in §1 above)
2. **GR-02** — caveat column on every 1/120 row; lead with 6/120 for false alarms; state that a legal
   1-validation-alarm rule exists and gives B the same 18/21.
3. **GR-03** — "only arm" → "one of three arms".
4. **GR-05**, **GR-06** — add the 2…10 sweep, the index-only rival and the within-day control. All three are
   minutes of CPU and I have supplied the numbers.
5. **GR-04**, **GR-07** — two disclosure columns.
6. **GR-08 … GR-12** — text and cell fixes.

Items that belong in **limitations, not new experiment branches**: the date/fault confound; one abnormal
recording; the `A005` blank probability; the R_LOW/LOAD_A overlap; the current-channel absolute-scale
residual risk from §D2.1; the fold-invariance of normal-only fits; cross-platform determinism.

*The critic recommends; the team decides.*
