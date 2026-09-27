# Data Contract v1 — KAMP 2026 (G1)

Author: `data-engineer` · Date: 2026-09-28 · Branch: `kampye`
Status: **APPROVED at the G1 gate, 2026-09-28**, with one team override — §16 row 5, primary decision
prefix **n = 5 → n = 4**. All other rows approved as written. The §16 table below is kept verbatim as it was
proposed; the decision, the override and one correction to row 5's wording are recorded in
`research/DECISIONS.md`, and the frozen values now live in `rules/EVALUATION.md` §E1–§E2 and `rules/DATA.md` §D2.
Serves rubric row **R1** (15 pts) and fixes the protocol that every later comparison uses.

Reproduce everything in this file with:

```
python src/kamp/data_audit.py        # tables -> results/g1/, manifest -> data/processed/
PYTHONPATH=src python -m kamp.data_relations   # results/g1/11_relations.csv
python src/kamp/data_audit_figs.py   # results/g1/fig_g1_overview.png
```

Evidence tags follow `rules/CLAIMS.md` §C1. Every `[VERIFIED]` number below was produced by
those three scripts in this repository on 2026-09-28. Counts carry a unit and a denominator
(`rules/EVALUATION.md` §E7).

---

## 1. Integrity and inventory

`[VERIFIED]` — `results/g1/01_integrity.csv`, `results/g1/02_inventory.csv`

| File | Size (bytes) | SHA-256 | Matches `data/raw/README.md` |
|---|---:|---|---|
| `press_data_normal.csv` | 1,211,960 | `f2d61cb3…45b0a7` | yes |
| `outlier_data.csv` | 38,823 | `9fad8c23…35ed2e` | yes |

Neither file is a 0-byte placeholder. **Proceed** (skill step 1 gate passed).

| Property | `press_data_normal.csv` | `outlier_data.csv` |
|---|---|---|
| Rows | 20,000 | 600 |
| Columns | 6 (unnamed index, `TimeStamp`, `AI0_Vibration`, `AI1_Vibration`, `AI2_Current`, `Equipment_state`) | same |
| Unnamed index | exactly `0…n-1`, no gaps | exactly `0…n-1`, no gaps |
| Time span | 2022-07-12 00:00:00.019 → 01:16:55.828 (4,615.809 s) | 2022-07-17 10:51:07.943 → 10:53:53.540 (165.597 s) |
| `Equipment_state` | `0` × 20,000 (100%) | `1` × 600 (100%) |
| Missing cells | 0 / 120,000 (0.000%) | 0 / 3,600 (0.000%) |
| Non-finite signal values | 0 / 60,000 (0.000%) | 0 / 1,800 (0.000%) |
| Timestamps non-decreasing | yes | yes |
| Negative `dt` | 0 | 0 |

Channel ranges `[VERIFIED]`:

| Channel | normal min / max / sd | abnormal min / max / sd |
|---|---|---|
| `AI0_Vibration` | −0.3146 / 0.3517 / 0.0706 | −1.5027 / 1.8032 / 0.4479 |
| `AI1_Vibration` | −0.3665 / 0.3998 / 0.1189 | −0.7513 / 0.5093 / 0.2412 |
| `AI2_Current` | −271.57 / 273.24 / 122.66 | −399.35 / 538.83 / 153.17 |

No column has a documented physical unit. The channel units are **unknown** (see §13).

---

## 2. Production unit (R1: "생산단위")

`[VERIFIED]` — `results/g1/05_gap_table.csv`, `06_bursts_normal.csv`, `07_bursts_abnormal.csv`

| Unit | Definition in this dataset | Count |
|---|---|---|
| **Row (sample)** | one 3-channel measurement at one timestamp; nominal period 0.1 s (10 Hz) | 20,000 normal / 600 abnormal |
| **Burst** | maximal run of consecutive rows with `dt ≤ 0.2 s` (§4) | 599 normal / 21 abnormal |
| **Recording** | one CSV file = one continuous acquisition session on one date | 1 normal / 1 abnormal |
| **Prefix (n)** | the first `n` rows of one burst — the only thing a decision at length `n` may use | — |
| **Window** | not used as a primary unit; any window must lie inside one burst (`rules/DATA.md` §D4) | — |
| **Physical event** | **not observable.** No failure time, no onset, no maintenance record. | 0 |

**Is one burst one press cycle? `[HYPOTHESIS]`** Evidence for:
burst-start-to-next-burst-start period is tightly clustered — normal median 7.96 s (min 1.55, max 17.64,
mean 7.71 s over 598 intervals), abnormal median 8.13 s (min 6.68, max 9.86, mean 8.21 s over 20 intervals);
burst duration is capped at exactly **4.9 s = 49 × 0.1 s** and burst length at exactly **50 samples** in
*both* recordings, which is the signature of a triggered, fixed-length acquisition rather than of a
free-running recorder. A machine cycle of ~8 s with a 5 s capture window per cycle is consistent with press
operation. Evidence against / unresolved: 9 normal bursts contain a single sample, and normal inter-burst
gaps run up to 16.6 s — i.e. some cycles were missed or the trigger failed, so burst count is **not** a
reliable cycle count. **Falsifier:** a machine cycle-time record or trigger configuration from the organizer.
Until then, report "599 bursts", never "599 press cycles".

**A burst is a segmentation, not an event.** 21 abnormal bursts are 21 segments of **one** abnormal
recording, not 21 failures (`rules/CLAIMS.md` §C6).

Burst-length distribution `[VERIFIED]`:

| | n bursts | min | p5 | p25 | median | p75 | max | mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| normal | 599 | 1 | 5 | 20 | 37 | 50 | 50 | 33.39 |
| abnormal | 21 | 3 | 4 | 15 | 28 | 47 | 50 | 28.57 |

