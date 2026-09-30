# EXP-### — <title>

## Before running (fixed before any result is seen)
- Date / proposal version / approving gate entry:
- Question (one):
- Rubric row(s) served and report section:
- Hypothesis `[HYPOTHESIS]` and what would falsify it:
- Model(s) / detector(s) — one row each in results; exact existing-component/ensemble/intervention OFF/ON run IDs where relevant:
- Single change being tested (vs which unchanged baseline):
- Simple alternative that could explain the same gain (best component and simple fusion for an ensemble):
- Data: split manifest version; real parent IDs/counts and generated child counts per training / development / locked synthetic evaluation role; validation and retrospective real-report blocks:
- Evidence class: supplied real / assumed-normal / measurement corruption / hypothetical degradation; scenario lane A/B and card IDs if used:
- Synthetic role: stress-test only / training eligible / both / none; G4 approval path and parent splits:
- Synthetic-assisted training: yes/no; if yes, separate B_real_only / (B+C)_real_only / (B+C)_synthetic_assisted rows and state probability target:
- Inputs and exact feature formulas; minimum prefix; undefined-case handling:
- Decision prefix and checked prefixes; sequential policy:
- Threshold: source (normal validation), budget, search direction, tie rule, resolution:
- Probability layer (§E5): target, method, calibration data, prevalence:
- Metrics with unit, numerator, denominator; Track A false alarms/quality/abstention and Track B family × severity × prefix first-alarm rates with cell exposure if applicable:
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

## Prospective G4 comparison contract
- Scientific factor vs nuisance choices vs frozen variables:
- Fair tuning budget per detector; candidate count and hard CPU/stop cap:
- Common per-case output schema: `.claude/skills/kamp-evaluation/references/paired-comparison.md`; abstention/error encoding:
- Minimum worthwhile effect and control ceilings (numeric, justified before results):
- Grouping/weighting unit; parent-block sensitivity or uncertainty plan and limits:
- Necessary vs convenience pilot assumption; failed / inconclusive decision rule:
- Handoff path and exact approval/input/config hashes:
