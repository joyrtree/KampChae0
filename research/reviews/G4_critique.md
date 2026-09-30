# G4 critique — Design Pass #2 (`PIPELINE_v3.md`), branch `kampye` at `0885957`

- Target: `research/proposals/PIPELINE_v3.md` (v3, commit `3ba73bd`), `research/HYPOTHESES.md` "G4 competing
  hypotheses" (`0e6a57b`), `research/g4/` DX script/results/out (`410e6c8`), `research/g4/scenarios/` (`0885957`),
  premises in `research/experiments/EXP-003b/failure_map.md`. Critic, fresh context, 2026-09-30. No code/proposal edited.
- Scope (team): material issues only. G3 package, N→2 order and B's selection are not re-audited.
- **Recommendation: REVISE (light).** No BLOCKER. The C = EMPTY / B-kept outcome is a correct application of the
  predeclared rule and stands. The fixes are wording, one-table recounts, EXP-012 criteria text, and card reads.
  None needs a new G3 experiment or a synthetic BUILD.

## What was verified
- **Order:** `0e6a57b` (register, 12:03:27) precedes `410e6c8` (DX, 12:05:39). File mtimes are consistent:
  `HYPOTHESES.md` 12:02:15 < script 12:03:23 < all `out/*.csv` 12:05:16. Commits prove commit order, not run order.
  The mtimes agree with the stated order. The read rules in `HYPOTHESES.md:52-62` were not edited after `0e6a57b`.
- **Reproduction `[VERIFIED]`:** I reran the script with OUT redirected to scratch. **7/7 CSVs are md5-identical** to
  `research/g4/out/`. Every number in `G4_DX_results.md:16-20` matches `dx_summary.csv`.
- **Leakage/test:** no normal test burst enters any threshold or read (`no_test` asserts, `g4_discriminating_checks.py:39-41,128,162`).
  Test rows are scored by `score_all()`, but no rule uses them. Whole-burst AI2 stats are used only to slice (DX-2).
  Ids 3/8/18 are outside every read rule (`NON_TARGET_LATE`, `:35`). DX-0 is descriptive only. **Q1: verdicts follow the rules as written.**
- **Choice rule (Q2):** H1 lands in the rule's "along the curve" branch, and H2/H3 are not supported. `HYPOTHESES.md:57-62`
  therefore returns C = EMPTY. **Correctly applied.** The union sits at the slice maximum on 9/9 thresholds at 0/44
  (recomputed), so "cannot reach B's rate at any §E3-admissible threshold" holds.

## Findings

**G4C-01 · MAJOR · central-tension claim is budget-specific** (`PIPELINE_v3.md:35-38`, `G4_DX_results.md:17,28-31`).
I recomputed the within-day forward alarms that fire under the union but not under B:
- **0/44:** 18 union-only alarms, **13/18 involve AI2** (11 on AI2 alone). The claim holds here.
- **2/44:** 16 union-only alarms, only **6/16 involve AI2**, 10/16 are AI0-led. The union also *drops* 4 of B's 22 alarms.
"13 of 26 ... first on AI2 alone" counts all union alarms, not the excess. The OR over 9 checks, each set at the max of a
44-burst slice, against B's 3 checks is a **multiplicity rival** that the rival matrix (`:83-89`) does not list.
*Fix:* report the union-only split at both budgets. Add a "9-vs-3 check multiplicity" row. Restrict "the same (current)
channel produces most of the extra alarms" to the 1/120-equivalent.

**G4C-02 · MAJOR · DX-0 misreported for id 8** (`PIPELINE_v3.md:30`). The text says "no legal statistic separates
them beyond chance at n ≤ 4 (DX-0)". DX-0 actually shows id 8 with **3/21 statistics** (AI1 mean/max/mad1) beyond every
validation burst (`dx0_in_sample_legal_statistics.csv`), and the map shows AI1 mean z −3.80 at 0/116 (`failure_map.md:52`).
H0 was registered only for 3 and 18. *Fix:* "3 and 18: 1/21 each, about chance. 8: three correlated AI1 statistics
beyond every validation burst at n = 4. All in-sample; none can validate a fix."

