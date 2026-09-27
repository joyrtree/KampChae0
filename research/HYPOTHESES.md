# Hypotheses

## A. Project hypotheses (this project's pipeline)

Empty until `/design pass1`. Every entry comes from this project's data contract, Diverge/Converge record, or a measured failure map, and links to its proposal version.

| ID | Hypothesis `[HYPOTHESIS]` | Source (proposal / failure map) | R5 category | Falsified if | Status |
|---|---|---|---|---|---|

## B. Prior examples from earlier exploration — reference only

These came from earlier chat sessions (AE proxy runs, 10-sample windows, already-seen abnormal recording). They are **examples, not the plan**: no obligation to test them, no special status, not shown to ideators. The team may add one at the Converge step as an ordinary candidate, scored like any other idea (`rules/CREATIVITY.md` §K9). All numbers `[TRANSMITTED]`; details in `references/CANDIDATE5_NOTE.md`.

| Example | Idea in one line | Transmitted signal | What it would still need |
|---|---|---|---|
| PhyS-USAD (Sine-Head + FT-Gate) | Replace a reconstruction model's current-channel decoder with a known-frequency sinusoid; track the frequency only on normal bursts | AE proxy: real abnormal windows 0.755 → 1.000; load-step false alarms 5.4% → 1.5%; vibration-only detection got worse | Real backbone reproduced, its own failure measured, matched-budget ablation, vibration-only counter-test |
| EPI / LEV + tree + SHAP | Periodicity and load-excess residual indices fed to a tree model | EPI 16/21 bursts at 3 samples | Label/split plan per §E2, §E5 |
| Load-FiLM | Condition a reconstruction model on current level | Small gain only | Evidence of load-driven errors |
| Physics-residual zero-shot forecasting | Subtract known structure, forecast the residual with a foundation model | Not run | CPU feasibility |
| Channel-budget ensemble | Per-channel detectors with an allocated alarm budget | Shared max threshold cut vibration sensitivity 0.75 → 0.43; allocation restored 0.75 | Complementarity check (§K8) |
