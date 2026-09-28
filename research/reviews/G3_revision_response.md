# G3 revision — lead's addendum to the critique response

Date: 2026-09-28 · Author: lead · Supplements `G3_critique_response.md`, which is left in place as the
pre-revision record. `research/reviews/G3_audit.md` is **not** edited — it is the independent audit that
triggered this revision.

The team returned **REVISE** at the G3 gate with a written instruction: turn the accepted critic findings
into formal reproducible artifacts rather than prose corrections, and stop again at the G3 gate. This file
records what was built, what changed relative to my earlier responses, and where a reproduction **disagrees**
with the audit.

---

## 0. One correction to my own earlier response — §E5 was nearly violated

`G3_critique_response.md` accepted GR-07 with the change "**every arm's probability goes through the same
Platt path**". That was wrong and the team's instruction caught it. `rules/EVALUATION.md` §E5 is FROZEN at
G1 and outranks a critic response: supervised models use their declared `predict_proba`, normal-only
detectors use Platt on the allowed selection block. Forcing Platt onto LR and GB to make the code path
identical would have been a silent protocol change.

**What was actually done in EXP-003b:** the *evaluation* path was unified, not the probability definition.
LR and GB keep `predict_proba`; A, TS, B, B_MCD, B2_IF keep Platt. Every arm's declared probability is scored
by one Brier/reliability function, a **`probability_source`** column names the method per arm, and
`calib_prevalence` no longer prints 7/127 on supervised rows (they now carry their own per-fold training
prevalence). A uniform-Platt variant exists only in `exp003b_probability_sensitivity.csv`, explicitly
labelled a sensitivity analysis and not a protocol change.

Brier ranking is unchanged either way: B 0.008432 < B_MCD 0.011868 < TS 0.019973 < B2_IF 0.019989 <
A 0.022997 < GB 0.035830 < LR 0.039138.

---

## 1. The threshold-policy amendment — authorized by this REVISE gate

**Recorded explicitly, not silently applied.** The G2 implementation (`PIPELINE_v2.md` §6.1) used one shared
quantile level `q` across checked prefixes. GR-02 verified that this puts the per-`n` thresholds exactly on
the **validation maximum** for all 7 arms, so the frozen 1/120 operating point was degenerate and
`precision = 1.0000` was a threshold artifact.

**The shared-`q` construction was already non-compliant with §E3's own wording** — §E3 requires "the most
sensitive threshold whose full-policy alarm fraction stays within the budget", and a threshold sitting at the
validation maximum is not the most sensitive admissible one. The amendment therefore moves *toward* §E3.

Amended rule (`fit_policy_amended`): after the shared-`q` search, descend the empirical **validation** score
grid one distinct value at a time while the full-policy validation alarm count still meets the budget; take
the most sensitive admissible configuration. Upper tail; strict `>` so ties do not alarm; stops when locally
maximal.

It preserves every G1-frozen item — split, prefix set, alarm budget, causal-input rules, test-blind
selection — uses validation normal bursts only, is applied identically to every arm, and every affected
comparison was re-run under it. **No value in `rules/EVALUATION.md` §E1–§E5 was changed.**

| Measure | Historical shared-`q` | Amended |
|---|---|---|
| Degenerate arm-seed rows at 1/120 | **11 / 13** | **0 / 13** |
| Validation alarms actually spent at 1/120 | 0 / 120 | 1 / 120 |
| B's n = 4 threshold at 1/120 | validation max | 82.968981 |

Historical EXP-003 is preserved: EXP-003b reproduces its numbers **104/104 on TP/FP/FN/TN** under the old
rule before reporting the amended ones.

## 2. What the amendment changed in the reading — and it matters

**B's F1 lead at the primary operating point was an artifact of the degenerate threshold.** Under the
amended rule B_MCD rises 17/21 → 18/21 and **ties B at F1 0.9231**. Three arms have zero test false alarms
at both operating points (B, B_MCD, B2_IF), which also corrects GR-03's "only arm" claim.

