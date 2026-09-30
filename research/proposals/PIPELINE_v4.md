# Pipeline Proposal v4 — KAMP 2026, Design Pass #2 (G4), revised after critique

- Date 2026-09-30 · pass 2 · previous version `PIPELINE_v3.md` (pre-critique, kept); Pass #1 = `PIPELINE_v2.md`.
- Critique: `research/reviews/G4_critique.md` (REVISE-light, no BLOCKER); responses: `research/reviews/G4_critique_response.md`.
- Request lock: G4 only — B's measured failure → competing hypotheses → discriminating checks → one C concept,
  a simple rival, rejection criteria, a matched-budget G5 real-only OFF/ON plan, and the §S0 Track A/B PLAN;
  for R2/R3/R5. **Excludes:** implementing C, running G5, synthetic BUILD, synthetic-assisted training, any G3
  re-run, any new G3 EXP, any `R_LOW` claim.
- Days left: freeze 2026-10-02 end of day (≈ 2 days); deadline 2026-10-04.

## 1. Evidence inventory

| Fact | Tag | Path |
|---|---|---|
| B (Mahalanobis, `v4`, amended N→2 rule) 18/21 at n = 4, misses 3/8/18, identical at 1/120 and 6/120 | `[VERIFIED]` | `results/g3/exp003b_r2_comparison_table.csv` |
| First alarm: 12/21 at k2 (all AI0-led), 4/21 at k3, 2/21 at k4, 3/21 none; **5/5 current-led detections are late** | `[VERIFIED]`, exploratory slice | `research/experiments/EXP-003b/failure_map.md` §4–5 |
| Misses have no channel marginal beyond the validation envelope at k ≤ 4 (0/3 vs 18/18 detections) | `[VERIFIED]`, in-sample ids | map §4 |
| Latency/misses are not threshold placement: 0/120 LOO changes, budget- and order-invariant | `[VERIFIED]` | map §2 |
| Within-day forward 8/176 (0/44) and 22/176 (2/44); inside HIGH current 17/54 vs 4/113 | `[VERIFIED]`, exploratory | map §6 |
| Validation FPs 6/6 HIGH current, 6/38 HIGH×HIGH vs 0/78 | `[VERIFIED]`, exploratory | map §4 |
| G4-H1 **along the curve — not SUPPORTED**; G4-H2, G4-H3 **not SUPPORTED** under read rules fixed before the run | `[VERIFIED]` | `research/g4/G4_DX_results.md` |
| Evidence status: no block is `untouched`; test 472–598 and abnormal report blocks consumed at G2; ids 3/8/18 in-sample; no `R_LOW` development evidence | governance | `research/reviews/G2_holdout_consumption_audit.md` |

## 2. Failure targeted

Exact detector: B, frozen fit on normal 0–351, `fit_policy_amended` on validation 352–471, sequential k = 2..4,
n = 4, 1/120 (6/120 secondary). Failure classes (one recording, k/21 bursts):
1. **Late current-first alarms** — 2, 4, 19 at k3; 15, 20 at k4; the AI2 marginal of 2, 4, 19 is already beyond
   every validation burst at k2 while the joint score is 0.76–0.93 of threshold. Non-target (not in {3, 8, 18}),
   but read at G2 as report blocks.
2. **Misses 3, 8, 18** — in-sample. DX-0 (descriptive): 3 and 18 each have 1/21 legal statistics beyond every
   validation burst, about what chance gives; **8 has 3/21 (AI1 mean/max/mad1)** — DX-0's read rule was registered
   for 3 and 18 only. None of this can justify or validate a fix. Not targeted.
3. **Normal false alarms in HIGH current** — development, exploratory; no supported mechanism (DX-2, DX-3).

## 3. First broken structure and central tension

The earliest structure that breaks for class 1 is the **current channel on its own** at k2, which is also the
channel confounded with the date/acquisition difference (normal 07-12 vs abnormal 07-17; EXP-010: B without AI2
falls to 16/21). The central tension (§K2) is measured: reading channels separately buys k2 alarms on 2, 4, 19
and costs within-day normal alarms. **At the 1/120-equivalent** 13 of the 18 union-only alarms involve AI2; at the
6/120-equivalent only 6 of 16 do (10 AI0-led) and the union also drops 4 of B's 22 — so "same channel for gain and
cost" holds at the primary budget only. Part of the excess is plain multiplicity (9 checks vs 3).

## 4. Diverge record — not run in this pass (reason stated)

`STATE.md` fixes the order *supported hypothesis → C design*. The predeclared choice rule
(`research/HYPOTHESES.md`) returned **C = EMPTY** because no hypothesis was supported, so there is no supported
target for blind ideators to design against. Generating new mechanisms now would open a second
hypothesis→check loop, which needs a team decision before the 10-02 freeze (`CLAUDE.md` §4). The team may
REVISE to request it; the brief would be written from the failure map and G4_DX_results only.

The single C concept carried here is the mechanism that G4-H1 tested (DX-1). It entered as the diagnostic the
failure map requested (map §9 C1, following §E3's channel-wise budget rule), not from a prior example.
Resemblance disclosed: `HYPOTHESES.md` §B lists a "channel-budget ensemble" example; it received no bonus
and was not consulted in DX-1's construction (§K9).

## 4b. Converge (weights copied from `rules/CREATIVITY.md` §K11 before scoring)

| Idea | Rubric 25 | Evidence 20 | Tension 15 | Falsifiability 15 | Feasibility 15 | Explain-it 10 | Total (lead) | Total (critic) |
|---|---|---|---|---|---|---|---|---|
| C-UNION | 3 | 3 | **1** | 4 | 5 | 4 | **65/100** | **57/100** (Rubric 2, Evidence 3, Tension 1, Falsifiability 3, Feasibility 5, Explain-it 4) |

Scale: total = Σ(score × weight)/5. Tension scores 1 because DX-1 measured a move along the curve. Kill criteria
(§K11): pitch ✔, insertion point ✔, "gain explainable by threshold tuning" — **partly** (§5 rival), date rival
discussable ✔, feasible ✔, no missing data ✔. Not killed; not supported.

Disagreement: Rubric (critic 2 — C-UNION cannot replace B and gets no ensemble credit under §K8) and
Falsifiability (critic 3 — the outcome of criterion 3 is already determined). Both accepted in §7.

Approaches the team can take, with the projected R5 status (G4C-06):

| Option | What happens | Projected R5 (10 pts) |
|---|---|---|
| **1. C = EMPTY, B final, no G5 run; DX-1 is the recorded negative result** — *recommended* | Pre-freeze time goes to the Track A stress test (R4/T1) and submission items | **At risk / weak.** R5 rests on the §E5 probability layer (burst-level target, per-fold prevalence, reliability with counts — but labelled *uncalibrated estimated probability*, no before/after) and on the documented negative channel-allocation check (DX-1). Neither is a validated differentiator |
| 2. C = EMPTY, B final, plus EXP-012 as a **negative-ablation record** | ≈ 0.5 day; adds per-fold probability and report-block rows for C-UNION | Same as 1, slightly better documented; **no ensemble credit** (§K8 fails: 0 bursts caught that B misses) |
| 3. REVISE: second loop — new Diverge (2 ideators) → hypothesis → check → C | ≈ 1 day before the 10-02 freeze; high freeze risk | The only route to a validated R5 differentiator; may still end EMPTY |

The rule's outcome is C = EMPTY under every option; options differ in what is recorded and in R5 risk.

## 4c. Refine — C-UNION

- **Pitch.** "B raises its first alarm late on bursts whose earliest departure is in the current channel alone,
  because one 15-feature distance averages that departure against two channels that stay normal. We judge each
  channel's 5-feature marginal distance from B's own fit under one validation budget, at B's decision layer —
  and the G4 check shows that on this data the earlier alarms are paid for in within-day normal false alarms."
- **Shape check.** CATCH-RG asked "Should every sensor be trusted equally?"; ours: "Should every channel be judged
  through one averaged distance?" Measured answer so far: not without paying for it in normal-change alarms.
- **Conclusion-first target (moot: DX-1 has already established the rejection condition):** "At the same 1/120
  budget and matched within-day false-alarm rate, the channel-marginal union alarms at 0.1 s on k more bursts
  than B, with no burst lost."
- **Rival-explanation matrix**

| Rival | KAMP instance | Discriminating check | Status |
|---|---|---|---|
| Multiplicity (G4C-01) | 9 channel × prefix checks vs B's 3 fire more often by count alone | compare at a matched within-day rate (the rival row below), not at a matched nominal budget | explains part of the within-day excess |
| Date/acquisition | the gain is AI2-led; block C carries a whole-burst current offset (19 is block C; 2, 4 are block A with normal-like whole-burst means) | none in-data; report gains by block, and the no-AI2 union row (§7) | open, limitation |
| Threshold tuning (K10) | a looser B budget buys the same earliness | compare with B's ladder at matched within-day forward rate (below) | **mixed — not dominated either way** |
| Operating condition | extra alarms fall on HIGH-current normals | within-day by current cell for the union | observed (AI2-led excess) |
| Short-sample statistics | k2 is a two-sample, rank-6 space | per-k counts; k2-only gains flagged | open |
| Chance | 3 bursts, one recording | report k/21 only | limitation |

**Simple rival, from existing results (no new run).** B's pre-registered ladder (`exp011_earliness_fp_frontier.csv`):
B@9/120 reaches within-day forward 27/176 with first-alarm counts k2/k3/k4 = 13/5/1, 19/21; C-UNION@1/120
reaches 26/176 with 15/1/2, 18/21 (DX-1). At a matched forward rate C-UNION is earlier on the k2 counter
(6 vs 8 bursts not yet alarmed) and worse on the k3 and k4 counters (5 vs 3, 3 vs 2). B's extra detection at
9/120 is in the in-sample set. Neither dominates: the rival explains part of the gain.
- **Riskiest assumption** "C-UNION does not raise normal-change false alarms" — **already piloted (DX-1) and
  failed**: at its most conservative admissible thresholds it raises 26/176 vs B's 8/176.
- **Novelty wording:** none planned; no search log needed (§K13).
- **Three strongest objections and answers.** (1) "This is threshold tuning" — partly, see the rival; stated.
  (2) "The gain is the date confound" — cannot be excluded; the no-AI2 row and block breakdown are reported.
  (3) "Why run a candidate G4 already rejects?" — only as a pre-registered negative ablation for R5/R3; B stays final.

## 5. Candidates

- **A:** unchanged (G3). **B:** unchanged final backbone (G3, R2c MET).
- **C-UNION:** insertion point = B's sequential decision layer (B's features, scaler, covariance and fit unchanged).
  For k = 2..4 and channel c ∈ {AI0, AI1, AI2}: d_c(k) = z_c' pinv(Σ_cc) z_c with Σ_cc the 5×5 block of B's
  covariance. Alarm at the first k where any d_c(k) > thr(k, c). Thresholds: §E3 rank descent from each
  check's validation maximum, order k 4→2, channels AI0→AI1→AI2, strict `>`, 120 validation bursts only, budget
  1/120 (6/120 secondary). Probability (§E5 normal-only path): Platt on s = max over evaluable (k, c) of
  d_c(k)/thr(k, c), fitted on the fold's selection block, labelled uncalibrated estimated probability.
  R5 category if it were adopted: ensemble (channel-specific detectors with one allocated budget). **It fails §K8's
  complementarity condition** (0 bursts it catches that B misses) and so earns no ensemble credit as measured.
