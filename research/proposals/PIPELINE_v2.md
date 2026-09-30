# Pipeline Proposal v2 — KAMP 2026, Design Pass #1 (G2)

> **RETROSPECTIVE ANNOTATION — 2026-09-28, added after the G3 gate. The design content below is unchanged
> and is preserved as the record of what was decided at the time.**
>
> A later holdout-consumption audit (`research/reviews/G2_holdout_consumption_audit.md`) established that
> **§7's test-read budget in this document forbids exactly what §1's evidence row E13 records having done**:
> the diagnostic prototype read the whole frozen normal test block 472–598 (R_LOW 0/86 *and* "the rest of
> test" 0/39) and all three abnormal rotation blocks, and those reads changed the experiment ordering, the
> C-slot status and the composition of the comparison set. This document is **not** rewritten to hide that.
>
> Consequences for any reader:
> - **No block in this dataset is `untouched`.** Test 472–598 and the abnormal blocks are
>   `retrospective/report data already consumed by design feedback`; train 0–351 and validation 352–471 are
>   `selection/development`.
> - §6.1's **shared-`q` threshold description is historical and superseded**. The team ratified the
>   current `fit_policy_amended` **N→2** tie-break on 2026-09-30 (RA-06). The operative rule is now owned by
>   `rules/EVALUATION.md` §E3. §6.1 below stays verbatim as the G2 design record, not current instructions.
> - Corrections to specific claims are registered append-only in
>   `research/reviews/G3_corrections_register.md`.


- **Date / pass / previous version:** 2026-09-28 · Pass #1 · supersedes `PIPELINE_v1.md` (kept)
- **Request lock:** Fixing candidates **A / B / B2 / LR** and the R2 probability plan for the whole project,
  serving **R2 (40)** primarily and **R3 (15) / R5 (10)** secondarily — **excluding** any selection of the
  final novel mechanism (Pass #2 at G4, against a measured failure map, `rules/CREATIVITY.md` §K1) and
  excluding synthetic data (`rules/SYNTHETIC.md` §S0).
- **Days left to freeze:** 4 · **Status as written: PROPOSED — awaiting the team's G2 decision.**
- **Gate disposition (annotation added after the decision; the design content below is unchanged):**
  **G2 APPROVED on 2026-09-28 — see `research/DECISIONS.md`.** Narrative record of the pass:
  `research/reviews/G2_gate_summary.md`.

> **What changed from v1, in one line.** The critic ran a cheap prototype of A and B and found that
> **`R_LOW` raises zero false alarms in either** — the failure four idea cards targeted does not exist in the
> candidates we actually chose. The C slot is therefore **provisionally vacated**, EXP-004 is moved to the
> front of the queue as the experiment that decides whether it is refilled, and the R2 table is widened so
> the 40-point row does not depend on that question at all. Full delta in §11.

---

## 1. Evidence inventory

Unchanged from v1 §1 except for the three rows below; the full table (E1–E12, H1–H3) stands. All `[VERIFIED]`
facts come from `src/kamp/data_audit.py`, `data_relations.py`, `data_audit_figs.py`, run 2026-09-28,
documented in `research/data_contract_v1.md` with tables in `results/g1/`.

| # | Fact | Tag | Source |
|---|---|---|---|
| E3 | Burst-level log–log regression RMS AI0 on RMS AI2, **all 599 normal bursts: slope 0.687, r 0.619**. Absent in abnormal (slope −0.303, r −0.151, 21 bursts) | `[VERIFIED]` | contract §5 |
| **E3a** | **The same fit on the train block only (0–351) gives slope ≈ 0.483**; halves 0.492 / 0.492; validation 0.650; `R_LOW` alone 1.926; bursts 560–598 0.270. **The 0.687 anchor is inflated by the very test regime the module was aimed at**, and the legal within-day range is roughly 0.47–0.65 | `[VERIFIED-critic]` — prototype, **to be reproduced under the frozen protocol in EXP-001** | critic review of v1, §0 |
| **E13** | Prototype of A (one-sided upper `ln RMS₄(AI0)`) and B (Mahalanobis on `v₄`), single fit on 0–351, threshold at 1/120 on validation: **both raise 0 false alarms in `R_LOW` (0/86) and 0 in the rest of test (0/39)**; B still raises 0/86 at budgets up to 48%. B's median score: train 12.3, validation 14.9, **`R_LOW` 7.0**, R_HIGH-test 11.0; `R_LOW` max 12.9 vs validation max 85.5. Same sign at n = 3, 4, 5, 10. Mechanism: on zero-centred channels a quieter regime moves sd/max/mad *down* and min *up*, i.e. **toward** the training mean (`R_LOW` standardized medians: AI0_sd −0.89, AI1_sd −1.02, AI1_max −0.92, AI1_min +0.90) | `[VERIFIED-critic]` — prototype, **not** the frozen protocol; **to be reproduced in EXP-004** | critic review of v1, §0 |
| H1 | Hand-feature detectors false-alarmed in the low-amplitude period at a 7.2× exposure-adjusted rate | `[TRANSMITTED]` — **now contradicted by E13 for our actual candidates** | `STATE.md` |

**Consequence.** H1 was the only support for the shared premise of four cards, it was never reproduced here,
and the first real measurement points the other way. Nothing in this proposal may assume an `R_LOW`
false-alarm problem until EXP-004 confirms or refutes it under the frozen protocol.

---

## 2. Framings considered

Unchanged from v1 §2 (five framings, with fit evidence and latency cost). One verdict moves: framing 4
(cross-channel consistency) is no longer "adopted as the C slot" but **"C-slot candidate, conditional on
EXP-004"**. Framings rejected outright are unchanged.

---

## 3. First broken structure and central tension

Unchanged from v1 §3, with one correction. The tension table's row for the load-conditioned residual read
"yes on `R_LOW`". Corrected:

| Direction | Earlier? | Fewer normal-change alarms? | Honest verdict after E13 |
|---|---|---|---|
| One-sided load-conditioned residual | neutral | **Unknown — and possibly zero benefit available.** If A and B raise no `R_LOW` alarms, there is nothing to remove | Premise suspended pending EXP-004; the ceiling cost (CR-03) remains real |
| Scale-invariant cross-channel shape | neutral | exactly invariant to a per-channel gain change | Cannot carry a headline while a wiring artifact is a live rival (CR-08) |
| Predictability residual | yes (n = 3) | first-order immune by normalization | Evidence thin (CR-10) |
| Multi-look policy | yes | budget-neutral by construction | Not at a 1-burst budget (CR-05); scoped to R4 and the 5% point |
| Out-of-support gate | neutral | premise is the same one E13 undermines | Scoped to R3/R4; premise suspended |

**The `R_LOW` question is now open in both directions, and that is itself a finding.** If B really does not
alarm there, the honest R3 story changes from "false alarms concentrate in the low-amplitude regime" to
"**an isotropic distance on spread features is anti-sensitive to a quiet regime — it under-reacts rather than
over-reacts**", which is a different and equally reportable concentration result, and it moves the search for
B's real failure to where the *misses* are (B missed ids 3, 5, 8, 18 in the prototype).

---

## 4. Diverge record

Unchanged from v1 §4 — brief, two blind ideator packs, the 9-column registry, four mechanism families plus
F4's fifth, P1/F1/F3 killed. One registry column is updated: the "Expected early signal" and "Kept/killed"
entries for **F2, F4** now carry "premise suspended pending EXP-004".

## 4b. Converge

Unchanged from v1 §4b — §K11 weights copied before scoring, lead and critic tables, the five recorded
disagreements, three approaches. **Recommendation still Approach 1** ("secure R2 first, one C candidate,
everything else measured not claimed"), and E13 strengthens it: the pass that commits to a spoon now would
have committed to one aimed at a failure that may not exist.

## 4c. Refine — the C **candidate**, provisionally vacated

**Status: the slot is empty pending EXP-004.** The candidate below is retained as the front-runner *if* the
failure is confirmed; it is not proposed for implementation at this gate.

**Pitch, corrected (PR-05).** "Existing amplitude detectors struggle because the one sustained normal
operating change in this recording drops all three channels together (`R_LOW`: RMS AI0 0.0377 vs 0.0733,
RMS AI2 86.0 vs 111.3), so any ***two-sided*** amplitude threshold tight enough to be early is also tight
enough to fire across 88 consecutive normal bursts. We insert a one-sided upper residual from the measured
healthy power law (**train-block slope ≈ 0.483**, all-burst 0.687) between canonicalization and the scoring
head, which works because `R_LOW`'s residual is on the quiet side, shown by OFF/ON at the matched 1/120
budget against **both** a one-sided and an unconditioned **two-sided** plain-RMS rule."

The word *two-sided* is the whole correction: a one-sided upper rule on plain amplitude is already blind to a
quieter regime, so the contrast A-vs-C on the `R_LOW` axis is 0 vs 0 and carries no information (PR-01,
critic §3). The rival that can discriminate an `R_LOW` false-alarm claim is the **unconditioned two-sided**
rule, now a mandatory arm in §7.

**Anchor number corrected (PR-04).** The pitch and every claim now quote the **train-only slope**, because
the 0.687 figure is fitted partly on the test regime it targets. Pre-stated stability criterion, written
before EXP-002 runs: the law is called *stable within the normal day* only if the three legal refits
(0–175, 176–351, 352–471) all lie within ±0.15 of their mean and all exclude 0; the observed legal range is
≈0.47–0.65, so this is a real test, not a formality.

**Shape check (§K5).** "Should a detector read how loud the machine is, or how loud it is *for the load it is
under*?"

**Conclusion-first.** Unchanged in form; the hoped-for sentence's final clause is rewritten so it is not
guaranteed true: *"…and neither an unconditioned two-sided rule nor a one-sided rule on raw amplitude did."*

**Rival-explanation matrix.** As v1 §4c, with two rows changed: the "simpler feature / threshold direction"
row's decisive check is now the **unconditioned two-sided arm** (not the one-sided arm, which is candidate A
and cannot discriminate); and the date/acquisition row adds the numeric stability criterion above.

**Riskiest assumption and pilot.** *Riskiest, and now demoted below a prior question:* whether the failure
exists at all. EXP-004 asks that first. Only if it does, EXP-002 asks whether a 599-burst whole-burst
relation survives at 4 samples. **EXP-002's pre-committed gate is re-derived (PR-02):** the v1 thresholds
(≥70% negative, |Δmedian|/s₀ ≥ 1.0) sat just below values measurable only on the *test* regime and are
unreachable on any legal slice (best legal run: 0.02σ, 52% negative). Replaced by criteria computable on
train/validation alone: **(a)** the train-block slope's bootstrap CI excludes 0 at n = 4; **(b)** the
within-day stability criterion above holds; **(c)** the residual's median is negative on the legal
low-amplitude run defined in EXP-001. If (a) or (b) fails, the C slot stays empty and Pass #2 re-opens it.

**Novelty search log (§K13).** None; no novelty wording is planned for G2.

---

## 5. Candidates

All arms share one canonicalization, one feature vector, one split scheme, one 3-fold rotation and one
policy-level budget (§6), so the R2 table is a fair comparison (§E6).

**`v₄` — FROZEN for the R2 table (PR-09).** Per channel ∈ {AI0, AI1, AI2}: {mean, sd, min, max,
mean |first difference|} over samples 1…4 of the canonicalized burst → **15 features**. Defined for n ≥ 2.
No whole-burst statistic, no final length, no gap, no timestamp, no index (§D2, §D6). **Any feature-pool
addition (§5 pool) creates a separate, later-dated table with every arm re-run** — it never edits the R2
table in place.

**"Accepted-normal" is defined (PR-12):** the normal bursts of the fold's **train block, ids 0–351, with no
screening step**. The word carries no other meaning anywhere in this project.

- **A — baseline (deterministic, one feature, one threshold).** One-sided upper-tail rule on
  `ln RMS₄(AI0)`; probability by Platt (§6). Prototype: 13/21 at 0 test FP. Expected to miss ids 3, 19, 20.
- **B — backbone, reproduced unchanged first.** Normal-only **Mahalanobis on standardized `v₄`**, mean and
  covariance from accepted-normal only; second configuration **`MinCovDet(support_fraction=0.9,
  random_state=0)`**, whose stochasticity is declared and which reports 3 seeds (PR-11). Platt-calibrated.
  **Why B (justification (3) rewritten, PR-01/PR-10):**
  1. 21 positives total, 7 per fold, and the label is collinear with the date (E12) — a supervised strong
     learner risks becoming a 2022-07-17 classifier. A normal-only fit never sees an abnormal burst.
  2. `R_LOW` is entirely in test and 42.0% of it lies below the training 5th percentile (E7); a tree cannot
     extrapolate there and would fail arbitrarily, while a distance extrapolates monotonically.
  3. ~~Its predictable failure is alarming on a low-amplitude regime.~~ **Retracted — E13 shows the opposite:
     an isotropic distance on spread features is *anti-sensitive* to a quiet regime, scoring `R_LOW` below
     ordinary normal bursts.** B is kept because its behaviour is *predictable and now measured*, which is
     what a failure map needs; the direction of that failure is an EXP-004 output, not an assumption.
  4. Deterministic (first configuration), seconds per fold, Run-All friendly.
- **B2 — second normal-only family (new, PR-10).** **`IsolationForest` on `v₄`** (train-only fit, 3 seeds,
  mean ± sd), Platt-calibrated. Different error structure from a distance, costs seconds, and hands §K8's
  complementarity 2×2 and oracle bound to G4 for free.
- **LR — supervised arm.** Logistic regression, `class_weight='balanced'`, on standardized `v₄`,
  `predict_proba`. Supplies R2's supervised vs normal-only contrast and the R5 *imbalance learning*
  supporting claim (class weighting **plus** the probability correction for the weighting, §K6).
- **GB — tree arm, promoted to ESSENTIAL-if-time (PR-10).** `HistGradientBoostingClassifier` on `v₄`, with
  the date-confound caveat printed in its row. It is the row a judge looks for; leaving it optional was the
  wrong risk on a 40-point row. Never B.
- **C — one-spoon slot: EMPTY at this pass (§K1), front-runner suspended pending EXP-004.** If refilled:
  one scalar `z₀ = (ln RMS_n(AI0) − a₀ − b₀ ln RMS_n(AI2)) / s₀`, rectified `max(0, z₀)`, appended to `v_n`
  after canonicalization and before standardization; (a, b, s) robust-fitted per fold on accepted-normal
  only, at each n separately. **Two channel pairs — AI0~AI2 and AI1~AI2 — so 6 global parameters and 2 added
  features** (PR-12). Zero parameters estimated from the burst's 4 samples. R5 category:
  manufacturing-knowledge integration.
- **Feature pool** (measured, not claimed): `C4` (P2) and `R3R` with its stripped rivals (P3). A pool feature
  may only enter a **separate** table, per the `v₄` freeze rule.
- **Supporting differentiator candidates** (≤2 ever claimed, §K6): F4's *regime notice ≠ alarm* decomposition
  scoped to R3+R4 with its plain-amplitude-mask rival run first; P4's two-level ladder at the 6/120 point
  scoped to R4. **Both premises are suspended pending EXP-004.**
- **R4 fallback that needs no new mechanism (PR-13):** a two-level alarm ladder read straight off **B's
  calibrated probability at 1/120 (hard alarm) and 6/120 (watch)**, plus a per-channel inspection pointer =
  the channel whose standardized `v₄` block deviates most. This is available from EXP-003 alone, so R4
  cannot end up empty if EXP-007/EXP-008 fail.
- **Simple alternative explanations for any future C gain:** candidate **A** (one-sided) *and* the
  unconditioned **two-sided** rule in §7. Both in the table from the start.
- **Fusion: DO NOT FUSE at G2.** §K8 needs a complementarity check on selection blocks; no model has run.
  Revisit at G4 with EXP-003/EXP-004 error sets and B2 in hand.

---

## 6. Protocol used (`rules/EVALUATION.md`, FROZEN 2026-09-28) + the gaps v1 left open

Frozen items unchanged: canonicalization first; decision prefix **n = 4**, reported n ∈ {3,4,5,10}, sweep
2…10; normal split 352/120/127; abnormal 3-fold rotation A = 0–6, B = 7–13, C = 14–20; budget ≤1/120 = 0.83%
under the full sequential policy plus a 6/120 = 5% secondary point; F1 unit = burst with TP/FP/FN/TN,
precision, recall and class ratio; abstentions count as "no alarm" and stay in the denominator.

**Six under-specified items, now closed (PR-06 … PR-09, PR-11, PR-14).**

> **CURRENT RULE POINTER (2026-09-30, RA-06):** The following §6.1 is the historical G2 shared-`q`
> specification. G3's ratified headline threshold construction and N→2 tie-break are owned by
> `rules/EVALUATION.md` §E3; do not implement the historical text below for G4.

1. **Sequential policy and thresholds (PR-08).** For a decision prefix `N`, the policy checks every
   `n ∈ {2,…,N}` at which the burst is evaluable; it alarms at the first check whose score exceeds that
   check's threshold. **Direction:** upper tail for every score (each arm defines its score so that higher =
   more anomalous). **Threshold rule:** one scalar quantile level `q` shared across checks; thresholds are
   the per-`n` empirical `q`-quantiles of the **validation normal** scores; `q` is lowered along the
   empirical grid until the *policy* alarm count on validation would exceed the budget, and the last
   admissible `q` is taken. **Tie rule:** prefer the higher (more conservative) threshold. **Resolution:**
   printed as 1/120 = 0.83% and also as the effective **1/116**, because 4 validation bursts (ids 370, 382,
   394, 416) are shorter than 4 samples and are not evaluable at n = 4.
2. **Platt calibration set and prevalence (PR-06).** Platt is fitted on the fold's **abnormal selection
   block (7 bursts) plus all 120 normal validation bursts**. Calibration prevalence = **7/127 = 5.5%**,
   printed with every reliability table. Test bursts never enter calibration.
3. **Pooled contingency for the headline F1 (PR-07).** Each of the 3 folds scores the **same 127 normal test
   bursts** under that fold's own threshold, and its own 7 abnormal report bursts. The pooled table sums
   over folds: **TP + FN over 21 abnormal decisions; FP + TN over 3 × 127 = 381 normal decisions; 402
   decisions total, prevalence 5.22%** — the convention already stated in `research/data_contract_v1.md` §8.
   Per-fold tables are printed beside the pooled one, always.
4. **Reliability bins, pre-declared before any table is seen.** Edges [0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0];
   any bin holding fewer than 5 bursts ⇒ the arm's output is labelled **"uncalibrated estimated
   probability"** (§E5) rather than presented as calibrated. With ~7 positives per fold this is the likely
   outcome for every arm, and the team should expect it rather than discover it.
5. **Determinism (PR-11).** A, B (Mahalanobis), LR and the C candidate are deterministic — declared, and
   verified by one rerun, rather than reported as three identical seeds (§E9). **`MinCovDet`, `IsolationForest`
   and `HistGradientBoosting` are stochastic** and report 3 seeds, mean ± sd.
6. **Recall convention, CR-14 / PR-14.** `rules/EVALUATION.md` §E3 states that a burst is judged by a
   sequential policy in which *any* check up to the decision prefix may alarm. Abnormal burst **id 5 has 3
   samples**, so it is undefined at n = 4 but evaluable at n = 3, which is inside the n = 4 policy. §E3 is
   the more specific text, so the **headline recall is reported at policy level as k/21**, with a footnote on
   every arm: *"of which k′ alarmed only at n < 4; the single-check-at-n = 4 abstention ceiling is
   20/21 = 95.2%, because burst id 5 has 3 samples."* The denominator is 21 in both conventions (§E4).
   **This is a wording clarification to §E1, not a change of a frozen value — the team is asked to confirm it
   in §11.** Until they do, both numbers are printed and neither is dropped.

**Imbalance handling:** `class_weight='balanced'` on LR (and GB if run), with the probability correction for
the weighting reported; normal-only arms need none.

---

## 7. Ablation and counter-tests

| Arm | Purpose |
|---|---|
| **A** one-sided upper `ln RMS₄(AI0)` | baseline; the §K10 rival for any *loud-side* claim |
| **TS** unconditioned **two-sided** plain-RMS rule on `v₄`'s amplitude block (new, PR-01/critic §3) | **the only rival that can fire on the quiet side**, therefore the rival for any `R_LOW` false-alarm claim |
| **B** Mahalanobis on `v₄` (+ `MinCovDet`) | backbone, reproduced unchanged first |
| **B2** IsolationForest on `v₄` | second normal-only family, different error structure (§K8 input) |
| **LR** supervised, balanced | supervised vs normal-only contrast; R5 imbalance claim |
| **GB** HistGradientBoosting | ESSENTIAL-if-time; caveated |
| **C-OFF-0 / OFF-1 / OFF-2 / ON** | conditioning off · two-sided \|z₀\| · pinned ratio · fitted one-sided — only if EXP-004 refills the slot |
| **Index-only rival** (input = burst position within its own recording) | if it matches any arm, that arm reads time, not physics |
| **Within-day control (respecified, PR-03)** relabel **normal 0–175 vs 176–351 — both inside train**, fit on the first half, threshold on a held-out slice of train, report on the second half; validation and test untouched | the date/acquisition counter-test, with no test read and no `R_LOW` contamination |
| **Non-target counter-test** vibration-only perturbation with current held | a load-conditioned module must **not** help where it should not |
| **Absorption test** | not applicable — no adaptive component proposed. Required if one enters at Pass #2 |

**Synthetic data:** none requested (§S0).

**Test-read budget, restated without contradiction (PR-03).** The budget restricts **tuning and selection
reads**, not the reporting that §E2-6 and §E4 already require. Concretely: no threshold, feature, arm,
hyper-parameter or card choice may be made using any statistic computed on normal bursts 472–598. The test
block is scored **once per arm per fold** to produce the reported tables, and the `R_LOW` breakdown inside
those tables is read **once, at G5, as a one-shot**. Every selection decision uses train (0–351) and
validation (352–471) only.

**On the legal proxy regime (PR-02) — stated plainly rather than papered over.** *No legal slice reproduces
`R_LOW`.* The best low-amplitude run inside train has a load-law shift of ≈0.02σ against `R_LOW`'s ≈1.76σ,
and the best run inside validation has 4.8% of bursts below the training 5th percentile against `R_LOW`'s
38.6%. Therefore: **(a)** thresholds are set on **validation normal bursts only**, per §E3 — the proxy slice
never sets a threshold; **(b)** the proxy slice is used only to *characterize* how a detector behaves as
amplitude falls, and is reported as a weak proxy with those two numbers attached; **(c)** every `R_LOW`
statement is a one-shot test readout. **Definition, now computable with no judgement calls:** sliding windows
of **exactly 20 consecutive burst ids** within **0–351**; statistic = **median of per-burst RMS AI0**
(canonicalized); pick the window with the lowest statistic; ties broken by the **lowest starting id**.

---

## 8. Rubric map

As v1 §8, with two rows changed: the **R4** row now names the no-new-mechanism fallback (B's two-level
probability ladder + per-channel attribution) as the primary path, with F4/P4 as upgrades; the **R5** row
notes that with A/B/B2/LR/GB the *ensemble with measured complementarity* claim becomes available and does
**not** depend on the `R_LOW` premise.

---

## 9. Experiments — reordered (PR-01)

CPU only. Nothing OPTIONAL starts while an R2 row is OPEN (§K12).

| ID | Purpose | Class | CPU | Target | Success / rejection criterion |
|---|---|---|---|---|---|
| **EXP-001** | Shared pipeline: canonicalize → bursts → `v_n` for n = 2…10 joined to `split_manifest_v1.csv`; verify leakage probes read ~100% for both files at stage `canonicalized`; reproduce E3a (train-only slope) and the E9 evaluable counts; compute and freeze the **legal low-amplitude run** by the §7 definition and print its two distance-to-`R_LOW` numbers; record which abnormal burst ids are unevaluable at n = 4 | ESSENTIAL | < 5 min | 09-28 | **Reject if** a probe deviates from ~100%, if any feature is computable from data outside samples 1…n, or if burst/evaluable counts disagree with the contract |
| **EXP-004** | **MOVED TO FRONT — the experiment that decides the design.** Fit B on the fold's accepted-normal; set thresholds on validation at 1/120 and 6/120; count alarms **with exposure** on validation, on the legal low-amplitude run, and on the test block split `R_LOW` (88) / non-`R_LOW` (39); repeat the sweep to a 48% budget; report which abnormal ids are missed. Replaces `[TRANSMITTED]` H1 and tests `[VERIFIED-critic]` E13 under the frozen protocol | **ESSENTIAL** | < 10 min | 09-28 | Descriptive, cannot "fail" — but it **decides**: if B does not concentrate alarms in low-amplitude conditions, the C slot stays empty, F4 and P4's premises are withdrawn, and §11's reversal fires |
| **EXP-003** | **A, TS, B (+MinCovDet), B2, LR under the full protocol** — 3 folds × n ∈ {3,4,5,10}, thresholds at both operating points, pooled + per-fold contingency by §6.3, F1 with counts, Brier, reliability with the pre-declared bins, latency distribution, per-regime test breakdown | **ESSENTIAL (R2b)** | < 20 min | 09-29 | **Reject if** any arm's measured validation policy alarm rate exceeds its budget, or §E9 fires without a pre-written explanation. *Pre-written explanation for the expected zero test FP:* the validation threshold is set by a single extreme validation burst (val max ≈ 85.5 vs R_HIGH-test max ≈ 39.6) |
| **EXP-005** | **Run-All notebook skeleton** regenerating EXP-003's tables end-to-end from `data/raw/` in one pass; `environment.yml`; determinism rerun; test-prediction file | **ESSENTIAL (R6, Z1 safety net)** | < 20 min | 09-29 | **Reject if** a clean-kernel Run All does not reproduce the tables exactly |
| **EXP-002** | C-candidate pilot — **runs only if EXP-004 refills the slot.** Train-block slope and bootstrap CI at n = 2…10; the three legal within-day refits against the ±0.15 stability criterion; z₀ on the legal low-amplitude run; z₀ for abnormal ids 3, 19, 20 | ESSENTIAL-conditional | ≤ 1 h | 09-29 | Gate (a)+(b)+(c) of §4c. Otherwise the slot stays empty |
| **EXP-006** | Feature-pool battery on train/validation only: `C4`, `R3R` and stripped rivals at n = 2…10; P3's length-matched subsampling null (CR-10); per-burst AI0–AI1 correlation distribution and the count of negative normal bursts (CR-07, §E9 if exactly 0) | RECOMMENDED | ≤ 3 h | 09-30 | A feature enters only a **separate** table; the periodogram claim is retired if abnormal values fall inside the null band |
| **EXP-007** | P4 pilot step (b) at both operating points; leave-one-out boundary stability over the 120 validation bursts | RECOMMENDED | ≤ 2 h | 09-30 | Keep the spending function only if ≥2 abnormal bursts are detectable at n = 2–3 but not n = 4 at 1/120 |
| **EXP-008** | F4 cheap-rival check (plain low-amplitude mask vs conformal gate), tuned on legal slices only | OPTIONAL | ≤ 4 h | 10-01 | If the mask matches the gate, report the mask |
| **EXP-009** | GB arm on `v₄`, 3 seeds, caveated | ESSENTIAL-if-time | < 10 min | 09-30 | Reported with the date-confound caveat; never promoted to B |

---

## 10. Critique response

v1 answered CR-01 … CR-14 (table retained in `PIPELINE_v1.md` §10, unchanged and still in force). The
critic then reviewed **the proposal itself** and raised PR-01 … PR-14:

| ID | Verdict | Premise it breaks | Change in v2 |
|---|---|---|---|
| **PR-01** | **ACCEPT (blocker)** | The targeted failure does not exist in A or B — `R_LOW` is on the quiet side and both score it *below* ordinary normal bursts | E13 added to §1; C slot **vacated pending EXP-004**; EXP-004 moved to the front; B's justification (3) retracted and rewritten; §3 tension table corrected; unconditioned **two-sided** arm added to §7 |
| **PR-02** | **ACCEPT (blocker)** | The "legal proxy regime" is not a proxy (0.02σ vs 1.76σ), is ambiguous, and lands in train where §E3 forbids setting thresholds | §7 states plainly that **no legal slice reproduces `R_LOW`**, separates "slice that sets thresholds" (validation only) from "slice that characterizes"; definition made fully deterministic; EXP-002's numeric gate re-derived on legal data |
| **PR-03** | **ACCEPT** | The test-read budget contradicted EXP-003 and §7's within-day control | Budget restated as restricting **tuning and selection reads**; within-day control moved inside train (0–175 vs 176–351) with an explicit split scheme |
| **PR-04** | **ACCEPT** | The 0.687 anchor is inflated by the test regime; train-only is ≈0.483 | E3a added; the pitch and all claims quote the train-only slope; a numeric within-day stability criterion (±0.15) pre-stated |
| **PR-05** | **ACCEPT** | v1's CR-01 row claimed struck wording that survived as the pitch's first sentence | Pitch rewritten with "**two-sided**"; the §10 overclaim is recorded here rather than quietly fixed |
| **PR-06** | **ACCEPT** | Platt needs both classes; the selection block is abnormal-only, so §E5 was unsatisfiable | §6.2: selection block + 120 validation normals; prevalence 7/127 = 5.5% printed |
| **PR-07** | **ACCEPT** | The headline F1 denominator was undefined under rotation | §6.3: 21 abnormal decisions, 3 × 127 = 381 normal decisions, 402 total, 5.22% |
| **PR-08** | **ACCEPT** | §E3 requires direction, tie rule and resolution; v1 gave only resolution | §6.1: checked prefix set, shared-`q` per-`n` thresholds, upper-tail direction, conservative tie rule, effective 1/116 printed |
| **PR-09** | **ACCEPT** | `v_n` was frozen and unfrozen in the same section | `v₄` frozen for the R2 table; pool additions go to a separate table with every arm re-run |
| **PR-10** | **ACCEPT** | R2 table thin, and B's rationale rested on a falsified prediction | **B2 (IsolationForest)** added; **GB promoted to ESSENTIAL-if-time**; B's justification (3) rewritten |
| **PR-11** | **ACCEPT** | `MinCovDet` is randomized; the blanket determinism claim was false | §6.5 splits deterministic from stochastic arms; `support_fraction=0.9, random_state=0` fixed and 3 seeds reported for it |
| **PR-12** | **ACCEPT** | v1 claimed detector/policy columns that no table had; "accepted-normal" undefined; C's channel pairs ambiguous | §6.3/§9 tables carry detector and policy separately; "accepted-normal" defined in §5; C uses two pairs → 6 parameters, 2 features |
| **PR-13** | **ACCEPT** | All of R4 depended on RECOMMENDED/OPTIONAL experiments and the suspended premise | §5 names a no-new-mechanism R4 fallback available from EXP-003 alone |
| **PR-14** | **ACCEPT** | §E3 is more specific than §E1's ceiling row; burst id 5 is reachable at n = 3 | §6.6 adopts the policy-level headline with a per-arm footnote; §11 asks the team only for a wording clarification |

**Nothing rejected.** One item (§6.6 / PR-14) still needs a team word.

---

## 11. Revision delta and reversal

**Delta from v1.** C slot vacated pending EXP-004; EXP-004 moved to the front of the queue; B2 and GB added
and the R2 table widened to five arms; an unconditioned two-sided rival added; E3a and E13 added to the
evidence inventory and B's justification (3) retracted; six protocol gaps closed (policy and thresholds,
Platt set and prevalence, pooled-F1 denominator, `v₄` freeze, determinism, recall convention); the legal
proxy regime made deterministic and honestly labelled as **not** a proxy for `R_LOW`; the test-read budget
restated without self-contradiction; the within-day control moved inside train; three v1 §10 rows corrected
where they overstated what the document did.

**Two questions for the team at this gate.**
1. **§6.6 recall convention (CR-14 / PR-14).** Confirm that `rules/EVALUATION.md` §E1's
   "maximum attainable recall 20/21 = 95.2%" is read as the **single-check-at-n = 4 abstention ceiling**,
   while the **headline is reported at policy level as k/21** with the footnote in §6.6. This is a wording
   clarification to §E1, not a re-freeze of a value — but it is the team's call (§E0).
2. **§K9.** Add any prior example (`research/HYPOTHESES.md` §B) to the registry as an ordinary candidate?
   Default: no.

**The one result that would reverse this design.** Unchanged, and now scheduled first: **if EXP-004 confirms
that model B does not concentrate its false alarms in low-amplitude conditions**, the premise shared by the
C candidate, F4 and half the card set is false. Pass #2 then re-opens from B's actual measured failure —
most likely its *misses* (prototype: ids 3, 5, 8, 18) rather than its false alarms — and the C slot stays
vacant rather than being filled with a module aimed at a failure that is not there.
