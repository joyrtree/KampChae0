# rules/CREATIVITY.md — Pipeline Design, Creativity, One-Spoon, Fusion

Owner of: how research ideas and pipelines are generated, filtered, and chosen. Procedure: `.claude/skills/kamp-pipeline-design/SKILL.md` (run through `/design`). Blind idea generation: `.claude/agents/ideator.md`.

Creativity here does not mean "use a newer model". It means: **an evidence-backed, testable, minimal mechanism that exploits a structure the baseline overlooks and improves early detection or error behavior** — stated in the judges' R5 vocabulary and defensible against rival explanations.

Pipeline design touches R2 (40), R3 (15), and R5 (10). Creativity serves those rows; it never displaces R2.

## K1. Historical passes and prospective G4 modes — Diverge → Converge → Refine
- **Pass #1 (G2, before the pipeline is frozen):** reframe the problem, generate structurally different pipeline candidates, and fix A/B/C plus the R2 probability plan. No final novel mechanism is selected.
- **Pass #2 (historical G4, after B's failure map):** one minimal intervention against the measured failure of exact model B. Its authorized five additional real-only iterations are complete; do not backfill or restart them.
- **Ensemble (prospective G4):** after approved existing-model comparisons, seek error complementarity at the same alarm budget and test against the best component and simple fusion.
- **Intervention (prospective G4):** only after an exact ensemble has been run and its remaining failure measured, propose our own minimal mechanism and an OFF/ON comparison against that unchanged ensemble.
- Each design round: **Diverge** (independent generation, K4) → **Converge** (prospective independent Lead/critic scoring and kill criteria, K11) → **Refine** (pitch, rivals, pilot, experiments, K5/K7/K12).

## K2. Two core questions
1. **First broken structure:** what becomes abnormal first, before the anomaly is obvious? Search single-channel dynamics; upper/lower vibration relation; current–vibration coupling; periodicity, apparent frequency, phase; residual structure; predictability; operating-regime consistency; uncertainty; short-vs-long timescale agreement. If no precursor is observed, the claim stays `[HYPOTHESIS]`.
2. **Central tension:** the task wants *earlier* detection *and* *fewer* normal-change false alarms, which usually trade off. Ideas that resolve the tension ("how do we get both?") rank above ideas that move along it (e.g. merely lowering a threshold).

## K3. Lenses (each Diverge round uses at least four; each lens must yield a concrete candidate or an explicit "nothing here")
| Lens | Question for KAMP |
|---|---|
| Problem reformulation | Change the objective, unit, timescale, or formalism: normal-only detection / supervised burst probability / change-point in the prefix / cross-channel consistency / condition-aware residual / sequential decision. |
| First principles | What is physically measured; what changes current; what changes vibration; which healthy relations must stay stable? Prefer forms that extrapolate outside the training range (power laws), not trees. |
| Constraint manipulation | Classify constraints as hard (10 Hz sampling, one abnormal recording, no process variables), soft (window-based modeling, one global threshold, one model for all channels), hidden (implicit assumptions). Relax or invert soft/hidden ones; turn hard ones into assets (e.g. "one anomaly only" → parameter-free, normal-only modules). |
| Inversion / negation | Negate core assumptions: magnitude is the main signal; noise should be removed; every channel should be modeled the same way; more sensors help; longer windows are better. What would we build if each were false? |
| Tension hunting (Janusian) | Hold "earlier" and "fewer false alarms" together; also sensitivity vs stability, flexibility vs short-window overfitting, adaptation vs anomaly absorption. Look for a mechanism that dissolves the conflict. |
| Failure analysis | Where does the accepted method break (short prefixes, low-amplitude regime, frequency drift, vibration-only change)? Pass #2 uses the measured failure map. |
| Structure-mapping analogy | Strip domain words, find a distant field with the same causal structure (power-grid frequency tracking, speech pitch tracking, radar CFAR, control-chart run rules), transfer the mechanism with a testable prediction. Reject surface metaphors. |
| Bisociation matrix | Cross data primitives taken from the data contract (e.g. channel periodicity, cross-channel scaling, burst prefixes, operating regimes) with borrowed mechanisms (gating, conditioning, calibration, abstention, sequential tests, physics heads). Keep cells that yield a non-trivial, testable question. |
| Scale / abstraction ladder | Sample → prefix → several prefixes → burst → across regimes; and up (general principle) / down (extreme constraint, e.g. n = 3). Which signal exists at which scale and what latency does it cost? |
| Adjacent possible | What became feasible recently (zero-shot time-series foundation models, cheap CPU fitting)? Is an old rejected approach viable under our constraints? |
| Stakeholder rotation | Operator (false-alarm cost), maintenance engineer (which channel to inspect), sensor/data engineer (measurement faults), judge (R2/R5 wording), adversary (the critic). Each view may reveal a requirement or a use. |
| Simplification cascade | After a complex idea, remove parts (physical residual instead of subnetwork; conditional threshold instead of second model). Prefer the simpler one if it keeps the behavior. |

