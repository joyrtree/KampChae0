# Governance note for a later `/retro` — do not apply until the team approves

Opened 2026-09-28 by the lead, under the team's FINAL REVISE §12. **This is a note, not a rule change.**
`rules/*.md` and `.claude/skills/` are untouched. `/retro` exists precisely so a lesson lands in
`LESSONS.md` and in exactly one rule, and that step needs the team.

## Lesson 1 — G2's "C slot" wording invited a false "done" state

**What the harness says.** `rules/CREATIVITY.md` §K1 and `.claude/skills/kamp-pipeline-design/SKILL.md`
describe Pass #1 as fixing "**A/B/C** plus the R2 probability plan", with §K1 also saying no final novel
mechanism is selected at that pass. `CLAUDE.md` §4's gate table says G2 is done when there is an
"A/B/C proposal with probability plan and rubric mapping".

**What happened.** The proposal duly produced a "C slot" with a named front-runner. Because the slot looked
filled, the front-runner accumulated privileged status — it was carried in `STATE.md`, it shaped EXP-002's
existence, and it survived as "the C candidate" well after its premise had been contradicted. It took an
explicit team instruction (FINAL REVISE §14) to reset the slot to genuinely empty.

**Proposed wording change, for the team to accept or reject at a `/retro`:**
> G2 freezes **A and B** and the probability plan, and **reserves** the C slot — registering a *shortlist of
> competing hypotheses*, never a front-runner. The intervention C is selected at **G4 only**, after B's
> measured failure map, by: measured failure → competing hypotheses → discriminating check → supported
> hypothesis → C design.

One rule owns it (`rules/CREATIVITY.md` §K1); `CLAUDE.md` §4's gate table row for G2 would follow.

## Lesson 2 — the project had the right rule and broke it anyway

`rules/CLAIMS.md` §C1 and `LESSONS.md` already forbid the "blind / untouched / independent holdout"
vocabulary that the holdout audit found in 9 places. The failure was not a missing rule; it was that
**nothing forced an evidence-status label onto a number at the moment it was produced**.

**Proposed change:** every results table carries an `evidence_status` column
(`selection/development` | `retrospective/report` | `untouched`) as a *required* field, and a reviewer's
first check is that no row claims `untouched` without a chronology that supports it. EXP-011 and the
threshold-order audit already do this voluntarily; the proposal is to make it structural, in
`rules/EVALUATION.md` §E7 (table rules), which already owns "one row = one detector" discipline.

## Lesson 3 — a diagnostic prototype needs the same chronology discipline as an experiment

The G2 critic prototype was legitimate work that produced a genuinely useful finding. The problem is that it
**read the nominal test block**, changed design, and left **no surviving code** — the pivot rests on an
unreproducible measurement, and the reads were not labelled as consumption at the time.

**Proposed change:** a reviewer prototype that touches any block outside train/validation must (a) declare
the blocks it read before running, (b) be committed or archived so it is reproducible, and (c) register the
read in `research/DECISIONS.md` at the time. Candidate owner: `rules/EVALUATION.md` §E3's "test data never
changes a threshold", extended to "…and a read of test/report data is recorded when it happens".

---

**Nothing above is applied.** Ask for a `/retro` when the team wants these turned into a lesson plus one
rule change each.
