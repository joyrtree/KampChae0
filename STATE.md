# Project State (read first; historical sections follow)

## Latest update — 2026-10-07 23:00 KST: G6 package revised after team correction (22:04)

[VERIFIED] After approving G6 the team asked for a readable submission: visible train/valid/test data, judge-readable names, no internal jargon in the notebook, a report built around the problem background (scarce anomalies → synthetic data drifts from real data → normal-only PACE; early detection vs false alarms solved with one shared false-alarm budget and strict/caution tiers), and B_MCD out of the baseline comparison. Done in `g6/` (index `g6/README.md`, change list `g6/4_검증기록/G6_체크리스트_v2.md`): deliverables in `g6/1_제출물/` (report PDF/DOCX, `KAMP2026_과제3_소스코드_PACE.zip`, 186 files). The package is built by `g6/5_작업도구/build_submission.py` (fixed rename map, no logic change) plus three new reader-facing modules (`src/kamp/export_datasets.py`, `key_results.py`, `notebook_utils.py`). Package Run-All vs repository outputs: 137/141 byte-identical after renaming, 4 wall-clock, 0 different. Two independent package runs: 148/152 generated files identical, 4 wall-clock. Report corrections found while rewriting: synthetic NN AUROC range is 0.519–0.953 (LfF-only variant 0.519), not 0.936–0.953; abstention applies to 1-sample cycles only. No model change. Still open: team name, official test file / report template, GUI Restart & Run All not demonstrated.

## Update — 2026-10-07 G6 APPROVED by the team (21:43 KST)

**G6 closed — APPROVED 2026-10-07.** Gate record `research/gates/G6_2026-10-07.md`; decision `research/DECISIONS.md`. Compliance at approval: R1, R2a, R2b, R2c, R3, R4, R5, R6, T1, Z1 MET with stated limits. Submission is done by the team. The open items below travel with the approval; no independent critic review was run at G6.

[VERIFIED] **G6 deliverables in `g6/`** (index `g6/README.md`, gate package `g6/G6_GATE.md`). Final report `g6/report/FINAL_REPORT.{md,pdf,docx}` (PACE = Mahalanobis + four team modules; figures from committed results by `g6/report/make_figures.py`). Submission ZIP `g6/submission/KAMP_PACE_submission.zip` (194 files: code, `requirements.txt` + `environment.yml`, raw training data with matching SHA-256, Korean README, `test_predictions.csv`). Fresh headless Run-All of the package copy: 7 min 39 s, 0 errors, 118/118 deterministic files md5-identical, `test_predictions.csv` identical, EXP-022 rerun 7/7 identical (`g6/verification/FRESH_RUN.md`). Merged `kampye-b-next` evidence (EXP-017/018/020/021) at `2c91748`. No model change. Open for the team: team name, test-data definition, report format, A005 blanks, Python 3.11.17 vs 3.11.15, merge without an explicit A/B answer, GUI Restart & Run All not demonstrated.

## Update — 2026-10-04 23:57 KST (post-freeze exploratory, supersedes nothing scientific)

[VERIFIED] **EXP-017 (P3, covariance shrinkage of B) — KILL under its pre-registered rule.** Card committed before results (`f7314e5`); module `src/kamp/exp017_p3.py`; outputs `results/exp017/`. B-LW fails all of C1–C5: loses real burst 20 and delays 2 and 4 (selection-view regression check), raises within-day FP at 2/44 (forward 33 vs 22), raises P03 gain-corruption alarms, loses up to 0.084 P01 detection at 1/120, and has no gain at the primary budget. B-DROP2 (ablation) reproduces the real-data change exactly. B stays the score model; next is P4 (threshold-procedure audit, empirical within-day FP) then P5 (per-prefix probability, A005), both on B. Design agreed with an external GPT review; not a gate decision.

## Latest update — 2026-10-03 (supersedes historical sections below)