---

## 3. Time–equipment–product relationships (R1: "시간·설비·제품 간 관계")

`[VERIFIED]` unless marked.

- **Time — within recording.** Normal covers 76.9 min of one night (00:00–01:17). Sampling inside a burst is
  exactly 0.1 s with no jitter (the set of within-burst `dt` values is `{0.1}` after de-duplication, 19,400
  intervals normal / 579 abnormal). There is **one** sustained operating-regime change (§9), no monotonic
  within-day drift in burst RMS (rolling-25 median of RMS AI0 stays in 0.069–0.083 outside the regime).
- **Time — between recordings.** The two files are **5 days apart** (07-12 vs 07-17) and at different times of
  day (00:00 night vs 10:51 morning). This is the central confound (§13).
- **Equipment.** There is **no equipment ID column**. Both files are asserted by the task statement to be the
  same press hydraulic-pump motor; the data cannot confirm this. Consequence: we cannot separate
  machine-to-machine variation from fault, and we cannot do leave-one-machine-out validation.
- **Product.** There is **no product, lot, part, recipe, or order column**. Consequence: rubric R3's
  "process conditions" cannot be real process variables. They must be **observable proxies** derived from the
  signals themselves (§9, `rules/EVALUATION.md` §E11) and must be labelled as proxies in the report.
- **Sensor layout.** No channel-to-axis mapping (radial/axial), no sensor position, no sampling-rate
  specification, no calibration constants. Consequence: no physical vibration-spectrum interpretation is
  possible at 10 Hz (`rules/CLAIMS.md` §C4).

What the data therefore **cannot** support: time-to-failure estimation, cross-machine generalisation,
product-quality correlation, root-cause attribution, and any claim of detecting a failure "N minutes in
advance" (`rules/CLAIMS.md` §C2).

---

## 4. Timestamps, gaps, and the burst rule

`[VERIFIED]` — `results/g1/05_gap_table.csv`

The `dt` distribution is **strictly bimodal with an empty decade between the modes**:

| File | within-burst `dt` | largest within-burst `dt` | smallest between-burst gap | `dt` values in (0.1 s, 1.5 s) |
|---|---|---:|---:|---:|
| normal | exactly 0.1 s (19,398 / 19,998 intervals) | 0.100 s | **1.545 s** | **0** |
| abnormal | exactly 0.1 s (579 / 599 intervals) | 0.100 s | **1.780 s** | **0** |

Burst counts versus threshold:

| gap threshold (s) | 0.12 | 0.15 | **0.2** | 0.3 | 0.5 | 1.0 | 1.5 | 1.6 | 1.7 | 2.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| normal bursts | 599 | 599 | **599** | 599 | 599 | 599 | 599 | 596 | 580 | 485 |
| abnormal bursts | 21 | 21 | **21** | 21 | 21 | 21 | 21 | 21 | 21 | 19 |

**Decision: keep `dt > 0.2 s`.** The result is *invariant over the whole range 0.11 s – 1.54 s* — a factor of
14 in threshold produces identical segmentation. 0.2 s sits with a 2× margin above the sampling period and a
7.7× margin below the smallest real gap. This is the most robust protocol value in the contract; the
`0.15 / 0.2 / 0.3` sensitivity sweep required by §E1 is **already run above and is a no-op** (599/21 at all
three). Rejected: 1.6 s or higher, which would start merging genuinely separate acquisitions (599→596→580→485)
with no principled reason.

---

## 5. Variable meaning and channel relationships

`[VERIFIED]` — `results/g1/11_relations.csv`

| Column | Meaning (evidence) | Tag |
|---|---|---|
| unnamed index | file row counter, `0…n-1`; **forbidden in X** (`rules/DATA.md` §D2) | `[VERIFIED]` |
| `TimeStamp` | acquisition time, ms resolution; **absolute value forbidden in X** (encodes the file, hence the label) | `[VERIFIED]` |
| `AI0_Vibration` | zero-centred oscillating vibration channel (normal mean −0.0001, sd 0.0706); the channel that separates the two recordings most strongly at burst level | `[VERIFIED]` |
| `AI1_Vibration` | second zero-centred vibration channel, ~1.7× the sd of AI0 in normal data | `[VERIFIED]` |
| `AI2_Current` | motor-current channel; strongly periodic, zero-centred in the normal recording (mean 1.45, sd 122.7) | `[VERIFIED]` |
| `Equipment_state` | constant per file (0 normal / 1 abnormal); it is a **file label, not a time-resolved state**; **forbidden in X** | `[VERIFIED]` |

**Current periodicity `[VERIFIED]`.** Averaging the Hann-windowed periodogram over the 202 normal bursts of
length 50: the peak is at **0.6 Hz carrying 65.2% of band power**, with 17.3% each in the 0.4 and 0.8 Hz bins
(spectral leakage; the frequency resolution of a 50-sample record at 10 Hz is 0.2 Hz). Mean within-burst
autocorrelation over 452 normal bursts with ≥20 samples: r1 = 0.903, r4 = 0.055, r8 = −0.781 — a sign change
near lag 4.2 and a minimum near lag 8.3, i.e. an apparent period of **≈16.6 samples = 1.66 s ≈ 0.60 Hz**.
This is an **aliased fingerprint** at 10 Hz sampling, not a measured motor or fault frequency
(`rules/CLAIMS.md` §C4). Physical cause: unknown, `[HYPOTHESIS]` only.

**The fingerprint differs between recordings `[VERIFIED]`.** Abnormal bursts show r1 = 0.460, r4 = 0.315,
r8 = 0.021 (13 bursts ≥20 samples) and no 0.6 Hz peak (dominant bin 0.2 Hz, 25.9%; only 5 abnormal bursts
reach length 50, so the spectrum estimate is weak). The loss of current periodicity is a genuine and
potentially useful discriminator — **but it is confounded with date and acquisition setup** (§13) and
must never be described as a fault mechanism.

**Vibration–current relation `[VERIFIED]`.** Burst-level log–log regression of RMS AI0 on RMS AI2 over 599
normal bursts: **slope 0.687, Pearson r 0.619**. A positive sub-linear power law is confirmed. Current is a
**load proxy**, not observed load (`rules/CLAIMS.md` §C4). In the abnormal recording the relation is absent
(slope −0.303, r −0.151, 21 bursts) — consistent with vibration there being driven by something other than load.

**Channel correlation, sample level `[VERIFIED]`.** normal AI0–AI1 = **+0.368**, abnormal AI0–AI1 = **−0.381**
(sign reversal). AI0–AI2 = 0.004 / 0.012 and AI1–AI2 = 0.001 / 0.034, i.e. current is essentially uncorrelated
with vibration sample-by-sample (they live on different timescales) while correlating at burst-RMS level.
The AI0–AI1 sign reversal is a strong `[VERIFIED]` observation with **no established cause**; a phase change,
a sensor remount, or a wiring difference between the two acquisitions would all produce it `[HYPOTHESIS]`.

---

## 6. Missing, duplicate, invalid, and outlier values (R1: "결측·중복·이상치")

`[VERIFIED]` — `results/g1/02_inventory.csv`, `04_dropped_duplicate_rows.csv`

**Missing.** 0 missing cells in 120,000 normal + 3,600 abnormal cells (0.000%). No imputation is needed.
*Missing in time*, however, is substantial and structural: 4,615.8 s of normal wall-clock time contains
19,999 samples ≈ 2,000 s of acquisition, so **56.7% of the elapsed normal period has no data** (the
inter-burst gaps). This is by design of a triggered acquisition, is **not** imputed, and is **not** evidence of
sensor dropout (`rules/CLAIMS.md` §C4).

**Duplicates.**

| Check | normal | abnormal |
|---|---:|---:|
| Duplicate timestamps | **1** / 19,999 intervals | 0 / 599 |
| Rows identical in timestamp + 3 signals + state | **1** / 20,000 (0.005%) | 0 / 600 |
| Zero `dt` | 1 | 0 |

The single duplicate is rows 11,564 and 11,565, both `2022-07-12 00:43:33.196`,
`AI0=-0.043437, AI1=-0.010376, AI2=86.722504`. It is byte-identical, so it is a **logger double-write**, not
two measurements. **Treatment: drop the second copy** (1 row, 0.005% of normal rows), because a `dt = 0`
interval breaks every difference-based feature. Burst count is unaffected (599 before and after); one burst
loses one sample. Logged in `results/g1/04_dropped_duplicate_rows.csv`.

**Outlier classification (`rules/DATA.md` §D7 — classify before removing).**

