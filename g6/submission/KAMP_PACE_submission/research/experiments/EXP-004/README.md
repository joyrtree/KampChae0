# EXP-004 — Model B's failure readout: does B concentrate false alarms in low-amplitude conditions?

Card: `research/proposals/PIPELINE_v2.md` §9, row EXP-004, "MOVED TO FRONT — the experiment that decides the
design" (team-approved at G2, 2026-09-28, `research/DECISIONS.md`). Run by `model-engineer`.
Status: **RUN and VERIFIED**.

**Answer: NO.** Numbers in "Results" §2, verdict and caveats at the end.

## Reproduction

| Item | Value |
|---|---|
| Command | `PYTHONPATH=src python -m kamp.exp004_failure_readout` — or `notebooks/EXP-004.ipynb`, Run All (run EXP-001 first: it freezes the low-amplitude run) |
| Commit at run time | `f8d2a592c2f9e95b3a41ee7027ce9586a78ca309` (branch `kampye`, working tree adds `features.py`, `exp001_pipeline.py`, `exp004_failure_readout.py`) |
| Logic | `src/kamp/exp004_failure_readout.py` (model B, policy, thresholds, Platt), `src/kamp/features.py` (`v_n`), `src/kamp/data_audit.py` (canonicalize / bursts). No algorithm duplicated in a notebook cell |
| Config | no YAML; all constants named at module level: `DECISION_N=4`, `POLICY_NS=(2,3,4)`, `TRAIN=(0,351)`, `VAL=(352,471)`, `R_LOW=(472,559)`, `NON_R_LOW=(560,598)`, `LOW_RUN=(131,150)`, `BUDGETS=(1,6,12,24,48,58)`, `RELIABILITY_BINS=[0,.05,.1,.2,.4,.6,.8,1]` |
| Seeds | **none — the card is deterministic.** No sampling, no randomized estimator; `MinCovDet` is explicitly out of scope here. Platt uses lbfgs logistic regression, deterministic for fixed input. §E1's "≥3 seeds" does not apply; the §6.5 substitute (one verification rerun) was done: a second full run reproduces every n=4 score exactly (report line [7]) |
| Runtime | **3.1 s** wall, CPU only (card budget: < 10 min) |
| Python / libs | 3.11.15; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1 |
| Headless check | `jupyter nbconvert --to notebook --execute notebooks/EXP-004.ipynb` completes without error |
| Outputs | `research/experiments/EXP-004/results.csv`; `results/g3/exp004_*.csv` (13 files) |

## Question

The proposal's §11 makes one result decisive: **if B does not concentrate its false alarms in low-amplitude
conditions, the C one-spoon slot stays empty**, F4's and P4's premises are withdrawn, and Pass #2 must re-open
from B's misses instead. `[TRANSMITTED]` H1 said hand-feature detectors false-alarmed in the low-amplitude
period at a 7.2× exposure-adjusted rate; `[VERIFIED-critic]` E13 said the opposite for B, from a prototype
outside the frozen protocol. This experiment settles it under the frozen protocol.

## Method

**Model B, per §5, first configuration only.** Normal-only squared Mahalanobis distance on standardized `v_n`.
Scaler mean/sd, distance center and covariance are fitted on **accepted-normal** = normal bursts 0–351, the
fold's train block, **with no screening step** (the §5 PR-12 definition). Higher distance = more anomalous.
`MinCovDet` is deliberately not run here.

