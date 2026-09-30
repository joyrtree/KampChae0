---
description: Build the FP/FN/latency failure map of an exact model or ensemble run (rubric R3); optionally compare approved component runs on the same parent bursts.
argument-hint: EXP-### [vs EXP-### ...]
---

Target run: $ARGUMENTS

1. Confirm the run's result files exist and name the exact detector, config, prefix, and threshold.
2. Delegate to `failure-analyst`. It must not propose fixes. For an ensemble, pass exact approved component run IDs and require a paired component-versus-ensemble error/false-alarm table grouped by real parent and evidence class.
3. Check the map for exposure denominators, "one recording, k/n bursts", predeclared vs exploratory slices, and observation vs hypothesis.
4. Summarize in Korean: top FP cluster, top FN cluster, latency pattern, normal-change alarms, and ranked rival explanations. Suggest `/design ensemble` only after existing-model comparison; suggest `/design intervention` only after the ensemble's own run and failure map. Historical B-only work may still point to `/design pass2`.
5. Commit.