| Class | Finding | Count / denominator | Action |
|---|---|---|---|
| Impossible measurement | none: no NaN, no ±inf, no rail/saturation (each channel's extreme value occurs 1–4 times, never as a clipped plateau), no stuck sensor (longest run of identical consecutive values = 3 samples, in normal AI2) | 0 / 20,600 rows | none |
| Legitimate operating change | the R_LOW regime, 88 normal bursts (§9) | 88 / 599 bursts | **keep**, tag as a regime |
| Suspicious but plausible | 9 normal bursts of length 1 and 7 of length 2 — truncated acquisitions | 16 / 599 bursts (2.7%) | **keep**; they become *undefined/abstain* at n ≥ 2 and stay in the denominator (§10) |
| Suspicious but plausible | the duplicate row above | 1 / 20,000 (0.005%) | drop the second copy, documented |
| Candidate anomaly | 53 abnormal samples with robust \|z\| > 6 on AI0 (MAD-scaled within the abnormal file) | 53 / 600 (8.83%) | **keep** — this is the signal we are trying to detect |

**No value is deleted for being rare.** Total rows removed: **1 / 20,600 (0.005%)**.

---

## 7. Acquisition-precision leakage — the most important finding of this audit

`[VERIFIED]` — `results/g1/03_leakage_probe.csv`. **This is new; it was not in the carried-over findings.**

The two CSVs were written with **different numeric precision on all three channels**, and either difference
alone is a **100%-accurate, single-sample classifier of which file a row came from**:

| Probe | Rule | normal (% of 20,000 rows) | abnormal (% of 600 rows) |
|---|---|---:|---:|
| **L1** | `AI2_Current` is an integer multiple of `1e7 / 2²³ = 1.1920928955` | **0.18%** | **100.00%** |
| **L2a** | `AI0_Vibration` is an integer multiple of `1e-6` | **100.00%** | **1.50%** |
| **L2b** | `AI1_Vibration` is an integer multiple of `1e-6` | **100.00%** | **0.83%** |

The abnormal current sits exactly on a 24-bit ADC grid (max residual 5.1 × 10⁻⁵ of one step over all 600
rows); the normal current does not (mean residual 0.250 steps, i.e. uniformly off-grid) and is instead
rounded to ~5 decimal places. Symmetrically, the normal vibration channels are rounded to 6 decimals while
the abnormal ones carry full float64 text.

**Why this matters.** Any model with access to raw values — a tree on raw samples, a k-NN, anything using
`x mod q`, or a reconstruction model that can memorise a value lattice — can reach F1 = 1.00 at prefix
length **n = 1** by reading the file's formatting, with zero physical content. Rule 9 of `CLAUDE.md`
("100% → suspect a bug first") would have been triggered late; this finding pre-empts it.

**Mandatory preprocessing (applies to every model, every split, every synthetic generator).**
Snap **both** files to the same canonical grids, before any feature is computed:

```
AI0_Vibration, AI1_Vibration := round(x, 4)                       # 1e-4 grid
AI2_Current                  := round(x / 1.1920928955) * 1.1920928955
```

Implemented once in `src/kamp/data_audit.py::canonicalize()` and applied there before burst assignment.
After canonicalization all three probes return **100.00% for both files** (`results/g1/03_leakage_probe.csv`,
stage `canonicalized`) — the discriminator is destroyed.

**Information cost `[VERIFIED]`:** maximum absolute change is 5 × 10⁻⁵ on vibration and 0.596 on current,
i.e. **≤ 0.49% of one channel standard deviation** in the normal file and ≤ 0.02% in the abnormal file.
Negligible relative to any real effect.

**Residual risk.** Canonicalization removes the *grid* fingerprint. It does not prove that the two
acquisitions used the same gain or anti-alias filter; if they did not, the current channel's *scale* may
also differ between files, which no preprocessing can undo. Kept as an unresolved ambiguity (§14).

---

## 8. Imbalance (R1: "불균형")

`[VERIFIED]`

| Unit | Positive | Total | Positive fraction |
|---|---:|---:|---|
| Row | 600 | 20,600 | **2.91%** |
| Burst | 21 | 620 | **3.39%** |
| Burst, evaluable at n = 5 | 18 | 588 | 3.06% |
| Burst, within the reporting protocol (§11) | 21 pooled | 21 + 3 × 127 = 402 decisions | **5.22%** |

**This imbalance is an artefact of how much data was supplied from each recording, not a measured defect
rate.** Field prevalence is unknown and must be stated as unknown wherever a probability is reported
(`rules/EVALUATION.md` §E5). Do not describe 2.91% as "the anomaly rate of the process".

---

## 9. Operating regimes (label-free, from signal summaries over time)

`[VERIFIED]` — `data/processed/split_manifest_v1.csv`, `results/g1/fig_g1_overview.png`

Two independent, label-free proxies were found. Both are **proxies** (`rules/DATA.md` §D8,
`rules/EVALUATION.md` §E11), not process variables.

**(a) `R_LOW` — a sustained low-amplitude period. The `[TRANSMITTED]` claim is CONFIRMED and sharpened.**
Per-burst RMS AI0 drops abruptly at the burst 471 → 472 boundary (0.0718 → 0.0288) and recovers at
559 → 560 (0.0392 → 0.0706). The regime is **normal bursts 472–559 inclusive — 88 bursts, t = 59.90 to
71.65 min** from the first sample. (Transmitted said "≈61–71 min": confirmed, with the start 1.1 min earlier.)

| | n bursts | median RMS AI0 | median RMS AI1 | median RMS AI2 | median length |
|---|---:|---:|---:|---:|---:|
| R_LOW (472–559) | 88 | 0.0377 | 0.0441 | 86.0 | 39 |
| R_HIGH (all others) | 511 | 0.0733 | 0.1074 | 111.3 | 36 |
| ratio | | **1.95×** | 2.44× | 1.29× | — |

All three channels drop together and burst length does not change, so this is an operating change, not a
sensor fault. A rolling-25-burst median scan over the whole recording finds **no other sustained regime**
(RMS AI0 rolling median range outside R_LOW: 0.069–0.083).

**(b) `LOAD_A / LOAD_B` — a per-burst load proxy, present throughout.** The per-burst RMS AI2 histogram is
bimodal: a sharp mode at 81–94 and a broad shoulder at 100–190, with the trough at ≈96. Cut at
**RMS AI2 < 96 → `LOAD_A`, else `LOAD_B`**. Unlike R_LOW this alternates burst-to-burst across the entire
recording (normal: 289 LOAD_A / 310 LOAD_B).

**(c) The two proxies interact, and this matters for the split.** R_LOW is **entirely** LOAD_A (88/88). But
R_LOW is **not merely** a run of the already-seen low-load state: train LOAD_A bursts have median RMS AI0
**0.0563** (144 bursts) whereas R_LOW bursts have median **0.0377** (88 bursts) — a further 33% reduction.
So a model trained outside R_LOW *has* seen low-load bursts, but has *not* seen this deeper, sustained
low-amplitude state. 42.0% of R_LOW bursts fall below the 5th percentile of all training-burst RMS AI0.
This is exactly the "normal operating change" the task statement asks us not to false-alarm on.

**(d) Abnormal-recording structure `[VERIFIED]`.** Burst mean current drifts monotonically across the
recording: bursts 0–6 mixed (−142 … +73), bursts 7–13 mostly negative (−185 … +97), bursts 14–20 all
strongly positive (+47 … +272). Burst RMS AI0 spans 0.032 to 0.964, and **3 of 21 bursts (ids 3, 19, 20) sit
below the 95th percentile of normal burst RMS AI0 (0.1037)** — the abnormal recording is *not* uniformly
high-amplitude, and those three bursts are the hard positives. Two of the three are in the last chronological
third (§11).

---

## 10. Causal prefix features (`rules/DATA.md` §D6)

A decision at prefix length `n` on burst `b` may use **only** samples `1…n` of `b`, plus quantities fitted on
**earlier accepted-normal bursts**. Final burst length, the next gap, later samples, and whole-burst
statistics are future information and are forbidden.

For a canonicalized prefix `x = (x₁ … xₙ)` of one channel:

| Feature | Formula | min n | Undefined when | Score direction |
|---|---|---:|---|---|
| `mean` | `(1/n) Σ xᵢ` | 1 | never | two-sided |
| `absmax` | `maxᵢ \|xᵢ\|` | 1 | never | higher = more anomalous |
| `rms` | `sqrt((1/n) Σ xᵢ²)` | 1 | never | two-sided (see §9c) |
| `std` | `sqrt(Σ (xᵢ − x̄)² / (n−1))` | **2** | never (no zero-variance prefix exists, §10 note) | two-sided |
| `p2p` | `max xᵢ − min xᵢ` | **2** | never | higher = more anomalous |
| `mad1` | `(1/(n−1)) Σ_{i≥2} \|xᵢ − x_{i−1}\|` | **2** | never | higher = more anomalous |
| `slope` | OLS slope of `xᵢ` on `i` | **2** | never | two-sided |
| `r1` | `Σ_{i=2..n}(xᵢ−x̄)(x_{i−1}−x̄) / Σ_{i=1..n}(xᵢ−x̄)²`, `x̄` = prefix mean | **3** | denominator = 0 | lower = more anomalous (§5) |
| `crest` | `absmax / rms` | 1 | `rms = 0` | higher = more anomalous |
| `ratio01` | `rms(AI0) / rms(AI1)` | 1 | `rms(AI1) = 0` | two-sided |

**Undefined / abstain accounting `[VERIFIED]`.** Zero-variance prefixes **never occur** in either file at
n ∈ {3, 5, 10} (0 of 583 / 570 / 530 normal and 0 of 21 / 18 / 17 abnormal prefixes). The **only** undefined
cause is `burst length < n`:

| n | seconds from first sample | normal evaluable | abnormal evaluable |
|---:|---:|---|---|
| 2 | 0.1 | 590 / 599 (98.5%) | 21 / 21 (100.0%) |
| 3 | 0.2 | 583 / 599 (97.3%) | 21 / 21 (100.0%) |
| **4** | **0.3** | **575 / 599 (96.0%)** | **20 / 21 (95.2%)** |
| **5** | **0.4** | **570 / 599 (95.2%)** | **18 / 21 (85.7%)** |
| 7 | 0.6 | 558 / 599 (93.2%) | 18 / 21 (85.7%) |
| **10** | **0.9** | **530 / 599 (88.5%)** | **17 / 21 (81.0%)** |
| 12 | 1.1 | 511 / 599 (85.3%) | 16 / 21 (76.2%) |

Per `rules/EVALUATION.md` §E4, an undefined burst counts as "no alarm" and **stays in the denominator**.
**Consequence to state before any model runs: at n = 5 the maximum attainable recall is 18/21 = 85.7%,
and at n = 4 it is 20/21 = 95.2%.** Two abnormal bursts have length exactly 4.

**Reference quantities** (scalers, frequency references, normal templates, thresholds, calibrators) are fitted
on the **normal train block only** and are never re-estimated on the prefix being scored (`rules/EVALUATION.md`
§E1, last two rows). A fitted per-prefix feature must estimate fewer than `n` parameters.

---

## 11. Split decision

Decided from the data contract only. **No model exists in this repository and no model output was consulted**
(`rules/EVALUATION.md` §E0, §E2 criterion 2). Machine-readable:
`data/processed/split_manifest_v1.csv` (620 rows; columns `burst_id, recording, burst, start_ts, end_ts,
duration_s, n_samples, split, rotation_block, role, regime, load_proxy, label, split_sensitivity_B,
rms_AI0, rms_AI1, rms_AI2, mean_AI2, p2p_AI0, t_start_min, t_end_min`).

### 11.1 Normal recording — chronological, boundary placed at the regime edge

| Split | Burst IDs | n bursts | % of 599 | samples | R_HIGH | R_LOW | LOAD_A / LOAD_B | len ≥ 5 | Role |
|---|---|---:|---:|---:|---:|---:|---|---:|---|
| train | 0 – 351 | **352** | 58.8% | 11,752 | 352 | 0 | 144 / 208 | 332 | fit scalers, templates, normal-only models |
| val | 352 – 471 | **120** | 20.0% | 3,877 | 120 | 0 | 40 / 80 | 114 | thresholds, model selection, calibration |
| test | 472 – 598 | **127** | 21.2% | 4,370 | 39 | **88** | 105 / 22 | 124 | report once |

Check against the §E2 criteria, in their priority order:

1. **Chronology kept.** Three contiguous blocks in burst-ID (= time) order. No shuffling. ✔
2. **Blind to models.** Boundaries come from the gap rule and the RMS-AI0 regime edge only. ✔
3. **Budget resolution.** Validation has 120 normal bursts → resolution **1/120 = 0.83%**, so a 1% budget is
   representable (≥ ~100 required). ✔
4. **Every regime evaluable where it lands.** R_LOW: 88 bursts in test (≥ 20 ✔). R_HIGH: 352 train / 120 val /
   39 test (≥ 20 in every block ✔). LOAD_A and LOAD_B each have ≥ 20 bursts in train and val; in test,
   LOAD_B has 22 (≥ 20 ✔) and LOAD_A has 105. ✔
5. **Trade-off — stated explicitly, and it is the reason the default was changed.** The PROPOSED 60/20/20
   default puts the val/test boundary at burst 479, i.e. **inside** R_LOW, giving val 7 regime bursts and test
   81. Seven bursts is far below the ≥ 20 guide, so the default **fails criterion 4** — it neither lets the
   threshold see the regime nor keeps the regime cleanly unseen. Moving the boundary to burst 472 (the exact
   regime edge) resolves this. Of the two clean resolutions we take **"regime unseen until test"** because
   `COMPETITION.md` §3 names "reducing false alarms caused by normal operating changes" as a primary task
   goal, and measuring that on a regime the threshold was tuned on is a materially weaker test; test is also
   larger (127 vs 79 bursts → FP resolution 0.79% vs 1.27%). Cost, stated plainly: **thresholds are calibrated
   without ever seeing R_LOW, so the validation alarm budget is not guaranteed to transfer to the test
   block.** That gap is itself a reportable result.
6. **Per-regime reporting.** Test results are reported for R_LOW (88) and R_HIGH (39) separately as well as
   overall, always with exposure. ✔

**Pre-registered sensitivity split B ("regime seen in validation")** — already in the manifest as
`split_sensitivity_B`, to be run once the main pipeline works (RECOMMENDED, not ESSENTIAL):
train 0–399 (400), val 400–519 (120: 72 R_HIGH + 48 R_LOW), test 520–598 (79: 40 R_LOW + 39 R_HIGH).
It satisfies criteria 1–4 too; it is the other side of the criterion-5 trade-off.

### 11.2 Abnormal recording — 3 chronological blocks, **rotation**

| Block | Burst IDs | n | lengths | len ≥ 5 | mean current |
|---|---|---:|---|---:|---|
| A | 0 – 6 | 7 | 4, 50, 47, 31, 18, 3, 50 | 5/7 | −142 … +73 (mixed) |
| B | 7 – 13 | 7 | 40, 25, 8, 4, 50, 42, 28 | 6/7 | −185 … +97 (mostly negative) |
| C | 14 – 20 | 7 | 15, 50, 50, 36, 24, 10, 15 | 7/7 | +47 … +272 (all positive) |

| Fold | positives for training (labelled models only) | selection + calibration | reported once |
|---|---|---|---|
| 1 | A | B | **C** |
| 2 | B | C | **A** |
| 3 | C | A | **B** |

**Decision: rotation, not the fixed 7/7/7.** Two data facts, both known before any model exists, make the
fixed split fragile:
- **Blocks are not exchangeable.** Burst mean current drifts monotonically across the recording (§9d), so
  block C is systematically different from A and B. Under fixed 7/7/7, C is the report block and no model
  ever trains on that condition.
- **The hard positives are unevenly placed.** Of the 3 abnormal bursts whose RMS AI0 lies inside the normal
  range (ids 3, 19, 20), **2 are in block C**. A fixed split would concentrate the difficulty in the single
  reported block.
- Small-count arithmetic (§E2): 7 reported bursts → 1 burst = **14.3 recall points**; 21 pooled → 1 burst =
  **4.8 points**.

Rotation keeps chronological blocks, reports every abnormal burst exactly once by a model that never saw it,
and makes the headline a pooled **k/21**. Cost: three fits per detector (cheap at this data size) and the
obligation to report per-fold results alongside the pooled number. **Headline framing stays
"one recording, k/21 bursts"** (`rules/CLAIMS.md` §C6).

Block boundaries stay at the natural 7/7/7 chronological positions; the len ≥ 5 evaluability is 5/6/7 per
block and the asymmetry is reported rather than engineered away.

**Pooled metric definition (needed because the normal test block is reused across folds):** pooled TP/FN over
the **21** abnormal bursts (each scored by the fold that did not see it); pooled FP/TN over **3 × 127 = 381**
normal test-burst decisions. Positive fraction of the pooled report set = 21/402 = **5.22%**; F1 depends on
this ratio and it must be printed next to every F1 (`rules/EVALUATION.md` §E4).

---

## 12. Leakage checklist

| # | Rule | Status | How it is enforced |
|---|---|---|---|
| 1 | `Equipment_state` never in X (§D2) | ✔ | it is constant per file; it exists only as `label` in the manifest |
| 2 | Unnamed row index never in X (§D2) | ✔ | renamed `row_index`, not exported to features |
| 3 | Absolute timestamp / date never in X (§D2) | ✔ | only *relative* within-burst position may be used; `start_ts`, `t_start_min` in the manifest are for split bookkeeping and slicing, **not** model inputs |
| 4 | File name / split ID / scenario ID never in X | ✔ | not exported |
| 5 | **Acquisition precision never in X (new, §7)** | ✔ | `canonicalize()` runs before any feature; probe table re-run each time as a regression test |
| 6 | Split by original burst ID before fitting anything (§D5) | ✔ | manifest written before any model; every derived sample inherits its parent burst's split |
| 7 | Scalers / templates / frequency references / thresholds / calibrators fitted on train (thresholds and calibration on val) only (§D5, §E3) | to enforce at G3 | one loader that returns train-only fitting data |
| 8 | No window or prefix across a burst boundary; no interpolation across gaps (§D4) | ✔ | features consume one burst's array only |
| 9 | Causal prefix: no final length, no next gap, no whole-burst statistic (§D6) | to enforce at G3 | feature functions take `x[:n]`, never the full burst |
| 10 | Test touched once, and never to set a threshold (§E3) | to enforce at G5/G6 | test block loaded only by the reporting script |
| 11 | Matching/conditioning not on the most discriminative feature (§D8) | ✔ | slices use RMS AI2 (load proxy, r = 0.62 with AI0) and burst length, not RMS AI0 |
| 12 | Every derived/synthetic sample stays in its parent's split (§D5) | to enforce if synthetic is approved | generator reads the manifest |

Rows marked "to enforce at G3/G5" are code obligations, not yet satisfied — they are listed so the critic can
check them.

---

## 13. Confounding statement (must be copied into the report's limitations)

The normal and abnormal data differ **simultaneously** in at least five ways, and this dataset cannot
separate them:

1. **Date and time of day** — 2022-07-12 00:00–01:17 (night) vs 2022-07-17 10:51–10:54 (morning), 5 days apart.
2. **Recording length** — 20,000 samples / 76.9 min vs 600 samples / 2.8 min; the abnormal file is 3.0% the
   size of the normal file.
3. **Acquisition numeric precision** — different ADC/rounding grids on all three channels (§7). Neutralised
   by canonicalization, but its existence proves the two files were produced by different pipelines or
   settings, which raises the prior that other acquisition parameters also differed.
4. **Label** — every normal row is state 0, every abnormal row is state 1. Label and file are the same variable.
5. **Channel relationships** — AI0–AI1 correlation sign reverses (+0.368 → −0.381) and the 0.6 Hz current
   periodicity disappears (r1 0.903 → 0.460). These may be fault signatures or acquisition differences.

Therefore: **there is no observed normal→failure transition, no failure time, and no onset.** What we can
honestly build and report is a **within-recording retrospective burst classification** between two
recordings that differ in date and in fault state (`rules/EVALUATION.md` §E2). Any statement of the form
"the model detects the pump fault" must be written as "the model separates bursts of the 2022-07-17 recording
from bursts of the 2022-07-12 recording using the first n samples, under a date/acquisition confound".
Detection latency is **prefix decision latency**, never "warning before failure" (`rules/CLAIMS.md` §C2).

---

## 14. Re-verification of the carried-over `[TRANSMITTED]` findings

Every item in `STATE.md` was recomputed here from the raw files.

| # | Carried-over claim | Verdict | This repository's number |
|---|---|---|---|
| 1 | normal 20,000 rows, one recording 2022-07-12; abnormal 600 rows, one recording 2022-07-17; `dt > 0.2 s` → 599 / 21 bursts | **CONFIRMED** `[VERIFIED]` | exact match on all six figures |
| 2 | current shows an aliased periodic fingerprint at **0.6006 ± 0.003 Hz** | **CONFIRMED in substance, PRECISION REFUTED** | dominant bin 0.6 Hz (65.2% of band power, 202 bursts); autocorrelation minimum at lag ≈8.3 → period ≈16.6 samples ≈ **0.60 ± 0.02 Hz**. A 50-sample record at 10 Hz has 0.2 Hz resolution, so **±0.003 Hz is not obtainable from this data**; do not quote 0.6006 |
| 3 | vibration AI0 scales with current by a power law, **slope ≈ 0.62** | **PARTIALLY CONFIRMED — the number is wrong** | slope = **0.687**, Pearson **r = 0.619** (599 bursts). 0.62 appears to be the correlation quoted as the slope. Use slope 0.687, r 0.619 |
| 4 | current level is at most a load proxy | **CONFIRMED** (as a framing, not a measurement) | AI0–AI2 sample-level r = 0.004; burst-RMS relation sub-linear. No observed load exists, so "proxy" stands |
| 5 | a low-amplitude normal operating period around **61–71 min** | **CONFIRMED and sharpened** | bursts 472–559, **59.90–71.65 min**, 88 bursts, 1.95× lower median RMS AI0 |
| 6 | hand-feature detectors raised false alarms there at **7.2× exposure-adjusted rate** | **NOT RE-VERIFIED — cannot be, at G1** | this is a *model* result; no model exists in this repository and §E0 forbids using model output to set protocol values. Kept `[TRANSMITTED]`; re-test at G3/G4 against the R_LOW test block. The structural precondition is confirmed (§9c) |
| 7 | 1-second (10-sample) decisions are near ceiling; **0.3–0.6 s (4–7 samples)** is where methods differ | **NOT RE-VERIFIED — cannot be, at G1** | also a model result. What is verifiable: evaluability drops from 96.0% (n=4) to 88.5% (n=10) on normal bursts and 95.2% → 81.0% on abnormal bursts, so longer prefixes cost positives (§10) |
| 8 | limitation sentences (date/fault confounding, one abnormal event, no physical spectrum at 10 Hz, current is a load proxy, …) | **CONFIRMED and extended** | §13; extended with the acquisition-precision confound (§7), which was **not** in the carried-over list |

**Net:** 4 confirmed, 2 confirmed with corrected numbers, 2 deferred as model claims, 1 new finding (§7)
that is more consequential than any of them.

---

## 15. Unresolved ambiguities (cannot be settled from the supplied files)

1. **Channel units.** Volts, g, mm/s, A, raw counts — unknown. All amplitudes are reported in channel units.
2. **Whether the abnormal current is on the same physical scale as the normal current.** §7 shows a different
   ADC grid; a gain difference would also change the scale, and nothing in the data distinguishes the two.
   This weakens any absolute current-level feature across files. Prefer shape/relative features.
3. **Whether a burst is one press cycle** (§2) — needs cycle-time or trigger metadata.
4. **The cause of the AI0–AI1 correlation sign reversal** (§5) — fault, phase, or remount.
5. **What fault occurred** on 2022-07-17, when it started, and whether it was present for the whole 2.8 min.
6. **Whether the 9 length-1 and 7 length-2 normal bursts are truncated captures or genuine short cycles.**
7. **Field prevalence** of the abnormal condition — unknown, so no prior-shift correction can be made for
   real (only as a sensitivity, §E5).

---

## 16. Decisions for G1 approval

The team approves or overrides each row; only then does it become FROZEN (`rules/EVALUATION.md` §E0).
Rows 1–4 are the data-engineer's decisions; rows 5–9 are recommendations for the remaining §E1 values.

| # | Item | Chosen value | Evidence | Alternative and why not |
|---|---|---|---|---|
| 1 | **Burst gap rule** | `dt > 0.2 s` (unchanged from PROPOSED) → **599 normal / 21 abnormal bursts** | §4 `[VERIFIED]`. Segmentation is identical for every threshold in 0.11–1.54 s; within-burst `dt` is exactly 0.100 s, smallest real gap is 1.545 s (normal) / 1.780 s (abnormal); **zero** `dt` values lie between | 0.15 s or 0.3 s: give the identical 599/21, so no reason to move. ≥ 1.6 s: starts merging separate acquisitions (599→596→580→485) with no physical justification |
| 2 | **Normal split boundaries** | Chronological **train 0–351 (352, 58.8%) / val 352–471 (120, 20.0%) / test 472–598 (127, 21.2%)**; the val/test boundary is placed exactly at the R_LOW regime edge | §9, §11.1 `[VERIFIED]`. Val 120 → 0.83% budget resolution (§E2-3). Every regime has ≥ 20 bursts in its block: R_LOW 88 in test, R_HIGH 39 in test, LOAD_B 22 in test (§E2-4) | **60/20/20 default (train 0–358 / val 359–478 / test 479–598): rejected because it fails §E2 criterion 4** — its boundary falls *inside* R_LOW, leaving only 7 regime bursts in validation, too few to report false alarms with exposure. **Sensitivity split B** (train 0–399 / val 400–519 / test 520–598, regime seen in val) is pre-registered in the manifest column `split_sensitivity_B` and will be run after the main pipeline; it was not chosen because the task explicitly targets false alarms from *unseen* normal operating changes, and it shrinks test from 127 to 79 bursts |
| 3 | **Abnormal-burst blocks** | Chronological blocks **A = 0–6, B = 7–13, C = 14–20**, used in **3-fold rotation** (train A/calib B/report C, then rotate). Headline = pooled **k/21**, plus per-fold results | §9d, §11.2 `[VERIFIED]`. Blocks are not exchangeable (burst mean current drifts −142 → +272 across the recording); 2 of the 3 hard positives (ids 3, 19, 20) sit in block C; 7 reported bursts = 14.3 recall points each vs 4.8 pooled | **Fixed 7/7/7: rejected.** It reports only block C — the systematically different block that also holds most of the hard positives — so the headline would be a lottery over which third landed last. Cost of rotation: 3 fits per detector and mandatory per-fold reporting |
| 4 | **Mandatory canonicalization (new row, not in §E1)** | Before any feature: `AI0, AI1 := round(x, 4)`; `AI2 := round(x / 1.1920928955) × 1.1920928955`, applied identically to both files | §7 `[VERIFIED]`. Without it, "current is a multiple of 1e7/2²³" classifies the two files at **100.00% vs 0.18% of rows** at prefix length n = 1 — a pure formatting artefact. After it, all three probes read 100% for both files. Cost ≤ 0.49% of one channel sd | Doing nothing: rejected, it invites a meaningless F1 = 1.00. Dropping the current channel: rejected, it discards the strongest load proxy and the 0.6 Hz fingerprint for a problem that rounding solves |
| 5 | **Primary decision prefix** | **n = 5** (0.4 s after the first sample) — unchanged from PROPOSED | §10 `[VERIFIED]`. Keeps 95.2% of normal bursts evaluable; sits in the transmitted "methods differ" band; 0.4 s is a clean field number | **n = 4 is the serious alternative and the team may prefer it:** it raises the abnormal evaluable fraction from 18/21 (85.7%) to 20/21 (95.2%) at a cost of 0.8 pp on normal bursts. n = 5 therefore **caps headline recall at 85.7% by abstention alone** — this is a data fact, not a model result, and it is disclosed here before any model runs. n = 10: rejected as primary, 81.0% abnormal evaluable |
| 6 | **Reported prefixes** | **n ∈ {3, 4, 5, 10}** (adding 4 to the PROPOSED set), full sweep n = 2…10 as sensitivity | §10 `[VERIFIED]`. n = 4 is the cheapest point that recovers a positive burst, so its cost/benefit must be visible next to the primary | Keeping {3, 5, 10}: rejected, it hides the 18→20 positive-burst step between n = 5 and n = 4 |
| 7 | **Common-comparison subset** | bursts with length ≥ 10 (normal 530/599, abnormal 17/21), plus the per-n evaluable fraction over all bursts — unchanged from PROPOSED | §10 `[VERIFIED]` | no change proposed |
| 8 | **Normal-alarm budget** | **≤ 1 alarming normal validation burst out of 120 = 0.83% ≤ 1%**, under the full sequential policy; resolution 1/120 = 0.83% printed with every threshold. **Additionally report a secondary operating point at ≤ 6/120 = 5%** | §11.1 `[VERIFIED]`. At a 1% budget with 120 val bursts the admissible count is only 0 or 1, so the threshold is effectively "max val score minus epsilon" and is high-variance; a second, looser operating point makes model ranking robust without weakening the headline | Budget as a bare percentage: rejected, it hides that 1% and 0.83% are the same single burst. Enlarging val to 150: rejected, the admissible count is still 0 or 1 and it costs 30 training bursts |
| 9 | **Seeds** | ≥ 3 for any stochastic model, mean ± sd — already FROZEN (lesson), no change | `rules/EVALUATION.md` §E1 | — |

**Flagged for the team's attention when deciding:** row 4 is new and not currently anywhere in `rules/`; if
approved it belongs in `rules/DATA.md` §D2 as a forbidden input class ("acquisition precision / value
lattice"). Row 5 is the only row where I recommend keeping the default while believing the alternative is
defensible — a one-word override to n = 4 is a reasonable team decision.

---

## 17. Artifacts

| Path | Contents |
|---|---|
| `src/kamp/data_audit.py` | integrity, inventory, canonicalization, leakage probe, bursts, prefix availability, manifest |
| `src/kamp/data_relations.py` | spectra, autocorrelation, power law, channel correlations, regime contrasts |
| `src/kamp/data_audit_figs.py` | overview figure |
| `data/processed/split_manifest_v1.csv` | 620 bursts → split, role, rotation block, regime, load proxy, sensitivity split |
| `results/g1/01…11_*.csv` | every table in this document |
| `results/g1/fig_g1_overview.png` | regimes, splits, burst lengths, abnormal blocks |
