# EXP-018 — report (P4 audit of B's §E3 threshold procedure)

Card: `card.md` (frozen, SHA-256 `678aa56e…`). Run record: `run_record.md`. Outputs: `results/exp018/run1/` (run2, run3 byte-identical).
Audit, not a candidate test: no KEEP/KILL, no change to B, §E3, budgets, §E5 or the submission path. Post-freeze exploratory work, not a gate decision.

## Status
**A1–A9: PASS 9 / MISMATCH 0 / NOT VERIFIABLE 0. A10: REPORT ONLY.** `[VERIFIED]` — `results/exp018/run1/audit_status.json` (individual checks: A1 128, A2 18, A3 36, A4 18, A5 24, A6 768, A7 79, A8 24, A9 28; failed 0).

| Item | Status | Key measured values | Evidence |
|---|---|---|---|
| A1 validation reproduction | PASS | thresholds (k2,k3,k4) 1/120: 22.176443 / 85.121091 / 82.968981, ranks (1,1,2); 6/120: 20.838233 / 74.357844 / 71.130379, ranks (3,3,4); grid 116 distinct per k; validation policy alarms 1/120 and 6/120; all equal the stored rows (round-6 rule for thresholds, exact for integers), folds 1–3 | `A1_threshold_reproduction.csv` |
| A2 full sequential budget | PASS | 1/120: single-check k2/k3/k4 = 0/0/1, union 1 (burst 422), first alarm at k4. 6/120: 2/2/3, union 6 (359, 367, 403, 420, 422, 453), first-alarm attribution 2/2/2. Union = `policy_alarm` count; denominator 120 | `A2_budget_union.csv` |
| A3 ties | PASS | exactly 1 evaluable validation burst ties each threshold (e.g. 1/120: 403 at k2, 453 at k3, 420 at k4); none alarms at its tied check, none is attributed there | `A3_ties.csv` |
| A4 one step lower | PASS | every coordinate's next lower grid value gives union 2 (1/120) or 7 (6/120) → excess +1 over the cap at all 6 coordinates × 3 folds | `A4_one_step_lower.csv` |
| A5 no dominated admissible vector | PASS | exhaustive: 1,547,439 (1/120) and 1,468,547 (6/120) componentwise-lower grid vectors searched, 0 admissible; A4 premise holds; cube count = `policy_alarm` at the current vector | `A5_dominance.csv` |
| A6 six orders (thresholds) | PASS | distinct threshold vectors over 6 orders: **1/120 → 3, 6/120 → 1**, in each of folds 1–3; every order's thresholds/ranks/alarm counts equal the stored rows | `A6_six_orders.csv`, `A6_distinct_vectors.csv` |
| A7 undefined prefixes / abstention | PASS | validation: 4/120 bursts (370, 382, 394, 416; 1 sample) undefined at every check → abstain, in denominator; within-day threshold forward 1/44, backward 0/44; report forward 2/176, backward 2/176 abstain (= stored `report_abstained`) | `A7_undefined_abstention.csv` |
| A8 integer budgets | PASS | threshold blocks 44; cap floor(44·1/120) = 0, floor(44·6/120) = 2; achieved 0/44 and 2/44 in both directions (= stored `budget_applied`, `thr_slice_alarms`) | `A8_integer_budget.csv` |
| A9 within-day report FP | PASS | forward 8/176 = 4.55% (1/120-eq), 22/176 = 12.50% (6/120-eq); backward 2/176 = 1.14%, 5/176 = 2.84%; fit 132 / threshold 44 / report 176 / abstained 2 equal the stored rows; `g4_iter_eval.readout` gives the same four counts | `A9_within_day_report.csv` |
| A10 threshold margin | REPORT ONLY | see below | `A10_*.csv` |

Quoted, not recomputed: test false alarms of B (`results/g3/exp003b_r2_comparison_table.csv`, `amended_rank_descent`): 0/381 at both budgets = 3 folds × the same 127 bursts; distinct 0/127; FP sets identical across folds (`results/exp018/run1/quoted_test_fp.csv`).