**G4C-03 · MAJOR · DX-2/DX-3 worded as refutation** (`G4_DX_results.md:35-37`). "Not explained by prefix phase ... nor by
a larger later-day spread" overstates both checks:
- DX-2 on validation rests on **6 alarms** (1/11, 4/19, 1/16). The within-day set gives **3.02×**, which meets the 2× bar.
- DX-3 tests spread only (0/5), not a location drift.
The verdict NOT SUPPORTED is correct. The explanation sentence is not. *Fix:* "Not supported under the predeclared rule.
Validation is underpowered (6 alarms), within-day is consistent with H2, and location drift was not tested." Carry this
into R3.

**G4C-04 · MINOR · H1 label** (`PIPELINE_v3.md:20`, `G4_DX_results.md:16`). The rule has three outcomes, and H1 met the
earliness half (3/5 earlier, 0 lost). Label it **"ALONG THE CURVE — not SUPPORTED"**. Do not write "dilution not
supported" in R3. The decision does not change.

**G4C-05 · MAJOR · EXP-012 is a record run, not a pre-registered test** (`PIPELINE_v3.md:78,120-142`).
- **(a)** Criterion 3 replays DX-1 deterministically: same fit, split and code, 26/176 > 8/176. The replacement branch
  therefore cannot be reached, and "DX-1 predicts failure" should read "DX-1 already determines failure".
- **(b)** Criterion 4 does not say which B rungs count (every rung, or only rungs with rate ≥ C's). It also does not say
  whether in-sample 3/8/18 count on the counters. B@9/120's extra detection is in-sample.
- **(c)** The counter row (union without AI2) is tautological: 2/4/19 moved only through AI2 (`dx1_union_vs_B_per_burst.csv`).
  It cannot probe the date rival, because that channel is the confounded one. The §E10 non-target condition on real data
  is the 12 AI0-led k2 bursts plus per-channel normal alarms.
Carrying the run forward is **not HARKing** if it is labelled a negative-ablation record. *Fix:* relabel EXP-012 that way.
Fix criterion 4 as "rungs with within-day rate ≥ C-UNION's; counters over the 18 non-in-sample bursts, with 3/8/18 in a
separate row". Relabel the counter as a channel-removal check.

**G4C-06 · MAJOR · R5 projection missing; the "ensemble" mapping fails §K6** (`PIPELINE_v3.md:64-67,112,150`).
§K6 counts an ensemble only if it beats the best single model at the same budget with complementary errors. The
proposal's own §K8 check finds 0 bursts that the union catches and B misses, and the within-day result is worse.
EXP-012 therefore cannot supply R5 evidence in the "ensemble" category, only a negative ablation. Option 2's "R5 rests
on §E5 calibration" has no before/after Brier/reliability evidence, and every arm is labelled uncalibrated.
*Fix:* state R5's projected status under options 1/2/3 in the gate package. Name any existing fallback (e.g. PIPELINE_v2's
LR imbalance arm) with its evidence. This is the trade the team needs for option 3.

**G4C-07 · MAJOR · validation parents include the threshold-defining bursts** (SC-A01 `:36,59`; SC-B01/B02 reads).
Every threshold equals an exact validation-parent score (recomputed):
- **B at 1/120:** N403 (k2), N453 (k3), N420 (k4). N422 already alarms.
- **Union:** 9 tied parents; the AI2 ones are 467/367/405.
SC-A01 read 1 allows 2/116 at 1/120 with 1 already used. Any spike that raises a tied parent's score by ε decides the read
by construction. *Ruling:* keep validation parents (train is in-fit and test is consumed). Predeclare now:
- read 1 counts **new alarms among parents that neither alarm nor tie at s = 0**;
- tied-parent children are shown in a separate row per model.
Apply the same rule to SC-B01/B02. SC-B03 is unaffected: its only tied parents are AI0/AI1 ties (411, 438), and it changes AI2.