## K4. Independent generation and diversity (anchoring control)
- **Blind first:** Diverge runs in 2–3 parallel `ideator` agents that receive only the ideation brief (competition, verified data facts, failure map, constraints) — **not** prior example designs, earlier candidate notes, or each other's output. Each ideator gets a different lens pack.
- **Share without evaluation**, then **cluster by mechanism** (not wording). Count reconstruction variants (AE/VAE/LSTM-AE and similar) as one family unless the mechanism differs.
- **Optionally** the team adds prior examples (`research/HYPOTHESES.md` §B) as ordinary candidates in the same registry; they get no bonus and no obligation to be tested.
- Registry columns: idea | mechanism family | new information used | expected early signal | K2 tension effect | R5 category | main risk | source (ideator / prior example) | kept / killed (why).
- Agreement among ideators is not evidence; it may be shared priors. Preserve minority ideas with their reasons until scoring.

## K5. One-spoon conditions and the pitch
All three are required:
1. Rooted in an observation from **this** dataset, with its evidence class explicit: supplied real retrospective or parent-separated synthetic development; generator-conditional observations alone do not establish a field mechanism.
2. Shaped as a module at an exact insertion point in an existing model or decision layer.
3. Contribution measured by OFF/ON under the frozen protocol (`rules/EVALUATION.md` §E10).

**Two-sentence pitch (explain-it test):** "Existing [model] struggles with [observed failure on this data] because [structural reason]. We [module] at [insertion point], which works because [insight], shown by [ablation]." If it cannot be written, the idea is not ready. The pitch becomes the R5 chapter's opening.

**Shape check** against prior winners (`references/PRIOR_WINNERS.md`): the pitch should pair with theirs as one question — e.g. CATCH-RG asked "Should every sensor be trusted equally?"; state our own one-question counterpart. The most unusual fact in **our** data contract is a strong starting point for a one-spoon.

**Conclusion-first:** before building, draft the result table and the one conclusion sentence we hope to report. If that sentence would not interest a judge even if true, drop the idea.

## K6. Map every differentiation to the R5 categories
R5 names imbalance learning, ensembles, uncertainty estimation, probability calibration, manufacturing-knowledge integration (examples, not exhaustive). Each claim states its category and **how it differs from the standard version of that technique** (what the standard does, what we changed, why this data needs it, the ablation that shows it).

**Report structure for R5:** one headline differentiator (the one-spoon, K5) plus at most two supporting differentiators, each with its own OFF/ON evidence. More claims dilute the story.

| Category | Standard version | What makes a KAMP version more than standard | Evidence that makes it count |
|---|---|---|---|
| Manufacturing-knowledge integration | Generic physics features or domain labels | A structure measured in our data contract built into a model (e.g. a physical constraint or residual at a specific insertion point) | OFF/ON vs the plain backbone at matched budget; rival matrix (K7) |
| Ensemble | Average or stack several models | Combining models or channel-specific detectors whose **errors differ** (K8 complementarity check), with an explicit alarm-budget allocation | Beats the best single model and simple averaging at the same budget; error-overlap table |
| Probability calibration | Platt/isotonic on a score | Burst-level probability with a stated target, prevalence reporting, and short-prefix reliability (§E5) | Brier and reliability table with counts, before vs after; also secures R2 |
| Uncertainty estimation | Predictive variance or conformal p-values | Abstain / "need more samples" when the prefix is too short or the regime was unseen; seed-ensemble spread | Fewer false alarms at equal recall, with abstentions kept in the denominator; no "guarantee" wording (§C5) |
| Imbalance learning | Class weights, SMOTE | Class weighting on burst-level labels with probability correction for the weighting | Effect on F1 **and** calibration shown together |

Prefer supporting differentiators that also secure R2 (calibration, imbalance handling).