- **Simple alternative:** B at a looser budget (§4c). **Fusion:** DO NOT FUSE C-UNION with B's joint score —
  §K8's complementarity check shows 0 bursts caught by the union that B misses (DX-1).

## 6. Protocol (FROZEN 2026-09-28; §E3 order ratified 2026-09-30)
n = 4; checks k = 2..4; budgets 1/120 and 6/120; normal split 0–351/352–471/472–598; abnormal rotation A/B/C;
F1 per burst (21 + 381 pooled decisions); §E5 Platt for normal-only; abstentions stay in denominators. No change.

## 7. G5 real-only OFF/ON plan (EXP-012 — a negative-ablation record, only if the team picks option 2)

**[Team 2026-09-30: D2 DECLINED — EXP-012 will not run. Kept as the written plan of record.]**

Status (G4C-05): **EXP-012 cannot make C-UNION replace B** — criterion 3 deterministically repeats DX-1
(26/176 > 8/176). It is a record run, not an open test; its purpose would be the per-fold probability layer and
report-block rows for the R3/R5 write-up.

| Row | Detector | Purpose |
|---|---|---|
| OFF | B (existing G3 values reproduced, not re-selected) | unchanged baseline |
| ON | C-UNION | the one change |
| Rival | B ladder rungs 2/120 … 24/120 (existing EXP-011 file) | threshold-tuning explanation at matched within-day rate |
| Removal | C-UNION without the AI2 marginal (AI0 + AI1 only) | §E10 removal ablation: shows the earliness gain is AI2-only. **Not** a date-rival probe (circular, G4C-05) |

