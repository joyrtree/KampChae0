# G2 Gate Summary — Design Pass #1

**Frozen to commit `f8d2a59` (2026-09-28).** Everything in the main body below was knowable from artifacts
that existed at that commit. No G3 result is used anywhere above the final separated section, and no G2
reasoning has been reinterpreted, improved or re-derived in the light of what was learned afterwards.

- **Gate disposition:** G2 **APPROVED to proceed** on 2026-09-28 — `research/DECISIONS.md`.
- **Decision artifact:** `research/proposals/PIPELINE_v2.md` (supersedes `PIPELINE_v1.md`, both kept).
- **Evidence available at `f8d2a59`:** `research/data_contract_v1.md` + `results/g1/` (12 tables, one
  figure) · `research/ideation/brief_v1.md` · `research/ideation/pass1_packP.md`, `pass1_packF.md` ·
  `research/proposals/PIPELINE_v1.md`, `PIPELINE_v2.md` (the two critic reviews are reproduced inside their
  §10 tables) · `rules/*.md` as frozen at G1 · `research/HYPOTHESES.md`.
- **`results/g2/` does not exist, and that is correct.** G2 ran no approved pipeline experiment. Its outputs
  are documents. The one execution that did happen at G2 is the critic's diagnostic prototype (§6), whose
  numbers are labelled `[VERIFIED-critic/provisional]` throughout and were never written to a CSV.

---

## 1. The design questions, derived from the data contract

Pass #1 did not begin from a model family or from any earlier session's design. It began from what G1 had
measured. Four facts in `research/data_contract_v1.md` set the whole search:

| Data fact `[VERIFIED]` | Design question it forces |
|---|---|
| `R_LOW` = normal bursts 472–559 (88 bursts), median RMS AI0 0.0377 vs 0.0733 elsewhere (1.95×), all three channels dropping together, burst length unchanged; **42.0% of `R_LOW` bursts fall below the 5th percentile of training-burst RMS AI0**, and `R_LOW` sits **entirely in the test block** (§9a, §9c, §11.1) | How does a detector avoid false-alarming on a normal operating change it has never seen? Regime-conditional fitting is **leakage** here, because no legal training data for that regime exists — so the answer has to be *invariance to* the regime, not *conditioning on* it |
| Burst-level log–log regression of RMS AI0 on RMS AI2 over 599 normal bursts: **slope 0.687, r 0.619**; absent in abnormal (slope −0.303, r −0.151, 21 bursts) (§5) | Is "how loud for this load" a better question than "how loud"? |
| Sample-level AI0–AI1 correlation **+0.368 normal / −0.381 abnormal**, cause unknown (§5) | Is the *relation between* channels more robust than any channel's level? |
| Evaluable at n = 4: 575/599 normal, **20/21 abnormal**; at n = 3, 21/21; abnormal burst lengths min 3, p5 4 (§10) | Earliness is not only latency — waiting **destroys the recall ceiling** on this data |

And one constraint bound every candidate: the **acquisition-precision leakage** (§7). "Is `AI2` a multiple
of 1e7/2²³?" separated the files 100.00% vs 0.18% of rows before canonicalization, so any raw-value model
could have reached F1 = 1.00 at n = 1 with zero physical content. The mandatory canonicalization
(`rules/DATA.md` §D2.1, FROZEN at G1) is upstream of every design below.

**The central tension**, carried from `COMPETITION.md` §3: earlier detection and fewer normal-change false
alarms pull against each other. An idea that merely slides along that curve was worth little; one that
dissolves it was what Pass #1 was looking for.

## 2. Diverge — 8 blind idea cards

Per `rules/CREATIVITY.md` §K4, two `ideator` agents ran **in parallel and blind**: each saw only
`research/ideation/brief_v1.md`, `COMPETITION.md`, and §K2/§K3/§K5/§K6 of the creativity rules. Neither saw
the other's output, `research/HYPOTHESES.md` §B, `references/`, or §K14's worked example. The brief itself
was written without naming any earlier design. Time-box (≤5 days to freeze): 2 packs, ≤4 cards each.

