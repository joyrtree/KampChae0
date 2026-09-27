# EXP-### — <title>

## Before running (fixed before any result is seen)
- Date / proposal version / approving gate entry:
- Question (one):
- Rubric row(s) served and report section:
- Hypothesis `[HYPOTHESIS]` and what would falsify it:
- Model(s) / detector(s) — one row each in results:
- Single change being tested (vs which unchanged baseline):
- Simple alternative that could explain the same gain:
- Data: split manifest version; bursts used per role (train / validation / selection / test):
- Track: real / assumed-normal / measurement corruption / hypothetical degradation (scenario card IDs):
- Inputs and exact feature formulas; minimum prefix; undefined-case handling:
- Decision prefix and checked prefixes; sequential policy:
- Threshold: source (normal validation), budget, search direction, tie rule, resolution:
- Probability layer (§E5): target, method, calibration data, prevalence:
- Metrics with unit, numerator, denominator:
- Seeds:
- Success criterion:
- Rejection criterion:
- CPU estimate and target date; ESSENTIAL / RECOMMENDED / OPTIONAL:

## Run record
- Command / notebook / `src` modules / config / commit:
- Environment:
- Runtime:
- Output files:

## Results (one detector per row)
| Detector / config | Unit & n | F1 | TP/FP/FN/TN | Brier | Latency (median, samples/s) | Normal-change alarms / exposure | Abnormal k/n | Seeds mean±sd | Tag |
|---|---|---|---|---|---|---|---|---|---|

- Sanity checks (§E9):
- Bursts newly fixed / newly broken vs baseline:

## Interpretation and limits
- Observations `[VERIFIED]` vs interpretations `[HYPOTHESIS]`:
- Limitations (one recording, explored data, generator assumptions, proxies):

## Recommendation (the team decides at a gate)
KEEP / REJECT / REVISE / NEED MORE EVIDENCE — reason, and the next command.
