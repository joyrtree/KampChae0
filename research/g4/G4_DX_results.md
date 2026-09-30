# G4 discriminating checks — results against the predeclared read rules

- Date 2026-09-30. Hypotheses and read rules: `research/HYPOTHESES.md` "G4 competing hypotheses", committed
  in `G4: register competing hypotheses ...` **before** this script ran.
- Script: `PYTHONPATH=src python research/g4/g4_discriminating_checks.py` → `research/g4/out/` (7 CSVs,
  rerun 7/7 md5-identical). Reuses `ModelB`, `fit_policy_amended`, `policy_alarm`, the EXP-010 within-day
  split and the EXP-011 train-derived grid edges. `src/` unchanged. No normal test burst is read (asserted).
- Evidence status: normal train/validation and abnormal selection-block reads = development. The abnormal
  bursts were also read at G2 as report blocks; ids 3, 8, 18 are **in-sample** and excluded from every rule.
  No `R_LOW` statement. Unit = burst; abnormal = one recording, k/21 bursts.

## Verdicts

| Hyp. | Check | Measured `[VERIFIED]` | Read rule | Verdict |
|---|---|---|---|---|
| **G4-H1** dilution | DX-1 channel-marginal union, frozen fit, validation-only rank descent | 1/120 and 6/120: TP 18/21 both (B 18/21); **earlier on 3/5 non-target late bursts (2, 4, 19: k3 → k2, all AI2-led)**; 15, 20 unchanged at k4; **0 later or lost**. In-sample 3, 8, 18: still missed | ≥ 2/5 earlier ✔, 0 lost ✔, within-day forward ≤ B ✘ | **NOT SUPPORTED — along the curve** |
| | DX-1 within-day forward (fit 0–131, thr 132–175, report 176–351) | **1/120-equiv. (0/44): union 26/176 = 14.77% vs B 8/176 = 4.55%**; **6/120-equiv. (2/44): 34/176 = 19.32% vs 22/176 = 12.50%**. Excess mostly AI2-led (13 of 26 alarms at 0/44 first on AI2 alone) | | |
| **G4-H2** phase extremity | DX-2 HIGH-current normal alarms by extremity tercile | validation (B 6/120): T1 1/11, T2 4/19, T3 1/16 → top/bottom **0.69×**; within-day forward (2/44): 3/22, 7/15, 7/17 → **3.02×** | ≥ 2× in both sets | **NOT SUPPORTED** (fails on validation) |
| **G4-H3** later-day variability | DX-3 sd of 5 AI2 features, HIGH-current, 220–351 vs 0–131 (38 vs 40 bursts) | ratios 1.05 / 1.13 / 1.02 / 1.09 / 1.12 (mean/sd/min/max/mad1); **0/5 ≥ 1.25** | ≥ 3/5 | **NOT SUPPORTED** |
| G4-H0 (constraint) | DX-0, in-sample, descriptive | beyond every validation burst: id 3 **1/21** (`r1_AI2_n4`), id 18 **1/21** (`AI1_min`), id 8 **3/21** (AI1 mean/max/mad1) | 0 → no n ≤ 4 fix justified | **Not confirmed as stated.** With 21 statistics and 116–120 validation bursts, one statistic beyond the range is close to what chance gives (≈ 2/117 per statistic); in-sample, it cannot justify or validate a fix |

## Consequence under the predeclared choice rule

No hypothesis among G4-H1/H2/H3 is SUPPORTED, so **the rule returns C = EMPTY and B is kept.**
The rule text was fixed before the run; it is applied as written, without re-reading it.

What the evidence does say, as an observation for R3/R2c (not a C):
- The only earliness lever found is the **current channel read on its own** (2, 4, 19 move k3 → k2 through the
  AI2 marginal). The same lever is where the extra within-day false alarms come from, and it is the channel
  confounded with the date/acquisition difference. On this data, earliness gained through the current channel
  is bought with normal-change false alarms: a move **along** the §K2 curve, not a resolution of it.
- The union cannot reach B's within-day forward rate at any §E3-admissible threshold: at 0/44 every one of its
  9 thresholds already sits at the threshold slice maximum (the most conservative admissible setting) and it
  still raises 26/176 against B's 8/176.
- The HIGH-current false-alarm concentration is **not** explained by prefix phase (validation 0.69×) nor by a
  larger later-day spread of the current features (0/5). It remains an exploratory observation with no
  supported mechanism; the date/within-day drift reading stays open.

## Limits
Post-G2 abnormal reads are consumed; the non-target ids 2, 4, 19 were read at G2 as report blocks although not as
targets. The within-day design fits on 132 bursts and thresholds on 44, so 1/120 is not attainable there (0/44).
DX-2 slices with whole-burst statistics (never model inputs). No field false-alarm rate is implied (§E8).