[VERIFIED] **G4R + G5R separate track — both 허용오차 내 수치 재현 PASS.** Team-directed re-implementation on the G3 base, run as two fresh-kernel nbconvert Run-Alls in sequence (env `requirements_g4_g5.txt`, no upstream download):
- `notebooks/G4R_RUN_ALL.ipynb` (`src/kamp/g4r/`, 26 min, exit 0): EXP-013 bridge, generator, EXP-015 primary/controls, development close (verdict REJECT), freeze. 56/56 G4 reference files, 54,300,644 cells, 0 unmatched rows, every decision identical. Tolerances rtol 1e-6 / atol 1e-9; learned weights/biases rtol 1e-6 / atol 1e-8 with shape/finite checks (team decision 2026-10-03, set after the first run). Only difference beyond the default: one bias element, SYN-OLFF.s2 n2 (|diff| 2.8e-9).
- `notebooks/G5R_RUN_ALL.ipynb` (`src/kamp/g5r/`, 2 min, exit 0): EXP-016 fixed read of the frozen G4R candidates; 16/16 registered G5 outputs, 7,726,128 cells, 0 unmatched rows; built-in independent recomputation audit PASS. Team direction: follow the registered pipeline but improve it critically. G5R adds the reporting the original read omitted under rules/EVALUATION.md: per-block k/7 (E2), precision/recall/class ratio/AUROC/AUPRC/CPU per decision (E4), per-regime/proxy FP and FN with exposure and a two-proxy grid (E1/E7/E11), operating-point degeneracy (31/124 zero-cap locked vectors; E6/E9), real-block reliability bins (E4/E5), seed disagreement (E8), and the submission G3 B in the same tables. No fit, tuning, re-thresholding or selection. Slice bin edges were set after earlier reads, so they are exploratory.
Not byte identity. G4 REJECT and the G3 B fallback are unchanged. Left for the team: A005 undefined-n4-probability alarms, a real-label calibration layer (§E5 frozen), and the zero-cap locked operating point. Evidence: `results/g4r/`, `results/g5r/` (REPORT.md, verification/, audit/, analysis/).

[VERIFIED] **2026-10-07 — EXP-022 PACE module ablation of the frozen G3 B (report evaluation, no model change).** Card committed first (`f6bef68`); stop rule PASS (PACE-FULL reproduces 18/21, 0/381, F1 0.9231, Brier 0.008432, within-day 8/22/2/5); run1 = run2 byte-identical. Bare Mahalanobis (all four modules OFF): F1 0.9091 / 0.8235, FP 3 / 9 of 381, median decision 2.85 s, Brier 0.0929, 20 / 21 detected; PACE: F1 0.9231, FP 0, 0.1 s, Brier 0.0084, 18/21. Per module: joint budget and Platt contribute; prefix, sequence and amended rule are trade-offs; canonicalization has no measured performance cost. Report: `research/experiments/EXP-022/report.md`, outputs `results/exp022/`. G3 B remains the submission model.

[VERIFIED] G4/G5 result delivery and the exact corrected independent G4/G5 arithmetic reviews are complete. All 16 G5 scientific reference outputs and all 114 frozen reference inputs remain unchanged. Registered G4 REJECT and original G3 B fallback remain.

[ACTUAL RUN] The explicitly requested original Run-All notebook completed in workflow 37044246152. Strict result MISMATCH: 87/104 files pass, 17 fail, 748.20 seconds; all 16 G5 scientific outputs are byte-identical in this execution. The original notebook and comparison criteria were unchanged. New actual audit, comparison and stdout are in research/reproduction/run_all_2026_10_03/. The three original replay files were restored exactly.

[CAUSE INVESTIGATION] EXP013 runtime.platform is still compared and differs from the reference OS/kernel string. Numerical differences propagate through CSV/JSON and their dependent hashes. Five fixed-input BLAS variants prove CPU-kernel sensitivity: Haswell/Sandybridge differ in 890/1,215 arrays, while same-kernel repeat and 1/2-thread contrasts differ in zero. The probe performs no network/head optimization; it reconstructs closed-form B statistics and solves one unapplied normal-contribution linear system. All 358 guarded files and 114 frozen inputs remain unchanged. It does not establish a sole historical cause for every control-training difference.

[REPEATABILITY] All 99 byte-comparison targets have identical regenerated hashes between the first original notebook execution and this latest execution; all 104 expected hashes are unchanged. The previous diagnostic remains distinct: 64/104 pass, five G5 scientific outputs differ numerically, with unchanged discrete decisions across 3,566,840 inspected prediction rows. Those prior numeric/discrete measurements are not substituted for this new run. All 613 pre-existing tracked files are unchanged after both new executions.

Read research/reproduction/2026-10-03_REPRODUCTION_CAUSE.md and research/reproduction/REPRODUCTION_CAUSE_2026-10-03.json for located numerical paths, measured controls, complete failure paths and historical-causation limits. The two earlier MISMATCH records remain preserved. Strict reference identity is not certified; no tolerance or reference was changed.

[VERIFIED REVIEW DELIVERY] Exact corrected G4 reviewer payloads and actual primary/forward/reverse arithmetic audit PASS remain committed at research/reviews/EXP015_2026_10_02_independent_audit.json and research/reproduction/G4_REVIEW_EXECUTION.json. The original known audit hash comparison remains explicit. No new candidate selection, tuning, desktop GUI verification, submission ZIP or human scientific acceptance is inferred.

