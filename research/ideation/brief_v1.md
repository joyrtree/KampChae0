# Ideation Brief v1 — KAMP 2026, Design Pass #1 (G2)

Date: 2026-09-28 · Branch: `kampye` · Author: lead
For: `ideator` agents (Diverge step, `rules/CREATIVITY.md` §K4)

You are designing **this project's pipeline from scratch**. Every fact below was produced by scripts in this
repository on 2026-09-28 and is tagged per `rules/CLAIMS.md` §C1. Nothing here is a proposed design, and no
earlier candidate design is described anywhere in this brief. Do not go looking for one.

---

## 1. The task

Using **upper vibration (`AI0`), lower vibration (`AI1`), and motor current (`AI2`)** time series from a press
hydraulic-pump motor, detect equipment anomalies **as early as possible**, while **reducing false alarms
caused by normal operating changes**, and **analyze the conditions under which misses and false alarms
concentrate**.

Scored rows (`COMPETITION.md`; R2 dominates):

| Row | Requirement | Points |
|---|---|---:|
| R1 | Data understanding, preprocessing and validation strategy | 15 |
| **R2** | **A model that predicts the *probability* of a manufacturing anomaly; ≥2 models incl. a baseline compared by F1 etc.; written rationale for the final model** | **40** |
| R3 | Key influencing variables, interactions, and the process conditions where FN and FP concentrate | 15 |
| R4 | Field use: pre-alarm, inspection priority, process checks, operator decisions | 10 |
| R5 | A differentiated method — imbalance learning, ensembles, uncertainty estimation, probability calibration, manufacturing-knowledge integration (examples, not exhaustive) | 10 |
| R6 | Run-All automatic execution from preprocessing to results in one environment | 10 |

R2 asks literally for a **probability**, not a score. Every candidate must carry a probability layer with a
stated target.

## 2. The central tension (`rules/CREATIVITY.md` §K2)

**Earlier detection and fewer normal-change false alarms pull against each other.** An idea that merely moves
along that curve (lower the threshold, wait longer) is worth little. An idea that dissolves the conflict —
that gets both — is what this pass is looking for.

The second question to answer: **what breaks first?** What becomes abnormal before the anomaly is obvious, at
3–5 samples (0.3–0.5 s) into a burst? If you cannot point at a `[VERIFIED]` observation below, your answer
stays a `[HYPOTHESIS]` and must say so.

---

## 3. Verified data facts

### 3.1 Shape and units
- Two CSVs, each **one continuous acquisition session on one date**: normal 20,000 rows (2022-07-12,
  00:00–01:17, 76.9 min), abnormal 600 rows (2022-07-17, from 10:51, ~2.8 min). `[VERIFIED]`
- Sampling inside a burst is **exactly 0.1 s with no jitter** (the set of within-burst `dt` after
  de-duplication is `{0.1}`, over 19,400 normal / 579 abnormal intervals). `[VERIFIED]`
- **Burst** = maximal run with `dt ≤ 0.2 s`. **599 normal / 21 abnormal bursts.** Segmentation is identical
  for any gap threshold in 0.11–1.54 s; the smallest real gap is 1.545 s. `[VERIFIED]`
- Burst duration is capped at exactly **4.9 s = 49 × 0.1 s**, burst length at exactly **50 samples**, in
  *both* files — the signature of a **triggered, fixed-length acquisition**. Burst-start to burst-start is
  tightly clustered (normal median 7.96 s, abnormal 8.13 s). `[VERIFIED]`
- "One burst = one press cycle" is `[HYPOTHESIS]` only: 9 normal bursts have length 1, gaps run to 16.6 s, so
  some triggers were missed. Say "bursts", never "cycles".
- Burst lengths: normal min 1, p25 20, median 37, max 50; abnormal min 3, p5 4, median 28, max 50. `[VERIFIED]`
- **56.7% of elapsed normal wall-clock time contains no data** (inter-burst gaps). By design, not dropout.
- Missing cells: **0** of 123,600. Duplicates: **1** byte-identical normal row (dropped, documented).
  No NaN, no rail/saturation, longest identical run 3 samples. `[VERIFIED]`

### 3.2 Channels
| Column | What it is | Normal stats |
|---|---|---|
| `AI0_Vibration` | zero-centred vibration; separates the two recordings most strongly at burst level | mean −0.0001, sd 0.0706 |
| `AI1_Vibration` | second zero-centred vibration channel | ≈1.7× the sd of AI0 |
| `AI2_Current` | motor current, strongly periodic | mean 1.45, sd 122.7 |

- **Current periodicity `[VERIFIED]`.** Averaged periodogram over 202 full-length normal bursts: peak at
  **0.6 Hz carrying 65.2% of band power** (0.4 and 0.8 Hz bins hold 17.3% each — leakage; resolution of a
  50-sample record at 10 Hz is 0.2 Hz). Mean within-burst autocorrelation over 452 normal bursts with ≥20
  samples: **r1 = 0.903, r4 = 0.055, r8 = −0.781** — sign change near lag 4.2, minimum near lag 8.3, i.e. an
  apparent period of **≈16.6 samples ≈ 0.60 Hz**. This is an **aliased fingerprint at 10 Hz**, not a measured
  motor or fault frequency. Physical cause unknown.
