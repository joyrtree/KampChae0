# EXP-021 — report (B-SEQ: fixed-rule combination of related prefix scores)

Card SHA-256 `9d16fa02…70ba` (frozen). Run record: `run_record.md`. Outputs: `results/exp021/run1/` (run2 byte-identical). Post-freeze exploratory work; not a gate decision. B and the submission path are unchanged.

## Outcome
**KILL.** Required non-loss criteria 1, 2, 3 and 4 all FAIL, and none of gain paths A, B, C is met. `[VERIFIED]` — `run1/verdict.json`; the independent aggregation/decision recomputation (`results/exp021/recompute_run1.json`, `recompute_run2.json`) agrees on every criterion, gain path and the outcome, with all completeness checks passing. B remains the score model.

## Verification and determinism
- Card §8 checks all PASS before any metric: B reference (14/14), generator inputs (bit-exact scales, equal lists, M = 167), B synthetic cases vs EXP-017 (16,700/16,700; 52/52 rates), B-MONO = B (28,550 decisions), prefix causality (54/54), boundary handling (log-floor hits 0; no missing values; short bursts undefined and kept in denominators).
- Determinism: 23/23 listed science files byte-identical (run1 vs run2, code `c23a58c7…`).
- Constants (in-sample l_n): forward a/b = 1.553/0.708, 2.514/0.608, 2.570/0.516; backward 1.536/0.751, 2.474/0.645, 2.522/0.591; frozen 1.562/0.705, 2.481/0.646, 2.528/0.589 (n = 2/3/4).

## Criteria (B-SEQ vs B)
| # | Status | Evidence (count / denominator) |
|---|---|---|
| 1 Within-day FA ≤ B | **FAIL** | forward 2 vs 8 (1/120), **25 vs 22** (6/120); backward 0 vs 2 (1/120), **8 vs 5** (6/120), /176 |
| 2 SC-P03 ≤ B | **FAIL** | forward 2 vs 8, **28 vs 26**; backward 1 vs 5, **9 vs 8**, /167 |
| 3 48 decision cells, loss ≤ 2 pp | **FAIL** | 17/48 cells fail: all 12 forward 1/120 cells of SC-P01/P02/P04 (losses 2.7–12.3 pp, e.g. SC-P01 s2 53 → 12 of 334), backward 1/120 SC-P01 s2 (18 → 11, 2.1 pp), forward 6/120 SC-P04 at all 4 severities (3.0–6.9 pp, e.g. s2 44 → 21) |
| 4 Real: B's 18 bursts, 0 lost / 0 later | **FAIL** | burst 20 lost at both budgets (B first alarm n4) |
| 5 Gain (A or B or C) | **FAIL** | A: no SC-P01/P02 × s1/s2 combination gains ≥ 5 pp in all four cells (forward 1/120 drops in every combination); B: same for final R (forward 1/120 drops everywhere; SC-P04 forward 6/120 drops); C: forward 2 ≤ 6 at 1/120 but 25 > 16 at 6/120 |

Gain paths met: none. There is therefore no exploratory improvement candidate on any axis.

## Readouts
**Normal false alarms and cumulative policy alarms** (evaluation blocks /176; cumulative = first alarm at n ≤ k):

| Context | Budget | Arm | Policy alarms | ≤ n2 | ≤ n3 | ≤ n4 |
|---|---|---|---|---|---|---|
| forward | 1/120 | B / B-MONO / B-SEQ | 8 / 8 / 2 | 0 / 0 / 0 | 4 / 4 / 2 | 8 / 8 / 2 |
| forward | 6/120 | B / B-MONO / B-SEQ | 22 / 22 / 25 | 10 / 10 / 17 | 21 / 21 / 23 | 22 / 22 / 25 |
| backward | 1/120 | B / B-MONO / B-SEQ | 2 / 2 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 2 / 0 |
| backward | 6/120 | B / B-MONO / B-SEQ | 5 / 5 / 8 | 2 / 2 / 3 | 2 / 2 / 4 | 5 / 5 / 8 |

Threshold blocks achieved 0/44 (c = 0) and 2/44 (c = 2) for every arm. Validation 352-471 achieved 1/120 and 6/120 for every arm; B-SEQ's validation alarms come earlier (≤ n2: 0 → 0 at 1/120, 2 → 5 at 6/120). At 6/120, B-SEQ raises early normal alarms (≤ n2: forward 10 → 17).

