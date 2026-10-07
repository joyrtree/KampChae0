# G4 bounded design iterations — ledger (team directive 2026-09-30, ceiling 5, not a quota)

Iteration 0 (closed, not relabelled): H1–H3 / C-UNION → C = EMPTY under the first-round rule
(`research/g4/G4_DX_results.md`, `research/reviews/G4_critique.md`). Every later iteration must be a
**distinct mechanism**; variants of C-UNION (any per-channel/union/budget-allocation reading) are not counted
as new ideas. Ideas come from the blind Pass #2 cards (`research/ideation/pass2_pack*.md`) and are triaged here.

## Common read rule — registered 2026-09-30 BEFORE any iteration check ran

Evaluator: `research/g4/iter/g4_iter_eval.py` (reproduces B: first alarm k2/k3/k4 = 12/4/2 on the 18
non-target bursts; within-day forward 8/176 and 22/176, backward 2/176 and 5/176). Candidate and B share the
same fit regions, `fit_policy_amended` thresholds, `policy_alarm` and within-day splits.

Evidence status of every read: within-day = **development** (normal train only); validation budget =
development; abnormal first-alarm = **selection-block view of bursts already consumed at G2 — not fresh
validation**. Ids 3, 8, 18 are **in-sample**: shown, never counted. Nothing reads normal test 472–598 or `R_LOW`.

A candidate is **KEEP** (a surviving minimal C that gets a G5 plan — not adopted) only if all hold:
- **K1 no loss:** 0 of B's non-target detections lost and 0 non-target bursts alarm later, at 1/120 and 6/120.
- **K2 not along the curve:** within-day forward **and** backward alarms ≤ B's, at both budgets.
- **K3 a real gain** at both budgets, at least one of: (a) strictly earlier on ≥ 2 non-target bursts; or
  (b) within-day forward alarms ≤ 75 % of B's (≤ 6/176 at 0/44 and ≤ 16/176 at 2/44).
- **K4 cost:** implementable inside B's pipeline before the freeze; per-prefix fitted parameters < n (§E1).
Otherwise **KILL**. K3 met with K2 failed = "along the curve". A mechanism-specific premise check, when
registered below before its run, can KILL earlier. The 75 % and ≥ 2 margins are predeclared exploratory reading
rules, not statistical guarantees (they are chosen above the 1–2 alarm jitter of a 44-burst threshold slice).

## Ledger
(filled per iteration: failure addressed and its evidence status · mechanism · rival / no-change explanation ·
falsifying check and read rule, registered before running · result · KEEP/KILL with matched false-alarm cost,
lost detections, first-alarm timing, added complexity)

## Triage of the blind Pass #2 cards — registered 2026-09-30 before any iteration check ran

8 cards (`pass2_packP.md` A–D, `pass2_packF.md` 1–4) cluster into **5 mechanism families**; one iteration each,
so the ceiling is reached only if every family earns a check. None is a C-UNION variant. Pack F's §0 note is
adopted as a triage rule: Mahalanobis is affine-invariant, so a linear residualization or linear ratio of
existing features is a no-op; P-A therefore reduces to its log geometry and is folded into I1.

| Iter | Family | Cards (representative first) | Measured limitation addressed (evidence status) |
|---|---|---|---|
| I1 | load conditioning in log geometry | F1 heteroscedastic load law · P-D one load axis + Huber cap · P-A load-law residual | within-day forward 22/176, high-current concentration (development); validation high-current alarms (development, exploratory slice) |
| I2 | operating-mode gating | F2 mode-gated reference | same as I1 |
| I3 | load-invariant current shape | F3 Prony annihilator · P-B ratio features (π2 folded; π1 cross-sensor ratio dropped — acquisition-confounded by construction) | high-current false alarms; current-dependence of detection (aggregate, consumed) |
| I4 | ordered raw-sample innovation distance | P-C | k = 2 rank 6; late alarms (aggregate, consumed) |
| I5 | single-sample leverage guard | F4 jackknife-min | thresholds set by single extreme validation bursts (development) |

### Premise checks (normal train/validation only — no abnormal burst, no test burst). Run: `research/g4/iter/g4_premise_checks.py`
A failed premise KILLs the family without a full read. A family whose premise holds goes to the full read under the
common rule above, with the ON arm and rival fixed here.

