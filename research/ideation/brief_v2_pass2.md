# Ideation Brief v2 — KAMP 2026, Design Pass #2 (G4, bounded iterations)

Date 2026-09-30 · lead · for `ideator` agents only. Read **this file only** plus `COMPETITION.md`,
`rules/CREATIVITY.md` §K2/§K3/§K5/§K6 and `rules/CLAIMS.md` §C1. Do not read other brief versions, proposals,
reviews, experiment folders or `results/`. Per-burst abnormal outcomes are deliberately withheld from you.

## 1. Task and tension
Press hydraulic-pump motor: `AI0_Vibration` (upper), `AI1_Vibration` (lower), `AI2_Current`. Detect anomalies as
early as possible while keeping false alarms from **normal operating changes** low; R2 (40 pts) needs a
probability. **We already have a fixed backbone B. You are proposing one small module inserted into B** that
dissolves the "earlier vs fewer normal-change false alarms" tension — not a new backbone, not a threshold change.

## 2. Data facts `[VERIFIED]`
- Normal file 2022-07-12 (599 bursts), abnormal file 2022-07-17 (21 bursts). Bursts are triggered, fixed-rate
  0.1 s, ≤ 50 samples; median length 37 (normal). One continuous session per file.
- Current is strongly periodic within a burst: apparent period ≈ 16.6 samples (≈ 0.6 Hz aliased fingerprint at
  10 Hz), within-burst autocorrelation r1 0.90, r8 −0.78 (normal). Physical cause unknown.
- Burst-level log–log slope of RMS AI0 on RMS AI2 over normal bursts: 0.687 (r 0.62) — a stable sub-linear
  vibration–current relation. Current is a **load proxy**, not measured load. Sample-level vibration–current
  correlation ≈ 0.
- Per-burst RMS AI2 is bimodal (low-load mode 81–94, shoulder 100–190) and alternates burst-to-burst.
- A sustained low-amplitude normal regime exists **only in the held-out test block**; there is no development
  evidence about it — do not design against it.
- Every difference between the two files is confounded with date and acquisition setup; the files were also
  written at different numeric precision (removed by a mandatory canonicalization). This cannot be fully removed.

## 3. Frozen protocol (design inside it)
Causal prefix only: a decision at n uses samples 1..n of the burst plus quantities fitted on earlier normal
training bursts. Primary decision n = 4 (0.3 s); sequential checks at k = 2, 3, 4 (alarm at the first check whose
score exceeds its threshold). Normal split: train 0–351 (fit), validation 352–471 (thresholds), test 472–598
(already consumed). Budget: ≤ 1 alarming validation burst of 120 under the whole sequential policy (secondary
6/120). Parameters estimated on the current prefix must number fewer than n. Forbidden inputs: labels, time,
row index, file identity, numeric-precision artefacts. CPU only; freeze in ~2 days.

## 4. Backbone B and its measured limitations
**B** = squared Mahalanobis distance (pseudo-inverse) of 15 standardized prefix features — per channel mean, sd,
min, max, mad1 (mean |first difference|) — fitted on normal train; one threshold per check k from validation.

Measured on development data `[VERIFIED]`:
1. **Abnormal side (aggregate only):** B does not alarm on every abnormal burst within 0.3 s, and alarms on some
   only at the 3rd or 4th sample. Removing all current features lowers detection. Per-burst details withheld.
2. **Within-day non-stationarity of normal data:** fit on the earliest 132 train bursts, threshold on the next
   44, report on the last 176 train bursts → **22/176 = 12.5%** alarms; the reverse direction → **5/176 = 2.8%**
   (4.4×). The forward alarms concentrate in **high prefix current** (17/54 = 31.5% vs 4/113 = 3.5%).
3. **Validation alarms (6/120 budget) are all high-current bursts** (6/38 in high current × high vibration vs
   0/78 elsewhere; exploratory slice).
4. The three current level features (mean, min, max) are nearly collinear (r 0.86–0.995); at k = 2 the 15×15
   covariance has rank 6.
5. Each per-check threshold is set by a single extreme validation burst.

**Already tested — do not propose these or variants:** judging each channel's marginal distance separately
under one shared budget (earlier on some bursts, but more later-day normal alarms); explaining the high-current
alarms by where the 4-sample prefix falls in the current waveform (not supported); explaining them by a larger
spread of current features later in the day (not supported); any threshold lowering/raising/reordering; swapping
the backbone for robust-covariance, isolation-forest or supervised classifiers (compared earlier).

## 5. What to produce
Up to **4 idea cards** (`templates/IDEA_CARD.md`) from **different mechanism families**, each naming which
limitation in §4 it addresses, its exact insertion point in B, a falsifying check that uses **only normal
train/validation data or aggregate counts** (≤ a few hours CPU), and the rival/no-change explanation. No
synthetic data. For every lens in your pack, give a candidate or "nothing here" with a reason.
