---
name: kamp-pipeline-design
description: "Procedure for KAMP pipeline design with creativity: Pass 1 reframes the problem and builds A/B/C candidates plus the R2 probability plan before the pipeline is frozen; Pass 2 designs one minimal intervention against a measured failure of model B. Both run Diverge (blind parallel ideators), Converge (predeclared scoring), Refine (pitch, rivals, pilot), then critique and a versioned revision. Use via /design."
---

# KAMP Pipeline Design And Creativity Procedure

Rules this procedure applies: `rules/CREATIVITY.md` (K1–K13), `rules/EVALUATION.md` (E5, E6, E10), `COMPETITION.md`. This file says *how*; those files say *what is required*.

## Step 0 — Scope (both passes)
One line: pass number, rubric rows served, artifact, exclusions. Read `STATE.md` (days to freeze), `research/DECISIONS.md`. Pass #2 also reads model B's failure map.

## Step 1 — Write the ideation brief
`research/ideation/brief_v#.md`, **without** naming prior example designs or earlier candidate notes:
- the competition rows and the central tension (K2);
- verified data facts and constraints (hard / soft / hidden, K3) from the data contract;
- Pass #2 only: model B's failure map summary (cases, slices with exposure, latency);
- what an idea card must contain (`templates/IDEA_CARD.md`).

## Step 2 — Diverge (blind, parallel)
Launch 2–3 `ideator` agents **in parallel**, each with the brief path and a different lens pack:
- **Pack P (physics):** first principles, constraint manipulation, scale/abstraction ladder, simplification cascade.
- **Pack F (failure & tension):** failure analysis, tension hunting, inversion/negation, stakeholder rotation.
- **Pack X (cross-field):** structure-mapping analogy, bisociation matrix, problem reformulation, adjacent possible.
Pass #2 may use two packs (F and one other). Do not show ideators each other's output.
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
- **Pass #2:** after B's failure map, register competing hypotheses and the smallest discriminating checks before choosing one intervention. Give C an insertion point, real-only OFF/ON matrix (§E10), simpler rival, non-target counter-test, absorption test if adaptive, and a riskiest-assumption pilot. Then ask `synthetic-data-engineer` to attach the required §S0 PLAN: model-independent Track A decision matrix (one family chosen) and Track B target/counter/assumed-normal cards. The cards test robustness and generator-conditional sensitivity; they cannot select or prove C by themselves. No BUILD before the G4 gate.

## Step 7 — Critique and revision
1. `critic` reviews the proposal (Pass #2: `failure-analyst` also confirms B fails in the named condition).
2. Answer each critique ID: ACCEPT / PARTIAL / REJECT, the premise it breaks, the exact change.
3. **Do not oscillate:** a critique changes the design only if it breaks a named premise, result, or feasibility constraint; otherwise it becomes a limitation sentence.
4. Save the new version (keep the old), then `/gate`.