| Iter | Premise check | Premise holds if | ON arm for the full read / rival |
|---|---|---|---|
| I1 | (a) chain-rule split of B's within-day forward alarms (forward fit, 2/44): share = D²(current 5-block) / D² at the alarm k; (b) on train k = 4: OLS log sd₄(AI0), log sd₄(AI1) on w = log RMS₄(AI2), then OLS of log\|e\| on w → slope d, bootstrap 95% CI (1000, seed 0) | median share ≥ 0.5 over high-current forward alarms → arm **P-D**; else d > 0 with CI excluding 0 for ≥ 1 vibration channel → arm **F1**; else **KILL** | P-D: AI2 mean/min/max → ℓ = log RMS_k(AI2); score = conditional Mahalanobis of the other 12 features given ℓ + Huber ψ(ℓ) (quadratic inside train q0.5–q99.5 of standardized ℓ, linear outside). Rival: collapsed only (ℓ in plain Mahalanobis). F1: log sd, mad1 (floor = train q01) per channel + w; vibration log-scale residuals on w scaled by exp(d·w). Rival: B on the same log features (A1) |
| I2 | 2-component Gaussian mixture on prefix mean AI2 at k = 2 (train, seed 0) vs the manifest's whole-burst load mode | misassignment ≤ 10% at k = 2 (card's own rule) | hard gate min_m[D²_m + log pdet Σ_m − 2 log π_m]; rival B |
| I3 | train k = 4: ω by grid over periods 8–30 samples (step 0.1) minimizing mean r²; ratio E[r²]/E[s²₄(AI2)]; Spearman \|ρ\|(\|r\|, RMS₄ AI2); σ_r on 0–131 vs 176–351 | ratio ≤ 0.25 **and** \|ρ\| ≤ 0.3 **and** σ_r ratio in [0.8, 1.25] | B + z = r/σ_r as 16th feature at k = 4; rival B + the 4 raw current samples at k = 4 |
| I4 | raw 12-sample vector at k = 4 (AI2 then AI0, AI1 per time step), Ledoit–Wolf covariance on train; mean squared standardized one-step error, high-current vs low-current train bursts (n = 4 grid) | ratio ≤ 2 (card's own rule) | raw-sample Mahalanobis (Ledoit–Wolf) replacing B at each k; rival B |
| I5 | k = 3, 4: leave-one-sample-out features (mad1 over remaining consecutive samples), train reference pooled over i; normalized leverage L = 1 − (s/med_train s)/(D²_B/med_train D²_B) with s = min_i D²_LOO,i | median L of the 5 highest-D²_B validation bursts ≥ train median L + 0.2, at both k = 3 and k = 4 | jackknife-min at k = 3, 4; rival: always drop sample 1 |

## Premise results — 2026-09-30 (`research/g4/iter/out/premise_summary.csv`, rerun md5-identical)

| Iter | Measured `[VERIFIED]` (normal train/validation only) | Verdict |
|---|---|---|
| I1 load conditioning | (a) current-block share of D² over the 17 high-current forward alarms: median **0.232** (< 0.5 → the load axis does not drive them, so P-D's cap has nothing to cap); (b) heteroscedastic slope d: AI0 −0.041 [−0.398, 0.264], AI1 **−0.671 [−0.975, −0.390]** — vibration spread does not grow with load (it shrinks for AI1), the opposite of F1's premise | **KILL** at premise (P-D, F1 and folded P-A) |
| I2 mode gating | k = 2 prefix-mean mixture vs whole-burst load mode: misassignment **0.486** (n = 348) — a 2-sample prefix cannot tell the modes apart | **KILL** at premise |
| I3 current-shape annihilator | fitted period 14.8 samples; E[r²]/E[s²₄] **0.086**; \|ρ\|(\|r\|, current level) **0.021**; σ_r late/early **1.088** | premise holds → full read |
| I4 raw-sample innovation | high/low-current mean squared standardized error **2.350** (> 2; n 111/112) — mis-specified where B already fails | **KILL** at premise |
| I5 leverage guard | median normalized leverage of the 5 highest validation scores: k = 3 **0.274** vs train −0.050; k = 4 **0.549** vs train −0.032 | premise holds → full read |

Both full reads use the common rule (K1–K4) with the ON arm and rival fixed in the premise table. Within-day
reads refit every train-fitted quantity (ω, σ_r, LOO reference) on the within-day fit region only.

## Full-read results — 2026-09-30 (`research/g4/iter/out/full_reads.csv`, `full_verdicts.csv`, rerun md5-identical)

Unit = burst; non-target = 18 abnormal bursts outside {3, 8, 18} (selection view of consumed bursts, not fresh);
within-day = development. B reference: first alarm k2/k3/k4 = 12/4/2; forward 8/176 and 22/176; backward 2/176 and 5/176.

| Arm | Budget | Non-target TP | First alarm k2/k3/k4 | Earlier / later-or-lost | Fwd | Bwd | In-sample 3/8/18 |
|---|---|---|---|---|---|---|---|
| I3 ON annihilator | 1/120 | 18/18 | 12/4/2 | none / none | 8 | 1 | 8 caught at k4 |
| | 6/120 | 18/18 | 12/4/2 | none / none | 21 | **7** (B 5) | 8 caught at k4 |
| I3 rival raw 4 current samples | 1/120 | 18/18 | 12/4/2 | none / none | 5 | 0 | 8 at k4 |
| | 6/120 | 18/18 | 12/4/2 | none / none | 24 | 10 | 8, 18 at k4 |
| I5 ON jackknife-min | 1/120 | **13/18** | 12/0/1 | none / **2, 4, 13, 15, 19, 20** (5 lost) | 7 | 0 | none |
| | 6/120 | **14/18** | 13/0/1 | 2 / 4, 13, 15, 19, 20 (4 lost) | 18 | 8 | none |
| I5 rival drop sample 1 | 1/120 | 18/18 | 12/1/5 | none / 2, 4, 19 | 11 | 1 | 8 at k4 |
| | 6/120 | 18/18 | 12/2/4 | none / 2, 4 | 22 | 4 | 8 at k4 |

## Ledger — every iteration closed

| Iter | Failure addressed (status) | Mechanism | Rival / no-change | Check (registered first) | Result | Decision |
|---|---|---|---|---|---|---|
| 0 | late current-first alarms; HIGH-current FPs | C-UNION channel-marginal union | B at a looser budget | DX-1..3 | along the curve | KILL (first round, unchanged) |
| I1 | within-day / validation high-current FPs (development) | log-geometry load conditioning (F1 / P-D / P-A) | log-B; collapsed load axis | premise (a)+(b) | load axis carries a median 0.23 of D² in high-current forward alarms; vibration spread does not grow with load | **KILL** at premise; cost 0 |
| I2 | same | operating-mode gate (F2) | B | premise | 2-sample mode misassignment 0.486 | **KILL** at premise |
| I3 | high-current FPs; current dependence (aggregate) | Prony annihilator on current at k = 4 (F3; P-B folded) | B + raw 4 current samples | premise ✔ → full read | no non-target detection or timing change; forward 8→8, 22→21; **backward 5→7 at 6/120** (K2 fails); only change is in-sample id 8 at k4, which the rival also gets | **KILL** (no real gain; K2 fails) |
| I4 | k = 2 rank 6; late alarms (aggregate) | ordered raw-sample innovation distance (P-C) | B | premise | standardized-error ratio high/low current 2.35 (> 2) — **not robust**: the card's log transform on vibration, omitted here, gives 2.04 or 1.66 (G4R-01) | **KILL** (premise kill fragile; the critic's exploratory full read with the transform also kills: 17/18, 1 lost, 6–8 later, backward 15 vs 5 at 6/120) |
| I5 | thresholds set by single extreme validation bursts (development) | jackknife-min leverage guard at k = 3, 4 (F4) | always drop sample 1 | premise ✔ → full read | premise true (top validation scores are single-sample driven) but **4–5 non-target detections lost** — abnormal evidence is itself single-sample at k ≤ 4; rival makes 2–3 bursts later | **KILL** (K1 fails) |

**Outcome: 5 of 5 additional iterations used and closed; no surviving C.** Per the team directive: close G4 with
**C = EMPTY, B retained**, no further search, and an explicit R5 risk statement (revised gate package).

## Post-review notes (focused critic `research/reviews/G4_rev2_critique.md`, APPROVE-READY, all MINOR)
- **Wording (G4R-05):** "registered before" means **committed before results** (commit order `e99e253` → `3413d71`
  → `81b7948` → `d356c8f`); git cannot exclude an unrecorded earlier run. Every deviation from the cards (I4
  without the log transform, I5's normalized leverage, I1's five-feature current block) worked against its candidate.
- **Merged ideas re-read (G4R-02):** the triage folded P-A's log geometry and P-B's log-ratio features as no-ops,
  but both are nonlinear. The critic's exploratory full reads (unregistered, scratch only, not counted as
  iterations) kill all four arms: log-B gains only with more false alarms (forward 30 vs 22, backward 13 vs 5);
  P-A as carded fails K1 (backward 20 vs 2); P-B ratios alone no gain (forward 31 vs 22); P-B both ratio types
  forward 38 vs 22 with 2 bursts later. The decision is unchanged.
- **I1 robustness:** the heteroscedasticity premise also fails at k = 2, 3 and for mad1; the five-feature share
  overstates the load share, so 0.232 < 0.5 is a conservative kill. **I2:** the best single cut on prefix RMS still
  misassigns 0.18–0.28 at k = 2–4. **I5:** the card's k = 4-only arm also fails (loses 15 and 20).
