# Decision Log (append-only)

Only the team decides. Claude records decisions verbatim after `/gate`. Never edit or delete past entries; a reversal is a new entry that links the old one.

## 2026-09-27 — Harness v2 adopted

- Decision: team replaced harness v1 with v2 (competition contract on top, team as gate authority, single-source rules, git instead of snapshot scripts, baselines before synthetic data).
- Research decisions: none yet. All earlier findings are `[TRANSMITTED]` (see `STATE.md`).
- Earlier example designs (PhyS-USAD etc.) are reference only (`research/HYPOTHESES.md` §B); the pipeline is designed fresh from the data contract.
- Next: G0 setup, then G1 `/data-contract`.

## 2026-09-28 — G1 Data contract & protocol — APPROVED with one override

- **Decision (team's words): `APPROVE`**, with the primary decision prefix overridden from `n = 5` to
  **`n = 4`**, and row 4 (mandatory value-lattice canonicalization) explicitly approved for addition to
  `rules/DATA.md`. Rows 1, 2, 3, 6, 7, 8, 9 approved as written.
- **Artifact decided on:** `research/data_contract_v1.md` (commit `ca9f8ce`), §16 "Decisions for G1 approval",
  9 rows; `data/processed/split_manifest_v1.csv`; `results/g1/`.
- **Evidence considered:** `research/data_contract_v1.md` §4, §7, §9, §10, §11, §16;
  `results/g1/03_leakage_probe.csv`; `data/processed/split_manifest_v1.csv`.
- **Critique IDs accepted / rejected:** none — no `/critique` pass was run on the data contract.
- **What changed (protocol, pipeline, scope):**
  - `rules/EVALUATION.md` §E1 — all rows FROZEN 2026-09-28; primary prefix **n = 4 (0.3 s)**; reported
    prefixes n ∈ {3, 4, 5, 10}; burst gap rule `dt > 0.2 s` → 599/21; normal-alarm budget ≤ 1/120 = 0.83%
    with a secondary 6/120 = 5% operating point; new row for mandatory canonicalization.
  - `rules/EVALUATION.md` §E2 — normal split FROZEN at train 0–351 / val 352–471 / test 472–598
    (352/120/127), sensitivity split B pre-registered; abnormal bursts FROZEN at 3-fold rotation over
    blocks A = 0–6, B = 7–13, C = 14–20, headline pooled k/21 plus per-fold results.
  - `rules/EVALUATION.md` §E5 — probability plan FROZEN; calibration on the fold's selection block.
  - `rules/DATA.md` §D2.1 — **new rule**: acquisition precision / value lattice is a forbidden input class,
    with the mandatory canonicalization formulas and the standing leakage probe check.
- **Correction recorded at the gate (row 5 wording).** §16 row 5 states that moving to n = 4 costs 0.8 pp on
  normal bursts. The sign is wrong. §10 `[VERIFIED]` gives normal evaluable 575/599 (96.0%) at n = 4 versus
  570/599 (95.2%) at n = 5, so n = 4 **gains** 0.8 pp on normal bursts and 9.5 pp on abnormal bursts
  (20/21 vs 18/21): it dominates n = 5 on both evaluable fractions. The genuine cost of n = 4 is less signal
  per decision (0.3 s instead of 0.4 s), whose effect on discriminative power is a model result and was not
  known at G1. The override to n = 4 was made with this correction on the table. During the gate the team
  briefly directed n = 5 and then reconfirmed n = 4 after the correction was restated; n = 4 is final.
  `research/data_contract_v1.md` §16 is kept verbatim as proposed; the corrected numbers live in
  `rules/EVALUATION.md` §E1.
- **Consequence to carry into the report:** at n = 4 the maximum attainable recall is 20/21 = 95.2% by
  abstention alone (one abnormal burst is shorter than 4 samples). This is a data fact fixed before any model
  ran, not a model result.
- **Next experiment(s) approved:** none yet — G2 `/design pass1` is authorised to produce the A/B/C pipeline
  proposal with the probability plan and rubric mapping. Experiments start at G3, after the G2 gate.
- **Result that would reverse this decision:** evidence that the canonicalization grids are wrong (a probe
  reading materially below 100% for either file at stage `canonicalized`), or a demonstration that the
  R_LOW-edge split boundary leaves a regime with fewer than ~20 bursts in its block. A model result cannot
  reverse a G1 value; changing one needs a new gate decision and invalidates comparisons made under the old
  value (`rules/EVALUATION.md` §E0).
- **Compliance rows still OPEN:** R1 (evidence exists, report chapter not written), R2a, R2b, R2c, R3, R4,
  R5, R6, T1, Z1 — all OPEN. No row moves to MET at G1.

## 2026-09-28 — G2 Pipeline v1 (Design Pass #1) — APPROVED to proceed

- **Decision (team's words, verbatim):** "critic independent scoring 하던거 이어서 진행해서 G2 마무리해.
  그리고 G3까지만 진행하고 멈춰." — i.e. finish G2 and proceed through G3, then stop. Recorded as
  **APPROVE to proceed**, with the two open questions below carried forward rather than decided.
- **Artifact decided on:** `research/proposals/PIPELINE_v2.md` (supersedes `PIPELINE_v1.md`, kept).
  Diverge record: `research/ideation/brief_v1.md`, `pass1_packP.md`, `pass1_packF.md`.
- **Evidence considered:** `research/data_contract_v1.md` §§2–11; the two ideator card files; the critic's
  independent card scoring (CR-01…CR-14) and its review of the proposal (PR-01…PR-14), both reproduced in
  the proposal's §10.
- **Critique IDs accepted / rejected:** CR-01…CR-14 all ACCEPT except CR-14 (PARTIAL, escalated).
  PR-01…PR-14 all ACCEPT. **Nothing rejected.**
- **What changed (protocol, pipeline, scope):**
  - **R2 candidates fixed:** A = one-sided upper `ln RMS4(AI0)`; B = normal-only Mahalanobis on a frozen
    15-feature `v4` (+ `MinCovDet`); B2 = IsolationForest on `v4`; LR = balanced logistic regression;
    GB = HistGradientBoosting (ESSENTIAL-if-time, caveated). Plus TS = an unconditioned two-sided rival.
  - **C / one-spoon slot: EMPTY.** Per §K1 no final mechanism is selected at Pass #1, and its front-runner
    (the one-sided load-conditioned residual) is **suspended** because its premise is contradicted.
  - **Six protocol gaps closed** inside the frozen values: sequential-policy prefix set and shared-`q`
    per-`n` thresholds with direction/tie rule/effective resolution 1/116; Platt calibration set =
    selection block + 120 validation normals, prevalence 7/127 = 5.5%; pooled contingency =
    21 abnormal + 3 x 127 = 381 normal = 402 decisions; `v4` frozen for the R2 table; determinism declared
    per arm instead of three identical seeds; recall reported at policy level with the n = 4 ceiling footnoted.
  - **No legal slice reproduces `R_LOW`** — stated plainly; thresholds are set on validation only, and every
    `R_LOW` number is a one-shot test readout at G5.
- **The finding that drove the revision `[VERIFIED-critic]`:** a critic prototype of A and B raises
  **zero false alarms in `R_LOW` (0/86), at budgets up to 48%**. The mechanism is structural — on
  zero-centred channels a quieter regime moves sd/max/mad down and min up, i.e. *toward* the training mean
  (B median score: train 12.3, validation 14.9, `R_LOW` 7.0). The low-amplitude false-alarm problem that
  four of the eight idea cards targeted **may not exist in the candidates we chose**; `STATE.md`'s 7.2x
  figure was `[TRANSMITTED]` and had never been reproduced here. Also found: the power-law slope is 0.687
  over all 599 bursts but **≈0.483 on the train block alone** — the anchor was inflated by the test regime.
- **Next experiments approved:** EXP-001 (pipeline + legal-slice definition + E3a reproduction),
  **EXP-004 first** (B's failure readout — the experiment that decides whether the C slot is refilled),
  EXP-003 (A/TS/B/B2/LR under the full protocol), EXP-005 (Run-All skeleton). EXP-002 runs only if EXP-004
  refills the slot. Success/rejection criteria are written per card in `PIPELINE_v2.md` §9.
- **Result that would reverse this decision:** EXP-004 confirming that B does not concentrate false alarms
  in low-amplitude conditions. Pass #2 then re-opens from B's *misses* (prototype: ids 3, 5, 8, 18) and the
  C slot stays vacant.
- **Still open for the team (carried into G3):**
  1. Confirm the §6.6 recall convention — §E1's 20/21 = 95.2% read as the single-check-at-n=4 abstention
     ceiling, headline reported at policy level as k/21 with that footnote. Both numbers are printed until
     confirmed. This is a wording clarification to §E1, not a re-freeze (§E0).
  2. §K9 — add a prior example (`research/HYPOTHESES.md` §B) to the registry as an ordinary candidate?
     Default: no.
- **Compliance rows still OPEN:** R1 (evidence exists, chapter unwritten), R2a, R2b, R2c, R3, R4, R5, R6,
  T1, Z1 — all OPEN. No row moves to MET at G2.

## Entry template

### YYYY-MM-DD — G# <title>
- Decision: APPROVE / REVISE / BLOCK (team's words):
- Artifact and version decided on:
- Evidence considered (paths):
- Critique IDs accepted / rejected:
- What changed (protocol, pipeline, scope):
- Next experiment(s) approved, with success / rejection criteria:
- Result that would reverse this decision:
- Compliance rows still OPEN:
