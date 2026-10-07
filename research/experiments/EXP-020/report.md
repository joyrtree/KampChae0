# EXP-020 — report (B-TRACK: gated slow center tracking on frozen B)

Card SHA-256 `6d8c1871…519e` (frozen). Run record: `run_record.md`. Outputs: `results/exp020/run1/` (run2 byte-identical). Post-freeze exploratory work; not a gate decision. B and the submission path are unchanged.

## Outcome
**KILL** under the card's rule (criteria 2, 4, 5, 6, 7, 8 FAIL; 1 and 3 PASS). B remains the score model. `[VERIFIED]` — `run1/verdict.json`, independently recomputed from the stored per-burst/per-case CSVs (`results/exp020/recompute_run1.json`, agreement on all criteria, the outcome, 80/80 criterion-6a cells and 272/272 criterion-8 cells).

## Verification (all PASS before any criterion was computed)
| Item | Result | Evidence |
|---|---|---|
| V1 lambda = 0 reproduces B | PASS: max |score diff| 0 in every block, single-shot and 272 sequence replays; thresholds, alarms, first n identical | `V1.csv` |
| V2 B reference numbers | PASS: within-day FP 8/176, 22/176 (forward), 2/176, 5/176 (backward); real 18/21, misses [3, 8, 18], n2/n3/n4 = 12/4/2 at 1/120 and 6/120; validation 1/120 and 6/120; frozen thresholds equal at round(6) | `V2.csv` |
| V2-F | PASS (table below) | `V2F.csv` |
| V3 child scoring leaves state unchanged | PASS (8/8 state hashes) | `V3.csv` |
| V5 clean replay = base run | PASS: 408/408 (2 directions × 68 scenarios × 3 arms); feature, score, state diff 0; gate decisions, alarms, first n identical | `V5.csv` |
| V6a generator inputs | PASS: scales bit-exact; fit/source lists equal (forward 129 fit, 3 excluded; backward 123 fit, 9 excluded; 9 excluded source each); M = 167 per direction | `V6a.json` |
| V6b B single-shot | PASS: 16,700/16,700 cases equal; 52/52 rate rows equal (M, injections, R bit-exact) — after the reference-parser fix in `run_record.md` | `V6b_cases.csv`, `V6b_rates.csv` |
| V7 B outside the window | PASS: 272/272 | `V7.csv` |
| V4 determinism | PASS: 29/29 listed science files byte-identical (run1 vs run2, same code hash) | `results/exp020/v4_determinism.json` |

V2-F (fit-block identity F = r(m−1)/m):

| Direction | n | m_n | r_n | ModelB.rank_ | F | F_ref | |F−F_ref| |
|---|---|---|---|---|---|---|---|
| forward (0-131) | 2 | 131 | 6 | 6 | 5.954198 | 5.954198 | 0 |
| forward | 3 | 129 | 15 | 15 | 14.883721 | 14.883721 | 1.8e-11 |
| forward | 4 | 129 | 15 | 15 | 14.883721 | 14.883721 | 1.1e-12 |
| backward (220-351) | 2 | 130 | 6 | 6 | 5.953846 | 5.953846 | 3.6e-15 |
| backward | 3 | 127 | 15 | 15 | 14.881890 | 14.881890 | 7.6e-12 |
| backward | 4 | 123 | 15 | 15 | 14.878049 | 14.878049 | 1.6e-12 |

