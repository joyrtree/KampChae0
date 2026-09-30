# Hypotheses

## A. Project hypotheses (this project's pipeline)

Empty until `/design pass1`. Every entry comes from this project's data contract, Diverge/Converge record, or a measured failure map, and links to its proposal version.

| ID | Hypothesis `[HYPOTHESIS]` | Source (proposal / failure map) | R5 category | Falsified if | Status |
|---|---|---|---|---|---|
| A1 | A one-sided upper residual of vibration against the measured vibration–current power law separates abnormal bursts while being blind to the low-amplitude normal regime, which deviates downward | `PIPELINE_v2.md` §4c (from ideator F2, merged with P1) | Manufacturing-knowledge integration | the train-block slope's CI includes 0 at n = 4, or the slope is unstable within the normal day (legal refits outside ±0.15 of their mean), or the residual's median is not negative on the legal low-amplitude run | **RETIRED to ordinary-candidate status, 2026-09-28.** Its premise — that the backbone spends false-alarm budget on the low-amplitude normal regime — is **not supported** by the measured backbone behaviour (EXP-004: 0/88 `R_LOW` alarms at every budget to 58/120). Per the team's FINAL REVISE §14 it **keeps no privileged status from having been the front-runner** and may re-enter only as an ordinary candidate if the finalized failure map independently supports its premise |
| A2 | A gain-invariant cross-channel statistic (3-pair differenced cosine between AI0 and AI1) separates the recordings at n = 4 while being exactly invariant to a per-channel amplitude change | `PIPELINE_v2.md` §5 feature pool (ideator P2) | Manufacturing-knowledge integration | the per-burst AI0–AI1 correlation does not separate on train/validation, or the effect is reproduced by a wiring/remount explanation that cannot be excluded (H2) | FEATURE POOL — measured in EXP-006, never a headline while H2 stands |
| A3 | Current predictability (a 2-term recurrence residual, scale-normalized) breaks in the abnormal recording and is measurable from 3 samples | `PIPELINE_v2.md` §5 feature pool (ideator P3) | Manufacturing-knowledge integration | the length-matched subsampling null contains the abnormal r1/periodogram values, or the plain normalized mean \|first difference\| matches it | FEATURE POOL — EXP-006 runs the null first |
| A4 | An isotropic distance on prefix spread features is **anti-sensitive** to a quiet normal regime — it scores the low-amplitude regime *below* ordinary normal bursts rather than alarming on it | critic prototype of `PIPELINE_v1.md`, E13 | (not a differentiator — a failure-mode finding for R3) | EXP-004 under the frozen protocol shows B concentrating alarms in low-amplitude conditions | **CONFIRMED — EXP-004** (0/88 `R_LOW` alarms to a 58/120 budget; first `R_LOW` alarm only at 54.2%; B median score `R_LOW` 7.01 vs train 12.26). The regime effect is real but **mis-signed** for this detector: flipping the test direction gives 29/88 = 33.0% vs 2/39 = 5.13%. This replaced the project's working assumption about where B fails |


### C-slot status: **genuinely EMPTY** (team instruction, 2026-09-28)

No intervention is selected, and **A1 does not hold the slot**. The required logic for G4 is

> measured failure → competing hypotheses → discriminating check → supported working hypothesis → C design

and **not** `preferred C idea → search for a failure that justifies it`.

Before Pass #2, and only after the finalized backbone failure map exists, **2–3 competing working
hypotheses** are registered here. Each must be tied to a measured failure class — early-prefix missed
detections or late alarms · normal non-stationarity false alarms · channel- or acquisition-sensitive
separation · another failure the finalized map directly supports — and each must declare **the smallest
discriminating diagnostic that could falsify it**. C is not selected until one hypothesis is better
supported than its rivals by allowed development evidence, and the chosen C must serve the objective:
**earlier detection, fewer false negatives, fewer normal-condition false alarms.**

**Two constraints on any future hypothesis, from `research/reviews/G2_holdout_consumption_audit.md`:**
- Miss ids **3, 8, 18** were read at G2. A C built against them produces an **in-sample** recall gain on
  those specific bursts by construction; it must be reported separately from any other gain.
- **No development evidence about `R_LOW` exists** — it lies entirely in the test block — so no hypothesis
  may claim development support for behaviour on that operating change.

**Failure classes currently evidenced, as raw material only (not hypotheses):** B misses ids 3, 8, 18 under
the frozen n = 4 policy; 3 of 21 abnormal bursts are not alarmed by n = 3; false alarms concentrate in the
HIGH current × HIGH vibration cell (6/38 = 15.79% development, exploratory); B shows one-sided within-day
non-stationarity (4.40×) where B_MCD does not (1.05×).

### G4 competing hypotheses — registered 2026-09-30, read rules fixed BEFORE any G4-DX check ran

Source: `research/experiments/EXP-003b/failure_map.md` (commit `07ebea5`). Checks run only on development
evidence: normal train 0–351, normal validation 352–471, and the 21 abnormal bursts as fold selection-block
reads. No normal test burst is read. Ids 3, 8, 18 are **in-sample** (read at G2) and are reported apart from
every read rule below. No hypothesis claims anything about `R_LOW`. Date/acquisition (map H4) is a standing
rival to every current-led result and has no in-data check. Script: `research/g4/g4_discriminating_checks.py`.

| ID | Failure class (map §) | Hypothesis `[HYPOTHESIS]` | Discriminating check | SUPPORTED if (all) | NOT SUPPORTED if |
|---|---|---|---|---|---|
| G4-H1 | late current-first alarms 5/21 and FN 8 (map H3) | A departure confined to one channel is diluted in B's isotropic 15-feature distance; judging each channel's 5-feature marginal distance from the **same** fit, under one validation-only budget, alarms earlier | **DX-1:** union policy over 3 channels × k = 2..4 (9 checks), marginal distance from the frozen B fit's 5×5 covariance block (pinv), thresholds by the §E3 rank descent (from each check's validation max, order k 4→2, channel AI0→AI1→AI2) on the 120 validation bursts at 1/120 and 6/120. Same construction on the EXP-010 within-day forward split (fit 0–131, threshold 132–175 at 0/44 and 2/44, report 176–351) | at 1/120: ≥ 2 of the non-target late bursts {2, 4, 15, 19, 20} alarm at a strictly earlier k; 0 of B's 18 detections lost; within-day forward alarms ≤ B's (8/176 at 0/44, 22/176 at 2/44) | ≤ 1 earlier, or any B detection lost. Earlier but more within-day forward alarms = **along the curve** (not a resolution of the §K2 tension) |
| G4-H2 | normal false alarms concentrated in HIGH current (map H1) | B's HIGH-current normal alarms come from the 4-sample prefix landing on an extreme of the current waveform, not from the burst's current level | **DX-2:** inside HIGH-current normal bursts (n = 4 grid cell), alarm rate by tercile of phase extremity e = \|prefix-4 mean AI2 − whole-burst mean AI2\| / whole-burst sd AI2 (whole-burst values are slicing statistics only, never inputs; tercile edges from train HIGH-current bursts); read on validation (B, 6/120) and within-day forward report (2/44) | top-tercile rate ≥ 2× bottom-tercile rate in **both** sets | the ratio < 2× in either set |
| G4-H3 | same FP class; within-day 4.40× asymmetry (map H5) — the rival to G4-H2 | The later part of the normal day is more variable in the current block, so an early fit alarms on later HIGH-current bursts regardless of phase | **DX-3:** sd of each of the 5 `AI2_Current` features at k = 4 within HIGH-current bursts, late 220–351 vs early 0–131 (train only) | ≥ 3 of 5 features have sd ratio late/early ≥ 1.25 | < 3 of 5 |
| G4-H0 (constraint, not a C candidate) | FN 3, 18 (map H2) | No legal causal statistic on samples 1..4 separates them | **DX-0:** for 3 and 18, count of the 15 `v_4` features plus the §E1 lag-1 r1 per channel (n = 3, 4) that lie beyond every validation burst. **In-sample, descriptive only** | 0 statistics beyond all validation → no n ≤ 4 fix is justified for 3 and 18 | any statistic beyond all validation (still in-sample; cannot validate a fix) |

**Choice rule for C, fixed now.** C addresses a SUPPORTED hypothesis among G4-H1/H2/H3 whose support does not
rest on ids 3, 8, 18. If G4-H1 is SUPPORTED at matched-or-better within-day false alarms, it takes precedence
(it moves earliness without spending false-alarm budget). If G4-H1 is only along the curve or not supported, and
G4-H2 is SUPPORTED while G4-H3 is not, the C targets G4-H2. If G4-H2 and G4-H3 are both supported, neither is
selected alone and the FP-side C is reported as confounded. If none is supported, C stays EMPTY and B is kept
(`CLAUDE.md` §1, a simpler winner is acceptable).

**Result (appended 2026-09-30 after the run; the rows above are unchanged):** G4-H1 ALONG THE CURVE — not
SUPPORTED · G4-H2 NOT SUPPORTED · G4-H3 NOT SUPPORTED · G4-H0 not confirmed as stated (in-sample, descriptive).
The choice rule returns **C = EMPTY, B kept**; confirmed by the critic (`research/reviews/G4_critique.md`).
Evidence: `research/g4/G4_DX_results.md`. The C slot stays EMPTY pending the team's G4 decision.

## B. Prior examples from earlier exploration — reference only

These came from earlier chat sessions (AE proxy runs, 10-sample windows, already-seen abnormal recording). They are **examples, not the plan**: no obligation to test them, no special status, not shown to ideators. The team may add one at the Converge step as an ordinary candidate, scored like any other idea (`rules/CREATIVITY.md` §K9). All numbers `[TRANSMITTED]`; details in `references/CANDIDATE5_NOTE.md`.

| Example | Idea in one line | Transmitted signal | What it would still need |
|---|---|---|---|
| PhyS-USAD (Sine-Head + FT-Gate) | Replace a reconstruction model's current-channel decoder with a known-frequency sinusoid; track the frequency only on normal bursts | AE proxy: real abnormal windows 0.755 → 1.000; load-step false alarms 5.4% → 1.5%; vibration-only detection got worse | Real backbone reproduced, its own failure measured, matched-budget ablation, vibration-only counter-test |
| EPI / LEV + tree + SHAP | Periodicity and load-excess residual indices fed to a tree model | EPI 16/21 bursts at 3 samples | Label/split plan per §E2, §E5 |
| Load-FiLM | Condition a reconstruction model on current level | Small gain only | Evidence of load-driven errors |
| Physics-residual zero-shot forecasting | Subtract known structure, forecast the residual with a foundation model | Not run | CPU feasibility |
| Channel-budget ensemble | Per-channel detectors with an allocated alarm budget | Shared max threshold cut vibration sensitivity 0.75 → 0.43; allocation restored 0.75 | Complementarity check (§K8) |