**Policy and thresholds, per §6.1.** For decision prefix N = 4 the policy checks every n ∈ {2,3,4} at which
the burst is evaluable and alarms at the first check whose score exceeds that check's threshold. Direction:
upper tail. One shared quantile level `q`; per-n thresholds are the empirical `q`-quantiles of the
**validation normal** scores (`np.quantile(..., method="higher")`, which implements the §6.1 tie rule "prefer
the higher, more conservative threshold"). `q` is lowered along the empirical grid (all `k/116` plus 1.0)
until the *policy* alarm count on the 120 validation bursts would exceed the budget; the last admissible `q`
is taken. The full admissible-q ladder is printed so the chosen row is auditable
(`results/g3/exp004_q_ladder.csv`). Resolution is reported as **1/120 = 0.83%** and as the effective
**1/116 = 0.86%**, because validation bursts 370, 382, 394, 416 are 1 sample long (verified in EXP-001).
Bursts evaluable at no check abstain → no alarm, and stay in the denominator (§E4).

**Test-read discipline.** No threshold or feature uses any statistic of normal bursts 472–598.
[CORRECTION 2026-09-29, `research/reviews/G3_corrections_register.md`] The original sentence also claimed no **choice** did. That is not
supportable: this experiment's own position at the front of the queue was chosen after a G2 prototype read
of that block (`research/reviews/G2_holdout_consumption_audit.md`, events 1–2). Code-level test-blindness
holds; researcher-level design-feedback consumption does not. The
test block is scored once to produce the tables below; the R_LOW breakdown is a one-shot readout under §7's
restatement of the budget.

**Folds.** B is normal-only, so **its fit and its thresholds are identical across the three abnormal rotation
folds** — no abnormal burst enters the fit and no abnormal burst sets a threshold. Only (i) the Platt
calibration set and (ii) which 7 abnormal bursts are that fold's report block differ. This README does not
present three fits as if they differed; per-fold recall is reported because the report block differs.

### Two named changes forced by the short prefixes

1. **Pseudo-inverse instead of inverse.** At n = 2 the 15 columns of `v_2` carry only 6 independent numbers:
   with two samples per channel, `mad1 = |x₂−x₁|`, `max − min = |x₂−x₁|` and `sd = |x₂−x₁|/√2` are the same
   quantity. The 15×15 covariance has **rank 6/15** and `np.linalg.inv` returns numerical noise (condition
   number ≈ 6×10¹⁶). B therefore uses `np.linalg.pinv(..., rcond=1e-10, hermitian=True)`, which equals the
   ordinary inverse to machine precision wherever the covariance is full rank — measured rank 15/15 with
   condition number 1.31×10⁵ at n = 3 and 3.07×10⁴ at n = 4. Rank and condition number are printed for every
   n. **This mattered:** before the fix the singular n = 2 inverse produced spurious R_LOW alarms (3/88,
   8/88, 14/88 at the three widest budgets) that vanished once the pseudo-inverse was used. Those numbers
   were an artifact, and anyone reproducing E13's prototype should check the same thing.
2. **B is fitted once per policy prefix.** The §6.1 policy needs a score at n = 2 and n = 3 as well as n = 4,
   so B is fitted separately on `v_2`, `v_3`, `v_4` over the train bursts evaluable at that n (348, 341, 334
   of 352). Nothing else changes, and no parameter is estimated from the burst being scored.

## Results

All counts carry a unit and a denominator. Unit = **burst** throughout.

### 1. Thresholds, from validation normal bursts only `[VERIFIED]`

`results/g3/exp004_thresholds.csv`. Score = squared Mahalanobis distance, dimensionless.

| Budget (alarming val bursts / 120) | shared q | thr n=2 | thr n=3 | thr n=4 | achieved val policy alarms |
|---|---:|---:|---:|---:|---|
| 1/120 = 0.83% | 0.991379 | 22.176 | 85.121 | 85.524 | **0/120 = 0.00%** |
| 6/120 = 5.00% | 0.974138 | 20.838 | 74.358 | 74.697 | 6/120 = 5.00% |
| 12/120 | 0.948276 | 17.314 | 43.723 | 50.003 | 11/120 = 9.17% |
| 24/120 | 0.879310 | 12.666 | 35.606 | 32.039 | 24/120 = 20.00% |
| 48/120 | 0.732759 | 9.698 | 22.169 | 20.716 | 47/120 = 39.17% |
| 58/120 | 0.663793 | 8.422 | 19.905 | 19.159 | 58/120 = 48.33% |

At the primary budget the grid is coarse: the next `q` down (0.982759) already yields 3 validation alarms,
so the last admissible `q` gives **0** validation alarms, not 1. Every arm in EXP-003 will face the same
coarseness, and it is a property of the 1/116 resolution, not of B.

### 2. Alarms with exposure — the decisive table `[VERIFIED]`

`results/g3/exp004_slice_alarms_sweep.csv`. Abstentions count as no alarm and stay in the denominator.

| Budget | validation 352–471 | legal low run 131–150 (train) | **test R_LOW 472–559** | test non-R_LOW 560–598 | test all 472–598 |
|---|---|---|---|---|---|
| **1/120** | 0/120 = 0.00% | 1/20 = 5.00% | **0/88 = 0.00%** | 0/39 = 0.00% | 0/127 = 0.00% |
| **6/120** | 6/120 = 5.00% | 1/20 = 5.00% | **0/88 = 0.00%** | 0/39 = 0.00% | 0/127 = 0.00% |
| 12/120 | 11/120 = 9.17% | 1/20 = 5.00% | **0/88 = 0.00%** | 1/39 = 2.56% | 1/127 = 0.79% |
| 24/120 | 24/120 = 20.00% | 2/20 = 10.00% | **0/88 = 0.00%** | 5/39 = 12.82% | 5/127 = 3.94% |
| 48/120 | 47/120 = 39.17% | 5/20 = 25.00% | **0/88 = 0.00%** | 10/39 = 25.64% | 10/127 = 7.87% |
| 58/120 | 58/120 = 48.33% | 6/20 = 30.00% | **0/88 = 0.00%** | 13/39 = 33.33% | 13/127 = 10.24% |

Abstentions: 4/120 validation, 1/20 legal low run, 1/88 R_LOW, 0/39 non-R_LOW.

**R_LOW alarms never appear, at any budget up to 48% of validation bursts.** The exposure-adjusted rate ratio
R_LOW / non-R_LOW is **0.00× at every budget where the denominator is defined** (12, 24, 48, 58 of 120); at
1/120 and 6/120 both sides are 0/·, so the ratio is undefined rather than 1.

### 2b. How far the budget must be pushed before one R_LOW alarm appears `[VERIFIED]`

`results/g3/exp004_first_rlow_alarm.csv`, `exp004_prefix_maxima.csv`. Walking the whole `q` grid:

- the **first** R_LOW alarm anywhere is at q = 0.586207: R_LOW 1/88, non-R_LOW 15/39 = 38.5%, at a validation
  policy alarm rate of **65/120 = 54.2%** — 65× the frozen budget, an unusable operating point;
- and the reason is structural: R_LOW's **maximum** score is below non-R_LOW's maximum at *every* policy
  prefix — n=2: 5.48 vs 16.61; n=3: 17.02 vs 52.32; n=4: 12.91 vs 39.58 (validation maxima 22.18 / 85.12 /
  85.52). **No upper-tail threshold exists that fires on R_LOW before firing on ordinary test bursts.**

### 3. B's score distribution at n = 4 `[VERIFIED]`

`results/g3/exp004_score_distribution.csv` (n = 2, 3, 4 all present).

| Slice | n evaluable | median | p90 | max |
|---|---:|---:|---:|---:|
| train 0–351 (fit slice) | 334 | 12.26 | 26.84 | 76.86 |
| validation 352–471 | 116 | 14.95 | 34.86 | 85.52 |
| legal low run 131–150 (train) | 17 | 14.68 | 32.35 | 44.37 |
| **test R_LOW 472–559** | 86 | **7.01** | **10.16** | **12.91** |
| test non-R_LOW 560–598 | 39 | 10.97 | 27.23 | 39.58 |
| abnormal, one recording, 21 bursts `[exploratory]` | 20 | 574.29 | 1108.52 | 2590.15 |

R_LOW's median score is **below** train's and well below validation's. Each R_LOW burst's n=4 score sits at
median **18.1%** and maximum **40.5%** of the 116 evaluable validation normal scores; **0/86** are above the
99th validation percentile. R_LOW is the *least* anomalous-looking slice in the dataset by B's own score.

### 4. Standardized `v_4` medians, R_LOW vs train — the mechanism `[VERIFIED]`

`results/g3/exp004_feature_shift.csv`. z = train standard deviations; shift = R_LOW median z − train median z.

| Feature | train median z | R_LOW median z | shift |
|---|---:|---:|---:|
| AI0_Vibration__mean | −0.055 | −0.066 | −0.012 |
| AI0_Vibration__sd | −0.095 | −0.886 | **−0.791** |
| AI0_Vibration__min | 0.032 | 0.563 | **+0.531** |
| AI0_Vibration__max | −0.084 | −0.628 | **−0.544** |
| AI0_Vibration__mad1 | −0.113 | −0.722 | **−0.609** |
| AI1_Vibration__mean | 0.022 | −0.028 | −0.051 |
| AI1_Vibration__sd | −0.197 | −1.018 | **−0.821** |
| AI1_Vibration__min | 0.287 | 0.903 | **+0.617** |
| AI1_Vibration__max | −0.026 | −0.918 | **−0.892** |
| AI1_Vibration__mad1 | −0.100 | −0.788 | **−0.688** |
| AI2_Current__mean | −0.066 | 0.357 | +0.423 |
| AI2_Current__sd | −0.108 | −0.808 | **−0.700** |
| AI2_Current__min | −0.217 | 0.299 | +0.516 |
| AI2_Current__max | 0.129 | 0.315 | +0.185 |
| AI2_Current__mad1 | −0.202 | −0.885 | **−0.684** |

The direction is consistent across all three channels and confirms E13's proposed mechanism. On roughly
zero-centred channels a quieter regime pushes every **spread** feature (sd, max, mad1) *down* and **min**
*up* — i.e. all nine spread features and all three minima move **toward** the training mean, not away from
it. An isotropic distance therefore *decreases*. The `mean` features barely move (|shift| ≤ 0.05 on both
vibration channels), so there is no compensating loud-side displacement. `[HYPOTHESIS]` for R3, not proven
physics: this is why a two-sided amplitude rule would fire on R_LOW while a Mahalanobis distance on spread
features cannot.

### 5. Abnormal recall — one recording, k/21 bursts `[VERIFIED]`

`results/g3/exp004_recall.csv`. Identical at the 1/120 and 6/120 operating points.

| Convention | Value |
|---|---|
| **Policy-level headline (§6.6)** | **18/21 = 85.7%** |
| of which alarmed under the policy but **not** by the single check at n = 4 | 1 burst — **id 5** (3 samples, reached at n = 3) |
| single-check-at-n=4 | 17/21 = 81.0% |
| abstention ceiling at n = 4 | 20/21 = 95.2%, because burst id 5 has 3 samples |
| **missed under the policy** | **ids 3, 8, 18** |
| per-fold report blocks | fold 1 (block C) 6/7, missed id 18 · fold 2 (block A) 6/7, missed id 3 · fold 3 (block B) 6/7, missed id 8 |

The three misses are spread one per rotation block, so no fold is carrying the loss. Recall rises to 19/21 at
a 12/120 budget (id 8 recovered) and 20/21 at 24/120 (id 18 recovered); **id 3 survives every budget tested**,
including 58/120 — its n = 4 score is 14.49 (n=2: 6.23, n=3: 14.19), i.e. inside the ordinary normal range
(train median 12.26), and its whole-burst RMS AI0 is 0.0458 over 31 samples, below the normal p95 of 0.1037.
The §6.6 footnote wording is confirmed by measurement: burst id 5 is detected, but only at n = 3.

### 6. §E1 / §E9 sanity checks, because zeros appear `[VERIFIED]`

`results/g3/exp004_sanity_checks.csv`. Zeros appear in two places (0/120 validation alarms at the primary
budget, 0/88 R_LOW alarms at every budget), so hard rule 9 applies. What was checked:

| Check | Result |
|---|---|
| detector is not dead | 18/21 abnormal bursts alarm at 1/120 |
| threshold direction is upper tail, not inverted | validation 0/120 at budget 1/120; alarms increase monotonically as q falls (see the q ladder) |
| R_LOW scores exist and are finite | 86/88 evaluable at n = 4, 1 abstained (1-sample burst); 0 NaN among evaluable |
| R_LOW is genuinely quieter, not a loading bug | median burst RMS AI0: R_LOW 0.0377 vs train 0.0723 — matches contract §9 exactly |
| scores are not identical | 575 distinct n = 4 values among 575 evaluable normal bursts |
| **counter-check: same policy, direction FLIPPED to lower tail, 1/120 budget** | 1/88 R_LOW — a 1-burst budget is too tight for *either* direction to separate R_LOW |
| **counter-check: same policy, direction FLIPPED to lower tail, 6/120 budget** | **R_LOW 29/88 = 33.0% vs non-R_LOW 2/39 = 5.1% → rate ratio 6.43×** |
| what the n = 2 check contributes | 0/127 test and 0/120 validation bursts have their first alarm at n = 2 (v_2's covariance is rank 6/15; see the named change above) |
| feature computability at each policy prefix | normal evaluable n=2: 590/599, n=3: 583/599, n=4: 575/599 |
| determinism | a second full run reproduces every n = 4 score exactly |

The flipped-direction counter-check is the important one: **the data does contain a strong R_LOW signal —
6.43× exposure-adjusted, close to H1's transmitted 7.2× — but it lies on the *quiet* side of B's score.**
So the zero is a property of B's direction, not of a dead pipeline or a missing regime. H1 is not so much
refuted as **mis-signed for this detector**.

### 7. §E5 probability layer `[VERIFIED]`

`results/g3/exp004_reliability.csv`, `exp004_predictions.csv`. Platt (logistic on the n = 4 score) fitted per
fold on the fold's abnormal selection block (7 bursts) plus all 120 validation normal bursts; calibration
prevalence **7/127 = 5.5%**; test bursts never enter calibration. Bins pre-declared per §6.4.

Target, stated and never renamed: **P(burst belongs to the abnormal recording | `v_4` of its first 4
samples)**, estimated on this dataset. Not a field failure probability, not a time-to-failure probability.

Per-fold Brier on the report set (127 normal test + 7 abnormal report bursts, 125+ evaluable): fold 1
**0.01052**, fold 2 **0.00759**, fold 3 **0.00718**. Occupied bins per fold: [0, 0.05) holds 126 bursts and
[0.8, 1.0] holds 5/5/6; fold 1 additionally has **1** burst in [0.2, 0.4). Since a bin holds 1–4 bursts, the
§6.4 rule fires and **B's output is labelled "uncalibrated estimated probability"**, exactly as §6.4
predicted the team should expect. Five of seven bins are empty in every fold.

## Success / rejection criterion (§9, verbatim) and whether it was met

> Descriptive, cannot "fail" — but it **decides**: if B does not concentrate alarms in low-amplitude
> conditions, the C slot stays empty, F4 and P4's premises are withdrawn, and §11's reversal fires.

The card sets no rejection threshold; it sets a decision. **The decision is taken: B does not concentrate
alarms in low-amplitude conditions**, so the §11 reversal condition is met. Every number this required exists
above with exposure on both sides, per §E7's rule for concentration claims.

## What the result implies

1. **`[VERIFIED]` E13 is reproduced under the frozen protocol, and strengthened.** The prototype said 0/86
   R_LOW alarms up to a 48% budget; the frozen-protocol run says 0/88 up to 48% and locates the first R_LOW
   alarm only at a 54.2% validation alarm rate. The prototype's B median scores (train 12.3, val 14.9, R_LOW
   7.0, R_HIGH-test 11.0) reproduce to within 0.1 (12.26 / 14.95 / 7.01 / 10.97). Its missed-id list differs:
   prototype 3, 5, 8, 18 versus measured **3, 8, 18** — id 5 is detected at n = 3 under the §6.1 policy the
   prototype did not implement.
2. **`[TRANSMITTED]` H1 must be restated, not simply dropped.** The low-amplitude regime is a real, strong
   effect — the flipped-direction counter-check reads 6.43× at 6/120, in the same range as H1's 7.2× — but
   for model B it sits on the quiet side of the score. H1 is correct about the *regime* and wrong about the
   *direction for this detector*. Report wording should say that, not "H1 was false".
3. **The C one-spoon slot stays EMPTY** (§11). The one-sided load-conditioned residual was designed to remove
   R_LOW false alarms that do not exist: at the matched 1/120 budget the OFF/ON contrast on the R_LOW axis
   would be 0/88 vs 0/88, which carries no information. **EXP-002 does not run** (it is
   ESSENTIAL-conditional on this card refilling the slot). F4's and P4's premises are withdrawn.
4. **Pass #2 must re-open from B's misses.** The measured failure is under-reaction, not over-reaction:
   abnormal ids **3, 8, 18** missed at the primary budget, with **id 3 unreachable at every budget up to
   58/120**. Ids 3, 19, 20 are the contract's three "hard positives" that fall below the normal p95 of burst
   RMS AI0; B recovers 19 and 20 but not 3. That is the concrete target for a Pass #2 intervention, and it is
   a `failure-map` question (EXP-004 does not propose the fix — `CLAUDE.md` §5).
5. **R3 gets a reportable concentration result anyway, with the opposite sign.** "False alarms concentrate in
   the low-amplitude regime" becomes "an isotropic distance on spread features is *anti-sensitive* to a quiet
   regime: it scores 88 consecutive unseen-regime normal bursts at the 18th percentile of validation, and its
   whole R_LOW maximum lies below the non-R_LOW maximum at every prefix." That is a §E7-compliant
   concentration statement about **misses**, and it needs no new mechanism.
6. **A live risk for R2/R4 that this card surfaces incidentally.** At the frozen 1/120 budget B raises **0
   false alarms on all 127 test bursts** and 0 on validation. That is not a triumph; it is the threshold
   being set by one extreme validation burst (validation max 85.52 vs non-R_LOW test max 39.58) — precisely
   the pre-written explanation §9 attached to EXP-003. B's test operating point is therefore effectively
   "threshold far above everything normal", and its 18/21 recall is achieved from that position. EXP-003
   should report this rather than presenting a perfect-precision row.

## Planned vs actually run

| Card item | Planned | Run |
|---|---|---|
| B on accepted-normal, first configuration | yes | yes — Mahalanobis only; `MinCovDet` deliberately out of scope |
| thresholds at 1/120 and 6/120 | yes | yes, plus the 12/24/48/58 sweep |
| validation alarms with exposure | yes | yes |
| legal low-amplitude run alarms | yes | yes — the run frozen by EXP-001 is bursts 131–150 |
| test split R_LOW (88) / non-R_LOW (39) | yes | yes, one-shot |
| budget sweep ~1, 6, 12, 24, 48, 58 of 120 | yes | yes, all six |
| score distribution per slice | yes | yes, at n = 2, 3 and 4 |
| standardized `v_4` medians R_LOW vs train | yes | yes, all 15 features |
| pooled k/21 and missed ids | yes | yes, plus per-fold report blocks |
| three folds | yes | run, and reported honestly: B is normal-only, so the fit and thresholds are identical across folds; only the Platt set and the report block differ |
| **not in the card, added** | — | the q ladder; the prefix-maxima table; the first-R_LOW-alarm search over the whole grid; the flipped-direction counter-check at two budgets; the Platt/§E5 layer (the card did not ask for it, but §E5 requires every compared model to output a probability, and having it here de-risks EXP-003) |
| **not in the card, changed** | — | the two named changes above: pseudo-inverse, and one fit per policy prefix |
