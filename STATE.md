# Project State (read first; keep under ~80 lines)

Updated: 2026-09-28 — **G3 run, awaiting the team's gate decision.** A/B/B2/LR/GB compared under the
frozen protocol, Run-All notebook reproduces everything (47/47 files md5-identical), so the project is
**submittable from now on**. Critic verdict: **REVISE**, one BLOCKER that changes the headline reading.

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

Schedule consequences: synthetic data is OPTIONAL unless G4 shows a question real data cannot answer; if G3 slips past 09-30, Pass #2 is cut to the single riskiest-assumption pilot of the chosen intervention; R2 rows must be MET by 10-02.

## Current Stage

**G3 — RUN, waiting for the team's gate decision (`APPROVE` / `REVISE: reason` / `BLOCK`).**
Package: `research/reviews/G3_audit.md` (critic) + `research/reviews/G3_critique_response.md` (lead).

G0, G1, G2 closed. EXP-001, EXP-004, EXP-003, EXP-005 are run and recorded in `research/experiments/`;
outputs in `results/g3/`. EXP-002 did **not** run — its premise was withdrawn (below).

**R2 comparison, n = 4, pooled 21 abnormal + 3x127 = 381 normal = 402 decisions, prevalence 5.22%:**
B (Mahalanobis on `v4`) 18/21, F1 0.9231, 0 test FP at both operating points, median first alarm n = 2,
folds 6/7 6/7 6/7 · B_MCD 17-18/21 · B2_IF 13.3-15/21 · A and TS 14/21, F1 0.8000 · LR 14-15/21 ·
GB 8-15/21, folds swinging 2/7 to 7/7. Lowest Brier: B, 0.0084.

**The two findings that matter more than the table.**
1. **EXP-004 — B does NOT concentrate false alarms in the low-amplitude regime.** 0/88 R_LOW at every
   budget up to 58/120; the first R_LOW alarm appears only at a 54.2% validation alarm rate. The regime
   effect is real and strong but sits on the **quiet** side: flipping the direction gives 29/88 = 33.0% vs
   2/39 = 5.13%, **6.43x**, close to the transmitted 7.2x. `[TRANSMITTED]` H1 was right about the regime and
   **mis-signed for this detector**. This is the R3 story and it needs no new mechanism.
   **Consequence: the C one-spoon slot stays EMPTY, EXP-002 is cancelled, F4 and P4 premises are withdrawn,
   and Pass #2 must re-open from B's MISSES — abnormal ids 3, 8, 18 (id 3 is missed by all seven arms at
   every budget).**
2. **BLOCKER GR-01 — B's margin is carried by the current channel.** Channel removal: without AI0 or
   without AI1, B stays 18/21; **without `AI2_Current` it is 14/21, F1 0.8000 — the amplitude baseline.**
   AI2's prefix-mean median moves monotonically in the label direction (train −7.90 / val −0.15 /
   test +23.54 / abnormal +60.65). Not evidence of leakage, but `rules/DATA.md` §D2.1 warns the two
   acquisitions' current *scale* may differ and nothing in this data can separate the two. **B's row must
   carry the same date-confound caveat as GB and LR, and the R2c sentence is "B extracts more from the
   current channel", not "B detects the fault earlier".**

**Queue agreed with the critic, for the team to approve or re-order:** EXP-010 (§E11 channel removal +
index-only rival + within-day control + sensitivity split B — clears GR-01, GR-06, < 10 min);
EXP-003b (corrected per-`n` threshold rule, full n = 2..10 sweep, unified Platt, `distinct_fp_bursts` and
`degenerate_operating_point` columns — clears GR-02, GR-04, GR-05, GR-07, < 5 min).

**Compliance:** PASS R2a, R6 · REVISE R1, R2b, R2c, T1, Z1 · **BLOCK R3** (no §E11 channel removal yet) ·
NOT YET DUE R4, R5. Root `README.md` is one line and no ZIP exists — Z1 work before G6.

**Known traps recorded so they are not rediscovered:** the `v_2` covariance is rank 6/15, so **always
`np.linalg.pinv`, never `inv`** — with `inv` the spurious R_LOW alarms 3/88, 8/88, 14/88 come back and point
the same way as our prior; the 1/120 operating point is **degenerate** (the shared-`q` threshold equals the
validation maximum), so `precision = 1.0000` is a threshold artifact and the 6/120 column leads any
false-alarm discussion; every arm's probability is labelled **"uncalibrated estimated probability"** because
~7 positives per fold leave thin reliability bins (§6.4 predicted this).

**Two questions still open for the team** (carried from G2, `research/DECISIONS.md`):
1. Confirm the recall-convention wording clarification to `rules/EVALUATION.md` §E1.
2. §K9 — add a prior example from `research/HYPOTHESES.md` §B to the registry? Default: no.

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

**2026-09-28 — G2 APPROVED to proceed** (`research/DECISIONS.md`). **G3 is run and awaiting a decision**;
no entry is written until the team answers.