- **Pack P (physics)** — first principles · constraint manipulation · scale/abstraction ladder ·
  simplification cascade → **P1** Load-Law Residual · **P2** Scale-Free Cross-Channel Coherence (C4) ·
  **P3** Resonator Recurrence Residual · **P4** Budget-Spending Sequential Boundary.
- **Pack F (failure & tension)** — failure analysis · tension hunting · inversion/negation · stakeholder
  rotation → **F1** Shape-Only Prefix · **F2** One-Sided Load-Conditioned Residual · **F3** Wealth Alarm
  (e-process) · **F4** Regime Notice, Not Alarm.

Clustered by mechanism (§K4), the eight cards are **four families plus one**: (i) load-conditioned one-sided
residual (P1 ≡ F2), (ii) scale-invariant prefix shape (P2 ≈ F1), (iii) AI2 predictability residual (P3),
(iv) multi-look decision policy (P4 ≡ F3), and (v) F4's selective-prediction gate. Two ideators converging
on the same mechanism is **not** evidence (§K4) — it is shared priors, and it is why P1 and F2 count once.

No prior example was added to the registry (§K9). The default stands: none has special status.

## 3. Converge — lead and critic scored independently

The §K11 weights were copied into the proposal **before any idea was scored** and were not changed
afterwards: Rubric leverage 25 · Evidence grounding 20 · Tension resolution 15 · Falsifiability 15 ·
Feasibility 15 · Explain-it 10.

Kill criteria were applied first. **Three cards died:**

| Card | Killed because |
|---|---|
| **P1** | Duplicate of F2 — same observation, same arithmetic, same insertion point — with a stronger claim and weaker statistics. Counting both would have violated §K6 |
| **F3** | **Arithmetic blocker.** With `e = 0.5/√p` and a pooled calibration set (m = 472), two looks reach e² = 118.3 against a threshold of 1/α = 120.48 — the policy is *incapable of alarming*. The card's own "1284 ≫ 120.5" was a max-of-maxes, not an attainable value |
| **F1** | Its cited facts establish that *amplitude* fails, never that prefix *direction* discriminates; and by computing each channel independently it is blind to the one verified directional fact (the AI0–AI1 sign reversal) |

Lead and critic totals for the survivors (out of 100) were **within 2 points across the top four**, so the
scores decided nothing — the structural objections did. The recorded disagreements are as informative as the
scores:

| Disagreement | Outcome |
|---|---|
| P1 vs F2 | **Critic right** — one mechanism, not two |
| F3 feasibility | **Critic right, and the lead had not done the sum.** The lead scored it 2/5 "tight"; the critic computed that it cannot cross at all. A feasibility *score* is not a substitute for the arithmetic |
| P4 rubric leverage | **Lead right on §E7** (one detector under two policies is not a second model for R2b), critic right that R4 value was under-weighted → P4 scoped to R4 and the 5% operating point |
| F4 feasibility | **Lead right** — F4 depends on other cards' detectors existing, and its τ/k cannot be tuned on any legal block |
| P2 tension | **Critic right** — a mechanism that must be reported "with and without" in case it is a wiring artifact cannot dissolve anything at headline level |

## 4. The gap the critic found, and the candidates that closed it

The critic's blunt finding on the card set: **"No card proposes a model. All eight are modules bolted onto a
base that nobody designed — and R2 is 40 of the 100 points."** Every card had assumed the same two bases as
*given*. Pass #1 had produced five candidate spoons for a 10-point row and zero candidates for the 40-point
row.

Candidates were therefore named and justified in the proposal, not inherited from the cards, on a **frozen
15-feature `v₄`** (per channel: mean, sd, min, max, mean |first difference| over samples 1…4 of the
canonicalized burst):

