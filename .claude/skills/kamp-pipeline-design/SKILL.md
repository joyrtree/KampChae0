---
name: kamp-pipeline-design
description: "KAMP creativity procedure via /design: historical pass1/pass2, plus ensemble mode after paired existing-model runs and intervention mode after an exact ensemble failure. Blind ideators diverge; Lead and critic independently score; approved experiment cards implement the result."
---

# KAMP Pipeline Design And Creativity Procedure

Rules this procedure applies: `rules/CREATIVITY.md` (K1–K13), `rules/EVALUATION.md` (E5, E6, E10), `COMPETITION.md`. This file says *how*; those files say *what is required*.

## Step 0 — Scope
One line: mode, rubric rows served, artifact, exclusions. Read `STATE.md` (days to freeze), `research/DECISIONS.md`. Historical Pass #2 reads model B's failure map; prospective ensemble reads paired existing-model runs, and intervention reads a tested exact ensemble failure map.

## Step 1 — Write the ideation brief
`research/ideation/brief_v#.md`, **without** naming prior example designs or earlier candidate notes:
- the competition rows and the central tension (K2);
- verified data facts and constraints (hard / soft / hidden, K3) from the data contract;
- Pass #2: model B's failure map summary; ensemble: paired existing-model error summary; intervention: exact ensemble residual failure and rival explanations. Supply only permitted development observations, with synthetic evidence class and unique-parent exposure; keep prior solutions and locked outcomes out of the brief;
- what an idea card must contain (`templates/IDEA_CARD.md`).

## Step 2 — Diverge (blind, parallel)
Launch 2–3 `ideator` agents **in parallel**, each with the brief path and a different lens pack:
- **Pack P (physics):** first principles, constraint manipulation, scale/abstraction ladder, simplification cascade.
- **Pack F (failure & tension):** failure analysis, tension hunting, inversion/negation, stakeholder rotation.
- **Pack X (cross-field):** structure-mapping analogy, bisociation matrix, problem reformulation, adjacent possible.
Pass #2 and each prospective mode may use two packs (F and one other). Do not show ideators each other's output or the Lead's preferred solution.
**Time-box:** with ≤ 5 days to the freeze date, use 2 ideators (packs P and F; X only if time allows), ≤ 4 cards each, and finish the whole pass (through the gate package) within half a working day.

## Step 3 — Share and cluster
Collect all cards unedited. Cluster by mechanism family (K4). Keep minority ideas. Only if the team asks, add a prior example (`research/HYPOTHESES.md` §B) as an ordinary card. Record accepted ideas in `research/HYPOTHESES.md` §A.

## Step 4 — Converge
1. Copy the K11 weights into the proposal **before** scoring.
2. Apply kill criteria; record every killed idea and the reason.
3. Score the survivors 0–5 per criterion. Ask `critic` to score the same list independently from the cards alone. Show both tables and the disagreements.
4. Name 2–3 approaches with trade-offs and recommend one (the team decides at the gate).

## Step 5 — Refine
For the recommended idea(s):
- two-sentence pitch and prior-winner shape check (K5);
- conclusion-first: the target result table and one hoped-for conclusion sentence;
- rival-explanation matrix with one discriminating check each (K7), date/acquisition confound first;
- riskiest assumption and a ≤ 1-day pilot (K12);
- literature/novelty search log if any novelty wording is planned (K13);
- responses to the three strongest objections.

## Step 6 — Build the proposal (`templates/PIPELINE_PROPOSAL.md`)
- **Pass #1:** A — simple baseline with a probability output; B — strong existing model family with a CPU reproduction path, reproduced unchanged first; C — one-spoon slot marked `[HYPOTHESIS]`, chosen from the Converge record and implemented only after Pass #2 confirms B's failure. Include the §E5 probability plan for every model, imbalance handling, decision prefix, budget, rubric map, and ESSENTIAL/RECOMMENDED/OPTIONAL experiments with dates; ESSENTIAL includes the Run-All skeleton by G3.
- **Historical Pass #2:** after B's failure map, register competing hypotheses and the smallest discriminating checks before choosing one intervention. Give C an insertion point, real-only OFF/ON matrix (§E10), simpler rival, non-target counter-test, absorption test if adaptive, and a riskiest-assumption pilot. Then ask `synthetic-data-engineer` to attach the required §S0 PLAN. This historical route remains readable but its five authorized real-only iterations are exhausted; do not restart it.
- **Ensemble (prospective):** require ≥2 exact, approved existing-model runs on permitted development parents. Show paired error-overlap/oracle bound, non-target and Track A controls, best component, simple averaging/fusion rival, budget allocation and latency. Propose a small bounded ensemble experiment, not a preselected architecture; if complementarity fails, record "do not fuse" (§K8).
- **Intervention (prospective):** require the exact tested ensemble and its failure map. Ideate against its residual failure, not against exposed real miss IDs. State mechanism, insertion point, rival explanation, same-ensemble OFF/ON and simple-fix comparison, generator-conditional target/counter/assumed-normal results, retrospective real check, probability meaning and feasibility. No synthetic-only gain establishes field value (K10).

## Step 7 — Critique and revision
1. `critic` reviews the proposal independently (Pass #2: `failure-analyst` confirms B's failure; prospective intervention: analyst confirms the exact ensemble failure). Lead and critic K11 raw score tables are written independently **before candidate outcomes**; never backfill historical attempts.
2. Answer each critique ID: ACCEPT / PARTIAL / REJECT, the premise it breaks, the exact change.
3. **Do not oscillate:** a critique changes the design only if it breaks a named premise, result, or feasibility constraint; otherwise it becomes a limitation sentence.
4. Save the new version (keep the old), then `/gate`.

## Prospective mode contract
For ensemble/intervention, load [prospective-design](references/prospective-design.md) before Step 1. It specifies isolated input packets, raw independent score sheets, assumption classification, bounded refinement and evidence handoffs. Preserve K11 weights; add confidence and premise reasoning without changing their weights. Do not reject a whole mechanism because one convenience estimator failed. Read source adoption/rejection rationale in `research/proposals/G4_HARNESS_CRITICAL_AMENDMENT_2026-09-30.md` when resolving a procedural conflict.
