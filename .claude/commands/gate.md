---
description: Prepare a gate package for the team and record their APPROVE / REVISE / BLOCK decision. Claude never approves on its own.
argument-hint: G# and the artifact to decide on
---

Gate and artifact: $ARGUMENTS

1. Fill `templates/GATE_PACKAGE.md` as `research/gates/G#_<date>.md`: what is decided, evidence (paths, tags), critic verdict and your responses, the compliance table from `COMPETITION.md` §5 with current status, days left to freeze, the next experiment(s) with success/rejection criteria, and the one result that would reverse this decision.
2. At G4, present distinct decisions: approve C as an experiment concept; approve or decline BUILD for each named Track A / Track B card and its use mode and split; authorize synthetic-assisted training separately, if proposed. State that no generator has been run. Show the team a short Korean summary and ask explicitly: APPROVE / REVISE / BLOCK (and any changes).
3. Wait for the answer. Do not continue the workflow on your own.
4. Record the decision verbatim in `research/DECISIONS.md` (append-only), mark protocol values FROZEN if this is G1, update `STATE.md`, and commit `G#: <decision>`.
