---
description: Run one team-approved experiment card (baseline, comparison, module, or ablation) under the frozen protocol and record the results.
argument-hint: EXP-### (must be approved in research/DECISIONS.md)
---

Experiment: $ARGUMENTS

1. Confirm the card exists in `research/experiments/$ARGUMENTS/card.md` and that `research/DECISIONS.md` approves it. If not, stop.
2. Confirm success and rejection criteria are written in the card before running.
3. Delegate implementation and execution to `model-engineer` (and `synthetic-data-engineer` BUILD only if the card includes approved scenarios).
4. When results exist, run the sanity checks in `rules/EVALUATION.md` §E9 yourself on the result files.
5. Update the card's result and decision sections (KEEP / REJECT / REVISE / NEED MORE EVIDENCE — as a recommendation), update `STATE.md`, and commit `EXP-###: <one-line result>`.
6. Report to the team in Korean: what ran, the one-row-per-detector table, the comparison against the pre-written criteria, and the suggested next command (`/critique`, `/failure-map`).

7. For prospective G4, require the approved card's exact version, tuning budget, output contract and input hashes. Return canonical per-case outputs and `templates/G4_HANDOFF.md`; do not reuse an old approval/review after a material card/config change. Paired analysis must not silently intersect away missing cases.

8. Before implementing a paper-based method, follow `kamp-reproducibility/references/paper-code.md`: inspect and pin official code, directly exercise reused symbols, record changes and derivative/adapter checks. If only a proxy was run, name it accordingly and keep its verdict separate. Current user-authorized G4/G5 scope is `research/g4/EXECUTION_SCOPE_2026-10-01.md`; authorization is not a scientific acceptance verdict.
