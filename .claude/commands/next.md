---
description: Advance the KAMP project to the next gate automatically — read STATE.md and the decision log, run the next step(s) of the workflow, and stop at the next /gate for the team's decision.
argument-hint: [optional extra instruction, e.g. "until G3" or a focus]
---

Extra instruction from the team: $ARGUMENTS

1. Read `STATE.md`, the last entries of `research/DECISIONS.md`, and `CLAUDE.md` §4. If the calendar has `<FILL>` values or raw files are empty placeholders, stop and say what is missing.
2. Determine the current gate and the next step in the workflow:
   - no data contract → `/data-contract` procedure
   - G1 approved, no approved pipeline → `/design pass1`
   - G2 approved → write experiment cards for the approved ESSENTIAL experiments, then `/experiment` each, then `/critique`, then `/submit-check skeleton`
   - G3 approved → `/failure-map` on model B, then `/design pass2`
   - G4 approved → `/experiment` the intervention and its ablations, then `/critique`
   - G5 decided, before freeze date → loop back to `/failure-map` + `/design pass2` if time allows; after freeze date → reporter drafts + `/submit-check final`
3. Execute those steps in order, following each command's file in `.claude/commands/`. Between steps, give the team a one-line Korean progress note.
4. **Stop at the next gate:** prepare the package with the `/gate` procedure and wait for APPROVE / REVISE / BLOCK. Never pass a gate on your own. Also stop early if a step fails, a sanity check (§E9) fires, or the plan no longer fits the calendar — report and propose options.
5. After the team's decision, record it, update `STATE.md`, commit, and end with: "다음 단계는 `/next`로 진행할 수 있어요."