**G4C-08 · MAJOR · SC-B02 is not a §S4 counter for C-UNION** (`SC-B02.md:59-60,85-86`; `SC-B01.md:39`).
The union's advantage (marginal reading) is channel-general. Criterion 3 (C-UNION ≥ B on SC-B02) is therefore a
replication, not a disconfirming counter. *Ruling:* SC-B02 is a valid counter for the **B-only** question "is dilution
current-specific?". *Fix (pick one):*
- drop the C-UNION reads from Track B (C = EMPTY, and §S9 says C's evidence is real OFF/ON); or
- add a distributed equal-z shift on all three channels, where B's joint distance should win, as the C-UNION counter.

**G4C-09 · MINOR · SC-B01 shape disclosure** (`SC-B01.md:9,25`). A whole-burst DC offset on AI2 has exactly the form of
the H4 acquisition rival (the block-C offset, `failure_map.md:163-171`). The class was chosen from abnormal-burst reads.
*Fix:* add one §S2 line saying the channel/shape choice is informed by the failure map, and that a positive SC-B01
cannot separate a degradation from an acquisition offset. The "cannot support H4" clause already covers the claim itself.

**G4C-10 · MINOR · SC-B03 support filter is marginal only** (`SC-B03.md:123-124`). The LOW-current parents need a gain
of ≥ 2.2× at q75, which scales sd/mad1 together with level. Each feature can stay in its train range while the 5-D
combination leaves train support. A precondition failure could then be misread in R4/T1 as "B alarms when load rises".
*Fix:* add a model-independent joint-support check, e.g. train nearest-neighbour distance in the 5-D AI2 k4 space ≤ the
train 99th percentile. Otherwise state the limitation.

## Rulings on the card author's ambiguities
The committed cards and matrix contain **no list of six ambiguities** (grep: none). I rule on the three named in the brief
and three I found:
1. **Validation bursts as parents:** accepted, with G4C-07's exclusion rule.
2. **SC-B02 not neutral for C-UNION:** it is not a C-UNION counter (G4C-08). It is valid for B.
3. **Self-chosen thresholds** (≥ 6 children; ceiling max(1, ⌈2·b·N⌉), i.e. 2× the nominal budget): acceptable because they
   are frozen before BUILD (§S3). Add a one-line rationale to each. Not material.
4. **A-GAIN moved to Track B as the assumed-normal control:** correct under §S1/§S8. Track A stays model-independent:
   SC-A01 is channel-symmetric and not tailored to C.
5. **Fixed + sign:** acceptable. Record it as a limitation.
6. **C-UNION reads inside Track A/B when EXP-012 is not approved:** run B alone. The C-UNION rows exist only if EXP-012 is approved.
The §S8/§S9 fields are otherwise present on all four cards: track, role, severity from train only and independent of
prefix, parents/split, whitelist, onset, claim scope.

## Independent §K11 score — C-UNION (from cards/proposal only)
| Rubric 25 | Evidence 20 | Tension 15 | Falsif. 15 | Feasib. 15 | Explain 10 | **Total** |
|---|---|---|---|---|---|---|
| 2 | 3 | 1 | 3 | 5 | 4 | **57/100** (lead 65) |

- **Rubric 2:** it cannot replace B, and it gets no R5 ensemble credit (G4C-06). Only an R3 insight remains.
- **Evidence 3:** a `[VERIFIED]` observation, but on bursts consumed at G2 and on the date-confounded channel.
- **Tension 1:** measured along the curve.
- **Falsifiability 3:** the outcome is already determined, the counter is tautological, and criterion 4 is ambiguous.
- **Feasibility 5:** under 5 min on CPU, and the code exists.
- **Explain 4:** the pitch is clear.

Disagreements with the lead: Rubric (−1) and Falsifiability (−1). Kill criteria: not killed. At matched within-day rate, no
B rung up to 12/120 reproduces the union's k2 counter (6 vs 8). "Explainable by threshold tuning" is partial, as the lead states.
