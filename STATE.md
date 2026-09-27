# Project State (read first; keep under ~80 lines)

Updated: 2026-09-28 — **G2 APPROVED to proceed**. A/B/B2/LR fixed, the C one-spoon slot is **empty**
(§K1, and its front-runner's premise is contradicted). Stage is now **G3 — baselines + Run-All skeleton**.
No model has been trained yet.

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

**G3 — baselines and the Run-All safety net.** Run, in this order: **EXP-001 → EXP-004 → EXP-003 → EXP-005**
(`research/proposals/PIPELINE_v2.md` §9), then `/critique`, then `/submit-check skeleton`, then the G3 gate.

G0, G1, G2 are closed. Do **not** re-run `/data-contract` or `/design pass1`, and do not regenerate the G1
artifacts or the ideation cards.

**The one thing EXP-004 must settle.** A critic prototype of candidates A and B raised **zero false alarms in
`R_LOW` (0/86), at budgets up to 48%** — an isotropic distance on prefix spread features appears
*anti-sensitive* to a quiet regime (B median score: train 12.3, validation 14.9, `R_LOW` 7.0). If the frozen
protocol reproduces this, the low-amplitude false-alarm premise behind the C candidate, F4 and P4 is
withdrawn, the C slot stays empty, and Pass #2 re-opens from B's **misses** (prototype: ids 3, 5, 8, 18).
`STATE.md`'s old 7.2x figure is `[TRANSMITTED]` and was never reproduced here.

**Candidates fixed at G2** (`PIPELINE_v2.md` §5): **A** one-sided upper `ln RMS4(AI0)` · **TS** unconditioned
two-sided rival · **B** normal-only Mahalanobis on the frozen 15-feature `v4` (+ `MinCovDet`, sf = 0.9,
seed 0) · **B2** IsolationForest on `v4` · **LR** balanced logistic regression · **GB**
HistGradientBoosting (ESSENTIAL-if-time, date-confound caveat). **C: empty.**

**Protocol decisions made at G2, inside the frozen values** (`PIPELINE_v2.md` §6):
- Policy for decision prefix N checks every evaluable n in 2..N; upper-tail direction; one shared quantile
  level q, per-n validation thresholds, conservative tie rule; resolution printed as 1/120 **and 1/116**
  (4 validation bursts are shorter than 4 samples).
- Platt on the fold's selection block **plus the 120 validation normals**; calibration prevalence
  **7/127 = 5.5%**; reliability bins [0,.05,.1,.2,.4,.6,.8,1]; any bin under 5 bursts ⇒ label the output
  "uncalibrated estimated probability".
- Pooled contingency: **21 abnormal + 3 x 127 = 381 normal = 402 decisions**, prevalence 5.22%; per-fold
  tables always printed beside it.
- `v4` is **frozen** for the R2 table; any feature-pool addition goes in a separate table with every arm re-run.
- A, B(Mahalanobis), LR are deterministic — declared and verified by one rerun, not three identical seeds.
  `MinCovDet`, IsolationForest, GB report 3 seeds, mean +/- sd.
- Recall headline at **policy level k/21**, footnoted with the single-check-at-n=4 ceiling 20/21 = 95.2%
  (burst id 5 has 3 samples). Both numbers printed until the team confirms the wording (see below).
- **No legal slice reproduces `R_LOW`.** Thresholds are set on validation only; the legal low-amplitude run
  (sliding 20-burst window in 0–351, lowest median RMS AI0, ties to the lowest start id) only *characterizes*
  behaviour; every `R_LOW` number is a one-shot test readout at G5. No selection may use any statistic from
  normal bursts 472–598.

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

**2026-09-28 — G2 APPROVED to proceed** on `research/proposals/PIPELINE_v2.md`, with the C slot left
empty and two wording questions carried forward. Full entry: `research/DECISIONS.md`.
