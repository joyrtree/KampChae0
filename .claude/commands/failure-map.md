---
description: G4 — build the FP/FN/latency failure map of one exact model's run (input for Creativity Pass #2 and rubric R3).
argument-hint: EXP-### of the model to analyze
---

Target run: $ARGUMENTS

1. Confirm the run's result files exist and name the exact detector, config, prefix, and threshold.
2. Delegate to `failure-analyst`. It must not propose fixes.
3. Check the map for exposure denominators, "one recording, k/n bursts", predeclared vs exploratory slices, and observation vs hypothesis.
4. Summarize in Korean: top FP cluster, top FN cluster, latency pattern, normal-change alarms, and the ranked hypotheses. Suggest `/design pass2`.
5. Commit.
