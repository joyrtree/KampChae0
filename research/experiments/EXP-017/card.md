# EXP-017 — P3: covariance shrinkage of B (B vs B-LW, B-DROP2 ablation)

## Before running (fixed before any result is seen)
- **Date / version / approval:** 2026-10-04, card v1. Post-freeze (2026-10-02) exploratory improvement of B, run on the user's direct instruction ("10/5까지 계속 돌려볼거야", P3 → P4 → P5). Design agreed between Claude and an external GPT review in four rounds; source documents: `P3_analysis_and_plan.md`, `P3_reply_to_GPT_review.md`, `P3_consensus_Claude_GPT.md`, GPT `KAMP_P3_EXECUTION_DECISION_FOR_CLAUDE_2026-10-04.md`. Not a gate decision; the team decides KEEP/KILL use at the next gate. G3 B remains the submission model unless this card's KEEP rule passes AND the team adopts it.
- **Question (one):** Does replacing B's sample covariance with Ledoit–Wolf shrinkage improve normal false alarms or synthetic vibration sensitivity at the same sequential alarm budget, without losing B's existing detections, earliness, current-shift sensitivity or gain-corruption robustness?
- **Rubric rows:** R2 (model comparison, selection rationale), R3 (influence of directions/channels), R5 (ablation). Report: §2 comparison table row, §3 influence analysis, §5 ablation.
- **Hypothesis `[HYPOTHESIS]`:** P3 is a re-allocation of distance sensitivity across eigen-directions, not a numerical-stability fix. Pre-run diagnostics (scratch, normal 0–351 only): the two smallest-variance directions at n=3,4 are 100% current features (variance 1.7e-4 and 5.6e-4 at n=4); out-of-region normal bursts inflate these two directions more than the rest (n=4 forward 1.77 vs 1.33, backward 2.12 vs 1.15 mean contribution per direction; fit-block 0.99 is an identity, not evidence); among normal bursts above the n=4 threshold-block maximum their median share is 0.16 forward (6 bursts) and 0.59 backward (2 bursts). LW lifts the smallest eigenvalue about 146× (shrinkage 0.025 on full train n=4, 0.06–0.08 on 132-burst fits). Falsified for adoption if any KEEP condition below fails.
- **Detectors (one row each):**
  - `B` — unchanged `ModelB` (`src/kamp/exp004_failure_readout.py`): standardize by fit-block mean/sd (ddof=1), S = `np.cov(Z, ddof=1)`, precision = `pinv(S, rcond=1e-10, hermitian=True)`, score = (z − z̄)ᵀ P (z − z̄).
  - `B-LW` — **the only adoptable candidate.** Same standardization and centring; α = `sklearn.covariance.ledoit_wolf(Z)[1]` re-estimated on every fit block and every n; Σ = (1 − α) S + α · tr(S)/p · I with S the same ddof=1 covariance as B (so the only change is shrinkage); precision = inv(Σ). n=2 included (structural null directions contribute 0; the 6 retained directions are reweighted, which is why full sequential earliness is checked).
  - `B-DROP2` — **explanatory ablation, not adoptable even if it passes.** Same as B but at n=3 and n=4 the two smallest eigen-directions among those pinv retains are removed from the precision matrix; n=2 identical to B (its two smallest retained directions are not current-dominated). The current loading of the dropped pair is recorded per fit block; if < 0.95 it is reported as a deviation, the rule is not changed.
