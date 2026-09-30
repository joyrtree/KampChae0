---
description: G2/G4 — creativity-driven pipeline design. "pass1" builds A/B/C candidates and the R2 probability plan; "pass2" designs one intervention against model B's measured failure. Blind parallel ideators diverge, the lead converges with predeclared scoring.
argument-hint: pass1 | pass2 [extra instruction]
---

Mode and instruction: $ARGUMENTS

1. Check preconditions. pass1 needs a FROZEN protocol (G1). pass2 needs a failure map of model B (G4). If missing, stop and say which command comes first.
2. Follow `.claude/skills/kamp-pipeline-design/SKILL.md` for the chosen pass, applying `rules/CREATIVITY.md`:
   brief (no prior examples) → 2–3 `ideator` agents in parallel with different lens packs → cluster → predeclared scoring by lead and `critic` → refine (pitch, rivals, ≤1-day pilot).
3. Save the proposal as `research/proposals/PIPELINE_v#.md` from `templates/PIPELINE_PROPOSAL.md` (never overwrite older versions).
4. For pass2, attach the Track A and Track B PLAN cards required by `rules/SYNTHETIC.md` §S0 through `synthetic-data-engineer` before the G4 gate; no CSV generation. Get an independent review from `critic` (pass2: also `failure-analyst` on whether B really fails there). Respond to each material critique ID and save the revised version.
5. At pass2 review only the G4 proposal and its named premises; do not re-audit approved G3 or generate a new G3 EXP. Run `/gate` with the revised proposal. Do not implement anything until the team approves.