Updated: 2026-09-30 — **Team REVISE of the revised G4 recommendation: synthetic-first G4-S PLAN is active; next stop is the named-card BUILD/use-mode/split gate.** The earlier revised gate package remains a historical real-only finding (`research/gates/G4_2026-09-30_rev2.md`).
Backbone fallback fixed: **B**. This authorization changes the prospective harness route and permits PLAN/critique, not synthetic BUILD, unapproved experiments, or G5. The project is submittable from here — Run-All regenerates
the package from `data/raw/` at **118/118 deterministic over 121 files**.

## Calendar (7 days from setup to deadline — historical five real-only G4 iterations exhausted; prospective synthetic route below)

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
| G4-S scenario PLAN and card-level decision | 10-01 |
| G4-M approved BUILD, existing models, ensemble | 10-01 → 10-02 |
| G4-I ensemble failure and intervention; G5 read if approved | 10-02 |
| Freeze | 10-02 |
| G6 report + `/submit-check final` | 10-03 → 10-04 |

Schedule consequences: use the completed real-only B failure map as context, then prepare Track A and Track B PLAN before new ensemble/intervention selection. BUILD still needs card-level approval (`rules/SYNTHETIC.md` §S0); /experiment still needs approved cards. Preserve R2 and the submittable B fallback; stop new mechanisms at the 10-02 freeze.

## Current Stage

**G3 closed — APPROVED 2026-09-29 (`research/DECISIONS.md`).**
**G4-S is active — prepare minimal Track A/B cards and focused critic review, then stop for the team's named-card decision.** The earlier revised G4 package recommended C=EMPTY/B retained after five real-only families were KILLED (`research/g4/ITERATIONS.md`). That verdict and focused critic review remain historical; the team prospectively REVISED the research route rather than approving R-D1–R-D4 as presented. D3b/D4 no longer prohibit a separately approved future BUILD/training experiment; **no card ID or training use mode has been approved yet**. B remains the submittable fallback. R5 remains at risk. No C, no G5, no generator run.
G3 approved package: `research/gates/G3_2026-09-28.md` at `9e45363`.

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

### Later team decisions (the 2026-09-29 G3 approval did not settle these)
1. **N→2 ratified 2026-09-30.** The current `fit_policy_amended` results are unchanged; RA-06 is CLOSED and
   `rules/EVALUATION.md` §E3 owns the tie-break. Other arms' order-dependent claims retain qualifiers.
2. **G4 released 2026-09-30.** At the earlier G3 approval R2c was OPEN and §S0's conditional tier had not
   triggered. The new team decision confirms B and closes R2c with a corrected rationale, then requires a
   minimal Track A + Track B PLAN at G4. BUILD still awaits card-level G4 approval.

### G4 execution
Current capability contracts and source critique: `research/proposals/G4_HARNESS_CRITICAL_AMENDMENT_2026-09-30.md`. Next `/next` prepares the scenario-card package using the generator manifest and handoff contract. Harness QA is not model-performance evidence; no BUILD/EXP approval is added.

Prospective logic: **existing B failure evidence → Track A/B PLAN → card-level decision → approved BUILD/audit →
existing-model comparison → ensemble proposal/test → ensemble failure map → creativity-led intervention OFF/ON →
locked synthetic and retrospective real read**. The real-only C slot was EMPTY; A1 remains an ordinary historical
candidate (`research/HYPOTHESES.md`). **Miss ids 3, 8, 18 were read at G2**; they cannot become fresh development
evidence, and no hypothesis has development support for `R_LOW` behaviour.

### Open, carried forward
`test_predictions.csv` still from the pre-revision path (verified
identical for B at n = 4 across all 804 rows) · **A005** — 14/804 rows carry an alarm with no probability;
§E5 is not silently redefined, filling it is a protocol change for the team · §E1 recall-convention wording ·
§K9 (default: no) · `research/reviews/GOVERNANCE_NOTE_for_retro.md` — three lessons drafted, **not applied**,
needs `/retro` · `research/reviews/HOUSEKEEPING.md` — one-line root README, no ZIP, GUI Restart-and-Run-All
not demonstrated.

**Compliance:** MET R2a, R2b, R2c, R3, R6 · OPEN R1, T1, Z1 · NOT YET DUE R4, R5.
R2c's current rationale and evidence are recorded in the 2026-09-30 `research/DECISIONS.md` entry; older
G3 gate prose is historical and may contain superseded figures.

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

**2026-10-07 — G6 APPROVE: final report and submission ZIP for the frozen G3 B (PACE).** Record: `research/gates/G6_2026-10-07.md`; full append-only entry: `research/DECISIONS.md`.

Previous: 2026-09-30 — N→2 ratified, B confirmed with R2c MET, G4 released and both scenario PLAN lanes required.