| Arm | What | Why it was chosen at G2 |
|---|---|---|
| **A** | One-sided upper-tail rule on `ln RMS₄(AI0)` | A genuinely simple baseline that is *also* the §K10 rival which could explain any later `R_LOW` gain. Putting the rival in the R2 table from the start is what makes a differentiation claim testable |
| **B** | Normal-only **Mahalanobis on standardized `v₄`** (+ `MinCovDet`) | 21 positives total, 7 per fold, and the label is collinear with the date — a supervised strong learner risks becoming a 2022-07-17 classifier, while a normal-only fit never sees an abnormal burst. `R_LOW` is entirely in test with 42.0% below the training 5th percentile, so a tree cannot extrapolate there and would fail *arbitrarily*, whereas a distance extrapolates monotonically and fails *predictably* |
| **B2** | `IsolationForest` on `v₄` | A second normal-only family with a different error structure; costs seconds and supplies §K8's complementarity 2×2 and oracle bound later |
| **LR** | Logistic regression, `class_weight='balanced'` | R2's supervised row with a native probability; the natural home for the R5 *imbalance learning* claim |
| **GB** | `HistGradientBoosting` (ESSENTIAL-if-time, caveated) | The row a judge looks for. Never B |
| **TS** | Unconditioned **two-sided** plain-RMS rule | Added because a one-sided upper rule is *already* blind to a quieter regime, so A-vs-C on the `R_LOW` axis would have been 0 vs 0 and carried no information. TS is the only rival that can fire on the quiet side |

## 5. Why the C slot was **not** finalized

Three independent reasons, all recorded at G2:

1. **`rules/CREATIVITY.md` §K1 forbids it.** Pass #1 exists to fix A/B/C *slots* and the probability plan;
   "no final novel mechanism is selected" at this pass. The one-spoon is chosen at Pass #2 against a
   **measured** failure map.
2. **The targeted failure had never been measured in this repository.** The only support for
   "an amplitude detector burns its budget on `R_LOW`" was `STATE.md`'s 7.2× figure, tagged
   `[TRANSMITTED]` and never reproduced here. Four of the eight cards rested on it.
3. **The front-runner's own cost was known and unattractive.** A one-sided residual was expected to miss the
   three hard positives (ids 3, 19, 20, all below the 95th percentile of normal burst RMS AI0), which would
   cap the pooled recall ceiling at 18/21 = 85.7% — roughly 10 points below the attainable 95.2%.

Two further objections made the front-runner's headline claim untestable as written. The critic showed the
claimed `R_LOW` immunity was a **threshold-direction change**: `R_LOW` is 1.95× *quieter*, so any one-sided
upper rule on plain RMS AI0 is already blind to it, conditioning or none. And the anchor number was
inflated — the 0.687 slope is fitted over all 599 bursts including the test regime the module targeted.

So the slot was left **empty**, with the load-conditioned residual named as a *candidate* whose pilot
(EXP-002) would run only if the failure turned out to exist.

## 6. The critic's diagnostic prototype — the event that reordered G3

While reviewing `PIPELINE_v1.md`, the critic **executed a diagnostic prototype** of candidates A and B. This
was not an approved pipeline experiment: single fit on normal bursts 0–351, a single check at n = 4, no
3-fold rotation, no sequential policy, no calibration, the critic's own loader (which did reproduce the
contract's 599/21 bursts and 575/20 evaluable counts). Every number it produced is
**`[VERIFIED-critic/provisional]`** and none was written to a results file.

What it found contradicted the prior:

| `[VERIFIED-critic/provisional]` | Value |
|---|---|
| A and B false alarms in `R_LOW` at a 1/120 threshold | **0 / 86** |
| B false alarms in `R_LOW` at budgets up to 48% | still **0 / 86** |
| B median score: train / validation / `R_LOW` / R_HIGH-test | 12.3 / 14.9 / **7.0** / 11.0 |
| `R_LOW` max score vs validation max | 12.9 vs 85.5 |
| Load-law slope: all 599 / train 0–351 / `R_LOW` alone | 0.687 / **0.483** / 1.926 |
| Best legal low-amplitude run in 0–471 vs `R_LOW`, residual shift | 0.02σ vs **1.76σ** |

