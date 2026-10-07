# EXP-003b failure map: backbone B (G4 `/failure-map`)

**Status:** descriptive analysis of existing G3 results plus development-only diagnostics. It does not
propose a fix, is not a new EXP, and is not a G3 re-run. Rubric rows: R3 (FN/FP conditions), and input to
Creativity Pass #2. Written by `failure-analyst`, 2026-09-30, HEAD `43a0125` (branch `kampye`), not committed.
Scripts: `analysis/b_failure_map.py`, `analysis/b_failure_map_checks.py`. Outputs: `analysis/out/*.csv`.
Command: `PYTHONPATH=src python research/experiments/EXP-003b/analysis/<script>.py`. Both are deterministic,
and `src/` was not edited. Every number is `[VERIFIED]` from these scripts or from the cited `results/g3/` file,
unless it is tagged otherwise.

## 1. Detector, config, evidence status

| Item | Value |
|---|---|
| Detector | **B**: `ModelB` (`src/kamp/exp004_failure_readout.py`). Normal-only squared Mahalanobis on standardized `v_k`, which is 15 causal prefix features (AI0/AI1/AI2 × mean, sd, min, max, mad1; `src/kamp/features.py`). Precision = `pinv` (rcond 1e-10). Fitted separately at k = 2, 3, 4 on normal train 0–351 (348/341/334 evaluable) |
| Thresholds | `fit_policy_amended` (`src/kamp/exp003b_r2_table_revised.py`), order N→2 (ratified 2026-09-30), 120 normal validation bursts 352–471. Upper tail, strict `>`. **1/120: k2 22.176443, k3 85.121091, k4 82.968981**. **6/120: 20.838233 / 74.357844 / 71.130379** |
| Policy | Sequential, k = 2..4. Primary prefix n = 4 (0.3 s). The first k whose score exceeds thr[k] raises the alarm. A burst evaluable at no k abstains, counts as no alarm, and stays in the denominator |
| Fold dependence | None for scores and thresholds. Only Platt depends on the fold. Per-burst decisions are identical under selection-block and report-block reads (EXP-011 §2: 42/42) |
| Reproduction | Scores at k = 2, 3, 4 match `results/g3/exp004_scores.csv` for 620/620 bursts. Thresholds match `threshold_order_thresholds.csv`. First-alarm k matches `exp011_latency_per_burst.csv` for 21/21. Within-day 8/176 and 22/176 match EXP-010 (`out/b_sanity_checks.csv`) |

| Block | Role for B | Evidence status |
|---|---|---|
| normal train 0–351 | fit; within-day control (re-split) | selection/development |
| normal val 352–471 | thresholds. Its alarm count equals the budget **by construction** | selection/development |
| normal test 472–598 (R_LOW 472–559 + 560–598) | report | **retrospective/report, ALREADY CONSUMED** by G2 design feedback (`research/reviews/G2_holdout_consumption_audit.md` C4, C6–C9) |
| abnormal 0–20 as report blocks | report | **retrospective/report, ALREADY CONSUMED** (G2 read 13/21 and miss ids 3, 5, 8, 18) |
| abnormal 0–20 as selection blocks (calib B, C, A) | allowed dev read, once each | selection/development. **But ids 3, 8, 18 were read at G2**, so any check or fix aimed at them is **in-sample** |
| R_LOW | test only | **no development evidence exists**. No hypothesis below claims any |

No block is `untouched`. Abnormal results are always **one recording, k/21 bursts**.

## 2. §E9 sanity checks, run before any mechanism story

