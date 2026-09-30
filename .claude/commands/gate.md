---
description: Prepare a gate package for the team and record their APPROVE / REVISE / BLOCK decision. Claude never approves on its own.
argument-hint: G# and the artifact to decide on
---

Gate and artifact: $ARGUMENTS

1. Fill `templates/GATE_PACKAGE.md` as `research/gates/G#_<date>.md`: what is decided, evidence (paths, tags), critic verdict and your responses, the compliance table from `COMPETITION.md` §5 with current status, days left to freeze, the next experiment(s) with success/rejection criteria, and the one result that would reverse this decision.
2. Under the prospective route, G4-S presents one concrete batch: each named Track A/B card, use mode, real-parent source and role split, critic audit, and bounded initial existing-model EXP IDs. Approval of PLAN alone is not BUILD approval; state whether generation has run. G4-M later decides ensemble/rival EXP cards from measured component errors; G4-I later decides intervention OFF/ON/rival EXP cards from an exact ensemble failure, plus a **conditional** locked-synthetic/retrospective-real read card and selection/fallback rule fixed before outcomes. Keep the historical G4 C gate record intact. Synthetic-assisted training requires an explicit card/use-mode and EXP approval, never inference from a general strategy decision. Show the team a short Korean summary and ask APPROVE / REVISE / BLOCK.
3. Wait for the answer. Do not continue the workflow on your own.
4. Record the decision verbatim in `research/DECISIONS.md` (append-only), mark protocol values FROZEN if this is G1, update `STATE.md`, and commit `G#: <decision>`.

5. For prospective G4, attach the handoff index and compare versions/hashes across approval, cards, outputs and review. Design gates show both independent raw K11 sheets and disagreements; result gates show paired fixes/regressions, achieved normal budgets, simple rival and controls. Distinguish auditable construction from a defensible scientific claim. No majority vote or source popularity establishes performance.
