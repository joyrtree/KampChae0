# Critic review — revised G4 package `research/gates/G4_2026-09-30_rev2.md` (committed at `ab3607d` on `kampye`; ledger/scripts/outputs at `d356c8f`)

Scope (team directive): only criticisms that could change R-D1 (C = EMPTY, B retained), R-D2 (SC-A01 scope), R-D4 (R5 statement).
G3, N→2, B's selection and the first-round C-UNION verdict were not re-audited. Critic sensitivity scripts are in the session scratchpad only;
their numbers below are `[VERIFIED]` critic reruns, **exploratory, unregistered, not counted as iterations**, same evaluator (`g4_iter_eval.readout`/`compare`) and K1–K4.

## Verdict: **APPROVE-READY** (no BLOCKER, no MAJOR). R-D1 holds under every check I ran. Fix G4R-03/04 wording before the team records R-D4.

## Q1 — registration, application, reproduction
- Commit order: common rule `e99e253` → triage + premise rules `3413d71` → premise results `81b7948` → full reads `d356c8f`. `git show` of the two
  result commits shows **append-only** edits to `ITERATIONS.md`; no registered rule text was changed after results.
- Rerun of `g4_premise_checks.py` and `g4_full_reads.py` (copies, output to scratch): all four CSVs **md5-identical** to `research/g4/iter/out/`.
  B reference reproduced (first alarm k2/k3/k4 = 12/4/2 on 18 non-target; forward 8/176, 22/176; backward 2/176, 5/176).
- Rules applied as written: the verdict code implements K1–K4 exactly (K3b ≤ 0.75 × B fwd). No test read: `_no_test` asserts on every
  threshold/report slice; premise checks index only train/validation ids; R_LOW is never scored into a decision. Ids 3/8/18 are excluded from every count in `compare`.

## Q2 — unfair kills, bugs, mis-clustering, blindness
- I1 (a) uses the marginal D² of all 5 current features; this upper-bounds P-D's one-axis share (marginal Mahalanobis is monotone in added variables), so
  0.232 < 0.5 is a conservative kill. The pinv chain rule is valid here: at k = 2 the features are linear in (mean, |Δ|) per channel, so z stays in range(Σ).
  I1 (b) is robust beyond k = 4: across k = 2, 3, 4 and sd/mad1, no vibration channel has d > 0 with a CI excluding 0 (AI1 negative at every k).
- I2: label = whole-burst RMS AI2 < 96 (checked in `data_audit.py`). 0.486 is near chance, so I sanity-checked it: even the best single cut on prefix **RMS** misassigns 0.279 / 0.229 / 0.183 at k = 2/3/4 (> 0.10). Fair kill.
- I3: the 16th feature is implemented as the card states (appended r/σ_r; ω and σ_r refit per fit region). Decisive reason is K3: no gain. K2 is secondary.
- I5: the LOO reference and the min rule match the card; mad1 spans the deleted gap, but the reference and scoring treat it the same way. The card's own "k = 4 only" arm also KILLs: it loses ids 15 and 20 at both budgets, and backward alarms are 10 vs 5 at 6/120.
- Blindness: the brief has aggregate abnormal facts only (no ids, no per-burst outcomes). The ideators' reading list excludes CREATIVITY §K14 (PhyS-USAD). Both are clean.

## Findings
**G4R-01 — I4 premise check did not implement the card's feature map (MINOR; decision unchanged).** The card (P-C) models vibration as g(·) = log amplitude or log
square ("check first"). The registered check used raw signed samples. Recomputed with the card's g, the ratio straddles the ≤ 2 rule: 2.039 (log|v|, floor 1e-6) vs 1.657 (log v², floor 1e-9).
Excluding the level term t1 gives 1.68 / 1.43. The kill reason "mis-specified where B already fails" is therefore transform-sensitive. Full read with g = log max(|v|, train q01)
(critic): **KILL**. Non-target 17/18 at both budgets; at 1/120 one burst is lost and 8 alarm later, at 6/120 one is lost and 6 alarm later; backward 4 vs 2 and 15 vs 5. The registered raw arm also KILLs (17/18, backward 15 vs 5 at 6/120).
*Fix:* in the I4 ledger row, say that the premise verdict depends on the choice of g and cite the critic full read as the deciding evidence. No rerun is needed.

