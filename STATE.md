# Project State (read first; keep under ~80 lines)

Updated: 2026-09-28 — **G1 APPROVED** (with the n = 5 → n = 4 override). §E1–§E5 and `rules/DATA.md` §D2.1
are FROZEN. Stage is now **G2 — pipeline v1**, nothing designed yet. No model has been trained yet.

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

**G2 — pipeline v1. Next command: `/design pass1` (`.claude/commands/design.md`).** Creativity Pass #1, then an
A/B/C candidate proposal with the probability plan and rubric mapping, then `/critique`, then the G2 gate.

G0 and G1 are closed.
- G0: real CSVs in `data/raw/` with SHA-256 matching `data/raw/README.md`; `kampye` is the working branch;
  `/experiment` and `/critique` verified working.
- G1: the team APPROVED `research/data_contract_v1.md` §16 on 2026-09-28 with one override
  (`research/DECISIONS.md`). **Do not re-run `/data-contract` and do not regenerate the G1 artifacts** —
  `research/data_contract_v1.md`, `data/processed/split_manifest_v1.csv`, `results/g1/`,
  `src/kamp/data_audit.py`, `data_relations.py`, `data_audit_figs.py`. Read them.

**Frozen protocol every G2 candidate must obey** (`rules/EVALUATION.md` §E1–§E2, `rules/DATA.md` §D2.1):
- Canonicalize before any feature: `AI0, AI1 := round(x, 4)`; `AI2 := round(x / 1.1920928955) * 1.1920928955`.
  Raw values and any grid/modulus residual are a forbidden input class.
- Bursts: `dt > 0.2 s` → 599 normal / 21 abnormal.
- Primary decision prefix **n = 4 (0.3 s)**; reported n ∈ {3, 4, 5, 10}; sweep 2…10 as sensitivity.
  **Maximum attainable recall is 20/21 = 95.2% by abstention alone** — state it before any model runs.
- Normal split: train 0–351 / val 352–471 / test 472–598 (352/120/127). Abnormal: 3-fold rotation over
  blocks A = 0–6, B = 7–13, C = 14–20; headline pooled k/21 plus per-fold results, so **every detector is
  fitted 3 times**.
- Normal-alarm budget ≤ 1/120 = 0.83%, plus a secondary operating point at 6/120 = 5%.
- Every compared model outputs a probability with a stated target (§E5). Seeds ≥ 3, mean ± sd.

## Settled At G1

Decided from data evidence before any model exists, approved by the team once, then FROZEN (`rules/EVALUATION.md` §E0):
- `data-engineer` decides: burst gap rule, normal split boundaries, abnormal-burst blocks (§E2 criteria), and recommends the other §E1 values.
- lead adds: the probability plan (§E5).
- The team does not pick numbers; it approves or overrides the data engineer's "Decisions for G1 approval" table.

## Carried-Over Findings From Earlier Sessions — all [TRANSMITTED] until reproduced here

- Data: normal 20,000 rows (one recording, 2022-07-12), abnormal 600 rows (one recording, 2022-07-17); `dt > 0.2 s` gives 599 / 21 bursts. [VERIFIED by direct file read in harness v1; re-verify at G1]
- Current shows an aliased periodic fingerprint at 0.6006 ± 0.003 Hz in 10 Hz sampling. Physical cause unknown.
- Vibration AI0 scales with current by a power law (slope ≈ 0.62). Current level is at most a load proxy.
- A low-amplitude normal operating period around 61–71 min; hand-feature detectors raised false alarms there (7.2× exposure-adjusted rate).
- 1-second (10-sample) decisions are near ceiling; 0.3–0.6 s (≈4–7 samples) is where methods differ.
- Earlier sessions also produced example designs (e.g. PhyS-USAD). They are reference only, not the plan — `research/HYPOTHESES.md` §B. Our pipeline is designed from this project's data contract and failure maps.
- Limitation sentences to carry into the report: date/fault confounding; one abnormal event; virtual endpoints only; generator-conditional synthetic results; no physical spectrum interpretation at 10 Hz; current is a load proxy; findings were discovered during exploration.

## Last Gate Decision

**2026-09-28 — G1 APPROVED** with the primary-prefix override n = 5 → n = 4 and row 4 (mandatory
canonicalization) approved into `rules/DATA.md` §D2.1. Full entry: `research/DECISIONS.md`.
