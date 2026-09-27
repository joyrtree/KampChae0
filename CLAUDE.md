# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

## 5. KAMP Research Creativity Protocol

This project must not treat "using a more complex model" as research novelty.

The primary source of novelty must be:
DATA OBSERVATION
→ HYPOTHESIS
→ FALSIFIABLE EXPERIMENT
→ RESULT
→ ERROR ANALYSIS
→ INDUSTRIAL INTERPRETATION.

### Before proposing a new method

For every new idea, provide:

1. Observed phenomenon in the actual dataset
2. Why the existing KAMP pipeline may fail to represent it
3. A falsifiable hypothesis
4. The minimum experiment required to test it
5. A negative control
6. An ablation experiment
7. Possible data leakage
8. What result would DISPROVE the hypothesis

Do not implement an idea merely because it sounds novel.

### Search for hidden structure

Actively investigate:

- signed sensor information
- relationships between sensors
- lagged relationships between sensors
- temporal consistency
- autocorrelation
- burst boundaries
- start/middle/end-of-burst behavior
- normal operating regimes
- false-positive clusters
- false-negative clusters
- threshold sensitivity
- anomaly-score persistence

### Relationship-first analysis

Do not analyze each sensor independently only.

Investigate whether normal operation is characterized by
stable relationships among AI0_Vibration, AI1_Vibration and AI2_Current.

Test whether anomalies correspond to a breakdown of those relationships.

Candidate experiments include:

- signed correlation
- rolling correlation
- cross-correlation with small lags
- covariance
- RMS ratios
- sensor-to-sensor prediction residuals
- vibration-current interaction features

### Negative-control experiments

Whenever a relationship is claimed to matter, attempt to destroy
that information intentionally.

Examples:

- shuffle time order
- shuffle sensor pairing across bursts
- replace signed signals with absolute values
- connect bursts across temporal gaps

If the claimed information is meaningful, destroying it should
measurably affect the relevant results.

### Error forensics

Never stop at F1 score.

For every model, identify FP and FN cases and search for recurring
conditions.

Compare:

- burst position
- amplitude
- RMS
- STD
- sensor relationship
- temporal consistency
- anomaly score
- distance from threshold

Try to convert error patterns into the next research hypothesis.

### Simplicity rule

Prefer a simple model that reveals a new property of the data
over a complicated model that only improves the score.

Novelty should come from understanding the manufacturing data,
not from model-name complexity.
