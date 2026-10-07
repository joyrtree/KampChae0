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
- Command: `PYTHONPATH=src python -m kamp.exp017_p3` (module `src/kamp/exp017_p3.py`); card committed first at `f7314e5`.
- Reused unchanged: `ModelB`, `fit_policy_amended`, `policy_alarm`, `WITHIN_DAY`, `research/g4/iter/g4_iter_eval.py` (`readout`, `compare`), `kamp.synth.prefix_scenarios.generate_for_parents(include_held=True)`.
- Environment: Python 3, numpy/pandas/scikit-learn 1.9.1 in the session container (not the pinned conda env).
- Runtime: about 1 min CPU.
- Output: `results/exp017/` — `verdict.json`, `real_frozen_protocol_compare.csv`, `within_day_normal_fp.csv`, `synthetic_detection_rates.csv`, `synthetic_case_alarms.csv.gz`, `secondary_partial_auroc_n4.csv`, `diagnostics_alpha_drop2.csv`, `explanatory_score_decomposition.csv`, `diagnostic_training_amount.csv`, `sanity_within_day_crosscheck.csv`, `generator_params_{forward,backward}.json`.
- Checks `[VERIFIED]`: B within-day FP reproduces the historical 8/22 (forward) and 2/5 (backward) and equals the G4 read-out for all arms (asserted); full rerun gives byte-identical CSV/JSON; all 252 synthetic R cells re-aggregated independently from per-case alarms, 0 mismatches; B-LW precision equals the spectral formula on B's eigenbasis (max |diff| 7e-14); dropped B-DROP2 directions have current loading ≥ 0.997 in every fit block (no deviation).

## Results
Unit: burst. Within-day evaluation blocks 176 normal bursts; synthetic M = 167 eligible parents per direction, 2M injections per signed cell; real = one already-consumed abnormal recording, 18 non-target bursts (ids 3, 8, 18 shown apart). Thresholds re-fitted per detector; within-day threshold budgets 0/44 and 2/44 achieved exactly.

| Condition | Measured `[VERIFIED]` (B-LW vs B) | Pass |
|---|---|---|
| C1 real regression, both budgets | B-LW loses burst 20; bursts 2 and 4 alarm later (k3 → k4); first-alarm k2/k3/k4 = 12/2/3 vs B 12/4/2; non-target TP 17/18 vs 18/18. In-sample id 8 alarms at k4 under B-LW (not counted) | **No** |
| C2 within-day FP ≤ B | forward 7 vs 8 (0/44), **33 vs 22** (2/44); backward 1 vs 2 (0/44), **7 vs 5** (2/44) | **No** |
| C3 P03 rate ≤ B | forward 0.048 = 0.048, **0.228 vs 0.156**; backward 0.006 vs 0.030, **0.078 vs 0.048** | **No** |
| C4 P01 loss ≤ 0.02 | worst **0.084** (severity 2, forward, 1/120); losses at the primary budget, gains only at 6/120 where B-LW alarms more on normals | **No** |
| C5a forward FP ≤ 75% of B | 7/8 = 88% and 33/22 = 150% | **No** |
| C5b single combo +0.10 everywhere | best (P02, s2): +0.006 / +0.147 forward, +0.087 / +0.195 backward (1/120 / 6/120) — fails at the primary budget | **No** |
| **Verdict** | | **KILL** |

Explanatory (not decision inputs):
- At the primary budget no detector separates the injected shifts from normals: R for P02/P04 severity 2 is 0.000–0.108 with normal FP rates of 0.6–4.5%; partial AUROC (max_fpr 0.05, n=4) 0.498–0.585 for every arm. The earlier full-AUROC gain (0.644 → 0.687 for AI1 2σ) lives in the high-false-alarm region and does not reach the operating point.
- B-LW's apparent synthetic gains at 6/120 coincide with more normal and P03 alarms (forward 33 vs 22): movement along the alarm curve, not across it.
- Score decomposition (forward fit, n=4, medians): for P01 severity 2, B-LW − B = −21.0 from the two smallest (current) directions and −4.0 from the rest; B's two-direction share 0.53. For normals, P02 and P04 the two-direction change is −1.2 to −1.4 and the rest −4.2 to −4.3. B's sensitivity to the injected current shift sits in those two directions; LW removes it.
- B-DROP2 reproduces B-LW's real-data change exactly (loses 20; 2 and 4 later) at both budgets: in this selection-view check, those three bursts' n=3/4 alarms depend on the two smallest current directions. B-DROP2 within-day FP: forward 7 (0/44), 16 (2/44); backward 0, 12 — mixed, not adoptable by design.
- Training-amount diagnostic (frozen protocol, selection view): B keeps 18/18 non-target with every other burst of 0–351 (176 bursts, same span) but drops to 17/18 at 1/120 with 0–175 (176 bursts, shorter span). The earlier 0–219 → 17/21 drop is therefore consistent with losing the later part of the day, not with too few samples. B-LW and B-DROP2 are 17/18 in every fit set.
- LW shrinkage α: 0.025–0.031 (frozen 0–351), 0.060–0.088 (132-burst within-day fits).

## Recommendation
**KILL (registered rule).** Keep G3 B as the score model; proceed to P4 (threshold-procedure audit and empirical within-day false-alarm reporting) and P5 (per-prefix probability) on B. Do not add candidates. Report use: R5 ablation row (shrinkage OFF/ON) and R3 influence text — "B shows high sensitivity to changes in some current-feature relations; removing or shrinking the two smallest current directions loses one and delays two of B's selection-view detections and lowers injected current-shift detection; at the primary budget neither variant separated injected vibration shifts from normals." Real-data statements are regression checks on already-seen data. The team decides at the next gate.
