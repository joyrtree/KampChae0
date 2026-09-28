# EXP-003b — the R2 comparison table, repaired after the G3 **REVISE** gate decision

Status: **RUN and VERIFIED.** Run by `model-engineer` on the team's G3 `REVISE` decision.
Target objections: **GR-02** (degenerate headline operating point), **GR-05** (the frozen n = 2…10 sweep was
never run), **GR-04** (pooled FP replication undisclosed), **GR-07** (mixed probability *evaluation* path),
**GR-03** and **GR-10** and **GR-12** (factual/labelling fixes). `research/reviews/G3_audit.md`.

> **EXP-003b does not replace EXP-003.** `src/kamp/exp003_r2_table.py`, `results/g3/exp003_*.csv` and
> `research/experiments/EXP-003/` are untouched on disk and remain the **historical G3 record**
> (verified: all 20 EXP-003 artefacts md5-identical before and after this experiment). Everything here is
> new and prefixed `exp003b_`. Both sets must be read together: EXP-003 = *as run at G3 (historical)*,
> EXP-003b = *post-revision*.

**Headline.** Under the amended, **non-degenerate** threshold rule at the primary prefix n = 4:
**B stays at 18/21 = 85.7%, 0/381 false alarms, F1 0.9231 at both operating points**, unchanged from
EXP-003 — but the degeneracy that made `precision = 1.0000` meaningless is gone (every arm now uses exactly
1/120 of its validation budget instead of 0/120), and **B_MCD rises to 18/21 and ties B on F1 at the 1/120
point (0.9231 vs the historical 0.8947)**. B's remaining separation from B_MCD is Brier (0.0084 vs 0.0119),
determinism, and no rank-deficiency warnings — not F1. `[VERIFIED]`