The mechanism offered was structural rather than incidental: on zero-centred channels a quieter regime moves
sd/max/mad **down** and min **up** — that is, *toward* the training mean — so an isotropic distance on
spread features is not merely blind to a quiet regime, it is **anti-sensitive** to one.

Three consequences were accepted at G2, before any approved experiment ran:

- The C slot's premise was **suspended**, not merely doubted. `research/HYPOTHESES.md` A1 was registered as
  SUSPENDED and A4 ("an isotropic distance is anti-sensitive to a quiet regime") as UNDER TEST.
- **The "legal proxy regime" that had been offered to satisfy the test-reuse objection was not a proxy at
  all** (0.02σ against 1.76σ), so the proposal had to state plainly that *no legal slice reproduces
  `R_LOW`*: thresholds are set on validation only, and every `R_LOW` number is a one-shot test readout.
- The anchor number in every claim was changed from the all-burst 0.687 to the **train-only ≈0.483**, with a
  pre-stated numeric stability criterion (legal refits within ±0.15 of their mean).

## 7. Why EXP-004 was pre-registered as G3's first check

A prototype outside the frozen protocol cannot settle a design question — but it can decide **what order to
ask questions in**. The proposal's §11 already named this as the single result that would reverse the
design. Running the C-candidate pilot (EXP-002) first would have spent a day probing whether a mechanism
works against a failure that might not exist, so the queue was inverted and EXP-004 was written as a
pre-registered card *before* it ran:

> **EXP-004 — MOVED TO FRONT, the experiment that decides the design.** Fit B on accepted-normal; set
> thresholds on validation at 1/120 and 6/120; count alarms **with exposure** on validation, on the legal
> low-amplitude run, and on the test block split `R_LOW` (88) / non-`R_LOW` (39); sweep to a 48% budget;
> report which abnormal ids are missed.
>
> *Criterion, pre-written:* "Descriptive, cannot fail — but it **decides**: if B does not concentrate alarms
> in low-amplitude conditions, the C slot stays empty, F4 and P4's premises are withdrawn, and §11's
> reversal fires."

**EXP-002 was made conditional on EXP-004's outcome.** That ordering, and that conditionality, are the
substantive output of G2.

## 8. Probability plan per candidate (`rules/EVALUATION.md` §E5, FROZEN at G1)

Target for every arm: **P(burst belongs to the abnormal recording | first n samples)**. Not a field failure
probability, not a time-to-failure probability.

| Arm | Probability path | Source |
|---|---|---|
| A, TS | Platt scaling on the single score | normal-only → §E5 Platt path |
| B, `MinCovDet`, B2 | Platt scaling on the distance / score | normal-only → §E5 Platt path |
| LR | native `predict_proba`, with the probability correction for `class_weight='balanced'` reported | supervised → §E5 `predict_proba` path |
| GB | native `predict_proba`, printed with the date-confound caveat | supervised → §E5 `predict_proba` path |

Fitted on the fold's abnormal **selection block (7 bursts) plus all 120 normal validation bursts**;
calibration prevalence **7/127 = 5.5%**, printed with every reliability table; test bursts never enter
calibration. Reliability bin edges were **pre-declared before any table was seen**:
[0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0], with the rule that **any bin holding fewer than 5 bursts ⇒ that
arm's output is labelled "uncalibrated estimated probability"**. With ~7 positives per fold this was
expected for every arm — recorded at G2 so it would be anticipated rather than discovered.

Six further protocol gaps were closed at G2 *inside* the G1-frozen values: the sequential-policy prefix set
and shared-`q` per-`n` threshold rule with direction, tie rule and effective resolution 1/116; the pooled
contingency convention (21 abnormal + 3 × 127 = 381 normal = 402 decisions, prevalence 5.22%); the `v₄`
freeze for the R2 table; per-arm determinism declared instead of three identical seeds; and the recall
convention (policy-level k/21 with the single-check-at-n = 4 ceiling 20/21 = 95.2% footnoted, because
abnormal burst id 5 has 3 samples).

## 9. Experiments handed to G3, with their pre-written criteria