So the R2c selection sentence is no longer "B has the best F1". It is: **B is chosen among three
zero-false-alarm arms on Brier (0.0084 vs 0.0119 vs 0.0200), determinism, and the absence of
rank-deficiency warnings** — and, per §4 below, not on "detects the fault earlier" either.

At 6/120 the amendment **costs** the loud arms: TS 3 → 6 FP, LR 9 → 13 (F1 0.6667 → 0.6122), GB 9 → 10.
B stays 18/21 with 0/381 at both points.

## 3. Responses to the audit items, as delivered

| ID | Delivered as | Where |
|---|---|---|
| **GR-01** | §E11 channel removal for B **and** a designated multi-channel comparator (LR), plus permutation importance for both, on selection data only | `src/kamp/exp010_robustness.py`, `results/g3/exp010_*.csv`, `research/experiments/EXP-010/README.md` |
| **GR-02** | Amendment above; `degenerate_operating_point` flag written into the machine-readable tables, computed from an actual check rather than hardcoded; 1/120 retained as frozen, 6/120 reported alongside and used for substantive false-alarm comparisons | `exp003b_*` |
| **GR-03** | Corrected in the EXP-003b README (historical README left intact) | EXP-003b |
| **GR-04** | `distinct_FP_bursts_of_127` column plus FP ids and a measured `fp_sets_identical_across_folds`. Pooled convention kept; the replication is now visible: **A's 3/381 at 6/120 is burst 569 counted three times (1 distinct)**; LR's 9 are 6 distinct | `exp003b_*` |
| **GR-05** | Full **n = 2…10** sweep, 468 rows, with an explicit §E9 treatment of the 16 rows at F1 = 1.0000 | `exp003b_*` |
| **GR-06** | Index-only adversarial control, within-day control, and the pre-registered sensitivity split B, all run through the project pipeline | EXP-010 |
| **GR-07** | Evaluation path unified **without** touching §E5 — see §0 above | EXP-003b |

**Reproducibility:** EXP-003b and EXP-010 are wired into `notebooks/RUN_ALL.ipynb` in dependency order
(EXP-001 → EXP-004 → EXP-003 historical → EXP-003b → EXP-010 → manifest). The old "47/47" claim is
discarded, not extended. From an emptied output tree, two clean-kernel runs produce **88 output files, 86 of
which are required to be identical, and 86/86 match**. The two exceptions are declared with reasons
(`exp003_runtime.csv`, `exp010_runtime.csv` — wall-clock timings under §E4); nothing stochastic is on that
list, since the seeded arms and the permutation importance reproduce byte-for-byte. The manifest now carries
`producer` and `revision_status` so historical EXP-003 outputs (21 files) are distinguishable from current
post-revision outputs (38 files) and shared unrevised ones (29).

## 4. Model B's interpretation — the required framing

Channel removal reproduced formally, under the amended rule, n = 4, pooled 21 abnormal / 381 normal:

| B fitted on | TP/21 | FP/381 | F1 | missed ids |
|---|---:|---:|---:|---|
| all three | **18** | 0 | **0.9231** | 3, 8, 18 |
| − AI0 | 18 | 0 | 0.9231 | 3, 8, 18 |
| − AI1 | 18 | 0 | 0.9231 | 3, 8, 18 |
| **− AI2_Current** | **16** | 3 (1 distinct) | **0.8000** | 3, 15, 18, 19, 20 |

**The R2c sentence, which must not be softened:**

> B obtains additional separation from the current channel, but with one normal acquisition and one abnormal
> acquisition on different dates, this dataset cannot determine whether that separation is true fault
> information or an acquisition/date difference.

