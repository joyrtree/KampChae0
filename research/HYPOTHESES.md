# Hypotheses

## A. Project hypotheses (this project's pipeline)

Empty until `/design pass1`. Every entry comes from this project's data contract, Diverge/Converge record, or a measured failure map, and links to its proposal version.

| ID | Hypothesis `[HYPOTHESIS]` | Source (proposal / failure map) | R5 category | Falsified if | Status |
|---|---|---|---|---|---|
| A1 | A one-sided upper residual of vibration against the measured vibration–current power law separates abnormal bursts while being blind to the low-amplitude normal regime, which deviates downward | `PIPELINE_v2.md` §4c (from ideator F2, merged with P1) | Manufacturing-knowledge integration | the train-block slope's CI includes 0 at n = 4, or the slope is unstable within the normal day (legal refits outside ±0.15 of their mean), or the residual's median is not negative on the legal low-amplitude run | **RETIRED to ordinary-candidate status, 2026-09-28.** Its premise — that the backbone spends false-alarm budget on the low-amplitude normal regime — is **not supported** by the measured backbone behaviour (EXP-004: 0/88 `R_LOW` alarms at every budget to 58/120). Per the team's FINAL REVISE §14 it **keeps no privileged status from having been the front-runner** and may re-enter only as an ordinary candidate if the finalized failure map independently supports its premise |
| A2 | A gain-invariant cross-channel statistic (3-pair differenced cosine between AI0 and AI1) separates the recordings at n = 4 while being exactly invariant to a per-channel amplitude change | `PIPELINE_v2.md` §5 feature pool (ideator P2) | Manufacturing-knowledge integration | the per-burst AI0–AI1 correlation does not separate on train/validation, or the effect is reproduced by a wiring/remount explanation that cannot be excluded (H2) | FEATURE POOL — measured in EXP-006, never a headline while H2 stands |
| A3 | Current predictability (a 2-term recurrence residual, scale-normalized) breaks in the abnormal recording and is measurable from 3 samples | `PIPELINE_v2.md` §5 feature pool (ideator P3) | Manufacturing-knowledge integration | the length-matched subsampling null contains the abnormal r1/periodogram values, or the plain normalized mean \|first difference\| matches it | FEATURE POOL — EXP-006 runs the null first |
| A4 | An isotropic distance on prefix spread features is **anti-sensitive** to a quiet normal regime — it scores the low-amplitude regime *below* ordinary normal bursts rather than alarming on it | critic prototype of `PIPELINE_v1.md`, E13 | (not a differentiator — a failure-mode finding for R3) | EXP-004 under the frozen protocol shows B concentrating alarms in low-amplitude conditions | **CONFIRMED — EXP-004** (0/88 `R_LOW` alarms to a 58/120 budget; first `R_LOW` alarm only at 54.2%; B median score `R_LOW` 7.01 vs train 12.26). The regime effect is real but **mis-signed** for this detector: flipping the test direction gives 29/88 = 33.0% vs 2/39 = 5.13%. This replaced the project's working assumption about where B fails |


### C-slot status: **genuinely EMPTY** (team instruction, 2026-09-28)

No intervention is selected, and **A1 does not hold the slot**. The required logic for G4 is

> measured failure → competing hypotheses → discriminating check → supported working hypothesis → C design

and **not** `preferred C idea → search for a failure that justifies it`.

Before Pass #2, and only after the finalized backbone failure map exists, **2–3 competing working
hypotheses** are registered here. Each must be tied to a measured failure class — early-prefix missed
detections or late alarms · normal non-stationarity false alarms · channel- or acquisition-sensitive
separation · another failure the finalized map directly supports — and each must declare **the smallest
discriminating diagnostic that could falsify it**. C is not selected until one hypothesis is better
supported than its rivals by allowed development evidence, and the chosen C must serve the objective:
**earlier detection, fewer false negatives, fewer normal-condition false alarms.**

**Two constraints on any future hypothesis, from `research/reviews/G2_holdout_consumption_audit.md`:**
- Miss ids **3, 8, 18** were read at G2. A C built against them produces an **in-sample** recall gain on
  those specific bursts by construction; it must be reported separately from any other gain.
- **No development evidence about `R_LOW` exists** — it lies entirely in the test block — so no hypothesis
  may claim development support for behaviour on that operating change.

**Failure classes currently evidenced, as raw material only (not hypotheses):** B misses ids 3, 8, 18 under
the frozen n = 4 policy; 3 of 21 abnormal bursts are not alarmed by n = 3; false alarms concentrate in the
HIGH current × HIGH vibration cell (6/38 = 15.79% development, exploratory); B shows one-sided within-day
non-stationarity (4.40×) where B_MCD does not (1.05×).

## B. Prior examples from earlier exploration — reference only

These came from earlier chat sessions (AE proxy runs, 10-sample windows, already-seen abnormal recording). They are **examples, not the plan**: no obligation to test them, no special status, not shown to ideators. The team may add one at the Converge step as an ordinary candidate, scored like any other idea (`rules/CREATIVITY.md` §K9). All numbers `[TRANSMITTED]`; details in `references/CANDIDATE5_NOTE.md`.

| Example | Idea in one line | Transmitted signal | What it would still need |
|---|---|---|---|
| PhyS-USAD (Sine-Head + FT-Gate) | Replace a reconstruction model's current-channel decoder with a known-frequency sinusoid; track the frequency only on normal bursts | AE proxy: real abnormal windows 0.755 → 1.000; load-step false alarms 5.4% → 1.5%; vibration-only detection got worse | Real backbone reproduced, its own failure measured, matched-budget ablation, vibration-only counter-test |
| EPI / LEV + tree + SHAP | Periodicity and load-excess residual indices fed to a tree model | EPI 16/21 bursts at 3 samples | Label/split plan per §E2, §E5 |
| Load-FiLM | Condition a reconstruction model on current level | Small gain only | Evidence of load-driven errors |
| Physics-residual zero-shot forecasting | Subtract known structure, forecast the residual with a foundation model | Not run | CPU feasibility |
| Channel-budget ensemble | Per-channel detectors with an allocated alarm budget | Shared max threshold cut vibration sensitivity 0.75 → 0.43; allocation restored 0.75 | Complementarity check (§K8) |
