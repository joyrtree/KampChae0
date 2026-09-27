# Project State (read first; keep under ~80 lines)

Updated: 2026-09-27 — harness v2.9 (commands `/experiment`, `/critique` confirmed working live). Real raw data placed and hash-verified. No experiment has been run in this repository yet.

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

**G0 — Setup, essentially done.** Verified:
1. Real `press_data_normal.csv` and `outlier_data.csv` are in `data/raw/`; SHA-256 matches `data/raw/README.md` exactly.
2. Git initialized; `kampye` branch is the working branch (not `main`).
3. `/experiment` and `/critique` commands (renamed from the broken `/run`/`/review`) verified working via live CLI run.

Next action: run `/data-contract` to start G1.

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

None yet. See `research/DECISIONS.md`.