| ID | Class | Success / rejection criterion **as written at G2** |
|---|---|---|
| **EXP-001** pipeline, leakage probes, E3a reproduction, legal-slice definition | ESSENTIAL | Reject if a probe deviates from ~100%, if any feature is computable from data outside samples 1…n, or if burst/evaluable counts disagree with the contract |
| **EXP-004** B's failure readout — **first** | ESSENTIAL | Descriptive; it *decides* whether the C slot is refilled (§7 above) |
| **EXP-003** A, TS, B, B2, LR under the full protocol | ESSENTIAL (R2b) | Reject if any arm's measured validation policy alarm rate exceeds its budget, or if §E9 fires without a pre-written explanation. *Pre-written explanation for the expected zero test FP:* the validation threshold is set by a single extreme validation burst |
| **EXP-005** Run-All skeleton, env files, test prediction file | ESSENTIAL (R6, Z1) | Reject if a clean-kernel Run All does not reproduce the tables exactly |
| **EXP-002** C-candidate pilot | ESSENTIAL-**conditional** | Runs **only if EXP-004 refills the slot**; then gated on (a) train-block slope CI excluding 0 at n = 4, (b) within-day stability ±0.15, (c) negative residual median on the legal low-amplitude run |
| **EXP-006** feature-pool battery · **EXP-007** P4 pilot · **EXP-008** F4 cheap rival · **EXP-009** GB arm | RECOMMENDED / OPTIONAL / if-time | Per card |

Two questions were escalated to the team rather than decided: the recall-convention wording clarification to
§E1, and whether to add a prior example to the registry under §K9 (default: no).

## 10. What G2 actually established

1. A blind, scored, independently-critiqued search over **four mechanism families plus one**, with three
   cards killed on substance and the survivors' duplication made explicit.
2. **Candidates for the 40-point row**, named and justified from this data's constraints — the thing the
   card set had not produced.
3. An honest statement that **no legal slice reproduces `R_LOW`**, and the discipline that follows from it.
4. A **pre-registered, pre-ordered** G3 queue whose first experiment was chosen to test the design's own
   premise rather than to confirm it.
5. An empty C slot — which, at a gate whose rules forbid selecting the final mechanism, is the correct
   outcome and not a deferral.

---
---

# Retrospective provenance note — not part of the G2 decision evidence

*Everything above is frozen to `f8d2a59`. This section exists only so the provenance of the prototype
numbers in §6 can be traced, and it must not be used to rewrite, strengthen or re-justify any G2 reasoning.*

The critic's diagnostic prototype (§6) was later reproduced formally at G3 by **EXP-004**, under the frozen
protocol — 3-fold rotation, the full sequential policy, validation-only thresholds, calibrated probabilities
— with code, README and CSVs in `src/kamp/exp004_failure_readout.py`,
`research/experiments/EXP-004/` and `results/g3/exp004_*.csv`. The formal run confirmed the prototype's
direction and sharpened it.

Provisional G2 numbers and their formal G3 counterparts, for traceability only:

| Quantity | `[VERIFIED-critic/provisional]` at G2 | `[VERIFIED]` at G3, EXP-004 |
|---|---|---|
| B's `R_LOW` false alarms, primary budget | 0/86 | **0/88** |
| Budget at which `R_LOW` alarms first appear | none found to 48% | **65/120 = 54.2%** |
| B median score, `R_LOW` vs train | 7.0 vs 12.3 | **7.01 vs 12.26** |
| Train-only load-law slope | 0.483 | **0.4831** |

G3 also recorded two things the G2 prototype could not have known, listed here as provenance rather than as
support for anything above: the regime effect is real but **mis-signed** for this detector — flipping the
test direction gives 29/88 = 33.0% against 2/39 = 5.13%, a ratio of 6.43× against `STATE.md`'s transmitted
7.2× — and the prototype's `v₂` covariance was rank 6/15, where `np.linalg.inv` silently returned noise and
produced spurious `R_LOW` alarms; `pinv` removes them.