## Reproduction

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.exp003b_r2_table_revised` — or `notebooks/EXP-003b.ipynb`, Kernel > Restart & Run All |
| Commit at run time | base `3aaeb3b113561fa0bf57cde45953268efe46520f` (branch `kampye`); working tree adds `src/kamp/exp003b_r2_table_revised.py` and `notebooks/EXP-003b.ipynb`. Nothing else was edited |
| Logic | `src/kamp/exp003b_r2_table_revised.py`. It **imports** the seven arms, `score_arm`, `probabilities`, `policy_ns`, `build_all_v` and the split helpers from `kamp.exp003_r2_table`, and `ModelB`, `fit_policy` (shared-`q`), `policy_alarm`, `platt_table`, `FOLDS`, `RELIABILITY_BINS` from `kamp.exp004_failure_readout`. The only new algorithm is `fit_policy_amended` (§ "The threshold amendment"). No logic in a notebook cell; no arm is re-implemented |
| Config | module constants: `SWEEP_NS=(2,…,10)`, `REPORTED_NS=(3,4,5,10)`, `PRIMARY_N=4`, `BUDGETS=(1,6)`, `SEEDS=(0,1,2)`, `RULES=("shared_q_historical","amended_rank_descent")`, `RELIABILITY_BINS=[0,.05,.1,.2,.4,.6,.8,1]`; splits inherited unchanged (`TRAIN=(0,351)`, `VAL=(352,471)`, `TEST=(472,598)`) |
| Seeds | **3 seeds (0, 1, 2), mean ± sd for `B_MCD`, `B2_IF`, `GB`.** `A`, `TS`, `B`, `LR` are **declared deterministic** and verified by a second fit+score run reproducing every n = 4 score exactly — not reported as three identical seeds (§E9 rule 10) |
| Runtime | **164 s** wall, CPU only |
| Determinism | the final module version was run **twice from the CLI** — **17/17 outputs md5-identical** — and once end-to-end through `notebooks/EXP-003b.ipynb` (`jupyter nbconvert --execute`, exit 0), which reproduced the same 17 files. No wall-clock column is written, so no output has to be excluded from the comparison |
| Python / libs | 3.11.15; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1, matplotlib 3.10.9 (identical to EXP-003) |
| Outputs | `research/experiments/EXP-003b/results.csv` (= the post-revision R2 table, 28 rows) and 16 `results/g3/exp003b_*.csv` files |

Output files, all with unit = burst and explicit denominators:
`exp003b_r2_comparison_table.csv` · `exp003b_pooled_contingency.csv` (468 rows: 7 arms × n 2…10 × 2 rules ×
2 budgets × seeds) · `exp003b_per_fold_contingency.csv` · `exp003b_sensitivity_sweep_n2_10.csv` ·
`exp003b_threshold_amendment.csv` · `exp003b_distinct_fp_bursts.csv` · `exp003b_e9_f1_one_decomposition.csv` ·
`exp003b_sanity_checks.csv` (101 rows) · `exp003b_reliability.csv` · `exp003b_calibration_labels.csv` ·
`exp003b_probability_sensitivity.csv` · `exp003b_predictions.csv` · `exp003b_latency.csv` ·
`exp003b_test_slice_alarms.csv` · `exp003b_test_slice_alarms_pooled.csv` · `exp003b_repro_vs_exp003.csv`.

## Question

Two questions, in order:

1. **Was the G3 headline an artefact of the threshold construction?** The audit showed the 1/120 operating
   point was degenerate. Repair the construction inside the frozen protocol, re-run every affected
   comparison, and report the before/after side by side so the effect of the repair is visible.
2. **What does the frozen §E1 sensitivity sweep n = 2…10 actually show**, including the F1 = 1.0000 rows the
   audit found at n = 7 and n = 8, treated under §E9 *before* anyone interprets them?

## The threshold amendment — authorized by the G3 REVISE gate decision

**What the G2 implementation did.** One scalar quantile level `q`, shared across every checked prefix;
per-`k` thresholds = the empirical `q`-quantile of the 120 normal validation scores; `q` lowered along the
empirical grid until the *policy* alarm count on validation would exceed the budget; last admissible `q`
taken.

**Why it had to change.** At the 1/120 budget the shared-`q` coupling makes the validation alarm count jump
0 → 3 in one grid step, so the last admissible `q` lands on the **validation maximum at every checked
prefix**: the policy alarms only above the single most extreme validation burst and raises **0/120**
validation alarms against a budget of 1/120. Measured here: **11 of 13 arm-seed rows at n = 4, 1/120 are
flagged degenerate** (all seven arms at seed 0 — `checks_at_validation_max = 3/3`; the two exceptions are
`B2_IF` seeds 1 and 2, which happened to reach 1/120). `[VERIFIED]` `exp003b_threshold_amendment.csv`,
`exp003b_sanity_checks.csv`.

This makes `precision = 1.0000` a statement about threshold placement, not discrimination
(`CLAUDE.md` hard rule 9, §E9).

**The amendment, stated once.** `rules/EVALUATION.md` §E3 requires *"the most sensitive threshold whose
full-policy alarm fraction stays within the budget"*. A threshold sitting on the validation maximum is **not**
the most sensitive admissible one, so the shared-`q` construction was **already non-compliant with §E3's own
wording**. The amendment therefore moves the implementation **towards** §E3 and **changes no frozen value in
§E1–§E5**: same split, same prefix set, same sequential policy, same budgets (1/120 and 6/120), same causal
inputs, same **validation-only threshold computation**.
[CORRECTION 2026-09-29, `research/reviews/G3_corrections_register.md`] This README originally said "test-blind selection". The *computation* is validation-only, but the
**decision** to amend followed a test read (GR-02 was raised once the EXP-003 tables existed), so
"test-blind selection" overstates. See `research/reviews/G2_holdout_consumption_audit.md`.

> **`fit_policy_amended` (src/kamp/exp003b_r2_table_revised.py).** Step 1: the unchanged shared-`q` search.
> Step 2: a **validation-only rank descent** — for k = N, N−1, …, 2, lower `thr[k]` to the next lower
> **distinct** validation score while the **full-policy** validation alarm count stays within the budget.
> **Direction:** upper tail. **Tie rule:** strict `>` at the threshold, so validation bursts tied at the
> threshold value do **not** alarm (the conservative side, identical in spirit to the shared-`q`
> `method="higher"`). **Resolution:** the empirical validation grid at each checked prefix. **Stopping
> property:** no single threshold can be lowered one rank without breaking the budget (locally maximal
> sensitivity). Applied **identically to every arm**; the function is called only with
> `scored[(recording == "normal") & (split == "val")]`, so **nothing from normal bursts 472–598 touches a
> threshold**, and it asserts its own budget compliance against `policy_alarm` before returning.

**Before / after at n = 4, fold 1, seed 0** `[VERIFIED]` (`exp003b_threshold_amendment.csv`):

| Arm | budget | shared-`q` thr at n = 4 | amended thr at n = 4 | ranks lowered | val alarms shared-`q` → amended | checks at val max | degenerate → |
|---|---|---:|---:|---:|---|---|---|
| A | 1/120 | −1.867084 | **−1.946228** | 1 | 0/120 → **1/120** | 3/3 → 1/3 | True → **False** |
| TS | 1/120 | 3.047595 | **2.630701** | 1 | 0/120 → **1/120** | 3/3 → 1/3 | True → **False** |
| **B** | **1/120** | **85.523520** | **82.968981** | **1** | **0/120 → 1/120** | **3/3 → 2/3** | **True → False** |
| B_MCD | 1/120 | 494.468399 | 419.432626 | 1 | 0/120 → 1/120 | 3/3 → 2/3 | True → False |
| B2_IF | 1/120 | 0.649533 | 0.580749 | 1 | 0/120 → 1/120 | 3/3 → 1/3 | True → False |
| LR | 1/120 | 0.892033 | 0.818189 | 1 | 0/120 → 1/120 | 3/3 → 1/3 | True → False |
| GB | 1/120 | 0.027017 | 0.020030 | 1 | 0/120 → 1/120 | 3/3 → 2/3 | True → False |

(B's amended threshold 82.968981 is exactly the value the audit constructed by hand in GR-02.)
At **6/120** the shared-`q` rule was already non-degenerate for every arm; the amendment still moves some
arms (e.g. TS 2.485473 → 2.190709, which raises TS's validation usage from 5/120 to the full 6/120).

**Degeneracy after the amendment: 0 of 13 arm-seed rows at n = 4, at both operating points**, and every arm
achieves exactly its budget (1/120 and 6/120). `[VERIFIED]` `exp003b_sanity_checks.csv`.

**Both rules are reported.** Every table carries a `threshold_rule` column with the two values
`shared_q_historical` and `amended_rank_descent`, and the historical rows **reproduce EXP-003 exactly**:
**104/104 pooled rows identical on TP/FP/FN/TN** (`exp003b_repro_vs_exp003.csv`). That is the proof that the
amended rows are the only change.

## Protocol used (unchanged, FROZEN)

Canonicalization before any feature; `v_n` = 15 causal prefix features; normal split 352/120/127; abnormal
3-fold rotation A = 0–6, B = 7–13, C = 14–20; sequential policy over every evaluable k ∈ {2,…,N}, upper tail;
budgets 1/120 = 0.83% (primary, **retained**) and 6/120 = 5.00%; pooled convention **TP + FN over 21 abnormal
decisions, FP + TN over 3 × 127 = 381 normal decisions, 402 decisions, prevalence 5.22%, class ratio
1 : 18.14**; abstentions count as "no alarm" and stay in every denominator; §E5 probability paths unchanged
(below). Test data never changed a threshold, a feature, an arm or a hyper-parameter.

## Results — unit = **burst** throughout

### 1. The R2 table at the primary prefix n = 4 `[VERIFIED]`

`research/experiments/EXP-003b/results.csv` = `results/g3/exp003b_r2_comparison_table.csv` (28 rows =
7 arms × 2 threshold rules × 2 operating points).

| Arm | rule | budget | val alarms | TP/21 | FP/381 | **distinct FP /127** | precision | **F1** | latency median | degenerate |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| A | shared-`q` | 1/120 | 0/120 | 14 | 0 | 0 | 1.0000 | 0.8000 | 2 | **True** |
| A | **amended** | 1/120 | **1/120** | 14 | 0 | 0 | 1.0000 | 0.8000 | 2 | False |
| A | shared-`q` | 6/120 | 6/120 | 14 | 3 | **1** | 0.8235 | 0.7368 | 2 | False |
| A | **amended** | 6/120 | 6/120 | 14 | 3 | **1** | 0.8235 | 0.7368 | 2 | False |
| TS | shared-`q` | 1/120 | 0/120 | 14 | 0 | 0 | 1.0000 | 0.8000 | 2 | **True** |
| TS | **amended** | 1/120 | **1/120** | 14 | 0 | 0 | 1.0000 | 0.8000 | 2 | False |
| TS | shared-`q` | 6/120 | 5/120 | 14 | 3 | **1** | 0.8235 | 0.7368 | 2 | False |
| TS | **amended** | 6/120 | 6/120 | 14 | 6 | **2** | 0.7000 | 0.6829 | 2 | False |
| **B** | shared-`q` | 1/120 | 0/120 | **18** | 0 | 0 | 1.0000 | **0.9231** | 2 | **True** |
| **B** | **amended** | **1/120** | **1/120** | **18** | **0** | **0** | 1.0000 | **0.9231** | **2** | False |
| **B** | shared-`q` | 6/120 | 6/120 | 18 | 0 | 0 | 1.0000 | 0.9231 | 2 | False |
| **B** | **amended** | **6/120** | 6/120 | **18** | **0** | **0** | 1.0000 | **0.9231** | **2** | False |
| B_MCD | shared-`q` | 1/120 | 0/120 | 17.00 ± 0.00 | 0 | 0 | 1.0000 | 0.8947 ± 0.0000 | 2 | **True** |
| B_MCD | **amended** | 1/120 | 1/120 | **18.00 ± 0.00** | 0 | 0 | 1.0000 | **0.9231 ± 0.0000** | 2 | False |
| B_MCD | shared-`q` | 6/120 | 6/120 | 18.00 ± 0.00 | 0 | 0 | 1.0000 | 0.9231 ± 0.0000 | 2 | False |
| B_MCD | **amended** | 6/120 | 6/120 | 18.00 ± 0.00 | 0 | 0 | 1.0000 | 0.9231 ± 0.0000 | 2 | False |
| B2_IF | shared-`q` | 1/120 | 0–1/120 | 13.33 ± 1.15 | 0 | 0 | 1.0000 | 0.7758 ± 0.0420 | 2 | 1 of 3 seeds |
| B2_IF | **amended** | 1/120 | 1/120 | 14.33 ± 0.58 | 0 | 0 | 1.0000 | 0.8111 ± 0.0192 | 2 | False |
| B2_IF | shared-`q` | 6/120 | 5–6/120 | 15.00 ± 1.00 | 0 | 0 | 1.0000 | 0.8327 ± 0.0325 | 2 | False |
| B2_IF | **amended** | 6/120 | 6/120 | 15.00 ± 1.00 | 0 | 0 | 1.0000 | 0.8327 ± 0.0325 | 2 | False |
| LR | shared-`q` | 1/120 | 0/120 | 14 | 4 | **4** | 0.7778 | 0.7179 | 3 | **True** |
| LR | **amended** | 1/120 | 1/120 | 14 | 4 | **4** | 0.7778 | 0.7179 | 3 | False |
| LR | shared-`q` | 6/120 | 5–6/120 | 15 | 9 | **6** | 0.6250 | 0.6667 | 3 | False |
| LR | **amended** | 6/120 | 6/120 | 15 | 13 | **10** | 0.5357 | 0.6122 | 3 | False |
| GB | shared-`q` | 1/120 | 0/120 | 8.00 ± 0.00 | 2 | **2** | 0.8000 | 0.5161 ± 0.0000 | 3 | **True** |
| GB | **amended** | 1/120 | 1/120 | **13.00 ± 0.00** | 5 | **5** | 0.7222 | **0.6667 ± 0.0000** | 3 | False |
| GB | shared-`q` | 6/120 | 5–6/120 | 15.00 ± 0.00 | 9 | **8** | 0.6250 | 0.6667 ± 0.0000 | 2 | False |
| GB | **amended** | 6/120 | 6/120 | 15.00 ± 0.00 | 10 | **9** | 0.6000 | 0.6522 ± 0.0000 | 2 | False |

Reading, at the amended 1/120 point: **B leads on F1 and recall (18/21 = 85.7%), tied by B_MCD**;
A/TS 14/21 = 66.7%; B2_IF 14.33/21; LR 14/21 with 4 false alarms; GB 13/21 with 5. B's per-fold record is
unchanged: **6/7, 6/7, 6/7**, missing abnormal ids **18, 3, 8** respectively (one per rotation block), and its
amended n = 4 threshold is the same 82.968981 in all three folds (normal-only arms are fold-invariant).

**GR-03 correction.** EXP-003's README says B is *"the only arm that raises zero test false alarms at both
operating points"*. **That is false**, under both threshold rules: **B, B_MCD and B2_IF all have 0/381 at
both operating points** (`exp003b_r2_comparison_table.csv`, `exp003b_distinct_fp_bursts.csv`). The correct
sentence is: *B is one of three zero-false-alarm arms (B, B_MCD, B2_IF); among those three it leads on Brier
(0.0084 vs 0.0119 and 0.0200) and ties B_MCD on F1 under the amended rule.* The historical EXP-003 README is
left as written; this is the correction of record.

### 2. GR-04 — `distinct_FP_bursts_of_127` beside `FP_of_381` `[VERIFIED]`

The pooled convention is **kept** (it is what makes the 3-fold abnormal rotation honest for positives), and
the replication is now visible in the machine-readable table. At n = 4, 6/120, seed 0
(`exp003b_distinct_fp_bursts.csv`):

| Arm | rule | FP/381 | distinct FP bursts /127 | ids | per-fold FP sets identical? |
|---|---|---:|---:|---|---|
| A | both | 3 | **1** | [569] | **yes** |
| TS | shared-`q` | 3 | **1** | [569] | yes |
| TS | amended | 6 | **2** | [569, 594] | yes |
| B / B_MCD / B2_IF | both | 0 | 0 | [] | yes |
| LR | shared-`q` | 9 | **6** | [560, 575, 576, 581, 583, 592] | **no** |
| LR | amended | 13 | **10** | [560, 574, 575, 576, 581, 583, 587, 590, 592, 593] | no |
| GB | shared-`q` | 9 | **8** | [494, 501, 511, 519, 525, 566, 575, 581] | no |
| GB | amended | 10 | **9** | [481, 494, 501, 511, 519, 525, 566, 575, 581] | no |

The `fp_sets_identical_across_folds` flag is **measured**, not assumed, and drives the `fp_counting_note`
column: for a fold-invariant normal-only arm `FP_of_381 = 3 × distinct_FP_bursts_of_127` (the same burst
counted once per fold); for the supervised arms it is not. So A's "3/381" is **one burst, 569, counted three
times**, while LR's 9 are 6 distinct bursts — exactly the asymmetry GR-04 raised. It does not change the
ranking (B has 0 either way), but the F1 column must not be described as like-for-like between families
without this column beside it.

### 3. GR-05 — the frozen §E1 sensitivity sweep n = 2…10 `[VERIFIED]`

Now run for **every arm, both budgets, both rules** (`exp003b_sensitivity_sweep_n2_10.csv`). The headline
remains the frozen primary prefix **n = 4**; this is sensitivity only. F1 at the amended 1/120 point:

| n | 2 | 3 | **4** | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A / TS | 0.7273 | 0.7647 | **0.8000** | 0.8000 | 0.8000 | 0.8000 | 0.8000 | 0.8000 | 0.8333 |
| **B** | 0.7273 | 0.8649 | **0.9231** | 0.9500 | 0.9756 | **1.0000** | **1.0000** | 0.9333 | 0.9333 |
| B_MCD | 0.7273 | 0.7647 | **0.9231** | 0.9756 | 0.9756 | 0.9919 | 0.9333 | 0.9333 | 0.9333 |
| B2_IF | 0.6867 | 0.7647 | **0.8111** | 0.8544 | 0.8947 | 0.8947 | 0.9321 | 0.9496 | 0.9752 |
| LR | 0.3200 | 0.5455 | **0.7179** | 0.6977 | 0.7805 | 0.7907 | 0.6296 | 0.5397 | 0.5231 |
| GB | 0.2308 | 0.5161 | **0.6667** | 0.6667 | 0.8085 | 0.8571 | 0.8636 | 0.8444 | 0.7755 |

B's TP/FP path at the amended 1/120 point: 12/0 (n = 2), 16/0, **18/0 (n = 4)**, 19/0, 20/0, **21/0 (n = 7)**,
**21/0 (n = 8)**, 21/3 (n = 9), 21/3 (n = 10). The FP figures are out of 381 pooled normal decisions
(= 3 × 127); the 3 at n = 9–10 are **1 distinct** test burst counted three times.

### 4. §E9 treatment of the F1 = 1.0000 rows `[VERIFIED]`

`CLAUDE.md` hard rule 9 and §E9 apply before interpretation. **16 of 468 sweep rows report F1 = 1.0000**
(B at n = 7–8, B_MCD at n = 7, B2_IF at n = 10) and **232 of 468 report FP = 0**. Every F1 = 1.0000 row is
decomposed in `exp003b_e9_f1_one_decomposition.csv`. For **B at n = 7, amended rule, 1/120**:

1. **It is a POLICY number, not a single-check number.** The n = 7 policy runs **6 checks** (k = 2…7) and
   alarms at the first one that exceeds its threshold. The first-alarm distribution is
   `{2: 12, 3: 4, 4: 2, 5: 1, 6: 1, 7: 1}` — 12 of the 21 detections already happen at n = 2. The single
   check **at** n = 7 gives **18/21**, and only **18/21** abnormal bursts are even 7 samples long. So the
   21/21 comes from accumulating checks, which is exactly what the frozen §E3 policy does; it is not
   discrimination at n = 7.
2. **The zero-FP side is threshold placement, measured per check.** At **every** one of the six checks the
   validation threshold sits above the whole normal test block: `k=2: 22.18 vs test max 16.61 · k=3: 85.12
   vs 52.32 · k=4: 85.52 vs 39.58 · k=5: 47.16 vs 27.39 · k=6: 58.4 vs 38.55 · k=7: 41.72 vs 34.65`. This is
   the card's pre-written zero-FP explanation, confirmed prefix by prefix. It is a **margin** statement about
   this one test block and this one abnormal recording, not proven zero false alarms.
3. **It is not the degeneracy of GR-02.** Under the amended rule the n = 7 policy uses its full 1/120
   validation budget (`degenerate_operating_point = False`), and it still gives 21/21 with 0 FP — so the
   result survives the repair. Under the historical shared-`q` rule the same row *was* degenerate (6/6 checks
   at the validation max, 0/120 validation alarms), which is why it must never be quoted without this note.
4. **It does not generalize along the sweep.** One more sample (n = 9) costs 3/381 false alarms, and at
   6/120 the amended rule gives F1 0.9333 at n = 8. A result that flips with one extra sample is not a
   robust "perfect" model.
5. **It is not the frozen decision prefix.** n = 4 is FROZEN as the primary prefix (§E1, team override at
   G1). n = 7 = 0.6 s costs 0.3 s more evidence per decision and is reported here as sensitivity only.

Other §E9 rows (`exp003b_sanity_checks.csv`, 101 rows): no arm's measured validation policy alarm rate
exceeds its budget under either rule (max 0.83% against 0.83%, 5.00% against 5.00%); no detector is dead
(TP > 0 everywhere at n = 4); **GR-10 is closed** — `TS` has **574 distinct n = 4 scores among 575 evaluable
normal bursts because normal bursts 129 and 275 tie** (a canonicalization tie in a max-of-absolute-values
statistic; A has 575/575, no ties); the four deterministic arms reproduced every n = 4 score on a second
fit+score run.

### 5. GR-07 — one evaluation path, §E5 untouched `[VERIFIED]`

**§E5 is FROZEN and was not changed.** Supervised arms (LR, GB) keep their declared `predict_proba`;
normal-only arms (A, TS, B, B_MCD, B2_IF) keep Platt fitted on the allowed selection block. What is unified
is the **evaluation**: every arm's declared probability goes through the same Brier / reliability code
(`reliability_unified`), the pre-declared bins `[0,.05,.1,.2,.4,.6,.8,1]` are unchanged, and a new
**`probability_source`** column names the method per arm in both the reliability file and the R2 table. No
column implies a shared calibration transform.

`calib_prevalence` is now correct per arm (the G3 file stamped the Platt set's "7/127 = 5.5%" on the
supervised rows too):

| Arm | probability_source | calibration/training prevalence | occupied bins (of 21) | bins with 1–4 bursts | **Brier** | §E5 label |
|---|---|---|---:|---:|---:|---|
| **B** | Platt (§E5 normal-only) | 7/127 = 5.5% (Platt set) | 7 | 1 | **0.008432** | uncalibrated estimated probability |
| B_MCD | Platt | 7/127 = 5.5% | 8 | 3 | 0.011868 | uncalibrated estimated probability |
| TS | Platt | 7/127 = 5.5% | 10 | 6 | 0.019973 | uncalibrated estimated probability |
| B2_IF | Platt | 7/127 = 5.5% | 15 | 11 | 0.019989 | uncalibrated estimated probability |
| A | Platt | 7/127 = 5.5% | 12 | 7 | 0.022997 | uncalibrated estimated probability |
| GB | native `predict_proba` (§E5 supervised) | n/a (no Platt set); training prevalence 6/340 = 1.8%, 7/341 = 2.1%, 7/341 = 2.1% per fold | 8 | 5 | 0.035830 | uncalibrated estimated probability |
| LR | native `predict_proba` | same as GB | 17 | 9 | 0.039138 | uncalibrated estimated probability |
| LR (class-weight corrected) | native, intercept-corrected | same | 8 | 5 | 0.036449 | uncalibrated estimated probability |

Every arm is still labelled **"uncalibrated estimated probability"** (§E5, §C3): with ~7 positives per fold at
least one occupied bin holds fewer than 5 bursts for every arm. The target sentence is unchanged:
*P(burst belongs to the abnormal recording | v₄ of its first 4 samples)* — not a field failure probability.

**Separately labelled sensitivity, not a protocol change** (`exp003b_probability_sensitivity.csv`): if the
supervised arms' scores were pushed through the same Platt layer the normal-only arms use (fitted per fold on
that fold's calibration set), their Brier would be **GB 0.031536** and **LR 0.035879** instead of 0.035830 and
0.039138. The ordering is unchanged and B still leads by a wide margin. Note that these two numbers differ
from the audit's GR-07 figures (LR 0.030199, GB 0.024665) — the audit's variant is not reconstructible from
its text, and our variant is the fold-consistent one (fold *f*'s model scores, fold *f*'s calibration set).
Either way the conclusion is the same, and neither is used in a headline row.

### 6. Operating points and the false-alarm axis `[VERIFIED]`

The frozen **1/120 point is retained** in every table, and 6/120 is reported alongside. Because five arms sit
at FP = 0 at 1/120 even after the repair, **6/120 remains the operating point that can order the arms on
false alarms**, and false-alarm statements should lead with it. Test slice alarms at n = 4, 6/120, amended
rule (`exp003b_test_slice_alarms_pooled.csv`, exposure denominators R_LOW 3 × 88 = 264, non-R_LOW
3 × 39 = 117, LOAD_A 3 × 105 = 315, LOAD_B 3 × 22 = 66):

| Arm | R_LOW | non-R_LOW | LOAD_A | LOAD_B |
|---|---:|---:|---:|---:|
| **B** | **0/264** | **0/117** | **0/315** | **0/66** |
| A | 0/264 | 3/117 | 0/315 | 3/66 |
| TS | 0/264 | 6/117 | 0/315 | 6/66 |
| LR | 0/264 | 13/117 | 3/315 | 10/66 |
| GB | 6/264 | 4/117 | 9/315 | 1/66 |

The direction of EXP-004's finding is unchanged by the amendment: no normal-only arm concentrates false
alarms in the quiet R_LOW regime; every normal-only false alarm lands in the loud non-R_LOW / LOAD_B slice.
(R_LOW and LOAD_A overlap almost completely in the test block, so those columns are not independent evidence.)

## Success / rejection criterion and whether it was met

Inherited from `PIPELINE_v2.md` §9 (EXP-003 row), verbatim:

> **Reject if** any arm's measured validation policy alarm rate exceeds its budget, or §E9 fires without a
> pre-written explanation.

Plus two criteria specific to this repair, written before the run:

> **Reject the amendment if** (a) it reads anything outside the 120 normal validation bursts, (b) it is not
> applied identically to every arm, (c) the historical shared-`q` rows fail to reproduce EXP-003, or (d) the
> amended policy exceeds the budget on validation.

**Not rejected, on all four.** (a) `fit_policy_amended` is called only with the validation slice and asserts
its own budget compliance; nothing from normal bursts 472–598 enters a threshold. (b) One code path, one rule
object, seven arms. (c) **104/104 pooled rows identical** to EXP-003 on TP/FP/FN/TN under the historical rule.
(d) Measured validation policy alarm rate is exactly 0.83% at the 1/120 budget and 5.00% at the 6/120 budget
for every arm, fold and prefix — never above. §E9 fired on the F1 = 1.0000 and FP = 0 rows and each is
decomposed above and in `exp003b_e9_f1_one_decomposition.csv`.

## What changed versus historical EXP-003

| | EXP-003 (historical, G3) | EXP-003b (post-revision) |
|---|---|---|
| Threshold rule | shared `q` only | **both** rules, side by side, `threshold_rule` column |
| 1/120 operating point | degenerate for all 7 arms at seed 0, undisclosed in the CSVs | degenerate rows **flagged in the CSV**; amended rows are non-degenerate (0/13) |
| Prefix sweep | {3, 4, 5, 10} | **n = 2…10**, every arm, both rules, both budgets |
| FP column | `FP_of_381` only | + `distinct_FP_bursts_of_127`, `distinct_FP_burst_ids`, `fp_sets_identical_across_folds`, `fp_counting_note` |
| Precision caveat | prose only | `degenerate_operating_point`, `checks_at_validation_max`, `precision_interpretation` columns **in the table** |
| Probability | mixed evaluation path, wrong `calib_prevalence` on supervised rows | one evaluation path, `probability_source` per arm, per-fold correct prevalence, uniform-Platt variant in a separate sensitivity file |
| Latency column | mean over folds of per-fold medians (GR-12) | one fixed formula: median of the pooled 3-fold latency frame, stated in `latency_formula` |
| B at n = 4, 1/120 | 18/21, 0 FP, F1 0.9231 | **unchanged**: 18/21, 0 FP, F1 0.9231 |
| B_MCD at n = 4, 1/120 | 17/21, F1 0.8947 | **18/21, F1 0.9231 — ties B** |
| GB at n = 4, 1/120 | 8/21, F1 0.5161 | 13/21, F1 0.6667 (5 FP) |
| "B is the only zero-FP arm" | stated in the README | **false; B, B_MCD, B2_IF all 0/381** (GR-03) |

**What the team's reading should change.** (i) The 1/120 column can now be quoted, with the caveat column
attached only to the historical rows. (ii) B's F1 lead over B_MCD at the primary point **disappears** once the
threshold is non-degenerate; the honest R2c sentence is that B is chosen among three zero-false-alarm arms on
Brier, determinism and the absence of rank-deficiency warnings, not on F1 at 1/120. (iii) The amendment
*costs* the supervised arms and TS: they convert their extra sensitivity into more false alarms (LR 9 → 13,
GB 9 → 10, TS 3 → 6 at 6/120), which strengthens rather than weakens the normal-only argument.

## Open items — not fixed here, on purpose

1. **GR-01 (BLOCKER) is not addressed by this experiment.** §E11 channel removal, permutation importance and
   the two-variable interaction view belong to **EXP-010**. Until that runs, no R2c sentence may claim B
   "detects the fault earlier" rather than "extracts more from the current channel" (`STATE.md`).
2. **GR-06** (index-only rival, within-day control, sensitivity split B) is also EXP-010's scope.
3. **A005 blank probability (GR-11) — reported, not patched.** `results/g3/test_predictions.csv` has
   **14 of 804 rows with no probability**, from 3 bursts: `N530` (1 sample, evaluable at no check, abstains),
   `N554` (3 samples) and **`A005` (3 samples)**. **2 of those 14 rows carry `alarm = True`** — both are
   `A005`, at the 1/120 and 6/120 operating points, alarming at n = 2 (0.1 s). Cause: §E5 defines the
   probability at the **primary prefix n = 4**, while the frozen §E3 policy may alarm at n = 2 or n = 3.
   Moving the probability to the first evaluable prefix would change the §E5 target and **needs a gate
   decision** — it is not patched here. Minimum ZIP-facing fix without a protocol change: a
   `probability_undefined_reason` column or a one-line note in the shipped README.
4. **The `test_predictions.csv` file still comes from EXP-003's shared-`q` policy — and needs no
   regeneration.** `[VERIFIED]` Measured in code (`exp003b_sanity_checks.csv`): for arm B at n = 4, over both
   operating points and all three folds, the per-burst **alarm decision and first-alarm prefix are identical
   under the two threshold rules — 0 differing cells over all 804 burst-decision rows**, i.e. exactly the 804
   rows of `results/g3/test_predictions.csv`. Nothing in the Z1 prediction file is wrong; it is only built
   under the older rule, and regenerating it would mean editing EXP-003's module — a lead decision.
5. ~~**`notebooks/RUN_ALL.ipynb` was not modified.**~~ [CORRECTION 2026-09-29, `research/reviews/G3_corrections_register.md`] **Superseded — EXP-003b IS now wired into
   `notebooks/RUN_ALL.ipynb`**, and the manifest no longer globs `exp00*`: it uses explicit producer
   groups with a coverage assertion, so no output can silently escape the determinism check.
   either way, and they are deterministic (three runs, 17/17 md5-identical).
6. **GR-08, GR-09** (the duplicated markdown cell in `RUN_ALL.ipynb`; the "49 checks"/"n = 3" slips in the
   EXP-003 and EXP-005 READMEs) are text fixes in files this experiment must not rewrite.

## Planned vs actually run

| Task item | Planned | Run |
|---|---|---|
| New module, new record, new CSVs; EXP-003 preserved | yes | yes — 20 EXP-003 artefacts md5-identical before/after |
| Validation-only, non-degenerate threshold amendment, identical for every arm | yes | yes, `fit_policy_amended`; both rules reported |
| Re-run every affected comparison under it | yes | yes — 7 arms × n 2…10 × 2 budgets × 2 rules × seeds = 468 pooled rows |
| Full frozen sweep n = 2…10 | yes | yes, every arm |
| §E9 treatment of the n = 7/8 F1 = 1.0000 rows | yes | yes, 5-point decomposition + a per-check threshold-vs-test-max column |
| `distinct_fp_bursts` column | yes | yes, plus ids and a measured fold-identity flag |
| `degenerate_operating_point` flag from the actual check | yes | yes, plus `checks_at_validation_max` and `precision_interpretation` |
| Retain 1/120, report 6/120 alongside | yes | yes |
| §E5 preserved, evaluation path unified, `probability_source`, correct prevalence | yes | yes; uniform-Platt kept in a separate sensitivity file |
| GR-03 correction stated | yes | yes, above |
| A005 blank-probability open item with row count | yes | yes, 14/804 rows, 2 with `alarm = True` |
| **not asked, added** | — | the reproduction check against EXP-003 (104/104 rows); the per-check threshold-vs-test-max §E9 column; the GR-10 tie identification (bursts 129, 275); the fixed latency formula (GR-12); the 804-row prediction-file equivalence check between the two rules; `notebooks/EXP-003b.ipynb`; a third determinism run through that notebook |
| **not run, on purpose** | — | GR-01/GR-06 (EXP-010's scope); any C intervention; any G4 work; regenerating `test_predictions.csv`; editing `RUN_ALL.ipynb` or the historical EXP-003 README |

## Limitations to carry into the report

The amendment changes the *threshold construction*, not the evidence: one abnormal recording, so every
abnormal number stays **"one recording, k/21 bursts"** (§C6); the date/fault confound (normal 2022-07-12,
abnormal 2022-07-17) still caveats LR and GB — and, per GR-01, B's current-channel dependence is still
unmeasured here; zero false alarms at n = 4 remain a **margin** statement about this test block, since the
validation threshold still sits above the whole test block at most checked prefixes; every probability is an
**uncalibrated estimated probability** and none is a field failure probability (§C3); `prefix detection /
decision latency`, never "detection delay" or "pre-failure warning" (§C2); current is a load proxy, so
LOAD_A/LOAD_B are proxy slices (§C4); R_LOW and LOAD_A overlap almost completely in the test block.
