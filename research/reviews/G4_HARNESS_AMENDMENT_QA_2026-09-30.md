# G4 harness amendment QA — 2026-09-30

Scope: static wiring and deterministic paired-error contract. This is not an independent scientific review, actual Claude routing test or model-performance experiment.

## Executed checks
- `python -m py_compile review-staging/scripts/g4_paired_errors.py`: PASS.
- `python -m unittest discover -s review-staging/scripts -p 'test_g4_paired_errors.py' -v`: 7/7 PASS.
  - Unequal sibling counts retain equal-parent weights.
  - Complementary errors yield diagnostic oracle headroom without implying deployable fusion.
  - Missing cases, mismatched labels, duplicate rows, unmatched budgets and cross-role parents rejected.
- Static local checks: skill frontmatter name/description, three directly linked reference files, ideator Write permission/template access, handoff/script paths and design/failure-map procedure links: PASS after correcting failure-map's explicit skill path.

Re-run in repository: `python -m unittest discover -s scripts -p 'test_g4_paired_errors.py' -v`.

## Limits and remaining execution evidence
No competition raw/generated data loaded, no scenario BUILD, no model trained, no EXP run and no G5 decision.
Fresh-session /next routing, genuine independent assessor access records, generator audit and actual matched-budget model comparisons must be observed during authorized G4 execution. Instruction contracts are not runtime access enforcement.
The paired helper validates alignment and computes descriptive binary-error cells. It does not verify threshold eligibility, achieved alarm ceilings, probability calibration, claims, permissions or causal validity; the named skills/critic retain those checks.
