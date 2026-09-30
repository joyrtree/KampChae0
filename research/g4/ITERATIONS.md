# G4 bounded design iterations — ledger (team directive 2026-09-30, ceiling 5, not a quota)

Iteration 0 (closed, not relabelled): H1–H3 / C-UNION → C = EMPTY under the first-round rule
(`research/g4/G4_DX_results.md`, `research/reviews/G4_critique.md`). Every later iteration must be a
**distinct mechanism**; variants of C-UNION (any per-channel/union/budget-allocation reading) are not counted
as new ideas. Ideas come from the blind Pass #2 cards (`research/ideation/pass2_pack*.md`) and are triaged here.

## Common read rule — registered 2026-09-30 BEFORE any iteration check ran

Evaluator: `research/g4/iter/g4_iter_eval.py` (reproduces B: first alarm k2/k3/k4 = 12/4/2 on the 18
non-target bursts; within-day forward 8/176 and 22/176, backward 2/176 and 5/176). Candidate and B share the
same fit regions, `fit_policy_amended` thresholds, `policy_alarm` and within-day splits.

Evidence status of every read: within-day = **development** (normal train only); validation budget =
development; abnormal first-alarm = **selection-block view of bursts already consumed at G2 — not fresh
validation**. Ids 3, 8, 18 are **in-sample**: shown, never counted. Nothing reads normal test 472–598 or `R_LOW`.

A candidate is **KEEP** (a surviving minimal C that gets a G5 plan — not adopted) only if all hold:
- **K1 no loss:** 0 of B's non-target detections lost and 0 non-target bursts alarm later, at 1/120 and 6/120.
- **K2 not along the curve:** within-day forward **and** backward alarms ≤ B's, at both budgets.
- **K3 a real gain** at both budgets, at least one of: (a) strictly earlier on ≥ 2 non-target bursts; or
  (b) within-day forward alarms ≤ 75 % of B's (≤ 6/176 at 0/44 and ≤ 16/176 at 2/44).
- **K4 cost:** implementable inside B's pipeline before the freeze; per-prefix fitted parameters < n (§E1).
Otherwise **KILL**. K3 met with K2 failed = "along the curve". A mechanism-specific premise check, when
registered below before its run, can KILL earlier. The 75 % and ≥ 2 margins are predeclared exploratory reading
rules, not statistical guarantees (they are chosen above the 1–2 alarm jitter of a 44-burst threshold slice).

## Ledger
(filled per iteration: failure addressed and its evidence status · mechanism · rival / no-change explanation ·
falsifying check and read rule, registered before running · result · KEEP/KILL with matched false-alarm cost,
lost detections, first-alarm timing, added complexity)