- **The fingerprint differs between recordings `[VERIFIED]`.** Abnormal: r1 = 0.460, r4 = 0.315, r8 = 0.021
  (13 bursts ≥20 samples), no 0.6 Hz peak (dominant bin 0.2 Hz at 25.9%, and only 5 abnormal bursts reach
  length 50, so this estimate is weak). Loss of current periodicity is a real discriminator — **and it is
  confounded with date and acquisition setup** (§5). Never call it a fault mechanism.
- **Vibration–current relation `[VERIFIED]`.** Burst-level log–log regression of RMS AI0 on RMS AI2 over 599
  normal bursts: **slope 0.687, Pearson r 0.619** — a stable sub-linear power law. In the abnormal recording
  it is **absent** (slope −0.303, r −0.151, 21 bursts). Current is a **load proxy**, not observed load.
- **Channel correlation, sample level `[VERIFIED]`.** normal AI0–AI1 = **+0.368**, abnormal AI0–AI1 =
  **−0.381** — a sign reversal with **no established cause** (phase change, sensor remount, or wiring
  difference would all produce it; all `[HYPOTHESIS]`). AI0–AI2 = 0.004 / 0.012 and AI1–AI2 = 0.001 / 0.034:
  current is essentially uncorrelated with vibration sample-by-sample, while correlating at burst-RMS level.
  The two live on different timescales.

### 3.3 Operating regimes — the thing we must not false-alarm on
Both are **label-free proxies** derived from the signals, not process variables.

- **`R_LOW` `[VERIFIED]`:** a sustained low-amplitude period, **normal bursts 472–559 (88 bursts, t = 59.90 to
  71.65 min)**. Per-burst RMS AI0 drops abruptly 0.0718 → 0.0288 at the 471→472 boundary and recovers
  0.0392 → 0.0706 at 559→560. Medians inside vs outside: RMS AI0 0.0377 vs 0.0733 (**1.95×**), RMS AI1 0.0441
  vs 0.1074, RMS AI2 86.0 vs 111.3. **Burst length does not change**, and all three channels drop together —
  an operating change, not a sensor fault. A rolling-25-burst scan finds **no other sustained regime**.
- **`LOAD_A / LOAD_B` `[VERIFIED]`:** per-burst RMS AI2 is bimodal (sharp mode 81–94, broad shoulder 100–190,
  trough ≈96). Cut at RMS AI2 < 96 → `LOAD_A`. This **alternates burst-to-burst across the whole recording**
  (289 / 310 in normal).
- **They interact, and this is the crux `[VERIFIED]`.** R_LOW is entirely LOAD_A (88/88), but it is **not
  merely** the already-seen low-load state: training LOAD_A bursts have median RMS AI0 **0.0563** (144
  bursts) while R_LOW bursts have **0.0377** (88) — a further 33% drop. **42.0% of R_LOW bursts fall below
  the 5th percentile of all training-burst RMS AI0.** A model trained outside R_LOW has seen low load but has
  never seen this deeper, sustained low-amplitude state. **R_LOW sits entirely in the test block.** This is
  precisely the "normal operating change" the task says not to false-alarm on.

### 3.4 The abnormal recording is not uniformly loud
- Burst mean current drifts monotonically: bursts 0–6 mixed (−142 … +73), 7–13 mostly negative (−185 … +97),
  14–20 all strongly positive (+47 … +272). `[VERIFIED]`
- Burst RMS AI0 spans 0.032 to 0.964, and **3 of 21 bursts (ids 3, 19, 20) sit below the 95th percentile of
  normal burst RMS AI0 (0.1037)** — the **hard positives**. Two of the three are in the last chronological
  third. `[VERIFIED]`
- 53 of 600 abnormal samples (8.83%) have robust |z| > 6 on AI0 within the abnormal file. Kept — this is the
  signal.

### 3.5 Imbalance
| Unit | Positive | Total | Positive fraction |
|---|---:|---:|---|
| Row | 600 | 20,600 | 2.91% |
| Burst | 21 | 620 | 3.39% |
| Burst, inside the reporting protocol | 21 pooled | 21 + 3 × 127 = 402 decisions | **5.22%** |

This reflects **how much data was supplied from each recording**, not a defect rate. Field prevalence is
unknown and must be reported as unknown.

---

## 4. The frozen protocol — every candidate must obey it
FROZEN 2026-09-28 at the G1 gate (`rules/EVALUATION.md` §E1–§E5, `rules/DATA.md` §D2.1). These are not
negotiable in this pass; design **inside** them.

1. **Canonicalize before any feature** (mandatory, every model and split):
   `AI0, AI1 := round(x, 4)`; `AI2 := round(x / 1.1920928955) * 1.1920928955`.
   Reason: the two files were written at different numeric precision, and "is `AI2` a multiple of
   `1e7/2²³`?" alone separates them at **100.00% vs 0.18% of rows** — a storage-format artefact that would
   hand any raw-value model **F1 = 1.00 at n = 1** with zero physical content. Raw values, grid/modulus
   residuals, decimal-place counts and string forms of the numbers are a **forbidden input class**.
