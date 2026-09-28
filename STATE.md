# Project State (read first; keep under ~80 lines)

Updated: 2026-09-28 — **G3 FINAL REVISE performed; awaiting the re-gate decision.** A holdout-consumption
audit confirmed the nominal test block and all abnormal rotation blocks were read at G2 and changed design:
**no block in this dataset is `untouched`.** Backbone re-decided on development evidence (EXP-011).
Run-All: **121 files, 118/118 deterministic identical**, 3 declared wall-clock. G4 not started.

## Calendar (7 days from setup to deadline — plan for one improvement loop, not several)

| Item | Date |
|---|---|
| Submission deadline | **2026-10-04** (time of day: confirm with the official notice) |
| Model freeze — no new mechanisms after this | **2026-10-02, end of day** |
| Report draft complete | **2026-10-03** |
| Final checks and submission | 2026-10-04 |

| Gate | Target date |
|---|---|
| G0 setup | 09-27 |
| G1 data contract & protocol frozen | 09-28 |
| G2 pipeline v1 approved (Pass #1) | 09-28 |
| G3 baselines A/B + Run-All skeleton (always submittable from here) | 09-30 |
| G4 failure map + Pass #2 | 10-01 |
| G5 intervention + ablation | 10-02 |
| Freeze | 10-02 |
| G6 report + `/submit-check final` | 10-03 → 10-04 |

Schedule consequences: synthetic scenario PLAN is OPTIONAL while R2/R3 rows are OPEN/BLOCKED, and becomes ESSENTIAL (Track B) / RECOMMENDED (Track A) once G3 is APPROVEd with R2/R3 MET — `rules/SYNTHETIC.md` §S0/§S8, team decision 2026-09-28; if G3 slips past 09-30, Pass #2 is cut to the single riskiest-assumption pilot of the chosen intervention; R2 rows must be MET by 10-02.

## Current Stage

**G3 — final revision done, waiting for the team (`APPROVE` / `REVISE: reason` / `BLOCK`),
plus a separate ratification: `RATIFY N→2 THRESHOLD ORDER` / `AUTHORIZE EARLY-PRIORITY TIE-BREAK`.**
Gate package: `research/gates/G3_2026-09-28.md`. **Do not start G4, Pass #2, or design C.**

### Evidence governance — the finding that reframes everything
`research/reviews/G2_holdout_consumption_audit.md`: all four suspected events **CONFIRMED**, plus a fifth.
The G2 diagnostic prototype read the **whole frozen normal test block 472–598** and **all three abnormal
rotation blocks**, and those reads changed experiment ordering, the C-slot status and the arm roster. The
`fit_policy_amended` rule was itself *chosen* after test reads — computation is validation-only, the
**decision** was not, so "test-blind selection" overstates.
- **`untouched`: none.** Test 472–598 (both halves), abnormal blocks 0–20 and sensitivity split B's
  overlapping portions are **`retrospective/report already consumed by design feedback`**. Train 0–351 and
  validation 352–471 are `selection/development`. `R_LOW` is a **pre-identified, model-held-out** regime —
  never "blind" or "unseen".
- **No code-level test fitting** was found; this is *researcher-level design-feedback consumption*. Keep the
  two separate in every statement.
- **G1 is not reopened.** Every §E1–§E5 value traces to a descriptive statistic; at `b08fab1` no model code
  existed. *G1 remains valid as a data/protocol contract; the problem begins with later holdout consumption.*
- No prototype code survives, so the G2 pivot rests on an **unreproducible measurement**.
- 9 unsupported "blind / untouched / independent" instances + 3 needing a qualifier are listed with
  file:line. Corrections are append-only in `research/reviews/G3_corrections_register.md`.

### Backbone decision on development evidence (EXP-011)
B and B_MCD **tie on detection** — both 18/21, identical miss set `[3, 8, 18]` — **but the tie is
order-dependent**: B_MCD reaches 18/21 only under a descent order visiting k = 4 first, else 17/21.
**Ids 3, 8, 18 are missed by all six arms, and B's miss set is a strict subset of every other arm's.**
B2_IF is **dominated** by both and is out. The two split on:
- **B better — earliness.** Median hides it (both n = 2). Distribution, 21 bursts:
  B `n2 12 | n3 4 | n4 2 | none 3` vs B_MCD `n2 12 | n3 1 | n4 5 | none 3` — **B moves 3 bursts 0.1 s
  earlier at identical TP**. Also Brier 0.0121 vs 0.0145 (development view) and closed-form determinism.
- **False alarms — settled at a MATCHED rate, not at matching budget labels.** The earlier "≈38% fewer"
  reading compared two budget *labels* and was wrong (final re-audit FA-01). B's earliness is identical at
  1/120 and 6/120 while its within-day rate moves 4.55% → 12.50%. The pre-registered ladder
  (`results/g3/exp011_earliness_fp_frontier.csv`) gives: **at a matched or better within-day forward rate,
  B is weakly earlier on every counter at 6 of B_MCD's 9 rungs** (B@2/120 4.55%/n3=5 dominates
  B_MCD@6/120 7.76%/n3=8). **B_MCD's only non-dominated points** are its two lowest rungs at **2.08%** —
  below anything B offers — and 9/120. It is also the only backbone without the forward/backward asymmetry
  (1.05× vs B's 4.40×). So: B is earlier at matched rates almost everywhere; B_MCD is the choice only if
  the team wants the lowest attainable rate and will pay 0.1 s on 3 of 21 bursts.
- **Earliness ≠ waiting longer.** Within the frozen 0.3 s policy, detections are 18/21 at every decision
  prefix from 4 to 10; every extra detection at n ≥ 5 is the *same three bursts* found later. **B's
  F1 = 1.0 at n = 7/8 is later detection, not better early detection.**

### Threshold order — open procedural question for the team
All 6 descent orders at n = 4: the outcome is decided by **which prefix descends first**, and 17 of 26
development cells admit more than one threshold vector. The rule guarantees a **deterministic,
coordinate-wise maximal configuration under its declared order** — not *the* most sensitive §E3 solution.
**B is invariant across all six orders** on every axis, so continuity is cheap. But three claims were
order-dependent, not consequences of the amendment: **TS 3→6 FP** (6 only when k = 4 descends first),
**"B_MCD ties B at 0.9231"** (18/21 only under k = 4-first; otherwise 17/21, F1 0.8947 — *no tie*), and
GB 8→13. See `research/reviews/threshold_order_audit.md`.

### R3 closed (RA-01)
`results/g3/exp011_interaction_2d.csv`, for **B and B_MCD**, grid predeclared from normal train 0–351.
**FP concentrate in one cell** — HIGH current × HIGH vibration, 6/38 = 15.79% inside vs 0/78 outside
(exploratory per §E7). **FN concentration is not demonstrable**: B's three misses land in three different
cells and no abnormal cell reaches 10 bursts — the honest answer for 21 bursts over 8 cells.

### The R2c sentence must respect all of this
Probability quality → misses → **earliest-alarm distribution inside the frozen n = 4 policy** → normal false
alarms **including within-day robustness** → complexity/determinism → the date/acquisition limitation.
Not "best F1" (the tie is order-dependent), not "detects the fault earlier" (see below), not "zero false
alarms" unqualified (0/381 is this test block; B alarms 12.50% outside its fit region).

**AI2 wording, narrowed:** *Among the tested arms, B's detection behaviour is particularly sensitive to the
`AI2_Current` channel.* With the standing limitation: B gains separation from current-channel features, but
the two recordings differ in date and the data cannot distinguish fault information from an
acquisition/date difference. No physical fault mechanism may be inferred.

### C slot — genuinely EMPTY
A1 (load-conditioned residual) is **retired to ordinary-candidate status**; it keeps no privileged status.
Required G4 logic: **measured failure → competing hypotheses → discriminating check → supported hypothesis →
C design**. Two constraints: miss ids 3, 8, 18 were read at G2, so a C built against them gains **in-sample**
on those bursts and must be reported separately; and **no development evidence about `R_LOW` exists at all**.

### Open at the re-gate
1. **Threshold-order ratification** (above) — the team's choice of principle, not a measurement.
2. **RA-06** — the owning rule text for §E3 is drafted but **applied only after ratification**;
   `PIPELINE_v2.md` §6.1 carries a retrospective annotation meanwhile.
3. `test_predictions.csv` is still the pre-revision file; commission it post-revision before G6.
4. **A005** — 14/804 rows carry an alarm with no probability (2 `alarm = True`). Disclosure note added; the
   §E5 target is **not** silently redefined. Filling it is a protocol change for the team.
5. Carried from G2, unanswered: §E1 recall-convention wording; §K9 (default: no).
6. `research/reviews/GOVERNANCE_NOTE_for_retro.md` — three lessons drafted, **not applied**; needs `/retro`.

**Compliance:** MET R2a, R2b, **R3**, R6 · OPEN R1, R2c, T1, Z1 · NOT YET DUE R4, R5.
Final re-audit verdict **REVISE (narrow, documentation-integrity)**; every FA item accepted and applied —
`research/reviews/G3_corrections_register.md` Part 5.
Housekeeping separate: `research/reviews/HOUSEKEEPING.md`.

### Known traps — do not rediscover
`v_2` covariance is rank 6/15 → always `np.linalg.pinv`, never `inv`. Every arm's probability is labelled
**"uncalibrated estimated probability"** (~7 positives per fold). **§E5 is FROZEN and outranks a critic
response:** supervised keep `predict_proba`, normal-only keep Platt; only the *evaluation* path is unified.
Platt prevalence is **7/123, 7/123, 6/122 per fold** — the old hardcoded 7/127 was wrong in all three.
The **index-only rival cannot produce a true positive at all** (both recordings index from 0), so it proves
nothing about position-reading. **Sensitivity split B overlaps primary test** — pre-registered, never
independent confirmation. Historical EXP-003/EXP-004 artifacts are evidence — never overwrite them.

## Settled At G1

Decided from data evidence before any model exists, approved by the team once, then FROZEN (`rules/EVALUATION.md` §E0):
- `data-engineer` decides: burst gap rule, normal split boundaries, abnormal-burst blocks (§E2 criteria), and recommends the other §E1 values.
- lead adds: the probability plan (§E5).
- The team does not pick numbers; it approves or overrides the data engineer's "Decisions for G1 approval" table.

## Carried-Over Findings From Earlier Sessions — all [TRANSMITTED] until reproduced here

- Data shape, bursts, regimes, leakage: all now `[VERIFIED]` in `research/data_contract_v1.md`. Superseded here.
- The 7.2x low-amplitude false-alarm figure is `[TRANSMITTED]` only and is **contradicted** by the first real
  measurement (see EXP-004 above). Do not reuse it.
- Earlier sessions also produced example designs (e.g. PhyS-USAD). They are reference only, not the plan — `research/HYPOTHESES.md` §B. Our pipeline is designed from this project's data contract and failure maps.
- Limitation sentences to carry into the report: date/fault confounding; one abnormal event; virtual endpoints only; generator-conditional synthetic results; no physical spectrum interpretation at 10 Hz; current is a load proxy; findings were discovered during exploration.

## Last Gate Decision

**2026-09-28 — G3 REVISE (second)**, under which the holdout-consumption audit, EXP-011, the
threshold-order audit and the R3 interaction view were produced. Full record: `research/DECISIONS.md`.
The revised package awaits the team's decision plus the threshold-order ratification.
