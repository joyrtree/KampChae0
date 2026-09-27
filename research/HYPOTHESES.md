# Hypotheses

## A. Project hypotheses (this project's pipeline)

Empty until `/design pass1`. Every entry comes from this project's data contract, Diverge/Converge record, or a measured failure map, and links to its proposal version.

| ID | Hypothesis `[HYPOTHESIS]` | Source (proposal / failure map) | R5 category | Falsified if | Status |
|---|---|---|---|---|---|
| A1 | A one-sided upper residual of vibration against the measured vibration–current power law separates abnormal bursts while being blind to the low-amplitude normal regime, which deviates downward | `PIPELINE_v2.md` §4c (from ideator F2, merged with P1) | Manufacturing-knowledge integration | the train-block slope's CI includes 0 at n = 4, or the slope is unstable within the normal day (legal refits outside ±0.15 of their mean), or the residual's median is not negative on the legal low-amplitude run | **SUSPENDED** — its premise (that a low-amplitude false-alarm problem exists) is contradicted by `[VERIFIED-critic]` E13; EXP-004 decides |
| A2 | A gain-invariant cross-channel statistic (3-pair differenced cosine between AI0 and AI1) separates the recordings at n = 4 while being exactly invariant to a per-channel amplitude change | `PIPELINE_v2.md` §5 feature pool (ideator P2) | Manufacturing-knowledge integration | the per-burst AI0–AI1 correlation does not separate on train/validation, or the effect is reproduced by a wiring/remount explanation that cannot be excluded (H2) | FEATURE POOL — measured in EXP-006, never a headline while H2 stands |
| A3 | Current predictability (a 2-term recurrence residual, scale-normalized) breaks in the abnormal recording and is measurable from 3 samples | `PIPELINE_v2.md` §5 feature pool (ideator P3) | Manufacturing-knowledge integration | the length-matched subsampling null contains the abnormal r1/periodogram values, or the plain normalized mean \|first difference\| matches it | FEATURE POOL — EXP-006 runs the null first |
| A4 | An isotropic distance on prefix spread features is **anti-sensitive** to a quiet normal regime — it scores the low-amplitude regime *below* ordinary normal bursts rather than alarming on it | critic prototype of `PIPELINE_v1.md`, E13 | (not a differentiator — a failure-mode finding for R3) | EXP-004 under the frozen protocol shows B concentrating alarms in low-amplitude conditions | **UNDER TEST — EXP-004.** If true, it replaces the project's working assumption about where B fails |

## B. Prior examples from earlier exploration — reference only

These came from earlier chat sessions (AE proxy runs, 10-sample windows, already-seen abnormal recording). They are **examples, not the plan**: no obligation to test them, no special status, not shown to ideators. The team may add one at the Converge step as an ordinary candidate, scored like any other idea (`rules/CREATIVITY.md` §K9). All numbers `[TRANSMITTED]`; details in `references/CANDIDATE5_NOTE.md`.

| Example | Idea in one line | Transmitted signal | What it would still need |
|---|---|---|---|
| PhyS-USAD (Sine-Head + FT-Gate) | Replace a reconstruction model's current-channel decoder with a known-frequency sinusoid; track the frequency only on normal bursts | AE proxy: real abnormal windows 0.755 → 1.000; load-step false alarms 5.4% → 1.5%; vibration-only detection got worse | Real backbone reproduced, its own failure measured, matched-budget ablation, vibration-only counter-test |
| EPI / LEV + tree + SHAP | Periodicity and load-excess residual indices fed to a tree model | EPI 16/21 bursts at 3 samples | Label/split plan per §E2, §E5 |
| Load-FiLM | Condition a reconstruction model on current level | Small gain only | Evidence of load-driven errors |
| Physics-residual zero-shot forecasting | Subtract known structure, forecast the residual with a foundation model | Not run | CPU feasibility |
| Channel-budget ensemble | Per-channel detectors with an allocated alarm budget | Shared max threshold cut vibration sensitivity 0.75 → 0.43; allocation restored 0.75 | Complementarity check (§K8) |