1. **Threshold resolution.** At 1/120, **2 of the 3 checks sit on the validation maximum**. k2 = N403's score and k3 = N453's score; both are ties, so under strict `>` they do not alarm. k4 is rank 2 (= N420's score, a tie, no alarm), so the 1/120 budget is spent on **N422 alone**. At 6/120 the thresholds are rank 3/3/4 of 116. N369's k3 score ties the 6/120 k3 threshold exactly, so the tie rule decides it. **Each per-check threshold is set by one validation burst.**
2. **Fragility test (new, dev-only).** Leave-one-out over the 120 validation bursts, refitting at budget 1: **0/120 drops change any abnormal first-alarm k** (4 distinct threshold vectors, `out/b_val_loo_threshold_fragility.csv`). First-alarm k is also identical at 1/120 and 6/120 for 21/21 bursts, and B is invariant across the 6 descent orders (`threshold_order_audit.md`). Latency and misses are therefore **not** a threshold-placement artefact at this resolution.
3. **Per-k evaluability.** Abnormal: 21/21 at k2 and k3, 20/21 at k4 (id 5 has 3 samples). Validation: 116/120 at k4. Bursts 370, 382, 394, 416 have 1 sample and always abstain.
4. **pinv rank.** Rank is **6/15 at k2** (with 2 samples sd = |Δ|/√2, mad1 = |Δ|, min/max = mean ∓ |Δ|/2, so the k2 score is a 6-D distance on (level, |Δ|) per channel; the z of sd equals the z of mad1 in every row). It is 15/15 at k3 (cond 1.31e5) and at k4 (cond 3.07e4). Per-feature contributions sum to the score (max error 8e-11).
5. **Per-feature contributions are unreliable in the current block.** In train, AI2 mean/min/max correlate at 0.995/0.995/0.981 at k2 and 0.963/0.965/0.861 at k4. Single current-feature contributions reach 5–20× the total score, with opposite-sign partners (e.g. N422 k3 AI2_max 20.2×). **Only channel shares and per-channel marginal distances are interpreted below.** The marginal distance uses the same fit and the 5×5 block of the covariance, and it is ranked against the 116 validation bursts ("val≥" = number of validation bursts at or above the value).
6. **Short bursts.** Abnormal 0, 10 (4 samples) and 5 (3 samples) all alarm at k2 through AI0. Id 5 has no n = 4 probability (A005 open item, not changed here).
7. **Zero test FP.** The threshold sits above every test score at every check: test max 16.61/52.32/39.58 vs 1/120 thresholds 22.18/85.12/82.97, and vs 6/120 thresholds 20.84/74.36/71.13. That is a **margin statement** about one consumed block.

## 3. Case table (n = 4 policy; ratio = score/threshold at 1/120 unless marked)

"Lead channel" = the largest channel share of the score at the alarm k (or at k4 for FNs). Proxies are from the
predeclared EXP-011 grid: current level = RMS₄(AI2), vibration level = max RMS₄(AI0, AI1), with train-tercile edges.
"Nearest" = nearest correctly handled case by Euclidean distance on standardized v₄ (pool: detected abnormal for
FNs; k2-detected abnormal for late bursts; validation non-alarm at 6/120 for FPs).

| ID | type | blk/len | ratio k2 / k3 / k4 | first k | val≥ (best k) | cur / vib (cell) | lead channel (share); marginal | nearest (dist) |
|---|---|---|---|---|---|---|---|---|
| A003 | FN | A/31 | 0.28 / 0.17 / 0.18 | – | 55 (k2) | 100.0 / 0.111 (MID×MID) | none. Max \|z\| 2.07 (AI0 min, 9 val ≥); every channel marginal val≥ ≥ 35 | A019 (4.33) |
| A008 | FN | B/25 | 0.44 / 0.62 / 0.60 | – | 4 (k3) | 82.4 / 0.165 (LOW×HIGH) | AI1 0.57 at k4; AI1 marginal val≥ 3; **AI1 mean z −3.80, 0/116 val as extreme** | A002 (2.29) |
| A018 | FN | C/24 | 0.26 / 0.15 / 0.40 | – | 13 (k4) | 146.4 / 0.058 (HIGH×LOW) | AI2 0.58 at k4; AI2 marginal val≥ 12; max \|z\| 1.92 (8 val ≥) | A020 (1.96) |
| A002 | late | A/47 | 0.93 / 2.12 / 1.96 | 3 | 0 | 94.1 / 0.145 (MID×HIGH) | AI2 0.91; AI2 marginal > all val **already at k2** | A001 (16.8) |
| A004 | late | A/18 | 0.76 / 1.69 / 7.98 | 3 | 0 | 86.9 / 0.212 (LOW×HIGH) | AI2 0.91; AI2 marginal > all val at k2 | A001 (10.6) |
| A019 | late | C/10 | 0.77 / 17.5 / 5.74 | 3 | 0 | 159.1 / 0.101 (HIGH×MID) | AI2 0.98; AI2 marginal > all val at k2 | A001 (14.2) |
| A013 | late | B/28 | 0.52 / 13.8 / 31.2 | 3 | 0 | 135.9 / 1.058 (HIGH×HIGH) | AI0 0.84; AI0 max z 2.1 at k2 → 21.2 at k3 | A000 (23.2) |
| A015 | late | C/50 | 0.32 / 0.63 / 2.45 | 4 | 0 | 68.4 / 0.026 (LOW×LOW) | AI2 0.89; AI2 marginal val≥ 24 → 2 → 0 | A001 (14.2) |
| A020 | late | C/15 | 0.24 / 0.42 / **1.29** | 4 | 0 | 179.2 / 0.035 (HIGH×LOW) | AI2 0.89; AI2 marginal val≥ 26 → 4 → 0. **Smallest margin of the 18 TPs** | A001 (14.5) |
| A005 | short | A/3 | 27.3 / 9.84 / n.e. | 2 | 0 | n.e. | AI0 0.91 | — |
| N422 | FP 1/120 + 6/120 | val/50 | 6/120: 0.38 / 0.36 / 1.20 (1/120 k4 1.03) | 4 | — | 242.6 / 0.168 (HIGH×HIGH) | AI2 0.77; AI2 mean z −2.07 | N397 (2.65), k4 ratio 0.34 |
| N420 | FP 6/120 | val/23 | 0.47 / 0.55 / 1.17 | 4 | — | 222.9 / 0.178 (HIGH×HIGH) | AI2 0.85 | N467 (2.98), 0.45 |
| N367 | FP 6/120 | val/37 | 0.48 / 1.01 / 0.60 | 3 | — | 205.9 / 0.172 (HIGH×HIGH) | AI2 0.91 | N369 (2.62), k3 tie 1.00 |
| N453 | FP 6/120 | val/11 | 0.99 / 1.15 / 1.05 | 3 | — | 224.2 / 0.227 (HIGH×HIGH) | mixed 0.30/0.37/0.33 | N427 (2.45), 0.25 |
| N359 | FP 6/120 | val/50 | 1.03 / 0.56 / 0.52 | 2 | — | 168.7 / 0.149 (HIGH×HIGH) | mixed; AI0 0.39 (AI0 min z −3.0) | N373 (2.93), 0.51 |
| N403 | FP 6/120 | val/21 | 1.06 / 0.45 / 0.42 | 2 | — | 152.5 / 0.236 (HIGH×HIGH) | AI0 0.64 (AI0 mean z 3.75) | N435 (4.08), 0.50 |

Interpretation per case. **Observation** vs **[HYPOTHESIS]**. Strength: S = strong (dev evidence, several consistent reads), M = moderate, W = weak or in-sample only.

| Case(s) | Observation | Suspected cause [HYPOTHESIS] | Competing causes | Smallest discriminating check | Str. |
|---|---|---|---|---|---|
| A003 | Inside the validation envelope on every channel at k ≤ 4. First exceeds the val max at n = 7, with mixed channels and max \|z\| ≤ 2.55 through n = 10 (`out/b_missed_trace_n2_10.csv`) | little or no departure in the first 0.3 s | recording-level label (burst may be normal-like); v_n misses a legal prefix signal | C2 (§9) | S obs / W cause (in-sample) |
| A018 | Inside the envelope at k ≤ 4; the current offset is mild (AI2 marginal val≥ 12). Exceeds the val max at n = 6; AI0 min z reaches 29 at n = 10 (whole-burst RMS AI0 0.666 vs prefix vibration 0.058) | the departure starts later in the burst | as A003; plus the current offset diluted by quiet vibration (H3) | C2, C1 | S obs / W cause |
| A008 | A single feature (AI1 mean) is beyond all 116 val at k4, but the joint score is val≥ 5. Exceeds the val max at n = 5 (AI1 mean \|z\| 7.5). B without AI2 detects it (EXP-010 §4.1) | a one-channel (AI1) departure diluted in the 15-D joint score | slow onset (\|z\| 1.7→2.4→3.8→7.5); threshold set by AI2-led val bursts | C1 | M (in-sample) |
| A002, A004, A019 | AI2 marginal exceeds all val at k2, yet the joint score is 0.76–0.93 of the k2 threshold. That threshold equals N403's AI0-led score | current-only departure diluted at k2 (rank-6 space) | small prefix (2 samples); date/acquisition (H4) | C1 | M |
| A015, A020 | The AI2 marginal crosses the val envelope only at k4. Each alarms at a single check (k4); A020 has the smallest margin (1.29). Both are block C | a current ramp or offset that builds over the prefix | H4 offset; dilution | C1; H4 has no in-data check | M |
| A013 | AI0 is ordinary at k2 (ratio 0.52) and explodes at sample 3 | a genuinely later signal; not a threshold effect | none material | — | S |
| N422, N420, N367 | AI2-led, HIGH current. The prefix current mean is −204 to −242, while the whole-burst mean is −47.6 to +0.1 | prefix at an extreme of the current waveform [fingerprint, §C4] | real high-load operation (whole-burst RMS AI2 164–179 vs val median 131.5); within-day drift | C3 | M |
| N403, N359, N453 | Vibration-led or mixed; HIGH×HIGH | vibration level co-occurring with high current | ordinary tail of a 116-burst sample | C3 | W |

## 4. Clusters (unit = burst, n = 4, amended rule; identical at 1/120 and 6/120)

**FN cluster: "within-envelope prefix", 3/21 (one recording).** At every k ≤ 4, **0/3 misses have any channel
marginal above every validation burst** (smallest val≥: A003 35, A008 3, A018 12). **18/18 detections have
one at their first-alarm k** (val≥ = 0; AI0 for 13 bursts, AI2 for 5). Cell spread: the misses land in three
different cells, and no abnormal cell reaches 10 exposure (EXP-011 §5), so **no FN condition concentration
can be claimed**. Rotation spread: one miss per block (A: 3, B: 8, C: 18). With the n = 5..10 sweep (sensitivity
only), the misses alarm at n = 5 (8), 6 (18) and 7 (3). That is waiting longer, not earlier detection.
Exploratory, post-hoc.

**Late cluster: "current-first", 5/6 late bursts.** Every detection whose first departing channel is AI2 is late: **5/5**
(2, 4, 19 at k3; 15, 20 at k4). Every k2 detection is AI0-led: **12/12**. The remaining late burst, 13, is AI0 with
onset at sample 3. Three of the six late bursts are in block C (15, 19, 20), one in B (13), two in A (2, 4).
Exploratory, post-hoc (channel-lead is not a predeclared slice).

**FP cluster: "HIGH current × HIGH vibration".** Validation, 6/120, dev: inside **6/38 = 15.8%**, outside
**0/78** evaluable + 0/4 unevaluable; the rate ratio is undefined (outside = 0). The grid is predeclared; the focus
cell was chosen after seeing the alarms, so it is **exploratory** (EXP-011). At 1/120 the only alarm (N422) is in the
same cell. At the alarm k, 3/6 are AI2-led, 1/6 is AI0-led and 2/6 are mixed.

## 5. Latency distribution (21 abnormal bursts, n = 4, 1/120 = 6/120, dev = report view)

| first alarm | k2 (0.1 s) | k3 (0.2 s) | k4 (0.3 s) | none by k4 | undefined at k4 |
|---|---|---|---|---|---|
| bursts | **12/21** | **4/21** (2, 4, 13, 19) | **2/21** (15, 20) | **3/21** (3, 8, 18) | 1/21 (id 5, 3 samples; alarmed at k2, counted in k2) |

Median over alarming bursts = k2. The median hides the late current-first group. Single-check-only alarms
(the most fragile TPs): 15 and 20 (k4 only), with margins 2.45 and 1.29. None changed under leave-one-out or
the budget move (§2.2). "Decision latency inside a burst", not detection delay (§C2).

## 6. Normal-change alarms with exposure (B recipe, amended rule)

| Set | Fit | Status | 1/120 | 6/120 | Slice (inside vs outside) |
|---|---|---|---|---|---|
| Validation 352–471 | frozen B (352) | dev; threshold set here, so the count = budget | 1/120 (N422) | 6/120 (359, 367, 403, 420, 422, 453) | HIGH×HIGH 6/38 vs 0/78: **exploratory** |
| Test 472–598 | frozen B | **retrospective/report, consumed** | 0/127 distinct (0/381 pooled) | 0/127 (0/381) | R_LOW 0/88, non-R_LOW 0/39. The threshold sits above every test score (§2.7). Regime split **predeclared** at G1 |
| Within-day **forward** | B refit on normal 0–131 (132), threshold on 132–175 (44 → 0/44 and 2/44 admissible), report 176–351 | dev, train only; **not the frozen fit** | 8/176 = 4.55% | **22/176 = 12.50%** | HIGH current **17/54 = 31.5% vs 4/113 = 3.5% → 8.9×** (+1/9 unevaluable): **exploratory** |
| Within-day backward | refit on 220–351, threshold on 176–219, report 0–175 | dev | 2/176 = 1.14% | 5/176 = 2.84% | HIGH current 5/57 = 8.8% vs 0/110 (+0/9) |

Forward ÷ backward = **4.0× (1/120), 4.40× (6/120)** (EXP-010 §6). "Forward" means B is fitted on the early day and
reported on later train bursts. This is within-day non-stationarity, not a field rate (§E8). New observation: the
asymmetry sits **inside HIGH current** (31.5% vs 8.8%). The HIGH×HIGH share of the fit sets is similar (24/132 vs
26/132), so fit-set composition does not explain it (`out/b_within_day_both_by_cell.csv`). **R_LOW: no development
evidence.** The test read is consumed, and EXP-004's lower-tail check puts R_LOW on the quiet side of B's score.

## 7. Earliest observed signal changes (observation only; channel marginals vs 116 validation bursts)

- **k2:** 12/21 abnormal bursts are above the validation envelope on **AI0**, and all 12 alarm. **AI2** is above the envelope for 2, 4, 19 (also 6, 16, 17, which alarm through AI0), but for 2/4/19 the joint score does not reach the k2 threshold. AI1 never leads.
- **k3:** 2, 4, 19 cross on the AI2-led joint score (share 0.91–0.98). 13's AI0 jumps (max z 2.1 → 21.2).
- **k4:** 15 and 20 cross on AI2 (marginal val≥ 0). 8's AI1 mean leaves the envelope (z −3.80) while its joint score stays below threshold.
- **Missed after k4 (sensitivity sweep, in-sample):** 8 at n = 5 on AI1 mean (\|z\| 7.5); 18 at n = 6 on mixed AI1/AI2; 3 at n = 7 with no single feature beyond \|z\| 2.55.
- **Validation FPs at the alarm k:** 403 and 359 at k2 (vibration or mixed), 367 and 453 at k3, 420 and 422 at k4 (AI2-led).

## 8. Ranked failure hypotheses (all `[HYPOTHESIS]`; physical causes stay hypotheses, §C4)

**H1 (FP): normal alarms come from HIGH prefix current, where the 4-sample prefix sits at an extreme of the
current waveform.** *Observation:* 6/6 val FPs are HIGH current. Within-day forward: 17/22 alarms HIGH current
(8.9×); backward 5/5. The three AI2-led FPs have a prefix current mean of −204 to −242 with a whole-burst mean
of −47.6 to +0.1. *Rivals:* real high load (current is a load proxy); co-occurring HIGH vibration; within-day
drift (H5). *Overturned if:* inside HIGH-current normal bursts, the alarm rate does not rise with
phase-extremity (\|prefix mean\| ÷ whole-burst RMS AI2), **or** HIGH current × LOW/MID vibration alarms as often
as HIGH×HIGH (forward so far: HIGH×MID 3/15 vs HIGH×HIGH 14/39). *Check:* C3. **Strength: S** (two
development sets).

**H2 (FN 3, 18; late 13): the departure is not present, or is too weak, in the first 0.3 s of these bursts.**
*Observation:* 0/3 misses leave the validation envelope on any channel through k4, while 18/18 detections do;
the misses cross the val max only at n = 5–7. *Rivals:* the label is recording-level, so a burst may be
normal-like; v_n omits a legal causal prefix statistic that would have separated them. *Overturned if:* any
§E1-legal statistic on samples 1..4 already places 3 or 18 beyond all 116 validation bursts. *Check:* C2,
**in-sample (ids read at G2), descriptive only; it cannot validate a fix.** **Strength: S for the observation,
W for the cause.**

**H3 (FN 8; late 2, 4, 19, and partly 15, 20): a one-channel departure is diluted in the isotropic 15-D
distance, while each per-check threshold is set by a validation burst whose extreme is in another channel.**
*Observation:* see §7. The k2 threshold = N403 (AI0-led); the k4 threshold = N420/N422 (AI2-led). B without AI2
recovers 8 but loses 15, 19, 20 (EXP-010). *Rivals:* slow onset (8's AI1 \|z\| grows every sample); a 2-sample
prefix; H4. *Overturned if:* a union policy over per-channel marginal distances from the **same** fit, budgeted
to 1/120 on the 120 validation bursts, does **not** alarm earlier on 2/4/19 or catch 8, i.e. the three channels'
validation extremes use up the budget. *Check:* C1 (a diagnostic; §E3 already requires channel-wise budget
allocation when channels are combined). 8 is in-sample; 2/4/19 were read at G2 but were not target ids.
**Strength: M.**

**H4 (rival for every current-led result): a date/acquisition difference, not a fault.** *Observation:* the
whole-burst current mean (a reporting statistic) has median 198.5 in block C (p05 79.5), versus 0.5 in normal
val (p95 67.1) and −24.7/−26.2 in blocks A/B. 6/7 block-C bursts exceed the val max on the AI2 marginal at k4;
0/14 train bursts with \|whole-burst mean\| > 67.1 do. Current-first detections 2 and 4 are in block A and have
a normal-like whole-burst mean (−9.3, −120.3). *Overturned if:* a same-date normal recording or a second
abnormal recording were available. **No such check exists in this dataset**; the 0/14 control shows that an
offset alone does not trigger B, but it does not separate fault from acquisition. The date confound (normal
07-12, abnormal 07-17) travels with H1–H3 wherever they separate the recordings. **Strength: open, cannot be
discriminated.**

**H5 (within-day asymmetry): bursts in the later half of the day at HIGH current look more anomalous to an
early fit.** *Observation:* forward 17/54 vs backward 5/57 inside HIGH current, with matched fit composition.
*Rival:* the later half is simply more variable (EXP-010 §6). *Overturned if:* the current-block covariance
and per-feature sd within HIGH current do not differ between 0–131 and 220–351. *Check:* C4. **Strength: M.**

**H6 (tested, not supported): misses and lateness come from fragile threshold placement.** Zero LOO changes,
budget-invariant, order-invariant (§2.2). EXP-004 (shared-q) needs 12/120 to recover 8 and 24/120 to recover
18; 3 is not recovered up to 58/120. *Would revive if:* a 2/120–5/120 rung changed first alarms (EXP-011
frontier rungs exist; not re-read here). **Strength: rejected at the tested resolution.**

## 9. Diagnostic checks requested (development evidence only; none is a fix)

| ID | For | Check | Data | Contamination |
|---|---|---|---|---|
| C1 | H3 | Per-channel marginal distances from the frozen B fit; union policy k2..4 × 3 channels budgeted to 1/120 on 120 val; first-alarm counts on the 21 selection reads; list the val bursts that consume the budget | train, val, selection reads | 8 in-sample; report the others separately |
| C2 | H2 | For 3 and 18 at n ≤ 4: rank among 116 val of each already-defined legal statistic (15 v_n features + §E1 lag-1 r1 per channel at n ≥ 3); count the statistics beyond all val | val, 2 selection reads | **in-sample**, descriptive only |
| C3 | H1 | Inside HIGH-current normal bursts (val + within-day report sets): alarms by phase-extremity tercile × vibration bin | train, val (whole-burst RMS for slicing only) | none |
| C4 | H5 | Current-block covariance / per-feature sd of HIGH-current bursts, 0–131 vs 220–351 | train | none |

Not requested: anything about R_LOW (no development evidence), or any test-block read.

## 10. Files

`analysis/out/`: `b_per_burst_policy.csv` (620 bursts: scores, ratios, first k, val≥, proxies) ·
`b_channel_decomposition.csv` · `b_case_feature_contrib.csv` · `b_nearest_cases.csv` ·
`b_val_loo_threshold_fragility.csv` · `b_within_day_forward_alarms.csv` · `b_within_day_both_by_cell.csv` ·
`b_missed_trace_n2_10.csv` · `b_whole_burst_current_mean_by_block.csv` · `b_level_by_block.csv` · `b_sanity_checks.csv`.
