# Project State (read first; keep under ~80 lines)

Updated: 2026-09-29 — **G3 APPROVED. G4 is approved as the next gate but is explicitly NOT started,
by team instruction.** Backbone fixed: **B**. The project is submittable from here — Run-All regenerates
the package from `data/raw/` at **118/118 deterministic over 121 files**.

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

**G3 closed — APPROVED 2026-09-29 (`research/DECISIONS.md`).**
**G4 is the next gate and is HELD: do not run `/failure-map`, Pass #2, a C design, or a synthetic PLAN
until the team releases it.** Approved package: `research/gates/G3_2026-09-28.md` at `9e45363`.

### What G3 fixed
**Backbone: B** — normal-only Mahalanobis on the frozen 15-feature `v4`. 18/21 under the frozen n = 4
policy, miss set `[3, 8, 18]`, Brier 0.0084 (report) / 0.0121 (development), deterministic, 0/381 test FP.

**The R2c rationale that must travel with it**, in this order — probability quality → misses →
earliest-alarm distribution inside the frozen policy → normal false alarms **including within-day
robustness** → complexity/determinism → the date/acquisition limitation. Three sentences are forbidden:
- **not "best F1"** — B_MCD ties at 0.9231, and even that tie is order-dependent (18/21 only when k = 4
  descends first; else 17/21, F1 0.8947);
- **not "detects the fault earlier"** — without `AI2_Current` B falls to 16/21, F1 0.8000. *Among the tested
  arms, B's detection behaviour is particularly sensitive to the current channel.* B gains separation from
  current-channel features, but the two recordings differ in date and **this data cannot distinguish fault
  information from an acquisition/date difference**. No physical fault mechanism may be inferred;
- **not "zero false alarms"** unqualified — 0/381 describes this test block, where the threshold sits above
  every test score at 3/3 checked prefixes in all 3 folds. Outside its fit region B alarms **22/176 =
  12.50%** (within-day non-stationarity, not a field rate, 132-burst fit).

**Matched-rate finding (the one that corrected an earlier lead error):** at a matched or better within-day
forward false-alarm rate, **B is weakly earlier on every counter at 6 of B_MCD's 9 rungs**
(B@2/120 4.55%/n3=5 dominates B_MCD@6/120 7.76%/n3=8). B_MCD keeps the single lowest attainable rate
(2.08%) and is the only backbone without the forward/backward asymmetry (1.05× vs 4.40×).

**Ids 3, 8, 18 are missed by all six arms**, and B's miss set is a strict subset of every other arm's.
**Earliness ≠ waiting longer:** within the frozen 0.3 s policy, detections are 18/21 at every decision
prefix from 4 to 10, so B's F1 = 1.0 at n = 7/8 is later detection.

### Evidence governance — binding on everything that follows
`research/reviews/G2_holdout_consumption_audit.md`. **No block in this dataset is `untouched`.** Normal test
472–598 and the abnormal rotation blocks 0–20 are **`retrospective/report already consumed by design
feedback`**; train 0–351 and validation 352–471 are `selection/development`; `R_LOW` is a **pre-identified,
model-held-out** regime, never "blind". **No code-level test fitting** was found — this is researcher-level
consumption, and the two stay separate in every statement. **G1 is not reopened.**
**No development evidence about `R_LOW` exists at all.**

### Two things the APPROVE did NOT settle
1. **Threshold-order ratification was not answered.** `fit_policy_amended` continues **unchanged** as the
   working rule; **RA-06 stays open** — the §E3 owning text is drafted but not applied, and
   `PIPELINE_v2.md` §6.1 keeps its retrospective annotation. Do not re-run or re-word on this axis without
   the ratification.
2. **`rules/SYNTHETIC.md` §S0's tier is NOT triggered.** It needs G3 APPROVEd **and R2/R3 MET**; **R2c is
   OPEN**, so synthetic work **stays OPTIONAL**. Do not read the promotion into this APPROVE.

### When G4 is released
Required logic: **measured failure → competing hypotheses → discriminating check → supported hypothesis →
C design** — never `preferred C idea → find a failure that justifies it`. The C slot is genuinely EMPTY and
A1 is retired to ordinary-candidate status (`research/HYPOTHESES.md`). Two constraints: **miss ids 3, 8, 18
were read at G2**, so a C built against them gains **in-sample** on those bursts and must be reported
separately; and no hypothesis may claim development support for `R_LOW` behaviour.

### Open, carried forward
Threshold-order ratification · RA-06 · `test_predictions.csv` still from the pre-revision path (verified
identical for B at n = 4 across all 804 rows) · **A005** — 14/804 rows carry an alarm with no probability;
§E5 is not silently redefined, filling it is a protocol change for the team · §E1 recall-convention wording ·
§K9 (default: no) · `research/reviews/GOVERNANCE_NOTE_for_retro.md` — three lessons drafted, **not applied**,
needs `/retro` · `research/reviews/HOUSEKEEPING.md` — one-line root README, no ZIP, GUI Restart-and-Run-All
not demonstrated.

**Compliance:** MET R2a, R2b, R3, R6 · OPEN R1, R2c, T1, Z1 · NOT YET DUE R4, R5.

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

**2026-09-29 — G3 APPROVED**, with G4 explicitly held and the threshold-order ratification left
unanswered. Full entry: `research/DECISIONS.md`.
