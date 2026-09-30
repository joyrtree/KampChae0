# G4 Team Directive — Revised Decision and Bounded Design Iterations

**Project:** KAMP 2026, `joyrtree/KampChae0`, branch `kampye`  
**Starting point:** G4 gate package at commit `d14ed6b` (`research/gates/G4_2026-09-30.md`)  
**Decision date:** September 30, 2026  
**Model freeze:** October 2, 2026

## Authority and scope

This team decision **supersedes the earlier suggestion to allow only one half-day G4 loop**. Keep G4 open for **up to five additional bounded design iterations after the completed H1–H3 / C-UNION assessment**. This is a ceiling, not a quota. Do not run five experiments merely to fill the allowance. The purpose is to assess distinct, testable ways to address measured limitations of backbone B before the model freeze, while retaining B as the submission fallback.

The prior G3 APPROVE, ratified N→2 threshold sequence, RA-06 ownership, corrected R2c rationale, and B backbone decision remain in force. Do not reopen or rerun G3. The existing first G4 verdict also remains valid: H1–H3 did not support C-UNION, C=EMPTY under the registered first-round selection rule, and no ensemble/R5 contribution has been established. Further G4 design work may propose a different C; it must not retroactively relabel the first-round result.

Read the current `STATE.md`, `research/DECISIONS.md`, `research/gates/G4_2026-09-30.md`, the G4 failure map and diagnostic results, `research/proposals/PIPELINE_v4.md`, `research/reviews/G4_critique.md`, `rules/CREATIVITY.md`, `rules/EVALUATION.md` §E3, `rules/SYNTHETIC.md` §S0, and the applicable `/failure-map` and `/design pass2` commands and skills. Use the repository's current versions as the operational source of truth. Record this authorization in `research/DECISIONS.md` and `STATE.md`; align any conflicting one-loop wording in `CLAUDE.md` without weakening the evidence rules.

## D1 — REVISE: keep G4 open for bounded exploration

Use the measured B failure map as the starting point. For each remaining iteration, make a short, reviewable record of:

1. The specific measured B failure or limitation being addressed, and whether its evidence is developmental, exploratory, or already consumed report/test evidence.
2. One **distinct mechanism** that could address it, plus a simple rival or no-change explanation. Do not count small variants of C-UNION as separate ideas.
3. The smallest falsifying check, its read rule, and the outcome that would kill the idea. Reuse G3/G4 evidence first. Register any genuinely necessary new **G4 diagnostic** and read rule before running it. Avoid a new check when the existing record already decides the issue.
4. A KEEP/KILL decision, including matched normal false-alarm cost, any lost abnormal detections, first-alarm timing, and added complexity. An idea that merely moves along the false-alarm frontier is not a demonstrated improvement.

Use `/design pass2` and `rules/CREATIVITY.md` to seek genuinely different, mechanism-based ideas. Brief blind ideation inputs may broaden candidate mechanisms, but they must not see exposed abnormal outcomes before stating their ideas. Do not repeatedly tune against exposed FN IDs **3, 8, and 18**; any improvement directed at those IDs is **in-sample exploration**. Do not claim developmental evidence for R_LOW, treat the consumed report/test blocks as fresh validation, or use synthetic outcomes to select C. Preserve the date/acquisition confounding and single-record limitation of the 21 abnormal bursts.

For any surviving minimal C, specify a simple alternative and a prospective, matched-budget G5 real-only OFF/ON validation plan. Compare against B at comparable normal false-alarm rates, including within-day forward and backward behavior, abnormal detection losses, first-alarm timing, and implementation cost. State in advance what would reject C and keep B. A new label such as “ensemble,” “calibration,” or “creativity” is not R5 evidence by itself.

**Stop early** if no remaining idea has a distinct testable premise, if the necessary check would rely on consumed evidence as though it were fresh, or if continuing would jeopardize the October 2 freeze and submission work. At five additional iterations, stop even if no C survives. If no supported hypothesis and credible minimal C emerge, close G4 with **C=EMPTY, B retained**, no further search, and an explicit R5 risk statement. Do not implement C or run G5 under this directive.

Consolidate the surviving proposal, killed alternatives, evidence status, and remaining uncertainty in one revised G4 gate package. Obtain one **focused critic review of the revised G4 proposal**. Address only specific criticisms that could change the decision; do not re-audit approved G3 or expand into an unbounded experiment loop. Return the package for my **APPROVE / REVISE / BLOCK** decision before C implementation or any G5 experiment.

## D2 — DECLINE EXP-012

Do not run EXP-012 simply to document the already decided C-UNION failure. DX-1 has already exposed the decisive matched-budget concern. Preserve the existing negative finding and the G4 critic's withdrawal of the ensemble R5 claim.

## D3a — Track A SC-A01: approve its limited purpose, defer BUILD

I accept SC-A01 as a **B-only, validation 352–471, stress-test** proposal, with no use for training or C selection. Prioritize the bounded D1 design work first. This directive does **not** authorize running the generator or BUILDing SC-A01 now; present its exact run scope and timing at the revised G4 gate for an execution decision. Before that gate, correct the SC-A01 q99 wording: adding a q99-sized perturbation to the original step does not guarantee that exactly 1% of unperturbed normal steps reach the resulting jump. If later approved for BUILD, keep its results separate from measured fault detection and R5 evidence.

## D3b — Track B: PLAN accepted, BUILD deferred

Retain SC-B01/B02/B03 as minimal **PLAN** cards for the selected fault-logic hypothesis: target, counter-scenario, and assumed-normal control. Keep severity independent of alarm prefix. They describe controlled hypothetical departures, not measured fault progression or real-world early detection. Do not BUILD Track B data before the freeze under this directive, and do not use the cards to overturn the measured C=EMPTY verdict.

## D4 — No synthetic-assisted training

Do not generate synthetic training examples, fit or tune B/C on synthetic outcomes, or run synthetic-assisted training. No such training plan is approved at this gate.

## D5 — Exploratory read rules only

Accept the card-author thresholds (a difference of at least 6 among 116, a 2× budget ceiling with a minimum of 1, and an indeterminate result when fewer than 20 retained samples remain) only as **predeclared exploratory reading rules**. They are not statistical guarantees or operational field limits. Report denominators, directions, and any indeterminate cases plainly; do not shift thresholds after seeing outcomes.

## Narrow document corrections and delivery

- In `PIPELINE_v4.md` §7, align the comparator wording with the critic response: compare C only to B ladder points whose within-day false-alarm rate is **at least** C's, rather than saying “every B ladder rung.” State that DX-1 has **already established** the relevant rejection condition, rather than predicting an undecided EXP-012 outcome.
- Correct SC-A01's q99 sentence as described above without inventing replacement numbers.
- Keep `test_predictions.csv`, A005 probability blanks, README, ZIP, and report tasks visible on the submission schedule; they are not new blockers to G4 design. Reserve time to finish them before submission.
- Commit and push the smallest coherent updated G4 package to `kampye`. In the handoff, give the new commit, iteration ledger, surviving or empty C decision, critic disposition, freeze risk, and the exact next decision requested. **Stop at the revised G4 gate.** Do not implement C, run G5, or BUILD any synthetic data on this authorization alone.
