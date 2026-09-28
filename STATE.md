# Project State (read first; keep under ~80 lines)

Updated: 2026-09-28 — **G3 REVISE performed; awaiting the re-gate decision.** The critic findings are now
formal reproducible artifacts (EXP-003b, EXP-010), not prose corrections. Run-All regenerates the package
from `data/raw/`: **86/86 deterministic outputs identical** over two clean-kernel runs. G4 not started.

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

**G3 — revised, waiting for the team's re-gate decision (`APPROVE` / `REVISE: reason` / `BLOCK`).**
**Do not start G4, do not run Pass #2, do not select a C mechanism.** G0–G2 closed.

Package in reading order: `research/reviews/` → `G3_audit.md` (original audit, **do not edit**) →
`G3_critique_response.md` → `G3_revision_response.md` (built under the REVISE) → `G3_reaudit.md`
(fresh re-audit, **REVISE (narrow)**) → `G3_reaudit_response.md`. G2 narrative: `G2_gate_summary.md`.
Re-audit verified on the new code: no leakage, no fabricated number, no test tuning, no irreproducible
result, **no frozen value changed**; its own Run-All gave 88/91 identical (the 3 are 2 declared wall-clock
files + the manifest hashing them). Both lead-vs-audit disagreements ruled **for the revision**.

### Threshold amendment (authorized by the REVISE gate — `research/DECISIONS.md`)
Shared-`q` put every per-`n` threshold on the **validation maximum**, so the frozen 1/120 point was
degenerate and `precision = 1.0000` was an artifact — **already non-compliant with §E3** ("the most
sensitive threshold within the budget"). `fit_policy_amended` descends the empirical **validation** grid
one distinct value at a time while the full-policy validation count still meets the budget. Validation-only,
identical for every arm, **no §E1–§E5 value changed**. Degenerate rows at 1/120: **11/13 → 0/13**.
Use **6/120 for substantive false-alarm comparison**; 1/120 stays frozen and is flagged
`degenerate_operating_point` in the tables.

### The R2c sentence must respect three measured constraints
1. **Not "best F1"** — once the degenerate threshold goes, B_MCD rises to 18/21 and **ties B at 0.9231**.
   B is chosen among three zero-FP arms (B, B_MCD, B2_IF) on Brier (0.0084 / 0.0119 / 0.0200), determinism
   and no rank-deficiency warnings.
2. **Not "detects the fault earlier".** EXP-010, amended rule, n = 4, pooled 21 abnormal / 381 normal:
   all channels 18/21 F1 0.9231 · −AI0 18/21 · −AI1 18/21 · **−AI2_Current 16/21, 3 FP, F1 0.8000**.
   > B obtains additional separation from the current channel, but with one normal acquisition and one
   > abnormal acquisition on different dates, this dataset cannot determine whether that separation is true
   > fault information or an acquisition/date difference.
   A rival explanation and a limitation — **not** proof of leakage, **not** of a fault mechanism. The
   dependence is **specific to B**: B2_IF loses nothing without AI2, LR's largest loss is AI1.
3. **Not "zero false alarms", unqualified** — 0/381 describes this test block. On a normal block outside its
   fit region B alarmed at **22/176 = 12.50%** (RA-03). Call it **within-day non-stationarity**, not a time
   trend, and do not compare that rate to 0/127 (different fit size).

### EXP-004 stands (unchanged by the revision)
B does **not** concentrate false alarms in the low-amplitude regime — 0/88 at every budget to 58/120, first
`R_LOW` alarm only at 54.2%. The effect is real but on the **quiet** side (lower-tail 29/88 = 33.0% vs
2/39 = 5.13%, **6.43x**): `[TRANSMITTED]` H1 was right about the regime and **mis-signed** for this
detector. **C slot stays EMPTY; Pass #2 re-opens from B's misses — ids 3, 8, 18.**

### Open at the re-gate
1. **R3 BLOCK — RA-01 is the only reason.** §E11 also wants a **two-variable interaction view with exposure
   in a 2-D proxy grid**; outside the EXP-010 scope the team wrote. Minutes of work; first thing on APPROVE.
2. **RA-02** row-level caveat says only "non-degenerate" though B's threshold still sits above the whole
   test block; **RA-06** `PIPELINE_v2.md` §6.1 still describes shared-`q`. RA-07…RA-15 MINOR. **None changes
   a headline number.**
3. `test_predictions.csv` still comes from the pre-revision path (verified identical for B at n = 4 across
   all 804 rows); commission it post-revision before G6.
4. **A005** — 14/804 rows have no probability, 2 carry `alarm = True`; §E5 defines it at n = 4 while §E3 may
   alarm at n = 2–3. Reported, **not patched**: a protocol change needs a gate decision.
5. Carried from G2, unanswered: §E1 recall-convention wording; §K9 (default: no).

**Compliance (re-audit):** PASS R2a, **R2b**, R6 · REVISE R1, R2c, T1, Z1 · **BLOCK R3** (RA-01) ·
NOT YET DUE R4, R5. Housekeeping separate: `research/reviews/HOUSEKEEPING.md`.

### Known traps — do not rediscover
`v_2` covariance is rank 6/15 → always `np.linalg.pinv`, never `inv` (with `inv` the spurious `R_LOW`
alarms 3/88, 8/88, 14/88 return, pointing the same way as our prior). Every arm's probability is labelled
**"uncalibrated estimated probability"** (~7 positives per fold → thin bins). **§E5 is FROZEN and outranks a
critic response:** supervised arms keep `predict_proba`, normal-only keep Platt; only the *evaluation* path
is unified. The **index-only rival is an adversarial control with a forbidden input** — and it cannot
produce a true positive at all, since both recordings index from 0 (RA-04), so it proves nothing about
position-reading. **Sensitivity split B overlaps the primary test block** — pre-registered and legal, but
never independent confirmation (RA-05). Historical EXP-003 artifacts are evidence — never overwrite them.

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

**2026-09-28 — G3 REVISE**, with the threshold amendment authorized under it. Full entry and the
amendment record: `research/DECISIONS.md`. The revised package awaits the team's re-gate decision.