**Synthetic cumulative alarms**, decision cells pooled (4,008 injections per direction × budget; generator-conditional):

| Dir | Budget | B ≤n2/≤n3/≤n4 (TP) | B-SEQ ≤n2/≤n3/≤n4 (TP) |
|---|---|---|---|
| forward | 1/120 | 4 / 93 / 248 (248) | 4 / 40 / 63 (63) |
| forward | 6/120 | 268 / 601 / 658 (586) | 488 / 632 / 669 (541) |
| backward | 1/120 | 12 / 17 / 73 (73) | 12 / 19 / 22 (22) |
| backward | 6/120 | 78 / 81 / 214 (198) | 124 / 190 / 277 (253) |

(TP applies the SC-P04 rule, which excludes n2 first alarms.)

**Same case-ID pairs (B → B-SEQ), all 6,847 cases per direction × budget:** forward 1/120: added 0, lost 443, common earlier 0 / same 500 / later 248; forward 6/120: added 153, lost 342, earlier 138 / same 1,272 / later 90; backward 1/120: added 9, lost 235, earlier 0 / same 441 / later 175; backward 6/120: added 218, lost 91, earlier 51 / same 897 / later 31. Added detections are not counted as earlier detections.

**Real record (one recording, all 21 bursts; already-consumed data, selection use):** B 18/21 at both budgets (first n2/n3/n4 = 12/4/2). B-SEQ 17/21: 1/120 — lost 1 (burst 20), same 17, added 0, earlier 0, later 0; 6/120 — lost 1 (burst 20), earlier 1 (burst 2, n3 → n2), same 16, added 0, later 0. Bursts 3, 8, 18 (targets already used in development) missed by all arms. B-MONO identical to B on every burst.

**Budget curve (report only; observed operating points, not a full ROC, no interpolation):** forward evaluation FA for B / B-SEQ at c = 0..6: 8/2, 15/16, 22/25, 27/44, 47/45, 52/46, 55/46; backward: 2/0, 3/2, 5/8, 15/10, 18/29, 36/31, 38/32. B-SEQ is below B at c = 0 and above B at c = 2 in both directions; at the same c the realised evaluation FA differs between arms, so same-c comparisons are not same-FA comparisons. Synthetic values per c are in `budget_curve.csv`; no c other than 0 and 2 is used for the verdict.

**Overlap diagnostic (c = 0, 2; report only):** at c = 0 both threshold blocks have 0 alarms for both arms (no overlap), so a budget saving from threshold-block overlap cannot explain any c = 0 difference. At c = 2, B-SEQ's threshold block has single-check alarms 2/2/2 with union 2 (overlap 4) vs B 1/2/1 → 2 forward and 1/0/2 → 2 backward (overlap 2 and 1); in the forward evaluation block B-SEQ single-check 17/15/9, union 25, overlap 16 vs B 10/16/7, union 22, overlap 11. This does not establish the cause of any change.

## Pre-registered predictions vs observed
| Prediction | Observed |
|---|---|
| B-MONO identical to B | Confirmed (all blocks and cases) |
| Some n3 gains (esp. SC-P01) but FA risk | Mixed by budget: at 6/120 n3-cumulative gains in several cells (e.g. backward SC-P01 s1 7 → 25 of 334) with higher normal FA (22 → 25, 5 → 8); at 1/120 large detection losses with lower FA |
| Real bursts first caught at n3/n4 at risk | Burst 20 (n4) lost at both budgets; burst 15 (n4) kept; burst 2 earlier at 6/120 |

## Conclusion
B-SEQ is **KILLED** by the card's rule. Under the same full-sequential threshold procedure it moved along a different trade-off rather than improving it: at the 1/120-equivalent point it alarmed less on normal bursts but lost most synthetic detections, and at the 6/120-equivalent point it raised normal and early normal alarms; in this record (one recording, 21 bursts) it lost burst 20. No improvement on any target axis is claimed. B stays the score model.

## Limits
Prefix scores share inputs and are not independent evidence; the sum is not a CUSUM or likelihood-ratio statistic. Within-day counts come from one day and two directions, not field rates. Synthetic results are generator-conditional. The real record is already consumed; criterion 4 is selection use. The current channel's fault information cannot be separated from date/acquisition effects. The multiple gain paths (A/B/C) would have left room for selection had any been met; none was.