## K7. Novelty test and rival explanations
Answer before prototyping: 1. observed failure targeted; 2. which model fails there; 3. structural reason; 4. previously unused information; 5. why it could appear earlier; 6. smallest intervention; 7. exact insertion point; 8. what would falsify it; 9. which ablation shows the contribution; 10. could threshold tuning or a simpler change explain the gain (if yes, not yet differentiated); 11. false alarms kept acceptable; 12. plausible field interpretation; 13. R5 category and report section.

**Rival-explanation matrix (required for the chosen idea).** For the signal the idea exploits, list rivals from different classes and one discriminating check each:

| Rival class | KAMP example | Discriminating check |
|---|---|---|
| Date / acquisition confound | Normal (07-12) and abnormal (07-17) differ in date and possibly acquisition settings, not only fault state | Does the signal also separate early vs late normal bursts, or shift with time within the normal day? Report it as a limitation if untestable. |
| Measurement / processing artifact | Aliasing, resampling seams, gap handling, prefix-length effects | Recompute with alternative preprocessing; check at several prefix lengths |
| Operating-condition confound | Low amplitude/load regime changes the feature | Compare within amplitude strata with exposure |
| Short-sample statistics | Formula variance at n = 3–5 | Null distribution on normal bursts of the same length |
| Competing mechanism | A simpler feature carries the same information | Give the simple feature to the baseline |
| Chance | One abnormal recording | Report k/n; no generalization claim |

## K8. Fusion
Fusion is justified only by complementary information or complementary failure modes. Every branch states input, targeted failure, unique contribution, latency, fusion point, and removal ablation. Compare against the strongest single branch and simple score averaging at the same budget. Weights/gates are fit on allowed training/validation data only. A gate must not suppress real channel-specific evidence (test vibration-only change). "Do not fuse" is a valid outcome.

**Complementarity check before any ensemble or fusion** (on permitted selection blocks, never locked evaluation): a paired 2×2 table of which bursts each model catches or falsely alarms; the overlap of errors; and the "oracle" bound (best possible if we always picked the right model per parent). For synthetic-first development, count unique real parents, separate target/counter/assumed-normal families, and label the finding generator-conditional. The supplied abnormal recording has already been consumed and may be shown only as retrospective context, not fresh selection evidence. If errors largely coincide or the oracle barely beats the best single model, do not ensemble.

## K9. Prior examples are not the plan
Designs from earlier sessions (`research/HYPOTHESES.md` §B, `references/`) are **examples, not the plan**. The pipeline is built from this project's data contract, Diverge/Converge record, and measured failure maps. A prior example may enter the registry only after blind generation (K4), as an ordinary candidate scored by the same matrix (K11), with no obligation to be tested. Do not design experiments so that any favored idea wins.

## K10. What does not count as the contribution by itself
A newer backbone; hyperparameter tuning; threshold tuning; many generic or FFT features without mechanism; SHAP alone; an ensemble or stack justified only by higher average F1; gains that vanish at matched budget; gains only on a synthetic scenario designed for the method; overlapping-window gains presented as event gains; "early warning" that is only faster post-onset detection; no ablation; novelty claims without a search log (K13). Anti-patterns to name when seen: novelty without impact, incremental by default, complexity worship, echo chamber (all ideas from the same source), single-perspective bias. Ensembles and calibration **do** count when complementarity or calibration quality is shown (K6).

## K11. Converge: predeclared scoring and kill criteria
Weights are fixed **before** any idea is scored, written in the proposal, and not changed afterwards.

| Criterion | Weight | Scored 0–5 on |
|---|---:|---|
| Rubric leverage | 25 | Points touched in R2/R3/R5; clear R5 category |
| Evidence grounding | 20 | Rooted in a reproducible observation with its evidence class stated (real retrospective or parent-separated synthetic development); never promote generator-conditional evidence to field evidence |
| Tension resolution (K2) | 15 | Earlier *and* fewer normal-change alarms, not a trade along the curve |
| Falsifiability and ablation | 15 | Clean OFF/ON, clear failure condition, rivals testable |
| Feasibility before freeze | 15 | CPU, days left, riskiest assumption testable in ≤ 1 day |
| Explain-it | 10 | Two-sentence pitch a judge understands |

**Kill criteria (any one drops the idea):** no two-sentence pitch; no exact insertion point; gain explainable by threshold tuning; the date/acquisition rival cannot even be discussed; cannot finish before the freeze date; needs data we do not have (process variables, run-to-failure history, organizer input).