Same split, prefix, budgets, evaluation code; within-day forward **and** backward; per-fold and pooled; report-
block numbers labelled retrospective/consumed; ids 3/8/18 in a separate row; bursts newly fixed/broken listed.
No absorption test (not adaptive). Track A/B cards (below) are stress-tests, never C's evidence (§S9).

**Success — C-UNION replaces B only if ALL hold** (written before any G5 run):
1. TP ≥ 18/21 and 0 of B's detections lost;
2. strictly earlier first alarm on ≥ 2 bursts outside {3, 8, 18};
3. within-day forward **and** backward alarms ≤ B's at the same nominal budget (forward 8/176 and 22/176;
   backward 2/176 and 5/176);
4. weakly earlier on all three counters than every B ladder point whose within-day forward false-alarm rate is
   **at least** C-UNION's [CORRECTED 2026-09-30, team directive; was "every B ladder rung"], taken from the pre-registered EXP-011 ladder (1/120 … 24/120, `exp011_earliness_fp_frontier.csv`), with the counters
   computed over the **18 bursts outside {3, 8, 18}** (in-sample ids shown separately);
5. development Brier (Platt, fold mean) ≤ B's 0.0121.

**Rejection:** any of 1–5 fails → record the negative result, B stays final. **DX-1 has already established** the
failure of criterion 3 (26/176 > 8/176), and the rival comparison in §4c already shows criterion 4 mixed
[CORRECTED 2026-09-30, team directive; was "predicts"].

## 8. Rubric map

| Piece | R-row | Report section |
|---|---|---|
| Failure map, FN/FP concentration, channel lead | R3 | influence & error analysis |
| Earliness-vs-false-alarm trade on the current channel | R2c, T1 | model selection rationale |
| DX-1 negative channel-allocation check (EXP-012 only if option 2); no ensemble credit | R5 (weak), R3 | differentiation / error analysis |
| Track A stress test | T1, R4 | field use / robustness |

## 9. Experiments

| ID | Purpose | Priority | CPU | Date | Success / rejection |
|---|---|---|---|---|---|
| EXP-012 | C-UNION negative-ablation record (OFF/ON + removal + rival) | OPTIONAL (option 2 only) | < 5 min | 10-01 | §7 |
| SC-A01 stress test | Track A on unchanged B (C-UNION only if EXP-012 runs) | RECOMMENDED (BUILD needs card approval) | minutes + critic audit | 10-01 | card v1.1 |
| SC-B01–B03 | Track B severity × prefix sensitivity of **B only** | OPTIONAL (BUILD needs card approval) | minutes + critic audit | 10-01/02 | cards v1.1 |

Not in this plan: synthetic-assisted training; any R_LOW work; any new mechanism after 10-02.

## 10. Critique response
See `research/reviews/G4_critique_response.md`.

## 11. Revision delta and reversal
- v3 → v4: G4C-01 tension claim limited to the 1/120-equivalent + multiplicity rival; G4C-02 DX-0 wording for id 8;
  G4C-04 H1 label; G4C-05 EXP-012 reframed as a record run, criterion 4 defined, counter relabelled as removal;
  G4C-06 R5 projection added and the ensemble credit withdrawn; recommendation moved from "run EXP-012" to option 1;
  Track B reads B only (G4C-08); cards amended to v1.1 (G4C-07/09/10).
- Reversal: a second loop (option 3) that produced a SUPPORTED hypothesis with a matched-rate gain would reopen C;
  nothing in the current evidence can replace B.