## Criteria (B-TRACK vs B)
| # | Status | Evidence (count / denominator) |
|---|---|---|
| 1 Real | PASS | One recording, 21 bursts: B 18/21 at both budgets; B-TRACK 18/21; of B's 18: lost 0, later 0, same 18 (both budgets) |
| 2 Within-day FA ≤ B | **FAIL** | forward 8 vs 8 (1/120), 21 vs 22 (6/120); backward **4 vs 2** (1/120), 4 vs 5 (6/120), /176 |
| 3 SC-P03 ≤ B | PASS | forward 8 vs 8, 24 vs 26; backward 5 vs 5, 6 vs 8, /167 |
| 4 Single-shot R loss ≤ 2 pp | **FAIL** | 47/48 within; SC-P01 severity 2, forward, 6/120: TP 104 vs 112 of 334 = loss 2.40 pp |
| 5 Persistent loss ≤ 2 pp | **FAIL** | 7/16 card×severity×direction×budget cells fail, e.g. SC-P01 s2 forward 6/120: k0-19 66 vs 81 of 240 (6.25 pp), k10-19 23 vs 37 of 120 (11.7 pp) |
| 6 Ramp | **FAIL** | 6a: NOT MET 16/80 cells, NOT VERIFIABLE 0; 6b: 3/8 fail (SC-P01 forward 6/120 44 vs 59 of 250 = 6.0 pp; SC-P01 backward 6/120 14 vs 26 = 4.8 pp; SC-P02 forward 6/120 31 vs 40 = 3.6 pp) |
| 7 Gain | **FAIL** | 7a: forward 8 → 8 (needs ≤ 6) and 22 → 21 (needs ≤ 16); 7b: no combination gains ≥ 10 pp in both directions and budgets |
| 8 Post-window non-increase | **FAIL** | 32/272 cells (8 at 1/120, 24 at 6/120) have more post-window alarms in the injected than in the clean B-TRACK replay (+1 or +2 alarms, 0 disappearing), NOT VERIFIABLE 0 |

Criterion 6a per direction × budget × card (MET split as B detects / does not detect within C; Σ|C|):

| Direction | Budget | Card | MET (B det.) | MET (no det.) | NOT MET | Σ|C| |
|---|---|---|---|---|---|---|
| forward | 1/120 | SC-P01 | 7 | 1 | 2 | 1416 |
| forward | 1/120 | SC-P02 | 1 | 6 | 3 | 1416 |
| forward | 6/120 | SC-P01 | 8 | 0 | 2 | 1302 |
| forward | 6/120 | SC-P02 | 6 | 1 | 3 | 1302 |
| backward | 1/120 | SC-P01 | 1 | 8 | 1 | 1438 |
| backward | 1/120 | SC-P02 | 0 | 10 | 0 | 1438 |
| backward | 6/120 | SC-P01 | 5 | 1 | 4 | 1426 |
| backward | 6/120 | SC-P02 | 3 | 6 | 1 | 1426 |

## Readouts
**8.1 Normal false alarms** (evaluation blocks /176; validation /120; threshold blocks achieved 0/44 and 2/44 for every arm):

| Context | Budget | B | B-TRACK | NOGUARD |
|---|---|---|---|---|
| forward | 1/120 | 8 | 8 | 8 |
| forward | 6/120 | 22 | 21 | 23 |
| backward | 1/120 | 2 | 4 | 2 |
| backward | 6/120 | 5 | 4 | 4 |
| validation 352-471 | 1/120 / 6/120 | 1 / 6 | 1 / 6 | 1 / 6 |

**8.2 Real (one recording, 21 bursts; already-consumed data, selection-view regression check):** B 18/21, first n2/n3/n4 = 12/4/2 at both budgets; B-TRACK identical per burst (18 same, 0 added/lost/earlier/later). NOGUARD (diagnostic): identical at 1/120; at 6/120 one burst (19) earlier (n3 → n2). Bursts 3, 8, 18 (targets already used in development) are missed by all arms.

**8.3 Single-shot (generator-conditional):** B-TRACK changes TP by −8 to +2 of 334 per cell (largest loss SC-P01 s2 forward 6/120); no cell gains ≥ 10 pp.

**8.4 Sequences (generator-conditional), totals over all k, cards, severities, starts, signs:**