Lead and `critic` score independently; report both raw score tables and where they disagree. The team decides at the gate; scores inform, they do not decide.

## K12. Refine, scope, feasibility
- For prospective pilots, distinguish necessary assumptions from convenience estimators and unidentifiable premises. A failed estimator rejects that variant only; an unstable check is INCONCLUSIVE, not a mechanism-wide KILL. Keep one ensemble and one intervention design round plus one focused correction per package by default; additional search requires a bounded team decision.
- **Riskiest-assumption pilot:** name the one assumption that would kill the idea and test it first in ≤ 1 day (e.g. "the unmodified backbone actually fails in the named condition at the decision prefix").
- Experiments are ESSENTIAL (needed for a rubric row or the final claim) / RECOMMENDED / OPTIONAL, with CPU time and target date. Nothing OPTIONAL starts while an R2 row is OPEN.
- Prepare responses to the three strongest objections before the gate.
- After the freeze date, no new mechanisms.

## K13. Literature and novelty search log
Before any "novel / first / not found" wording: a dated log of queries, sources (Google Scholar, arXiv, Semantic Scholar, GitHub), and the closest matches with how ours differs. Without the log, use "we did not find ... in the searched scope" only if a search was actually done (`rules/CLAIMS.md` §C5).

## K14. Worked example (reference only — not the plan; ideators do not read this section)

How the rules above look when applied to one design from an earlier session, PhyS-USAD (`research/HYPOTHESES.md` §B, numbers `[TRANSMITTED]` from an AE proxy). Use it to see the expected level of detail, not as a candidate with special status.

| Rule | Applied to the example |
|---|---|
| K5 one-spoon conditions | (1) data observation: an aliased periodic fingerprint in the 10 Hz current; (2) insertion point: the current-channel output of a reconstruction model's decoder, replaced by a known-frequency sinusoid; (3) OFF/ON: backbone vs backbone + head vs backbone + frequency-tracking gate vs both |
| K5 pitch | "Existing reconstruction models miss current anomalies that break periodicity while keeping amplitude, because a flexible decoder reconstructs them anyway. We replace the current decoder with a known-frequency sine head, which works because the sampled current has a fixed apparent period, shown by head OFF/ON at matched budget." |
| K5 shape check | CATCH-RG: "Should every sensor be trusted equally?" ↔ example: "Should every channel be reconstructed by a neural network?" |
| K6 category | Manufacturing-knowledge integration (standard: generic physics features; here: a measured signal structure built into the decoder) |
| K7 rivals | Date/acquisition confound: does the fingerprint also shift between early and late normal bursts? Short-sample statistics: a 3-parameter fit needs n ≥ 4. Simpler feature: give a template-residual feature to the baseline. |
| K12 riskiest assumption | "The unmodified backbone actually fails on the current channel at the decision prefix" — test first, in ≤ 1 day |
| Known weakness | Vibration-only sensitivity dropped under a 50/50 budget split → needs the §K8 budget-allocation check |

## Sources (checked 2026-09-27; ideas adapted, not copied)
- Orchestra-Research/AI-Research-SKILLs (≈13.1k★) — `21-research-ideation`: ten lenses, Diverge/Converge/Refine, explain-it test, anti-patterns; creative-thinking frameworks (bisociation, structure-mapping, constraint manipulation, negation, abstraction ladder, adjacent possible, Janusian thinking).
- K-Dense-AI/scientific-agent-skills (≈32k★) — `scientific-brainstorming` (independent generation before discussion, predeclared criteria, preserved dissent, adversarial review) and `hypothesis-generation` (rival explanation classes, discriminating predictions, no HARKing).
- SakanaAI/AI-Scientist-v2 (≈7.2k★) — idea card fields (short hypothesis, related work, experiments, risk factors), reflection rounds, literature-grounded novelty check.
- obra/superpowers (≈290k★) — brainstorming: 2–3 approaches with trade-offs and a recommendation, approval gate before implementation, YAGNI.
- andrehuang/research-companion (≈0.7k★, below the 1k bar; used only for "conclusion-first" and "kill early").
- Domain check: TheDatumOrg/TSB-AD (NeurIPS 2024 benchmark, <1k★) — simple/statistical methods are often competitive on univariate series; a strong simple baseline is mandatory.