**G4R-02 — Two folds hid ideas that are not affine no-ops (MINOR; decision unchanged).** P-A (log geometry + power-law residual) had no premise test of its own. I1 tested
only P-D's load-share premise and F1's heteroscedasticity premise. P-B's π2/π3 are log-ratios and nonlinear, so they are not covered by §0 affine invariance and differ from a current-only Prony filter.
Critic full reads, all **KILL**: log-B (A1) is along the curve (earlier on 2–3 ids, but forward 9/8 and 30/22, backward 6/2 and 13/5). P-A as carded misses K1 (6 later at 1/120) and has backward 20/2.
B + π2 is forward 10/8 and 31/22 with no gain. B + π2 + π3 is forward 19/8 and 38/22, with 2 later.
*Fix:* add one ledger line recording these folds and the critic reads (unregistered, not iterations).

**G4R-03 — The R5 statement overstates what was tested (MINOR; affects R-D4 text).** The claim "Six mechanisms … were tested against B's measured failures … none improved B
without a loss or a false-alarm cost" is inaccurate. Only C-UNION, I3 and I5 had ON arms; I1, I2 and I4 stopped at a premise check.
*Fix:* "three mechanisms were read in full and none improved B without a cost; three stopped at a premise check." Otherwise the statement is accurately calibrated.
"No validated differentiator" and "expected to score low" follow from the evidence. The §K6 calibration row requires Brier and reliability **before vs after**, and those do not exist (only after-tables such as `exp003b_reliability.csv`).
Optionally, name the only remaining R5-category item that does not reopen C: a before/after calibration table on the existing §E5 layer, with B's alarms unchanged and still labelled uncalibrated at ~7 positives per fold. Whether to produce it before the freeze is a team call, not a recommendation.

**G4R-04 — The "What the G4 record says about B" section overclaims three things (MINOR; this text feeds R3/R2c).** (i) "not driven by … operating-mode mixing": I2 only
showed that a 2-sample prefix cannot identify the mode. It did not test whether mode mixing causes the alarms. (ii) The 0.23 load share is measured on 17 forward within-day alarms at 2/44 (development), not on "B's high-current normal alarms" in general.
(iii) "so is much of the abnormal evidence [single-sample]" is inferred from I5's losses on consumed bursts, not from measured abnormal leverage.
*Fix:* scope (ii), drop or rephrase (i), and tag (iii) `[HYPOTHESIS]`, consumed bursts.

**G4R-05 — "Registered before" means commit order only (MINOR).** Rules, scripts and results were committed 1–2 min apart, and each script was committed together with its results. Git proves that the rule text was fixed before the results
and never edited afterwards. It cannot exclude an unrecorded earlier run. Mitigation: most rules copy the cards' own falsifiers, and every deviation (I4 without g, I5 normalized L, I1 5-block share) worked **against** its candidate.
*Fix:* write "committed before results" in the package instead of implying proof of run order.

## Q3 — consequence
The directive's stop rule is met: 5/5 iterations closed, no survivor. Seven additional critic sensitivity arms (I4 with the card's g, I4 raw, log-B, P-A, π2, π2+π3, I5 at k = 4) all KILL.
**C = EMPTY, B retained is the correct consequence.** The Reversal clause is accurate.

## Q4 — SC-A01 scope
The package is consistent with card v1.1, the directive (D2 declined → B only; D3a stress-test, validation 352–471), §S0 (card ID, use mode and source split named for BUILD approval), §S8 (severity × k grid,
denominator per cell, no within-burst ramp) and §S9 (Track A: false alarms, abstentions, exposure). The parent count was verified: 120 validation bursts, 116 with ≥ 4 samples, and the 4 excluded are 370/382/394/416.
Anchors are fit on train only. Results are kept out of R5 and C selection. No finding. The team's DECLINE option is equally consistent: the item serves only R4/T1.
