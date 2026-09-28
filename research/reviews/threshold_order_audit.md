# Threshold-order dependence audit — `fit_policy_amended`

**Status: DIAGNOSTIC, RUN and VERIFIED. No headline number changed, no frozen value touched, no
procedure switched.** This document lays out a procedural choice for the team at the re-gate; it does
not make it. G4 is not started and no C mechanism is proposed here.

**Target of the audit:** the greedy rank descent inside
`src/kamp/exp003b_r2_table_revised.py::fit_policy_amended`, the current working threshold rule
authorized as a G3 revision (`research/DECISIONS.md`). Raised by the re-audit as
**`research/reviews/G3_reaudit.md` RA-09** ("greedy in a declared but arbitrary prefix order; one
reported number depends on it").

---

## 1. Reproduction

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.threshold_order_audit` |
| Commit at run time | HEAD `82f56148eb9dd6980fe29e5ae1434bd924b0df23`, branch `kampye`. Working tree adds `src/kamp/threshold_order_audit.py` and one modification to `src/kamp/exp003b_r2_table_revised.py` (the `order` parameter + `descent_index_sequence`, default unchanged). **Not committed.** |
| Logic | `src/kamp/threshold_order_audit.py`. Every arm, feature, score, policy and threshold function is **imported** from `kamp.exp003_r2_table`, `kamp.exp003b_r2_table_revised` and `kamp.exp004_failure_readout`. No arm and no policy is re-implemented. `ArmB` still uses `np.linalg.pinv(rcond=1e-10, hermitian=True)`. |
| Config | `PRIMARY_N = 4`, checked prefixes `(2, 3, 4)`, `BUDGETS = (1, 6)`, `SEEDS = (0, 1, 2)`, 3 rotation folds, threshold rule `amended_rank_descent`, **6 descent orders** (all permutations of the 3 checked prefixes). Splits, rotation, canonicalization, causal inputs, §E5 paths: inherited unmodified. |
| Seeds | 3 seeds (0, 1, 2) for `B_MCD`, `B2_IF`, `GB`; `A`, `TS`, `B`, `LR` are declared deterministic and run once. |
| Runtime | **18.6 s** first run, 19.3 s second (wall, CPU only, 2 cores). |
| Determinism | the module was run **twice from the CLI**: all 6 outputs md5-identical. |
| Headline-safety check | after the `order` parameter was added, `kamp.exp003b_r2_table_revised` was re-run end to end: **all 17 `results/g3/exp003b_*.csv` files plus `research/experiments/EXP-003b/results.csv` came back md5-identical**. The default path is provably unchanged. A second in-code check (`threshold_order_sanity_checks.csv` row 1) asserts `fit_policy_amended(val, b, pns)` = `…, order="desc_N_to_2")` = `…, order=(4,3,2))` for all 7 arms × 2 budgets. |
| Python / libs | 3.11.15; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0 |
| Outputs | `results/g3/threshold_order_diagnostic.csv` (the machine-readable table, 312 rows, `evidence_status` on every row) · `threshold_order_thresholds.csv` (per prefix/fold: value, grid rank, ranks lowered, single-check counts) · `threshold_order_budget_attribution.csv` · `threshold_order_desc_vs_asc.csv` · `threshold_order_spread.csv` (development) · `threshold_order_spread_report.csv` (retrospective) · `threshold_order_sanity_checks.csv` |

### Evidence discipline

`research/reviews/G2_holdout_consumption_audit.md` established that the normal test block 472–598 and
all three abnormal rotation blocks were read at G2 and that those reads changed design. Accordingly
every row of every output carries `evidence_status`:

- **`selection/development`** — validation normals 352–471 (thresholds, budget) and the fold's abnormal
  **SELECTION (calib)** block, pooled over the rotation so all 21 abnormal bursts appear exactly once,
  each scored by a detector that never trained on it. **This is the only evidence that may rank an
  order.**
- **`retrospective/report`** — the fold's abnormal REPORT block and normal test 472–598. Printed for
  completeness and for continuity with the R2 table. **These rows may not choose an order.**

A further honesty note that belongs next to any wording about this rule: the *computation* of
`fit_policy_amended` is validation-only (re-verified here: no call in this module sees a burst with
`burst > 471` on the normal side), but the *decision to adopt the rule* was taken after test reads.
"Validation-only computation" is correct; "test-blind selection" is not.

---

## 2. What the rule does and does not guarantee

`fit_policy_amended` starts from the shared-`q` solution and then walks the checked prefixes in a fixed
order, lowering one threshold at a time to the next lower distinct validation score for as long as the
**full-policy** validation alarm count stays within the budget. Alarms are monotone non-decreasing in
every lowering, so the walk terminates and the end state has a real property:

> **Guaranteed:** the returned threshold vector is **coordinate-wise (locally) maximal under the order it
> was given** — no single threshold can be lowered one rank without the full policy exceeding its
> validation budget — and the procedure is deterministic.

> **Not guaranteed, and the repository must not say otherwise:** that this is *the* most sensitive §E3
> solution, that it is the unique coordinate-wise maximum, or that it maximises anything over the joint
> threshold grid. There are generally several coordinate-wise maxima; a greedy descent reaches the one its
> visiting order steers it to. **The amended rank descent is not the unique most-sensitive §E3 solution;
> it is a deterministic, locally maximal configuration under the order `N → … → 2`.**

Measured directly: at n = 4 there are 6 descent orders, and over the 26 (arm × budget × seed) development
cells, **17 of 26 cells land on more than one distinct threshold vector** depending on the order (max 3
distinct vectors per cell). So the non-uniqueness is not theoretical — it is the normal case in this
dataset.

**Structure found (all 78 arm × budget × seed × first-prefix groups):** the outcome is fully determined by
**which prefix descends first**; the order of the remaining two never changed a threshold. The 6 orders
therefore collapse to exactly 3 distinct policies at n = 4 (`k = 2 first`, `k = 3 first`, `k = 4 first`).
`desc_N_to_2` = "k = 4 first"; `asc_2_to_N` = "k = 2 first". `threshold_order_diagnostic.csv`,
`evidence_status = selection/development`.

---

## 3. Is earlier-prefix sensitivity sacrificed to later-prefix sensitivity? — measured, four ways

### 3.1 Threshold rank on the validation grid (rank 1 = the validation maximum)

Unit: one (arm × budget × seed) cell, 13 cells per budget (7 arms; 3 seeds each for `B_MCD`, `B2_IF`,
`GB`). `threshold_order_desc_vs_asc.csv`, `evidence_status = selection/development`.

| Budget | Quantity | `desc_N_to_2` (current) | `asc_2_to_N` |
|---|---|---:|---:|
| 1/120 | cells with the **k = 2** threshold on the validation maximum | **10/13** | **0/13** |
| 1/120 | cells with the **k = 4** threshold on the validation maximum | 0/13 | 10/13 |
| 1/120 | mean rank at k = 2 (higher = more sensitive) | 1.18 | 2.00 |
| 1/120 | mean rank at k = 4 | 2.00 | 1.18 |
| 6/120 | mean rank at k = 2 | 3.61 | 4.05 |
| 6/120 | mean rank at k = 4 | 4.23 | 3.79 |

This is the sacrifice, stated as a number. At the 1/120 point the policy can afford exactly one
descent step in total, and the current order spends it at the **last** check: in 10 of 13 cells the
**earliest** check sits exactly on the validation maximum — the same single-check configuration GR-02
called degenerate — while the full policy is correctly non-degenerate.

### 3.2 Budget attribution: which check consumes the validation alarms

Unit: pooled validation alarms over 39 arm-seed-fold cells (13 cells × 3 folds), denominator 120 normal
validation bursts per cell. `threshold_order_budget_attribution.csv`.

| Budget | Order | claimed at k = 2 | k = 3 | k = 4 | total |
|---|---|---:|---:|---:|---:|
| 1/120 | `desc_N_to_2` | 7 (17.9%) | 9 (23.1%) | **23 (59.0%)** | 39/39 |
| 1/120 | `asc_2_to_N` | **39 (100%)** | 0 | 0 | 39/39 |
| 6/120 | `desc_N_to_2` | 102 (43.6%) | 67 | 65 | 234/234 |
| 6/120 | `asc_2_to_N` | 119 (50.9%) | 63 | 52 | 234/234 |

### 3.3 Single-check sensitivity actually purchased at each prefix

Unit: abnormal SELECTION bursts (pooled over the rotation, denominator 21) that exceed the threshold at
that check alone. `threshold_order_desc_vs_asc.csv`.

The rank shift of §3.1 buys almost nothing in detections on this dataset. Across all 26 development
cells, `single_check_sel_TP_k2` differs between the two orders in **one arm only**:

| Arm, budget | k = 2 single-check TP, desc | asc |
|---|---:|---:|
| GB, 1/120 (3 seeds) | 5/21 | **6/21** |
| GB, 6/120 (3 seeds) | 8/21 | **9/21** |
| every other arm/budget/seed | identical | identical |

In the other direction, the later checks pay for it: `single_check_sel_TP_k4` is **higher under desc** for
`B_MCD` (16 vs 15 at 1/120, 3 seeds), `GB` (8 vs 6 at 1/120; 14 vs 11 at 6/120) and `B2_IF` seed 0
(14 vs 9 at 1/120).

### 3.4 First-alarm distribution — the axis the team cares about

Unit: 21 abnormal selection decisions, `n = 2 / 3 / 4 / none`, abstentions counted as "none" and kept in
the denominator (0 abstentions occur at n = 4 because every abnormal burst is evaluable at k = 2).

**The first-alarm distribution is identical under all 6 orders for every arm except GB.** GB gains one
first alarm at n = 2 under the ascending order (1/120: 5→6 of 21; 6/120: 8→9 of 21) at the cost of one
alarm moving later or disappearing. For the final model **B** the distribution is
`n2 12/21 | n3 4/21 | n4 2/21 | none 3/21` under **all six orders at both budgets**.

**Reading:** the descent order systematically and measurably reallocates threshold sensitivity from the
early checks to the late checks, exactly as RA-09 suspected — but on this dataset the reallocation almost
never converts into a different *decision*. The one exception is the supervised GB arm.

---

## 4. How far apart do the orders land?

### 4.1 Development evidence (this is what may decide)

`threshold_order_spread.csv`, 26 cells. Spread = max − min over the 6 orders.

| Quantity | Cells affected | Worst case |
|---|---|---|
| distinct threshold vectors per cell | 17/26 cells have > 1 | 3 distinct vectors |
| selection TP (of 21) | **7/26 cells** | `B2_IF` 1/120 seed 0: **12 → 15 of 21** (spread 3) |
| selection TP, typical affected cell | — | spread **1/21** (`B_MCD` 1/120, all 3 seeds: 17 vs 18; `GB` 6/120, all 3 seeds: 15 vs 16) |
| first alarms at n = 2 (of 21) | 6/26 cells (all GB) | spread **1/21** |
| §E3 budget violated | **0/156** arm-budget-order-seed cells | — |

**The final model B is order-invariant on every measured axis**: 18/21 selection TP, the same first-alarm
distribution, the same missed ids, at both budgets, under all 6 orders. At 6/120 all six orders return the
*identical* threshold vector for B.

**The one development result that moves a written claim:** `B_MCD` at 1/120 reaches **18/21 only under the
two orders that visit k = 4 first** (i.e. the current one); under any order that visits k = 2 or k = 3
first it is **17/21**, in all 3 seeds.

### 4.2 Retrospective / report rows — printed, never decisive

`threshold_order_spread_report.csv`. Denominators: 21 abnormal report decisions; 381 = 3 × 127 pooled
normal test decisions. **`evidence_status = retrospective/report`.**

| Arm, budget | TP/21 range | FP/381 range | F1 range |
|---|---|---|---|
| **TS, 6/120** | 14 (flat) | **3 → 6** | 0.7368 → 0.6829 |
| **GB, 1/120** (3 seeds) | **8 → 13** | 2 → 5 | 0.5161 → 0.6667 |
| **GB, 6/120** (3 seeds) | 15 (flat) | **9 → 15** | 0.5882 → 0.6667 |
| **B_MCD, 1/120** (3 seeds) | **17 → 18** | 0 (flat) | 0.8947 → **0.9231** |
| **B2_IF, 1/120** seed 0 | **12 → 15** | 0 (flat) | 0.7273 → 0.8333 |
| LR, 1/120 | 14 (flat) | 4 → 5 | 0.7000 → 0.7179 |
| **B, both budgets** | **18 (flat)** | **0 (flat)** | **0.9231 (flat)** |
| A, both budgets | 14 (flat) | flat | flat |

**RA-09 is confirmed exactly.** TS at 6/120: **6/381 pooled normal-test decisions under the current
descending order, 3/381 under any order that does not visit k = 4 first** (`threshold_order_sanity_checks.csv`
row 4). The repository sentence *"the amendment costs the loud arms (TS 3 → 6 FP)"* attributes to the
amendment an effect that is produced by the **descent order**, not by the amendment. That sentence has to
change regardless of which option the team picks.

---

## 5. Which claims in the repository are order-dependent

| Claim, as currently written | Order-dependent? | Measured |
|---|---|---|
| `STATE.md`: B 18/21, F1 0.9231, 0/381 at both points | **No** | identical under all 6 orders, both budgets |
| `STATE.md`: "B_MCD rises to 18/21 and **ties B** at 0.9231" | **YES** | 18/21 only when k = 4 descends first; otherwise 17/21, F1 0.8947, no tie. All 3 seeds |
| `G3_revision_response.md` / re-audit §2: "it costs TS (3 → 6 FP)" | **YES** | 6/381 only when k = 4 descends first; 3/381 otherwise |
| Re-audit §2: "it helps GB (8 → 13 TP at 1/120)" | **YES** | 13/21 only when k = 4 descends first; 8/21 under `k = 2 first`, 9/21 under `k = 3 first` |
| Re-audit §2: "it costs LR (9 → 13 FP at 6/120)" | **No** | 13/381 under all 6 orders |
| Re-audit §2: "it helps B_MCD (17 → 18 TP at 1/120) more than B" | **YES** (same fact as row 2) | see row 2 |
| "degeneracy 11/13 → 0/13 at 1/120" | **No** | 0/156 cells exceed the budget; every order spends its full budget |
| B's R2c selection rationale (chosen among three zero-FP arms on Brier, determinism, warnings) | **Not broken, but its premise moves** | the premise "B and B_MCD tie on F1, so Brier decides" holds only under a `k = 4 first` order; under an early-priority order B leads B_MCD on F1 as well |

The net effect on the *final model choice* is: under an early-priority order, B's case becomes **stronger**
(it would no longer be tied by B_MCD). Nothing in this audit argues against B.

---

## 6. The procedural choice — for the team, not for this audit

Both options are legal under §E3, which fixes the *objective* ("the most sensitive threshold whose
full-policy alarm fraction stays within the budget") but not the *tie-break* between several
coordinate-wise maxima. Whatever is chosen has to be written down as a tie-break, because §E3 alone does
not determine it.

### Option 1 — ratify `N → 2` as the deterministic tie-break, for continuity

- **Evidence it rests on:** every headline artifact in the repository was produced under it; the Run-All
  determinism claim (86/86, reproduced across operators) is a claim about that tree; the rule is declared
  in `RULE_TEXT` and in the module docstring, so it is not a hidden degree of freedom; B, the intended
  final model, is order-invariant, so continuity costs nothing on the headline row.
- **Cost:** three written claims stay true only with an "under the declared descent order" qualifier
  (§5 rows 2, 3, 4), and the R2c premise "B and B_MCD tie on F1" is an artifact of the tie-break rather
  than of the detectors. The earliest check sits on the validation maximum in 10/13 cells at 1/120 — the
  configuration GR-02 objected to, now one level down.
- **Work required:** none computational. Wording only: add the qualifier to the three claims, strike
  "the amendment costs TS 3 → 6 FP", and record the tie-break in exactly one rule file (this is also
  RA-06's fix).

### Option 2 — authorize an explicitly **early-priority** tie-break (`2 → N`), then re-run

- **Evidence it rests on, all `selection/development`:** the task statement (`COMPETITION.md` §3) puts
  early detection first, and §3.1–§3.2 above show the current order systematically spends the budget on
  the latest check (100% of the 1/120 budget goes to k ≥ 3 in 32 of 39 cells, and 59% to k = 4). An
  early-priority tie-break makes the procedure's preference match the project's stated objective instead
  of being an implementation accident. Measured gain on development evidence: **+1 first alarm at n = 2
  for GB at both budgets**, and nothing else. Measured cost on development evidence: **−1/21 selection TP
  for B_MCD (3 seeds) and −3/21 for B2_IF seed 0 at 1/120**; **+1/21 for GB at 6/120**. B unchanged.
- **Cost:** it is a change to the working threshold rule after test reads, so it must be a gate decision,
  and everything downstream must be regenerated and re-checked.
- **What would have to be re-run** (every call site of `fit_policy_amended`; ~10 min total, well inside
  the 2026-10-02 freeze):
  1. `kamp.exp003b_r2_table_revised` — the R2 comparison table, the n = 2…10 sweep, the per-fold and
     pooled contingency files, the amendment file, the F1 = 1.0000 decomposition, the §E9 checks
     (17 files + `EXP-003b/results.csv`). ~165 s.
  2. `kamp.exp010_robustness` — channel removal (the AI2 result), permutation importance, the index-only
     control, the **within-day control** (the 22/176 = 12.50% number) and sensitivity split B. ~3 min.
  3. `kamp.exp011_backbone_decision` — all four axes, `early_detection_frontier.csv`, the §E11
     interaction grid and its two figures.
  4. `results/g3/test_predictions.csv` (the Z1 submission-facing file) — already flagged in `STATE.md`
     as needing re-commissioning post-revision.
  5. `notebooks/RUN_ALL.ipynb` end to end + a fresh `run_all_manifest.csv`, and a new two-run
     determinism comparison (`EXP-005`).
  6. Written updates: the three §5 claims, the R2c rationale premise, `PIPELINE_v2.md` §6.1 (already
     stale per RA-06), `STATE.md`, `research/DECISIONS.md`.

### What this audit will not do

It will not recommend an order. Ranking the orders on the `retrospective/report` rows would be selecting a
procedure on consumed blocks; the development rows do not produce a winner either (one arm prefers each
direction, and the intended final model is indifferent). The choice is therefore a **stated principle**
— continuity vs. early-detection priority — and it belongs to the team.

---

## 7. §E9 sanity checks

`results/g3/threshold_order_sanity_checks.csv`, 6 rows. Highlights:

| Check | Result |
|---|---|
| default reproduction: parameterised call with its default = the old unparameterised call, 7 arms × 2 budgets | **True**; and all 18 EXP-003b outputs md5-identical after the edit |
| §E3 admissibility under **every** order | **0/156** arm-budget-order-seed cells exceed the validation budget |
| identical-values trip at 1/120 | identical selection TP in 9/13 cells but a single threshold vector in only 2/13 — i.e. the identical TPs are genuine, not a stuck search: the orders land on *different* thresholds that classify the 21 selection bursts the same way |
| identical-values trip at 6/120 | identical TP in 10/13; single threshold vector in 7/13 |
| RA-09 reproduction (retrospective) | TS 6/120: descending **6/381**, ascending **3/381**, difference 3 |
| abstentions (§E4) | 0/21 abnormal selection bursts abstain at n = 4 (all are evaluable at k = 2); every abstention would have counted as "no alarm" and stayed in the denominator |

Zero-valued results in this audit that §E9 requires an explanation for: B's `FP = 0/381` and the flat
rows in §4.2 are **not** produced by this audit and inherit the standing explanation — B's thresholds sit
above the entire test block at every checked prefix (`exp003b_sanity_checks.csv` rows 80–81, re-audit
RA-02). This audit adds that the margin is large enough to survive all 6 descent orders.

---

## 8. Housekeeping finding (not part of the audit question)

`kamp.run_all_manifest.build_manifest` currently **fails its coverage assertion**: 20 `results/g3/exp011_*`
files, `early_detection_frontier.csv`, two `fig_exp011_*.png`, `research/experiments/EXP-011/results.csv`
and the 6 new `threshold_order_*.csv` files are in neither `GROUPS` nor `META_EXCLUDED`. The EXP-011
outputs were already uncovered before this audit; this audit adds 6 more. The assertion is doing exactly
its job. Wiring new producers into `GROUPS` (and therefore into Run-All) is a lead decision, so it is
reported here rather than patched.

**RESOLVED (2026-09-28, EXP-005 re-run).** The lead authorized the wiring. Two `GROUPS` entries were added —
`kamp.exp011_backbone_decision` and `kamp.threshold_order_audit`, both labelled
`revision_status = retrospective_development_audit` — placed after EXP-010 in dependency order;
`META_EXCLUDED` was **not** widened. The audit writes **7** `threshold_order_*.csv` files, not 6 (the count
above is off by one: `budget_attribution`, `desc_vs_asc`, `diagnostic`, `sanity_checks`, `spread`,
`spread_report`, `thresholds`); all 7 are covered and all 7 are md5-identical across two clean-kernel Run
Alls. Full record: `research/experiments/EXP-005/README.md` §C (115 / 115 over 118 files).

---

## 9. Separate verification task — did EXP-011 axis 3b really add `B_MCD` to EXP-010's within-day control?

**Answer: yes. The protocol is identical and EXP-010 does not need to be re-run with the arm.**

Checked on the artifacts, not on the prose. `results/g3/exp011_axis3b_within_day_backbones.csv` (28 rows)
against `results/g3/exp010_within_day_control.csv` (24 rows); the two files overlap on
**16 rows** (`B`: 2 directions × 1 seed × 2 budgets; `B2_IF`: 2 × 3 × 2).

| Protocol element | EXP-010 | EXP-011 axis 3b | Same? |
|---|---|---|---|
| fit / threshold / report slices | 0–131 / 132–175 / 176–351 and 220–351 / 176–219 / 0–175 | same literal values | **yes** |
| budget conversion | `floor(budget/120 × 44)` → 0/44 and 2/44 | same expression | **yes** |
| threshold rule | `fit_policy_amended` (default order) | `fit_policy_amended` (default order) | **yes** |
| decision prefix / checked prefixes | n = 4, {2,3,4} | n = 4, {2,3,4} | **yes** |
| scoring driver | `_score_region` | **imports** `_score_region` from `kamp.exp010_robustness` | **yes** |
| alarm evaluation | `policy_alarm` | `policy_alarm` | **yes** |
| leakage guards | `assert_no_test_read` on both slices | `assert_no_test_read` on both slices | **yes** |
| seeds | 3 for stochastic arms, 1 for deterministic | 3 for `B_MCD`/`B2_IF`, 1 for `B` | **yes** |
| numeric agreement on the 16 overlapping rows | — | **all 16 shared columns byte-equal, including `thr_at_decision_n` to 6 dp, `report_alarms`, `report_abstained`, `thr_slice_alarms`** | **yes** |
| row schema | 21 columns | 21 columns | **near** — EXP-010 has `fit_bursts` (constant 132, also stated in `split_scheme`), EXP-011 has `evidence_status`. No measurement differs |

**Two things to hand to the lead with it:**

1. *(minor, procedural)* EXP-011 **re-declares** the `WITHIN_DAY` dict as a literal instead of importing
   `kamp.exp010_robustness.WITHIN_DAY`. The two copies are verbatim identical today, but this is a
   divergent copy of a config constant (`CLAUDE.md` §6). One-line fix, no re-run.
2. *(substantive, and not currently computed anywhere)* EXP-010 also produced a derived asymmetry readout
   (`exp010_within_day_asymmetry.csv`, with the "≥ 2.0 → one-sided" reading rule). **EXP-011 produced no
   such readout for `B_MCD`.** Computed here from EXP-011's own rows (unit: normal train bursts; exposure
   176 per direction; mean over seeds):

   | Arm | Budget | forward | backward | ratio | EXP-010's reading rule |
   |---|---|---|---|---:|---|
   | B | 6/120-equiv | 22/176 = 12.50% | 5/176 = 2.84% | **4.40x** | ONE-SIDED |
   | B2_IF (3 seeds) | 6/120-equiv | 28.0/176 = 15.91% (sd 6.24 bursts) | 13.0/176 = 7.39% (sd 3.61) | **2.15x** | ONE-SIDED |
   | **B_MCD (3 seeds)** | 6/120-equiv | 13.67/176 = 7.77% (sd 2.31 bursts) | 13.0/176 = 7.39% (sd 0.00) | **1.05x** | **roughly symmetric** |
   | B | 1/120-equiv | 8/176 = 4.55% | 2/176 = 1.14% | 4.00x | ONE-SIDED |
   | B2_IF (3 seeds) | 1/120-equiv | 21.0/176 = 11.93% (sd 6.08) | 4.33/176 = 2.46% (sd 3.21) | 4.85x | ONE-SIDED |
   | **B_MCD (3 seeds)** | 1/120-equiv | 3.67/176 = 2.08% (sd 1.15) | 5.0/176 = 2.84% (sd 0.00) | **0.73x** | **roughly symmetric** |

   `B_MCD` is the only backbone that does not show the asymmetry, and its forward rate at the
   6/120-equivalent point is **7.77% vs B's 12.50%** on the same 176-burst exposure. This bears directly
   on re-audit **RA-03** (the within-day rate is the strongest new limitation) and on R2c, where B was
   chosen over B_MCD on Brier/determinism. It is an observation from EXP-011's existing artifact, **not**
   a re-ranking: the 132-burst-fit caveat of re-audit §3.2 applies to every row above, and
   `research/reviews/G2_holdout_consumption_audit.md` still governs which evidence may decide.