2. **Forbidden in X:** `Equipment_state`, the row index, file name, absolute timestamp, split ID, and anything
   encoding absolute time (the two files are 5 days apart, so absolute time *is* the label).
3. **Causal prefix.** A decision at prefix length `n` on burst `b` uses **only samples 1…n of `b`** plus
   quantities fitted on **earlier accepted-normal bursts**. Final burst length, the next gap, later samples
   and whole-burst statistics are future information.
4. **Primary decision prefix `n = 4` (0.3 s).** Reported n ∈ {3, 4, 5, 10}; sweep 2…10 as sensitivity.
   Evaluable fractions: n=3 583/599 & 21/21 · **n=4 575/599 (96.0%) & 20/21 (95.2%)** · n=5 570/599 & 18/21 ·
   n=10 530/599 & 17/21. Undefined counts as "no alarm" and **stays in the denominator**, so **maximum
   attainable recall at n = 4 is 20/21 = 95.2%**.
5. **Splits.** Normal, chronological: **train 0–351 (352) / validation 352–471 (120) / test 472–598 (127)**;
   the val/test boundary sits exactly on the R_LOW edge, so **R_LOW is an unseen-regime stress test**.
   Abnormal: **3-fold rotation** over blocks **A = 0–6, B = 7–13, C = 14–20** (train / calibrate / report,
   rotate); headline is **pooled k/21** plus per-fold results — so **every detector is fitted 3 times**.
6. **Normal-alarm budget ≤ 1 alarming validation burst out of 120 = 0.83%**, under the **full sequential
   policy** (any check up to the decision prefix may alarm — 1% per check is not 1% per policy). A secondary
   operating point at 6/120 = 5% is reported alongside.
7. **Probability (§E5).** Target: P(burst belongs to the abnormal recording | first n samples). Supervised →
   `predict_proba`; normal-only → Platt scaling on the score, fitted on the fold's selection block (no
   isotonic, too few positives). Report Brier and a reliability table with bin counts and the calibration
   prevalence.
8. **Seeds ≥ 3** for anything stochastic; mean ± sd. **CPU only.** Anaconda/Jupyter; one Run-All notebook must
   regenerate everything (R6).

## 5. Constraints (`rules/CREATIVITY.md` §K3 — classify and exploit)

**Hard (cannot be changed; turn them into assets):** 10 Hz sampling, so no physical vibration-spectrum
interpretation; **one** abnormal recording, 5 days and 11 hours of day apart from the normal one, so the
date/acquisition confound can never be fully removed; no equipment ID, no product/lot/recipe column, no
failure time, no onset, no maintenance record; 3 channels only; ~4 days to the model-freeze date (2026-10-02
EOD) on CPU.

**Soft (question them):** that detection must be window-based; that one global threshold serves all bursts;
that all three channels deserve the same model; that magnitude is the signal; that longer prefixes are better;
that a single model must handle both regimes.

**Hidden (name them if you rely on them):** that the abnormal recording's differences are the fault rather
than the date; that burst 1 of a recording is comparable to burst 500; that a burst is a cycle; that current
and vibration should enter one feature vector despite living on different timescales.

**The confound you must address, not avoid.** Normal is 2022-07-12 at night; abnormal is 2022-07-17 in the
morning. Every difference between the files — including the precision artefact already removed, the current
periodicity loss, and the AI0–AI1 sign reversal — is confounded with date and acquisition setup. For any
signal your idea exploits, give **one discriminating check**: does the signal also separate early from late
normal bursts, or move within the normal day? If it cannot be tested, it becomes a written limitation.

**What the data cannot support** (do not propose it): time-to-failure estimation, cross-machine
generalisation, product-quality correlation, root-cause attribution, "detects failure N minutes in advance",
run-to-failure modelling, or anything requiring process variables or organizer input.

---

## 6. What to produce

Fill `templates/IDEA_CARD.md` for each idea. Aim for **4 cards** across **different mechanism families**
(count all reconstruction variants — AE/VAE/LSTM-AE and relatives — as one family). For every lens in your
assigned pack, produce at least one concrete candidate **or** write "nothing here" with a reason.

Each card must be concrete about:
- the **`[VERIFIED]` observation from §3** it rests on (quote the number);
- the **base model and the exact insertion point** (which layer, which decision stage, which channel);
- the effect on the **central tension** in §2 — earlier *and* fewer normal-change alarms, or which way it trades;
- the **OFF/ON ablation** that would measure its contribution at matched budget;
- what result would **falsify** it;
- the **rival explanations** to rule out, date/acquisition first;
- the **riskiest assumption** and a **≤ 1-day CPU pilot** that tests it;
- feasibility at **n = 4 samples** — a module that needs more parameters than samples is dead on arrival.

Do not score, rank, or reject ideas; convergence happens later and is not your job. Write in English.