This is a rival explanation and a limitation. It is **not** proof of leakage and **not** proof of a fault
mechanism. Supporting observations, labelled as observations: AI2 prefix-mean medians move monotonically in
the label direction (train −7.8976 / val −0.1490 / test +23.5438 / abnormal +60.6477), but the abnormal shift
is **0.588 train-sd** — monotone yet under two thirds of one sd; and the channels differ *in kind*, with the
vibration channels barely moving in level while their abnormal prefix means are 4–10× more spread, and
current moving in level with almost no spread change. A level shift on an absolute current scale is what an
acquisition/gain difference would look like — and also what a load change would look like.
`rules/DATA.md` §D2.1's residual risk stands unresolved.

**The current dependence is specific to B, not to the data.** B2_IF loses nothing without AI2 (16.00 ± 0.00
/21 with 0 FP/381 at 6/120) and loses 5–5.7 detections without AI0; LR's largest loss is AI1, not AI2. That
is recorded as a Pass #2 agenda item, not proposed as a mechanism — no C selection happens at this gate.

## 5. Where the reproduction **disagrees** with the audit

Both are stated so the team can rule, rather than resolved by me.

1. **The AI2 effect is −2/21 under the amended rule, not −4/21.** Under the historical shared-`q` rule the
   audit's figures reproduce exactly (18/18/18/14). Under the non-degenerate amended rule B-without-AI2
   catches **16/21**, paid for with 3 FP (1 distinct burst), and its missed set is a strict **subset** of
   A/TS's. F1 lands on 0.8000 either way, so "without AI2, B falls to the amplitude baseline's **F1**" holds
   under both rules — but "puts B exactly on the A/TS baseline" is an F1 statement only, since B-without-AI2
   still catches 16 against their 14.
2. **The within-day control is one-sided, not symmetric.** The audit used unequal report regions (the
   backward direction reported on its own 132-burst fit slice) and read the result as roughly symmetric,
   i.e. small-sample noise. Under a **size-matched** design (fit 132 / threshold 44 / report 176, all inside
   train 0–351, validation and test untouched) **10 of 12 arm-seed-budget cells are one-sided**: at the
   6/120-equivalent point A is 22/176 forward vs 1/176 backward (21.9×), TS 34 vs 10 (3.4×), **B 22/176 =
   12.50% vs 5/176 = 2.84% (4.4×)**. By the card's own rule that indicates a **within-day time trend in the
   normal recording**. B is the least affected of the four arms and has the lowest absolute forward rate,
   but it is affected. An alternative reading that cannot be excluded: the later half may simply be more
   variable. **Either way this is a new limitation sentence that no current draft carries.**

## 6. Open items carried to the gate

1. **R3 is not yet cleared.** GR-01's channel removal is done, but §E11 also requires **one two-variable
   interaction view with exposure in a 2-D proxy grid** for the final model and at least one comparator.
   That was not in the EXP-010 scope the team wrote and was not run. It is the remaining gap between R3 and
   PASS, and it is cheap.
2. **The within-day design ruling** (§5.2) — which design is authoritative decides whether a time-trend
   limitation enters the report.
3. **`results/g3/test_predictions.csv` — the Z1 submission prediction file — is still written by the
   pre-revision `exp003_r2_table`** (detector B, n = 4, shared-`q`). Verified harmless for B at n = 4: the
   per-burst alarm and first-alarm prefix are **identical under both rules across all 804 rows**. But the
   submission file should be commissioned from the post-revision path before G6.
4. **A005's blank probability** (14/804 rows lack a probability; 2 carry `alarm = True`). §E5 defines the
   probability at n = 4 while §E3 may alarm at n = 2–3. Reported, deliberately **not** patched — changing it
   is a protocol change needing a gate decision.
5. **Housekeeping, kept out of this scientific revision as instructed:** `THIRD_PARTY_NOTICES.md` was
   deleted on the remote while `CLAUDE.md` §2 still cites it, and the root `README.md` is a single line with
   no submission ZIP built. Filed separately in `research/reviews/HOUSEKEEPING.md`.