| Budget | Arm | Family | Dir | (a) injected alarms | (b) clean alarms | (c) additional rel. to injection | earlier rel. to injection |
|---|---|---|---|---|---|---|---|
| 1/120 | B | persistent | fwd / bwd | 95/960, 22/960 | 56, 8 | 41, 18 | 3, 0 |
| 1/120 | B-TRACK | persistent | fwd / bwd | 88/960, 22/960 | 56, 24 | 32, 5 | 4, 0 |
| 1/120 | B | ramp | fwd / bwd | 61/1000, 18/1000 | 48, 12 | 14, 9 | 4, 0 |
| 1/120 | B-TRACK | ramp | fwd / bwd | 55/1000, 18/1000 | 48, 24 | 7, 1 | 4, 0 |
| 6/120 | B | persistent | fwd / bwd | 208/960, 80/960 | 128, 32 | 83, 55 | 14, 1 |
| 6/120 | B-TRACK | persistent | fwd / bwd | 176/960, 58/960 | 120, 24 | 61, 37 | 16, 0 |
| 6/120 | B | ramp | fwd / bwd | 164/1000, 52/1000 | 124, 32 | 45, 27 | 7, 1 |
| 6/120 | B-TRACK | ramp | fwd / bwd | 138/1000, 36/1000 | 116, 24 | 25, 15 | 8, 0 |

(c) is not a detection rate. Per-k and per-start/sign tables: `seq_readouts_k.csv`, `seq_readouts_scenario.csv`.

**8.6 Post-window, all arms** (cells with injected > clean of 136 per budget): B 0 and 0 (fixed model); B-TRACK 8 (1/120) and 24 (6/120); NOGUARD 11 and 26.

**8.7 Gate diagnostics:** the gate passed most evaluable bursts in every normal block (B-TRACK evaluation blocks: forward 170/174, 164/171, 146/167; backward 173/174, 168/170, 159/167 at n = 2/3/4), and also most **injected** window bursts (e.g. forward persistent: 2,511 of 2,800 window checks passed vs 2,608 in the clean replay). Injected replays moved the center further (max d 1.49–2.13 vs 0.74–0.76 clean). On the abnormal recording the gate blocked most bursts (B-TRACK n4: 2/20 pass), so the center barely moved (d_end ≤ 0.30) — consistent with criterion 1 holding; NOGUARD moved it to d ≈ 4.4 at n4.

**8.8 Mean-shift contribution (future information; descriptive only):** ratio (E−O)/(E−F) — forward 0.169 / 0.070 / 0.070, backward 0.827 / 0.135 / 0.096 at n = 2/3/4. Except backward n2 (denominator 0.25), a block-mean shift accounts for 7–17 % of the evaluation block's excess D² over the fit block; most of the excess is not a center shift. This is a description of this development data, not a mechanism claim.

## Pre-registered predictions vs observed
| Prediction | Observed |
|---|---|
| Forward false alarms may decrease; uncertain | 8 → 8 and 22 → 21 of 176; backward 1/120 rose 2 → 4 |
| Gate may block tracking under real drift | Not observed in normal blocks (gate passed 87–99 %); 8.8 shows the excess is mostly not a mean shift, so center tracking had little to absorb |
| Single-shot R within ±2 pp | 47/48 cells; one 2.40 pp loss |
| NOGUARD loses more than B-TRACK on sequences | Mixed: fewer injected-window alarms at 1/120, similar at 6/120; more post-window increases (11/26 vs 8/24 cells) |
| Real bursts 20 and 4 most at risk | No real loss or delay for B-TRACK at either budget |

## Conclusion (card §10 wording)
B-TRACK is **KILLED** by the pre-registered rule: no false-alarm improvement candidate and no synthetic additional-detection improvement. In this record (one recording, 21 bursts) B-TRACK detected the same 18/21 bursts as B with identical first alarms; in the within-day controls of this development data it did not lower normal false alarms (backward 1/120 rose from 2/176 to 4/176). On generator-conditional sequences it lost persistent/ramp detections at 6/120 and added post-window alarms after injected windows, because injected bursts mostly passed the gate and moved the center. No claim of earlier detection is made. B stays the score model.

## Limits
Real data: one already-consumed recording, selection-view regression check. Within-day counts come from one day and two fit directions; not field rates. Synthetic results are generator-conditional. The current channel's fault information cannot be separated from date/acquisition effects. lambda and the gate level were fixed by the card; no sensitivity was run.
