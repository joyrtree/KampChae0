---
name: kamp-evaluation
description: Procedure for computing KAMP comparisons, thresholds, probability layers, latency, condition slices, ablations, and failure root-cause analysis under the frozen protocol in rules/EVALUATION.md. Use when running or analyzing any model result.
---

# KAMP Evaluation Procedure

All numbers and definitions come from `rules/EVALUATION.md`. This file is the order of operations.

## A. Before computing
1. Confirm the protocol values used are FROZEN (§E0); note their date.
2. Load the split manifest; assert that no test burst is used for fitting, thresholds, or calibration. For approved synthetic development, also check real-parent training/development/locked-evaluation roles, sibling/donor isolation and scenario metadata exclusion (§S2/§S6).
3. Confirm each feature is computable at each prefix and how undefined cases are handled (§E1, DATA §D6).

## B. Per model
1. Fit on train (normal-only or labelled per the card).
2. Score all bursts at every checked prefix length.
3. Threshold on normal validation bursts for the full sequential policy (§E3); record direction, tie rule, resolution.
4. Probability layer (§E5): `predict_proba` or Platt on the selection blocks; Brier and reliability table with counts.
5. On a frozen candidate, read the test/report blocks under their **already-consumed retrospective** status: burst-level F1 with TP/FP/FN/TN at the decision prefix; latency per abnormal burst; alarms/exposure per condition slice (§E11); secondary window-level metrics labelled as such. Never claim this is a newly blind test.
6. Seeds ≥3 for stochastic models; report mean ± sd.
7. Sanity checks (§E9) before writing any interpretation.

## C. Comparison and ablation
1. One results table, one row per detector (§E7), all at the same budget and decision prefix.
2. OFF/ON rows for each component; unchanged baseline; simple alternative; target and non-target tests (§E10).
3. List bursts newly fixed and newly broken versus the baseline. For ensembles, align exact component and fusion runs by real parent, prefix and budget; give overlap/double-fault and oracle counts, best single component, simple fusion rival, and intervention OFF/ON. Keep real, Track A and Track B in separate tables, with unique-parent and child denominators for synthetic cells.
4. Selection rationale for R2: probability quality, F1, latency, normal-change false alarms, complexity — in that written order of trade-offs, decided by the team at a gate.

## D. Failure root cause (failure-analyst)
For each FP, FN, late, or unstable alarm: name the exact detector/ensemble and policy → reproduce → localize burst/prefix/channel → compare nearest correct case → list competing causes → smallest discriminating check → rank by evidence → hand unresolved mechanisms to `/design ensemble` or `/design intervention` only when their prerequisites exist. Mark synthetic findings generator-conditional and real-report findings retrospective. Mark post-hoc slices exploratory; keep physical causes as hypotheses.

## E. Output files
`research/experiments/EXP-###/results.csv`, `reliability.csv`, `latency.csv`, `slices.csv`, figures in `figures/`, and a note with evidence tags and limitations.

## F. Common detector outputs and paired diagnostics
For multi-model / ensemble / OFF-ON work, load [paired-comparison](references/paired-comparison.md) before implementation or analysis. Emit its common predictions schema; run the shared paired-error helper instead of improvising an oracle calculation. Return aligned cases, both raw child and equal-parent cell counts, fixes/regressions, achieved normal-policy rates, exact config hashes and the handoff index. An oracle or disagreement score is a diagnostic, not an ensemble result.
