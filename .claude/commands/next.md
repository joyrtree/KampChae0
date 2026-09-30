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
   - G3 approved and G4 released by the team → `/failure-map` on model B, competing hypotheses and checks, `/design pass2` with synthetic PLAN cards per §S0, then G4 `/gate`. If G4 remains HELD in `STATE.md`, stop.
   - G4 approved → BUILD only the named scenario cards and use modes the team approved; audit generator provenance and leakage; run real-only B vs B+C at matched budget first, then approved Track A/Track B stress tests and optional separately approved synthetic-training ablation; `/critique` and G5 `/gate`
   - G5 decided → another G4/G5 loop only if the team explicitly authorizes it before the model freeze; otherwise reporter drafts + `/submit-check final`. After freeze, no new mechanism.
3. Execute those steps in order, following each command's file in `.claude/commands/`. Between steps, give the team a one-line Korean progress note.
4. **Stop at the next gate:** prepare the package with the `/gate` procedure and wait for APPROVE / REVISE / BLOCK. Never pass a gate on your own. Also stop early if a step fails, a sanity check (§E9) fires, or the plan no longer fits the calendar — report and propose options.
5. After the team's decision, record it, update `STATE.md`, commit, and end with: "다음 단계는 `/next`로 진행할 수 있어요."