- **Single change tested:** covariance estimator (B → B-LW). Thresholds are re-fitted per detector with the same procedure; threshold values are not copied from B.
- **Simple alternative explanation:** any gain could be the removal of the two current directions alone (B-DROP2) or a different alarm budget (excluded: same budgets, same procedure). OAS and B-BLOCK are deferred (OAS shrinkage ≈ LW; B-BLOCK has no mechanism and too many free choices).
- **Data:** split manifest v1 unchanged. Frozen protocol: fit 0–351, thresholds on validation 352–471. Within-day controls (`kamp.exp010_robustness.WITHIN_DAY`): forward fit 0–131 / threshold 132–175 / evaluation 176–351; backward fit 220–351 / threshold 176–219 / evaluation 0–175. No normal 472–598 read. Abnormal recording read only through the frozen-protocol first-alarm readout.
- **Evidence class:** within-day normal = development; synthetic = generator-conditional hypothetical degradation (P01, P02, P04) and measurement corruption assumed normal (P03); real abnormal 21 = **selection-view regression check on already-consumed data**, not independent evidence. Using it to veto candidates is itself selection use and is reported as such.
- **Synthetic role:** stress test only, no synthetic training. Generator: existing `kamp.synth.prefix_scenarios.generate_for_parents(fit_ids, source_ids, include_held=True)` with scales from each direction's own fit block (ddof=1 std of parent prefix-4 means). Children are made only from evaluation-block parents (never threshold-block parents). Cards SC-P01..P04 v1, severities 0.25/0.5/1/2, signs ±, P01/P02 onset 1 primary (onset 3 reported, not used for the decision), P04 onset 3 (sample 3 only), P03 gain ×1.02.
- **Synthetic-assisted training:** no.
- **Inputs:** frozen 15-feature v_n (mean, sd ddof=1, min, max, mean|diff| × AI0, AI1, AI2) on canonicalized samples 1..n. Parents shorter than 4 samples are excluded from synthetic evaluation and counted.
- **Policy:** sequential n = 2, 3, 4, first alarm wins (`policy_alarm`); thresholds `fit_policy_amended` order N→2, strict `>`.
- **Budgets:** frozen protocol 1/120 (primary) and 6/120 (secondary); within-day floor(44·b/120) = 0/44 and 2/44 (the existing integer budgets; achieved counts are recorded).
- **Probability layer:** not changed in this card (P5 later).
- **Metrics:**
  - Frozen protocol: per non-target abnormal burst (18, excluding in-sample 3, 8, 18) detection and first-alarm n; lost and later lists; validation alarms achieved.
  - Within-day normal false alarms: alarmed evaluation bursts / 176 per direction × budget (abstentions stay in the denominator).
  - Synthetic detection rate per (card, severity, onset, direction, budget): **R = (TP₊ + TP₋) / (2M)**, M = eligible unique evaluation parents, 2M injections; per-sign rates reported separately. A P01/P02 onset-1 child is detected if it alarms at any n ∈ {2,3,4}. **A P04 child is detected only if its first alarm is at n = 3 or 4; a first alarm at n = 2 is a pre-injection false alarm (the n=2 prefix equals the parent) and counts as not detected.**
  - P03 alarm rate = alarmed children / M (one child per parent).
  - Secondary only: partial AUROC (max_fpr 0.05) at n=4 per synthetic cell vs evaluation-block normals; α per fit block and n; per-case score-change decomposition B-LW − B = Δ(two smallest directions) + Δ(rest) in the common eigenbasis at n=3,4 (score explanation, not an additive decomposition of alarm rates); training-amount diagnostic in the frozen protocol (fit on even-numbered bursts of 0–351 = same span thinned, vs fit 0–175 = shortened span), validation thresholds unchanged procedure.
- **Seeds:** none (all detectors closed-form, deterministic).
- **Success criterion — KEEP B-LW only if ALL hold:**
  - **C1 real regression (both budgets 1/120, 6/120):** among the 18 non-target abnormal bursts, 0 lost detections and 0 later first alarms vs B.
  - **C2 normal false alarms:** within-day FP(B-LW) ≤ FP(B) for both directions and both budgets.
  - **C3 gain corruption:** P03 alarm rate(B-LW) ≤ P03 rate(B) for both directions and both budgets.
  - **C4 current-shift loss:** for P01 onset 1 at every severity 0.25/0.5/1/2, R(B) − R(B-LW) ≤ 0.02 (absolute detection rate, sign-averaged) for both directions and both budgets. (Same unit and value as the EXP-015 registered detection-loss tolerance.)
  - **C5 a real gain — at least one of:**
    - **(a) false-alarm branch (G4 K3(b) form + zero guard):** forward within-day FP(B-LW) ≤ 0.75 · FP(B) at both budgets, with FP(B, forward) > 0 at both budgets; backward is covered by C2. This is the original G4 K3(b) (forward-only 75%) with an added zero guard; the backward 75% variant was not adopted because backward B counts are 2 and 5, so a 25% cut is a one-burst difference.
    - **(b) synthetic branch (new criterion K3-P3, added for this card; does not alter historical G4 verdicts):** one single pre-listed combination among (P02, s1), (P02, s2), (P04, s1), (P04, s2) satisfies R(B-LW) − R(B) ≥ 0.10 in both directions and both budgets. Mixing combinations across directions or budgets is not allowed. +0.10 is a team-set practical effect size, not a significance statement (one injection ≈ 0.3 percentage points at M ≈ 170).
- **Rejection criterion:** any of C1–C5 fails → KILL; B stays the score model and P4/P5 proceed on B. B-DROP2 cannot replace B-LW in this card whatever its result. No criterion is changed after results are read; any later analysis is labelled post hoc.
- **Pre-registered predictions:** B-LW raises P02/P04 sensitivity and lowers P01 sensitivity (C4 at risk); C1 is at risk because n=2 thresholds and weights change and real detections are current-heavy (12/21 at n=2); the false-alarm effect is uncertain (a small contribution share can still be decisive near a threshold). B-DROP2 moves in the same direction as B-LW at n=3,4.
- **CPU / date / tier:** < 10 min on CPU; results by 2026-10-05 12:00 KST; RECOMMENDED (post-freeze improvement).

## Wording rules for any report sentence from this card
- Not "B detects mainly through two current directions" or "date-confounded channel"; say "B shows high sensitivity to changes in some current-feature relations; current features contribute to detection on the current development data, but fault information and acquisition/date effects cannot be separated."
- If only stability improves: "kept detection while improving estimation stability", not "improved early detection".
- Real abnormal results: "regression check on already-seen development data".

## Run record
(filled after the run)

## Results
(filled after the run)

## Recommendation
(filled after the run; the team decides)