## Readings `[VERIFIED]` unless tagged
- **Procedure behaves as recorded.** Under N→2 the current B vector is admissible (full-policy union ≤ cap on 120 validation bursts), no coordinate can be lowered one grid step, and no componentwise-lower admissible vector exists on the validation grid. It is an admissible vector that cannot be lowered further under N→2, **not** a unique or global optimum.
- **Supplementary (A5, normal validation only):** the full grid holds 3 admissible coordinate-wise-maximal vectors at 1/120 (the same 3 the six orders reach) and 20 at 6/120 (the six orders all reach one of them). No performance of the other vectors was computed.
- **Operating-point shape at 1/120.** The k2 and k3 thresholds sit on the validation maximum (A10 ratio max/threshold = 1.000); the single allowed validation alarm is spent at k4 (burst 422). At 6/120 the budget is spread 2/2/2 over k2/k3/k4. This matches `research/reviews/threshold_order_audit.md` §3.1.
- **Within-day false alarms (T1, R2 rationale input):** in the within-day controls of this development data, 8/176 (forward) and 2/176 (backward) report bursts alarm at the 1/120-equivalent operating point, and 22/176 and 5/176 at the 6/120-equivalent. The 1/120-equivalent maps to a 0/44 threshold cap, so it is the maximum-of-threshold-block operating point; 2/44 is the secondary point readable at 44 bursts. These are counts over non-independent bursts of one day, not field rates; no intervals are given. Forward first-alarm k at 6/120-eq: k2 10, k3 11, k4 1 (of 22).
- **Resolution:** one burst = 0.8333% of 120, 2.2727% of 44, 0.5682% of 176.

## A10 — threshold margin (report only; descriptive on already-seen data)
Ratio = unrounded score ÷ threshold at that check; not a probability, degradation level or alarm grade.
- Validation max ÷ threshold (1/120): k2 1.000, k3 1.000, k4 1.031; (6/120): 1.064, 1.144, 1.202 (116/120 evaluable at each k).
- Abnormal (one recording, 21 bursts; frozen protocol, N→2): detected 18/21 at both budgets, first alarm n2/n3/n4 = 12/4/2, equal to `readout`. Ratio at the first-alarm check, 1/120: min 1.285 (burst 20, k4), then 1.694 (burst 4, k3), median 6.97, max 27.3; at 6/120 burst 20 is 1.499.
- Missed (in-sample ids 3, 8, 18; reported apart): max ratio over evaluable n — 1/120: 0.281, 0.623, 0.398; 6/120: 0.299, 0.713, 0.464. All ≤ 1 at every evaluable check; none is undefined at n ≤ 4 (lengths 31, 25, 24).
- Cross-reference, not a new finding: the two smallest detected margins (bursts 20 and 4) are among the three bursts (2, 4, 20) whose n=3/4 alarms EXP-017 found to depend on B's two smallest current directions.

## Implementation verification (added after run1; not a card criterion)
- Determinism: run1 vs run2 (same module) 20/20 files byte-identical; run1 vs run3 (module with the added `--independent` path) 20/20 byte-identical.
- Independent recomputation without the kamp pipeline (own canonicalization, dedup, burst split, features, Mahalanobis, shared-q + N→2 descent, policy): **22/22 checks pass** — scores (rtol 1e-9), thresholds (rtol 1e-9), validation alarms 1 and 6, abnormal 18/21 with n2/n3/n4 = 12/4/2 and miss set [3, 8, 18], within-day 8/22/2/5 of 176 with identical alarm ids (`results/exp018/independent_recomputation.json`).
- §E9: the all-PASS result was treated as suspicious first: checks are non-empty (1,141 individual checks), each threshold has exactly one tied burst, A4 trials exceed the cap by exactly one burst, and an independent implementation reproduces the counts.

## Limits
- Reproduction audit of known numbers; nothing here is a new performance result or blind evidence. Validation 352–471 and the abnormal recording were consumed at G2; within-day controls are development data inside 0–351.
- Within-day rates come from one day of normal operation and two fit directions; they are not field false-alarm rates and carry no guarantee.
- The current signal: fault information and date/acquisition effects cannot be separated (A10 margins include current-feature directions).
- Probability (§E5) not touched; "uncalibrated estimated probability" label unchanged.

## Observations for the P5 card (no P5 work done)
- The decision-prefix probability is undefined whenever n4 is undefined. In this audit's blocks: abnormal burst 5 (3 samples) alarms at k2 but has no n4 score; validation has 4 one-sample bursts undefined at every check; the forward report block has 9 bursts undefined at n4, 7 of them evaluable earlier, and at the 6/120-eq point 1 of them alarms before n4. This is the mechanism behind A005 (14/804 rows with an alarm and no probability, `STATE.md`), stated here only as context; A005 counts were not recomputed.
- At 1/120 the k2 and k3 thresholds equal the validation maximum, so no validation normal exceeds them; single-check validation alarms are 0/0/1 (1/120) and 2/2/3 (6/120) at k2/k3/k4 — any per-prefix probability layer has very few normal exceedances near the operating point.
- Per-prefix evaluable counts for calibration sets: validation 116/120 at each of k = 2, 3, 4.
