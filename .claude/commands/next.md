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
   - G3 approved and prospective G4-S active → reuse the completed B failure evidence; `/synthetic plan` and focused `/critique` on the cards, then `/gate G4-S`. Stop before BUILD. The historical `/design pass2` and its five real-only iterations are complete; do not rerun them.
   - G4-S card and initial EXP approvals recorded → `/synthetic build` for exactly those IDs/use modes/parent splits, independent critic audit; `/experiment` the approved existing-model comparison cards. Stop if controls, provenance, approval, or sanity checks fail.
   - Existing-model comparison complete → `/failure-map` on exact component runs, then `/design ensemble` and `/gate G4-M` for the concrete ensemble/rival EXP cards. After approval, `/experiment` those cards and `/failure-map` on the exact ensemble with paired component errors.
   - Ensemble failure documented → `/design intervention` with blind ideators and independent critic K11 scores, then `/gate G4-I` on OFF/ON, simple rival, and a conditional final-read EXP card with a predeclared selection/fallback rule. After approval, `/experiment` the development OFF/ON card and `/critique`; if its predeclared condition holds, freeze candidate configurations and `/experiment` the already-approved locked-synthetic and retrospective-real read, then `/critique` and `/gate G5` for final selection. Never choose a mechanism before its measured prerequisite or tune after the final read.
   - G5 decided → freeze the selected configuration or B fallback, then reporter drafts + `/submit-check final`. If no credible complementarity or ensemble failure survives, return a documented B/strongest-supported fallback gate instead of inventing an intervention. After the 2026-10-02 freeze, no new mechanism. Only an explicit team decision can authorize another bounded design loop.
3. Execute those steps in order, following each command's file in `.claude/commands/`. Between steps, give the team a one-line Korean progress note.
4. **Stop at the next gate:** prepare the package with the `/gate` procedure and wait for APPROVE / REVISE / BLOCK. Never pass a gate on your own. Also stop early if a step fails, a sanity check (§E9) fires, or the plan no longer fits the calendar — report and propose options.
5. After the team's decision, record it, update `STATE.md`, commit, and end with: "다음 단계는 `/next`로 진행할 수 있어요."

## Artifact-driven resume
Before dispatch, read the latest `research/g4/handoffs/` index using `templates/G4_HANDOFF.md`. Check input/config/card hashes, exact approval scope, required output files and review target version. A STATE heading, old review or chat assertion cannot satisfy a prerequisite. If inputs changed, invalidate only dependent outputs and return to their owner; do not rerun completed historical G4. For a failed step, record BLOCKED and its smallest correction, with the approved CPU/EXP cap. Follow one focused correction pass per package; additional research needs a bounded team decision. No loop-until-dry.
Commands select owners/stages; skills own methods; cards own architectures and numerical criteria. Use supported agent delegation only, without assuming external Workflow APIs or model tiers.
