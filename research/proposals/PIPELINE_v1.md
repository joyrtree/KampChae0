# Pipeline Proposal v1 — KAMP 2026, Design Pass #1 (G2)

- **Date / pass / previous version:** 2026-09-28 · Pass #1 · none (first proposal)
- **Request lock:** Fixing candidates **A / B / C-slot** and the R2 probability plan for the whole project, serving **R2 (40)** primarily and **R3 (15) / R5 (10)** secondarily — **excluding** any selection of the final novel mechanism (that is Pass #2 at G4, against a measured failure map, `rules/CREATIVITY.md` §K1) and excluding any synthetic data (`rules/SYNTHETIC.md` §S0).
- **Days left to freeze:** 4 (model freeze 2026-10-02 EOD; submission 2026-10-04).
- **Status: PROPOSED — awaiting the team's G2 decision.** Nothing here is approved.

---

## 1. Evidence inventory

All `[VERIFIED]` facts below were produced by `src/kamp/data_audit.py`, `data_relations.py`,
`data_audit_figs.py` on 2026-09-28 and are documented in `research/data_contract_v1.md`
(tables in `results/g1/`). Full statements and denominators live there and in
`research/ideation/brief_v1.md` §3; this section lists only what the design rests on.

| # | Fact | Tag | Source |
|---|---|---|---|
| E1 | 599 normal / 21 abnormal bursts; segmentation identical for any gap threshold in 0.11–1.54 s; within-burst `dt` exactly 0.100 s | `[VERIFIED]` | contract §4 |
| E2 | Burst duration capped at exactly 4.9 s / 50 samples in **both** files → a triggered fixed-length acquisition; the trigger configuration did not change between recordings | `[VERIFIED]` | contract §2 |
| E3 | Burst-level log–log regression RMS AI0 on RMS AI2 over 599 normal bursts: **slope 0.687, r 0.619**; absent in abnormal (slope −0.303, r −0.151, 21 bursts) | `[VERIFIED]` | contract §5 |
| E4 | Sample-level AI0–AI1 correlation **+0.368 normal / −0.381 abnormal** (sign reversal, no established cause); AI0–AI2 ≈ 0.004/0.012, AI1–AI2 ≈ 0.001/0.034 | `[VERIFIED]` | contract §5 |
| E5 | Normal current: 0.6 Hz peak with 65.2% of band power (202 bursts of length 50); within-burst autocorrelation r1 = 0.903, r4 = 0.055, r8 = −0.781 (452 bursts ≥20 samples). Abnormal: r1 = 0.460, r4 = 0.315, r8 = 0.021 (13 bursts), no 0.6 Hz peak (**only 5 abnormal bursts reach length 50 — weak estimate**) | `[VERIFIED]` | contract §5 |
| E6 | `R_LOW` = normal bursts **472–559** (88 bursts, t = 59.90–71.65 min); median RMS AI0 0.0377 vs 0.0733 (1.95×), AI1 0.0441 vs 0.1074, AI2 86.0 vs 111.3; burst length unchanged; **no other sustained regime** | `[VERIFIED]` | contract §9a |
| E7 | `R_LOW` is 88/88 `LOAD_A`, yet deeper than seen load: training `LOAD_A` median RMS AI0 0.0563 (144 bursts) vs `R_LOW` 0.0377 (88) — a further 33% drop; **42.0% of `R_LOW` bursts below the 5th percentile of all training-burst RMS AI0**; `R_LOW` sits **entirely in the test block** | `[VERIFIED]` | contract §9c, §11.1 |
| E8 | Abnormal burst mean current drifts −142 … +272 across blocks A→C; **3 of 21 bursts (ids 3, 19, 20) sit below the 95th percentile of normal burst RMS AI0 (0.1037)** — the hard positives, 2 of 3 in block C | `[VERIFIED]` | contract §9d |
| E9 | Evaluable at n = 4: **575/599 normal (96.0%), 20/21 abnormal (95.2%)**; at n = 3: 583/599 and **21/21**; abnormal burst lengths min 3, p5 4 | `[VERIFIED]` | contract §10 |
| E10 | Acquisition-precision leakage: "`AI2` multiple of 1e7/2²³" separates the files 100.00% vs 0.18% of rows; destroyed by the mandatory canonicalization, which costs ≤0.49% of one channel sd | `[VERIFIED]` | contract §7 |
| E11 | Imbalance: burst-level 21/620 = 3.39%; inside the reporting protocol 21/402 = 5.22%; **not** a field defect rate | `[VERIFIED]` | contract §8 |
| E12 | Date/acquisition confound: normal 2022-07-12 night, abnormal 2022-07-17 morning; no equipment ID, no product/lot column, no failure time | `[VERIFIED]` | contract §3, §13 |
| H1 | Hand-feature detectors false-alarmed in the low-amplitude period at a 7.2× exposure-adjusted rate | `[TRANSMITTED]` — **not reproduced in this repository** | `STATE.md` |
| H2 | The AI0–AI1 sign reversal could be a phase change, a sensor remount, or a wiring difference | `[HYPOTHESIS]` | contract §5 |
| H3 | One burst = one press cycle | `[HYPOTHESIS]`, falsifier = organizer cycle-time record | contract §2 |

**The most consequential gap in this inventory:** there is **no `[VERIFIED]` false-alarm number for `R_LOW`
in this repository.** H1 is `[TRANSMITTED]` only. Four of the eight idea cards target a failure that has not
yet been measured here. This is why Pass #1 fixes a **C slot**, not a one-spoon (§K1), and why the G3 failure
readout is an ESSENTIAL experiment (§9, EXP-004).

---

## 2. Framings considered (Pass #1)

Five framings, each with the fit evidence and the latency cost of the earliest decision it permits.

| # | Framing | Fit evidence | Earliest decision / latency | Verdict |
|---|---|---|---|---|
| 1 | **Normal-only novelty on a prefix summary vector** — model the accepted-normal prefix distribution, score distance | 578 legal normal training/validation bursts vs 21 positives total (E11); the label is date-confounded (E12), and a normal-only fit never touches an abnormal burst | n = 4 (0.3 s); no accumulation needed | **Adopted as B.** Cuts the largest validity threat in the project |
| 2 | **Supervised burst-level probability** — classify prefix features with labels | Native `predict_proba` satisfies §E5 directly; but only 7 positives per fold and the label is perfectly collinear with the date (E12) | n = 4 | **Adopted as a third R2 arm, not as B.** Its date-confound exposure is exactly why it must not be the backbone |
| 3 | **Within-prefix predictability / change-point** — score how badly sample n is predicted from 1…n−1 | E5 gives a real predictability contrast (r1 0.903 vs 0.460), but the abnormal side rests on 13 bursts and the spectral half on 5 | n = 3 (one residual) — the only framing that reaches the length-3 burst | **Feature pool.** Promising, evidentially thin (CR-10) |
| 4 | **Cross-channel consistency** — score the relation *between* channels rather than any channel's level | E3 (n = 599, r = 0.619) is the strongest verified relation in the dataset; E4 is verified but its cause is unknown (H2) and its effective n is ≈21, not 600 (CR-07) | n = 2–4 | **Adopted as the C slot** (load-conditioned form, E3-based). The E4-based form goes to the feature pool |
| 5 | **Sequential decision policy over prefix lengths** — spend one policy-level budget across checks at n = 2,3,4 | §E3 defines the budget at policy level; E9 shows the evaluable ceiling *falls* with n (21/21 at n=3 → 17/21 at n=10) | n = 2 | **Scoped to R4 + the 5% operating point** (CR-05: a 1-burst budget cannot be subdivided) |

**Framings rejected outright:** anything conditioning a model on the operating regime (no legal training data
exists — `R_LOW` is entirely in test, E7, so regime-conditional fitting is leakage); anything using whole-burst
statistics, final length or the next gap (future information, §D6); anything requiring process variables,
run-to-failure history, or organizer input (§K11 kill criterion).

---

## 3. First broken structure and central tension

**What breaks first?** Three `[VERIFIED]` candidates, in descending order of evidential strength:

1. **The vibration–current amplitude relation (E3).** Strongest anchor: 599 bursts, r = 0.619. In the
   abnormal recording the relation is *not estimable* (r = −0.151 over 21 bursts) — which is weaker than
   "absent", and the proposal says so.
2. **Current predictability (E5).** Real contrast, but 13 bursts on the abnormal side and 5 for the spectrum.
3. **The AI0–AI1 sign (E4).** Verified as an observation; cause unknown (H2); a sensor remount or lead
   polarity change on 2022-07-17 would produce it identically and **cannot be excluded from this data**.

None of these is established as a *precursor*. Every one is a file-level difference, so no "detects N minutes
in advance" wording is permitted anywhere (§C2). Precedence stays `[HYPOTHESIS]` until a failure map exists.

**The central tension** (earlier vs fewer normal-change alarms) and how each surviving direction moves it:

| Direction | Earlier? | Fewer normal-change alarms? | Honest verdict |
|---|---|---|---|
| One-sided load-conditioned residual (C slot) | neutral (defined at n = 2) | yes on `R_LOW` **if** the −0.4877 shift survives at n = 4 and in the tail, not just the median | Partly dissolves; **trades away the 3 hard positives** (CR-03) |
| Scale-invariant cross-channel shape | neutral | exactly invariant to a per-channel gain change, which is what `R_LOW` is | Would dissolve — but it cannot carry a headline while a wiring artifact is a live rival (CR-08) |
| Predictability residual | yes (n = 3) | scale-normalized, so first-order immune | Partly dissolves; evidence thin |
| Multi-look policy | yes | creates no signal; budget-neutral by construction | Dissolves only the *accounting*, and not at a 1-burst budget (CR-05) |
| Out-of-support gate | neutral (parallel path) | yes, if the budget is actually being spent on `R_LOW` — **unmeasured** (H1) | Best R3/R4 story; premise unverified |

---

## 4. Diverge record

- **Brief:** `research/ideation/brief_v1.md` (written without naming any earlier design, §K4).
- **Ideators:** 2 in parallel (time-box: ≤5 days to freeze → 2 packs, ≤4 cards each).
  **Pack P (physics)** = first principles · constraint manipulation · scale/abstraction ladder ·
  simplification cascade → `research/ideation/pass1_packP.md`.
  **Pack F (failure & tension)** = failure analysis · tension hunting · inversion/negation ·
  stakeholder rotation → `research/ideation/pass1_packF.md`.
  Neither saw the other's output, `research/HYPOTHESES.md` §B, `references/`, or `rules/CREATIVITY.md` §K14.
- **Prior examples (§K9):** none added to the registry. The team may add one at the gate as an ordinary
  candidate; it would get no bonus and no obligation to be tested.

### Registry (§K4)

| Idea | Mechanism family | New information used | Expected early signal | Tension effect | R5 category | Main risk | Source | Kept / killed |
|---|---|---|---|---|---|---|---|---|
| **P1** Load-Law Residual | (i) load-conditioned one-sided residual | E3 power law as a prefix-causal residual | vibration high for the current at n = 4 | partly dissolves; misses hard positives | Mfg-knowledge | immunity claim is a threshold-direction change (CR-02) | ideator P | **KILLED** — duplicate of F2 with a stronger claim and weaker statistics; transferable parts merged into F2 |
| **F2** One-Sided Load-Conditioned Residual | (i) same | E3 + robust z-normalization + pre-installed two-sided and pinned-ratio rivals | same | same | Mfg-knowledge | CR-01, CR-02, CR-03 | ideator F | **KEPT → C slot candidate** |
| **P2** Cross-Channel Coherence (C4) | (ii) scale-invariant prefix shape | E4 as a gain-invariant 3-pair cosine | AI0–AI1 co-movement breaks | would dissolve | Mfg-knowledge + uncertainty | cause of E4 unknown (H2); n_eff ≈ 21 (CR-07); must be reported with and without (CR-08) | ideator P | **KEPT → feature pool, not a differentiator** |
| **F1** Shape-Only Prefix | (ii) same family | per-channel prefix direction on S² | waveform shape differs | attacks both sides | Mfg-knowledge + ensemble | discriminative premise unsupported (CR-06); blind to E4 by construction | ideator F | **KILLED** — same family as P2 without P2's verified anchor |
| **P3** Resonator Recurrence Residual | (iii) AI2 predictability residual | E5 turned into a 2-term recurrence usable at n = 3 | current stops being predictable | partly dissolves, earliest of all | Mfg-knowledge + uncertainty | abnormal side = 5/13 bursts (CR-10); may reduce to mean abs. first difference | ideator P | **KEPT → feature pool** |
| **P4** Budget-Spending Boundary (BSB) | (iv) multi-look decision policy | §E3's policy-level budget as a spendable resource | detections at n = 2–3 | dissolves the accounting only | Uncertainty + calibration | 1-burst budget cannot be subdivided (CR-05) | ideator P | **KEPT → scoped to R4 + the 5% operating point** |
| **F3** Wealth Alarm (e-process) | (iv) same family | e-values / Ville's inequality over prefix looks | same | same | Uncertainty | **arithmetically cannot cross** at α = 0.0083 with two looks (CR-04); calibration pool would be in-sample | ideator F | **KILLED** — arithmetic blocker; dominated by P4 |
| **F4** Regime Notice, Not Alarm | (v) selective prediction / support gate | E7 (42.0% of `R_LOW` below the training 5th percentile) as an out-of-support condition | "new operating point" ≠ "wrong behaviour" | dissolves on the `R_LOW` axis without latency | Uncertainty + ensemble | τ, k cannot be tuned on any legal block (CR-11); premise H1 unmeasured | ideator F | **KEPT → scoped to R3 + R4** |

**Four mechanism families from eight cards, plus F4's fifth.** §K6 permits one headline plus at most two
supporting differentiators, so at most three may ever be claimed.

---

## 4b. Converge

**Weights, copied from `rules/CREATIVITY.md` §K11 before any scoring** (and not changed afterwards):
Rubric leverage **25** · Evidence grounding **20** · Tension resolution **15** · Falsifiability and ablation
**15** · Feasibility before freeze **15** · Explain-it **10**. Weighted total = Σ (score/5 × weight).

**Kill criteria applied first** (any one drops the idea): no two-sentence pitch; no exact insertion point;
gain explainable by threshold tuning; the date/acquisition rival cannot even be discussed; cannot finish
before 2026-10-02; needs data we do not have. Lead and critic scored independently; the critic never saw the
lead's table (`research/ideation/` cards only).

| Idea | Rubric 25 | Evidence 20 | Tension 15 | Falsif. 15 | Feas. 15 | Explain 10 | **Total (lead)** | **Total (critic)** |
|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| F2 One-Sided Residual | 4 | 5 | 4 | 5 | 5 | 5 | **92** | **82** |
| P1 Load-Law Residual | 4 | 5 | 3 | 5 | 5 | 5 | **89** | **KILL** |
| P2 C4 | 4 | 3 | 5 | 5 | 5 | 5 | **87** | **84** |
| F4 Regime Notice | 5 | 4 | 4 | 5 | 2 | 4 | **82** | **84** |
| P3 R3R | 4 | 3 | 3 | 5 | 4 | 4 | **76** | **79** |
| P4 BSB | 3 | 4 | 3 | 5 | 4 | 4 | **75** | **83** |
| F1 Shape-Only | 3 | 2 | 3 | 4 | 4 | 4 | **64** | **71** |
| F3 Wealth Alarm | 3 | 3 | 4 | 4 | 2 | 3 | **63** | **KILL** |

*(Lead scores are the 0–5 column shown; the critic's own 0–5 breakdown is in its review, reproduced in §10.)*

### Where lead and critic disagreed, and who was right

| Disagreement | Lead | Critic | Resolution |
|---|---|---|---|
| **P1 vs F2** | scored both highly, kept both | killed P1 as a duplicate with an overclaim | **Critic right.** They are one mechanism, one observation, the same −0.4877 arithmetic, the same insertion point. Counting both would have been a §K6 violation. P1 killed, its transferable parts merged into F2 |
| **F3 feasibility** | 2/5 ("tight") | KILL — the policy **cannot cross** 1/α with two looks (e² = 118.3 < 120.48) even with the pooled pool | **Critic right, and the lead did not check the arithmetic.** Recorded as a lesson candidate: a feasibility score is not a substitute for doing the sum |
| **P4 rubric leverage** | 3 | 4 | **Lead right on the narrow point** (§E7: the same detector under two policies is not a second model for R2b — CR-09), but the critic's higher score reflects R4 value, which the lead under-weighted. Net: P4 scoped to R4 + the 5% point |
| **F4 feasibility** | 2 | 3 | **Lead right.** F4 depends on other cards' per-channel detectors existing, and its τ/k cannot be tuned on any legal block (CR-11). Scoped down |
| **P2 tension** | 5 | 4 | **Critic right.** Exact gain-invariance is real, but a mechanism that must be reported "with and without" in case it is a wiring artifact cannot dissolve anything at headline level |
| **−0.4877 arithmetic** | accepted the cards' figure | recomputed independently, agrees to 4 d.p., and adds that the sign is robust to any slope < 2.578 | **Both agree; the critic strengthened it.** But the number is a median-vs-median shift in unnormalized ln units, and the budget is decided by the tail (CR-01) |

### Three approaches with trade-offs, and the recommendation

- **Approach 1 — Secure R2 first, one C candidate, everything else measured not claimed.** A + B + a
  supervised third arm running by G3 with a Run-All notebook; F2 as the C *candidate* with CR-02's rival
  mandatory; C4, R3R computed in a cheap pilot battery and offered as features; F4 and P4 scoped to R3/R4.
  *Trade-off:* the R5 headline is not fixed until G4. *That is what §K1 requires.*
- **Approach 2 — Commit to F2 as the one-spoon now** and build the whole pipeline around the load law.
  *Trade-off:* it caps the R2 headline at 85.7% or 81.0% by design (CR-03), it is committed before any
  failure is measured, and if the law dies at n = 4 (a live possibility — E3 is a whole-burst relation) two
  days of the four are gone.
- **Approach 3 — Commit to F4 as the one-spoon** for maximum rubric breadth. *Trade-off:* its premise (that
  the budget is being burned on `R_LOW`) is `[TRANSMITTED]` only (H1), and its own parameters cannot be
  tuned on any legal block (CR-11).

**Recommendation: Approach 1.** It is the only one consistent with §K1 and with the team strategy in
`CLAUDE.md` §1 ("take a strong existing model, **measure its own failure**, insert one data-rooted module").
The team decides at the gate.

---

## 4c. Refine (the C **candidate**, not yet the one-spoon)

**C candidate: one-sided load-conditioned residual** (F2, with P1's prefix-causal fit, slope-pinned and
plain-ratio simplification cascade, and index-only rival merged in).

**Two-sentence pitch.** "Existing amplitude detectors struggle because the one sustained normal operating
change in this recording drops all three channels together (`R_LOW`: RMS AI0 0.0377 vs 0.0733, RMS AI2 86.0
vs 111.3), so any amplitude threshold tight enough to be early is also tight enough to fire across 88
consecutive normal bursts. We insert a one-sided upper residual from the measured healthy power law (slope
0.687, r 0.619 over 599 bursts) between canonicalization and the scoring head, which works because `R_LOW`'s
residual is −0.4877 ln units — on the quiet side, where an upper-tail test cannot see it — shown by OFF/ON at
the matched 1/120 budget against a one-sided upper threshold on plain RMS AI0."

**Shape check (§K5).** Our one-question counterpart: *"Should a detector read how loud the machine is, or how
loud it is **for the load it is under**?"*

**Conclusion-first.** Target table: arms {plain RMS one-sided · two-sided |z| · pinned-ratio · fitted
one-sided} × {n = 3,4,5,10} × 3 folds, each with pooled k/21, F1 with TP/FP/FN (unit = burst), test normal
alarms split `R_LOW` (88) / non-`R_LOW` (39), Brier and a binned reliability table. Hoped-for conclusion
sentence: *"Conditioning vibration on current, and testing only the upper side, removed the low-amplitude
regime's false alarms at the same measured budget while keeping pooled recall — and a one-sided threshold on
raw amplitude alone did not."* If the last clause fails, there is no differentiator here, only a threshold
direction, and we report that as a negative result.

**Rival-explanation matrix.**

| Rival class | Concretely | Discriminating check |
|---|---|---|
| **Date / acquisition (first)** | The law's absence in the abnormal file could be a gain, coupling or clamp-placement change on 2022-07-17; r = −0.151 over 21 bursts is "not estimable", not "absent" | Refit the law on normal bursts 0–175, 176–351, 472–598 and on the 88 `R_LOW` bursts alone. If the slope is unstable **within the normal day**, absence is evidence of nothing. Plus a mandatory **index-only rival detector** (input = position within its own recording); if it matches, the residual has no physical content. Supporting argument the other way: E2 — the 4.9 s / 50-sample trigger cap is identical in both files, so the trigger configuration did not change |
| **Simpler feature / threshold direction** | `R_LOW` is 1.95× *quieter*, so **any** one-sided upper rule on plain RMS AI0 is already blind to it (CR-02) | **Mandatory arm:** one-sided upper threshold on `ln RMS₄(AI0)`, same folds, same budget. The C candidate must beat *that*, not the two-sided baseline |
| **Contaminated conditioner** | Current is a load proxy, not observed load; if the fault moves current, the residual is not load-normalized. E8's monotone current drift (−142 … +272) is consistent with contamination | Report residuals by abnormal burst index and by block A/B/C |
| **Operating condition** | `LOAD_A`/`LOAD_B` alternate burst-to-burst (289/310) and sit inside the conditioner | Report residual distributions by `LOAD_A`/`LOAD_B` and inside/outside the legal proxy regime, with exposure |
| **Short-sample statistics** | 4-sample RMS of a channel with a ≈16.6-sample apparent period is phase-biased; a whole-burst r = 0.619 may not survive | Bootstrap CI for the slope at each n ∈ {2…10}; replace RMS₄ with mean-absolute-value and with range |
| **Chance** | One abnormal recording, 21 bursts, 7 per fold | Report k/21 pooled plus all three folds; no generalization claim |

**Riskiest assumption and ≤1-day pilot.** *Riskiest: that a relation established on whole-burst RMS over 599
bursts survives when both sides are computed from 4 samples.* Pilot = **EXP-002** (§9), ≤1 h CPU, no model
trained. Pre-committed decision rule, written before running: proceed only if at n = 4 the training-block
slope's bootstrap CI excludes 0 **and** ≥70% of legal-proxy-regime bursts have negative z₀ **and** the
shift-to-spread ratio |Δmedian| / s₀ ≥ 1.0. Otherwise the C slot reverts to the feature pool and Pass #2
re-opens it against the measured failure map.

**Novelty search log (§K13).** None yet, and **no novelty wording is planned for G2.** Load-normalized
residual monitoring and "normal behaviour models" are standard condition-monitoring practice. If any
"we did not find …" wording is wanted at G5, a dated log is written first.

**Three strongest objections and responses.**
1. *"This is a threshold direction, not a differentiator."* Largely fair, and it is why CR-02's plain
   one-sided RMS arm is mandatory and appears in the R2 table from the start. If the C candidate does not
   beat it, we report a negative result and keep the simpler rule.
2. *"It caps recall below the frozen ceiling."* True and stated before running: if it misses ids 3, 19, 20
   the pooled ceiling is 18/21 = 85.7% against the attainable 95.2%. Consequence: it is a **candidate**, and
   it can only become the final model if the measured F1/latency/false-alarm trade at G5 justifies the cap.
3. *"The abnormal-side evidence is 21 bursts."* Yes. The claim is therefore about the *normal* side — that a
   stable relation exists and that the normal operating change deviates from it downward — which rests on
   599 and 88 bursts respectively. The abnormal side is reported as k/21 with no generalization.

---

## 5. Candidates

All three arms use the same canonicalization, the same prefix-causal features, the same splits, the same
3-fold abnormal rotation and the same policy-level budget (§6), so the R2 table is a fair comparison (§E6).

**Shared feature vector `v_n`** (prefix-causal, canonicalized): per channel ∈ {AI0, AI1, AI2}, the 5 scalars
{mean, sd, min, max, mean |first difference|} over samples 1…n → **15 features**. Defined for n ≥ 2. No
whole-burst statistic, no final length, no gap, no timestamp, no index (§D2, §D6).

- **A — simple baseline (deterministic, one feature, one threshold).**
  **One-sided upper-tail rule on `ln RMS₄(AI0)`** of the canonicalized prefix; threshold = the most sensitive
  value keeping the full sequential policy within the budget on the 120 validation normal bursts; probability
  = Platt on the single score, fitted on the fold's selection block.
  *Why this baseline:* it is genuinely simple, it is the §K10 rival that could explain any later `R_LOW`
  gain, and putting it in the table from the start is what makes the C candidate's claim testable (CR-02).
  Its expected failure is explicit: it should miss ids 3, 19, 20.
- **B — strong existing family, reproduced unchanged first.**
  **Normal-only multivariate novelty: Mahalanobis distance on standardized `v₄`**, mean and covariance fitted
  on the fold's accepted-normal training bursts only, with **`MinCovDet` (robust covariance)** as the second
  configuration; Platt-calibrated on the fold's selection block.
  *Why B is not a boosted tree:* (1) 21 positives total, 7 per fold, and the label is collinear with the date
  (E12) — a supervised strong learner risks becoming a 2022-07-17 classifier; a normal-only fit never sees an
  abnormal burst. (2) `R_LOW` is entirely in test and 42.0% of it lies below the training 5th percentile
  (E7); a tree cannot extrapolate there, so its failure would be arbitrary rather than informative, while a
  distance extrapolates monotonically and fails **predictably**. (3) That predictable failure — an isotropic
  two-sided distance with no load conditioning alarming on a low-amplitude regime — is exactly what G4's
  failure map needs to measure. Choosing a B whose weakness is already understood is the team strategy
  stated literally (`CLAUDE.md` §1). (4) Deterministic, seconds per fold, Run-All friendly.
- **Third R2 arm (not B) — supervised probability.**
  **Logistic regression, `class_weight='balanced'`, on standardized `v₄`**, `predict_proba`. Gives R2 a
  native-probability supervised row, supplies the supervised vs normal-only contrast that the date confound
  makes interesting, and is the natural home for the R5 *imbalance learning* supporting claim (class
  weighting **plus** the probability correction for the weighting, §K6). A `HistGradientBoosting` arm on the
  same features may be added as a clearly-caveated fourth row; **never** as B.
- **C — one-spoon slot, `[HYPOTHESIS]`, NOT selected at this pass (§K1).**
  *Candidate:* the one-sided load-conditioned residual of §4c. *Insertion point:* one scalar
  `z₀ = (ln RMS_n(AI0) − a₀ − b₀ ln RMS_n(AI2)) / s₀`, rectified as `max(0, z₀)`, appended to `v_n` after
  canonicalization and before standardization, with (a₀, b₀, s₀) robust-fitted per fold on the **accepted-
  normal training bursts only, at each n separately**. *§K5 conditions:* (1) rooted in E3, an observation of
  this dataset; (2) a module at an exact insertion point in A/B; (3) contribution measured by OFF/ON at the
  matched budget. *Parameters:* 6 global (a, b, s per channel pair × 2) fitted on 352 bursts, **0 estimated
  from the burst's 4 samples**. *R5 category:* manufacturing-knowledge integration.
  **The slot is decided at G4 against B's measured failure map, not here.**
- **Feature pool (measured in the pilot battery, offered to A/B/C as features, not claimed as
  differentiators):** `C4` = 3-pair differenced cosine between AI0 and AI1 (P2); `R3R` = scale-normalized
  2-term recurrence residual on AI2 and its stripped rivals — pinned AR(2) at a = 1.858, b = −1, AR(1) at
  r1 = 0.903, and normalized mean |first difference| (P3). A feature earns a place in `v_n` only if the
  pilot shows it separating on **training/validation** data.
- **Supporting differentiator candidates (at most two ever claimed, §K6):** F4's *regime notice ≠ alarm*
  decomposition and per-channel attribution, scoped to **R3 + R4**, with its cheap rival (a plain
  low-amplitude mask) run first; and P4's two-level alarm ladder at the **6/120 = 5%** operating point,
  scoped to **R4**, conditional on its pilot step showing ≥2 abnormal bursts detectable at n = 2–3 but not
  at n = 4.
- **Simple alternative explanation for C's expected gain:** a one-sided upper threshold on plain
  `ln RMS₄(AI0)` — which is candidate **A**. This is deliberate: the rival is the baseline.
- **Fusion decision: DO NOT FUSE at G2.** §K8 requires a complementarity check (error-overlap 2×2 and the
  oracle bound) on selection blocks before any ensemble, and no model has run. Revisit at G4 with EXP-004's
  error sets in hand.

---

## 6. Protocol used (`rules/EVALUATION.md`, FROZEN 2026-09-28)

- **Canonicalization first, always:** `AI0, AI1 := round(x,4)`; `AI2 := round(x/1.1920928955)×1.1920928955`
  (`rules/DATA.md` §D2.1). Raw values and grid/modulus residuals are a forbidden input class.
- **Decision prefix n = 4 (0.3 s)**; reported n ∈ {3, 4, 5, 10}; sweep 2…10 as sensitivity.
- **Splits:** normal train 0–351 / validation 352–471 / test 472–598 (352/120/127); abnormal 3-fold rotation
  over A = 0–6, B = 7–13, C = 14–20 → every detector fitted 3 times; headline pooled k/21 plus per-fold.
- **Budget:** ≤1 alarming validation normal burst out of 120 = 0.83%, under the **full sequential policy**;
  secondary operating point 6/120 = 5%. Resolution 1/120 printed with every threshold.
- **F1 unit:** burst, at the primary decision prefix, on the test blocks; TP/FP/FN/TN, precision, recall and
  the class ratio reported; undefined/abstained bursts count as "no alarm" and stay in the denominator.
- **Probability plan (§E5):** target = P(burst belongs to the abnormal recording | first n samples).
  Supervised → `predict_proba`; normal-only → Platt on the score, fitted on the fold's selection block (no
  isotonic). Brier + reliability table with bin counts and the calibration prevalence; field prevalence
  stated as unknown. **Pre-declared now, before any table is seen:** bin edges at
  [0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]; if any bin holds fewer than 5 bursts the output is labelled
  **"uncalibrated estimated probability"** per §E5 rather than presented as calibrated.
- **Imbalance handling:** `class_weight='balanced'` on the supervised arm only, with the probability
  correction for the weighting reported; normal-only arms need none.
- **Seeds:** A, B and the C candidate as specified are **deterministic**; the proposal declares this rather
  than reporting three identical seeds, which would trip §E9 (CR-13). Seed spread is reported only for a
  stochastic component if one is introduced (e.g. a `HistGradientBoosting` arm), and determinism is verified
  by one rerun.
- **Two protocol items this proposal asks the team to settle (§11):** the legal selection slice for
  `R_LOW` behaviour (CR-12) and whether the 95.2% ceiling binds the decision prefix or the policy (CR-14).

---

## 7. Ablation and counter-tests

OFF/ON at matched budget, matched folds, matched features, per §E10.

| Arm | Purpose |
|---|---|
| **A** one-sided upper `ln RMS₄(AI0)` | baseline **and** the §K10 rival for every `R_LOW` claim |
| **B** Mahalanobis on `v₄` (+ `MinCovDet`) | backbone, reproduced unchanged first |
| **B + supervised LR** | R2 second/third model, supervised vs normal-only contrast |
| **C-OFF-0** raw prefix RMS into the head | no conditioning |
| **C-OFF-1** two-sided \|z₀\| | isolates the **sidedness** decision |
| **C-OFF-2** pinned ratio `ln RMS(AI0) − ln RMS(AI2)` | isolates whether the *fitted* exponent matters |
| **C-ON** fitted one-sided `max(0, z₀)` | the candidate |
| **Index-only rival** input = burst position within its own recording | if it matches any arm, that arm reads time, not physics |
| **Within-day control** relabel normal 0–299 vs 300–598 and rerun the whole policy | the date/acquisition counter-test; any arm that "detects" this contrast is reading drift |
| **Non-target counter-test** vibration-only perturbation with current held | a load-conditioned module must **not** help where it should not |
| **Absorption test** | not applicable at G2 — no adaptive component is proposed. Required if any EWMA/adaptive baseline enters at Pass #2 |

**Synthetic data:** none requested. `rules/SYNTHETIC.md` §S0 forbids it before a baseline failure map exists.

---

## 8. Rubric map

| Piece | R-row | Report section |
|---|---|---|
| Data contract v1, split manifest, canonicalization rule | R1 (15) | Ch. 1 Data understanding |
| A, B, supervised LR — same protocol, F1 with counts, probability + Brier + reliability | **R2 (40)** | Ch. 2 Model development and comparison |
| Final-model rationale incl. latency and normal-change alarms | R2c | Ch. 2.4 |
| Per-channel influence, `LOAD_A`/`LOAD_B` and regime slices with exposure, FN/FP concentration | R3 (15) | Ch. 3 Influencing factors and error analysis |
| Alarm ladder (P4 at 5%), regime notice vs alarm, per-channel inspection pointer (F4) | R4 (10) | Ch. 4 Field use |
| Headline differentiator (decided at G4) + imbalance learning + probability calibration | R5 (10) | Ch. 5 Differentiation |
| Run-All notebook, `environment.yml`, configs, determinism statement | R6 (10) | Ch. 6 Reproducibility + README |
| Early detection and normal-change false alarms as first-class metrics | T1 | Ch. 2.4, Ch. 3 |

---

## 9. Experiments

CPU only. ESSENTIAL = needed for a rubric row or the final claim. Nothing OPTIONAL starts while an R2 row is
OPEN (§K12).

| ID | Purpose | Class | CPU | Target | Success / rejection criterion |
|---|---|---|---|---|---|
| **EXP-001** | Build the shared feature pipeline: canonicalize → bursts → `v_n` for n = 2…10, joined to `split_manifest_v1.csv`; verify the leakage probes read ~100% for both files at stage `canonicalized`; **define and freeze the legal proxy regime** (CR-12) = the lowest-median-RMS-AI0 contiguous run of ≥20 bursts inside 0–471 | ESSENTIAL | < 5 min | 09-28 | **Reject if** a probe deviates from ~100%, or any feature is computable from data outside samples 1…n |
| **EXP-002** | C-candidate pilot (§4c riskiest assumption): slope and bootstrap CI at n = 2…10 on train only; z₀ distribution inside/outside the legal proxy regime with the fraction negative, |Δmedian|/s₀, and max z₀; the three within-normal-day slope refits; z₀ for abnormal ids 3, 19, 20 | ESSENTIAL | ≤ 1 h | 09-28 | **Proceed only if** CI excludes 0 at n = 4 **and** ≥70% of proxy-regime bursts have z₀ < 0 **and** \|Δmedian\|/s₀ ≥ 1.0. Otherwise C reverts to the feature pool |
| **EXP-003** | **A and B under the full protocol** — 3 folds × n ∈ {3,4,5,10}, thresholds at 1/120 and 6/120, F1 with counts, Brier, reliability, latency distribution; plus the supervised LR arm | **ESSENTIAL (R2b)** | < 15 min | 09-29 | **Reject if** any arm's measured validation policy alarm rate exceeds its budget, or if §E9 fires (0%, 100%, zero alarms, identical values) without an explanation |
| **EXP-004** | **Failure readout of B** on the legal proxy regime and on validation: alarms with exposure, per `LOAD_A`/`LOAD_B`, per prefix — the first `[VERIFIED]` replacement for H1 | **ESSENTIAL** | < 5 min | 09-29 | Descriptive; it cannot fail, but it decides whether four of the idea cards still have a premise |
| **EXP-005** | **Run-All notebook skeleton** regenerating EXP-003's tables end-to-end from `data/raw/` in one pass, plus `environment.yml` and a determinism rerun | **ESSENTIAL (R6, safety net)** | < 20 min | 09-29 | **Reject if** a clean-kernel Run All does not reproduce the tables bit-for-bit |
| **EXP-006** | Feature-pool battery: `C4` and `R3R` and their stripped rivals at n = 2…10 on train/validation only; P3's length-matched subsampling null for the periodogram claim (CR-10); per-burst AI0–AI1 correlation distribution and the count of negative normal bursts (CR-07) | RECOMMENDED | ≤ 3 h | 09-30 | A feature enters `v_n` only if it separates on train/validation; the periodogram claim is retired if the abnormal values fall inside the null band |
| **EXP-007** | P4 pilot step (b): how many abnormal bursts are detectable at n = 2–3 but not n = 4, at **both** operating points; leave-one-out boundary stability over the 120 validation bursts | RECOMMENDED | ≤ 2 h | 09-30 | Keep the spending function only if ≥2 such bursts exist at 1/120; otherwise keep the two-level ladder for R4 only |
| **EXP-008** | F4 cheap-rival check: plain low-amplitude mask vs the conformal support gate, both tuned on the legal proxy slice only | OPTIONAL | ≤ 4 h | 10-01 | If the mask matches the gate, report the mask |

**Test-slice read budget (CR-12):** the `R_LOW` test slice (normal bursts 472–559) is read **once per arm, at
G5, as a one-shot**. All selection, tuning and card comparison uses the legal proxy regime defined in
EXP-001. No experiment above reads it.

---

## 10. Critique response (`/critique`, critic review of the card set, 2026-09-28)

The critic scored the cards independently and raised CR-01 … CR-14. Full review reproduced in the gate
package. Responses:

| ID | Verdict | Premise it breaks (or "limitation only") | Change |
|---|---|---|---|
| CR-01 | **ACCEPT** | The −0.4877 shift is a median-vs-median quantity in unnormalized ln units; the budget is decided by the tail of 88 bursts | EXP-002 must report \|Δmedian\|/s₀, the count of proxy-regime bursts with z₀ > 0, and the max z₀. The pre-committed rule now includes \|Δmedian\|/s₀ ≥ 1.0. "Cannot alarm at any threshold" wording is struck from the proposal |
| CR-02 | **ACCEPT (blocker cleared)** | `R_LOW` is 1.95× *quieter*, so any one-sided upper rule on plain RMS AI0 is already blind to it — the conditioning may contribute nothing | The one-sided upper `ln RMS₄(AI0)` rule is promoted to **candidate A**, so the rival is in the R2 table from the start and the C candidate must beat it |
| CR-03 | **ACCEPT** | A one-sided residual likely misses ids 3, 19, 20 → pooled ceiling 18/21 = 85.7% (or 81.0%) vs the attainable 95.2% | Written into §4c objection 2 and into the C card before it runs. EXP-002 reports z₀ for ids 3, 19, 20. Whether the length-3 burst is among them is resolved in EXP-001 |
| CR-04 | **ACCEPT** | e² = 118.3 < 1/α = 120.48 — the e-process cannot cross with two looks; and pooling training bursts into the conformal set makes p-values anticonservative | **F3 killed.** Recorded in the registry with the arithmetic so it is not revived unexamined |
| CR-05 | **ACCEPT** | Per-look allocations of a 1-burst budget are 0.004–0.68 bursts, all below the 1-burst resolution, so no ρ is distinguishable | P4 scoped to R4 + the 6/120 operating point; EXP-007 runs its own pilot step (b) at both points before anything is claimed |
| CR-06 | **ACCEPT** | F1's cited facts establish that amplitude fails, not that direction discriminates; and it is blind to E4 by construction | **F1 killed**; the scale-invariant family's representative is C4, demoted to the feature pool |
| CR-07 | **ACCEPT** | Samples within a burst are dependent (AI2 r1 = 0.903), so E4's effective n is nearer 21 than 600 | EXP-006 reports the per-burst AI0–AI1 correlation distribution and the count of negative normal bursts, with §E9 applied if that count is exactly 0 |
| CR-08 | **ACCEPT** | A differentiator that must be reported "with and without" in case it is a wiring artifact cannot be the one-spoon | C4 demoted to the feature pool; H2 carried into the limitations |
| CR-09 | **ACCEPT** | §E7: one row = one detector; the same detector under two policies is not a second model for R2b | The R2 table gains separate **detector** and **policy** columns, and contains ≥2 distinct detectors (A, B, supervised LR) independently of any policy work |
| CR-10 | **ACCEPT** | The "no 0.6 Hz peak" fact rests on 5 bursts; r1 = 0.460 on 13 | EXP-006 runs the length-matched subsampling null **first**, and reports the plain first-difference arm alongside. R3R stays in the feature pool until it passes |
| CR-11 | **ACCEPT** | Validation (352–471) contains **zero** `R_LOW` bursts, so τ and k cannot be tuned or verified on any legal block | EXP-001 defines a legal proxy regime inside 0–471; F4 is scoped to R3/R4 and any `R_LOW` number for it is a one-shot |
| CR-12 | **ACCEPT (blocker cleared)** | Six of eight cards stated their success criterion on a slice that lives in the **test** split — test reuse under §E3/§E6 | Legal proxy regime defined in EXP-001 and used for **all** selection; the `R_LOW` test slice is read once per arm at G5. Stated in §9 |
| CR-13 | **ACCEPT** | A, B and C as specified are deterministic; three identical seeds would trip §E9 | §6 now declares determinism explicitly and verifies it by one rerun; seed spread is reported only for a stochastic arm |
| CR-14 | **PARTIAL — team question** | §E3 lets the policy alarm at n = 3, which would reach the length-3 burst, but §E1/`STATE.md` freeze the ceiling at 20/21 = 95.2% | Not reinterpreted here. §11 asks the team. **Interim conservative rule:** the headline stays the n = 4 decision-prefix reading with the 95.2% ceiling; any policy-level 21/21 figure is reported separately and clearly labelled |
| Critic §5 | **ACCEPT (blocker cleared)** | No card proposed a model; the 40-point row had no candidate and the targeted failure was inferred, not measured | §5 now names and justifies A, B and the supervised arm; EXP-004 measures B's `R_LOW`-proxy failure and replaces `[TRANSMITTED]` H1 |
| Critic §7 | **ACCEPT** | — | A, B and the third arm adopted as the critic proposed; the reliability bin edges and the <5-per-bin labelling rule are pre-declared in §6 |

**Nothing rejected.** One item (CR-14) is escalated to the team rather than decided.

---

## 11. Revision delta and reversal

- **Changed from the previous version:** first version.
- **Two questions for the team at this gate:**
  1. **CR-14:** does the frozen "maximum attainable recall 20/21 = 95.2%" bind the **decision prefix** (n = 4)
     or the **full sequential policy** (which §E3 allows to alarm at n = 3, reaching the length-3 burst and a
     21/21 ceiling)? The interim conservative rule above is in force until the team answers; a change to the
     frozen row needs a gate decision (§E0).
  2. **§K9:** does the team want any prior example (`research/HYPOTHESES.md` §B) added to the registry as an
     ordinary candidate? Default is no.
- **The one result that would reverse this design:** if EXP-004 shows model B does **not** concentrate its
  false alarms in the low-amplitude proxy regime, then the premise shared by the C candidate, F4 and much of
  the card set is false. In that case Pass #2 re-opens from B's actual measured failure, and the C slot is
  vacated rather than filled.
