# G2 Holdout-Consumption Audit — forensic review of historical design feedback

**Review target:** the G2 design pass as frozen at commit `f8d2a59`, and everything downstream of it that
cites G2 evidence. Repository `/home/claude/kampchae0`, branch `kampye`, HEAD `82f5614`.
**Auditor scope:** *not* code-level leakage (already cleared by `G3_audit.md` / `G3_reaudit.md`). This audit
asks one question only: **were model outcomes computed on the nominal test / report blocks read by a
researcher and did those readings change design decisions?**
**Answer, in one line:** **yes — repeatedly, openly documented, and never previously audited as such.**

The two things below must not be collapsed:

| | Status |
|---|---|
| **Code-level test fitting** — a scaler, threshold, feature, or model parameter numerically fitted on bursts 472–598 | **No evidence of any.** Every threshold in every artifact is fitted on normal validation 352–471. `G3_audit.md`, `G3_reaudit.md` and my own read of `src/kamp/` agree. |
| **Historical design-feedback consumption** — a human reading model outcomes on 472–598 (and on all 21 abnormal report bursts) and changing the design because of them | **CONFIRMED, at least five times.** This is what the rest of this document is about. |

---

## 1. Chronology reconstructed from repository evidence

| # | Date / commit | Who read what | Splits / burst IDs read | Raw-descriptive or **model outcome**? | What it changed |
|---|---|---|---|---|---|
| C1 | 09-28 00:51 `ca9f8ce` | `data-engineer` G1 audit | all 599 normal + 21 abnormal, incl. 472–598 | **raw/descriptive only** (RMS medians, percentiles, burst lengths, gap table, leakage probe). No model exists in the tree: `git ls-tree b08fab1 -- src` = `data_audit.py`, `data_relations.py`, `data_audit_figs.py` | Split boundary placed at burst **472** = the R_LOW regime edge; abnormal 3-fold blocks; prefix recommendation |
| C2 | 09-28 01:32 `b08fab1` | team G1 gate | — | — | §E1–§E5 FROZEN. Commit message: *"No model has run."* |
| C3 | 09-28 ~02–04 (pre-`f8d2a59`) | two blind `ideator` agents | brief only | descriptive facts about R_LOW restated from the contract | 8 idea cards; 4 of 8 rest on the premise that detectors burn their budget on R_LOW |
| C4 | 09-28 ~04 (pre-`f8d2a59`) | **`critic`, reviewing `PIPELINE_v1.md`** | **normal train 0–351 (fit), validation 352–471 (threshold), TEST 472–598 split as R_LOW 0/86 and non-R_LOW 0/39, and all 21 abnormal bursts** | **MODEL OUTCOMES.** False-alarm counts, alarm budgets swept to 48%, per-block median/max scores, TP count 13/21, per-burst miss IDs | **The single most consequential event in the project.** See §2, Events 1–4 |
| C5 | 09-28 04:39 `f8d2a59` | lead, writing `PIPELINE_v2.md` | C4's outputs | — | C slot **vacated**; EXP-004 **moved to front**; EXP-002 made conditional; **TS arm created**; **B2 added, GB promoted**; B's justification (3) retracted; E3a/E13 added to §1; "legal proxy regime" demoted to "not a proxy"; load-law anchor changed 0.687 → 0.483; Pass #2 direction pre-set to "B's misses" |
| C6 | 09-28 06:19 `3aaeb3b` | EXP-004, EXP-003, EXP-005 | 472–598 + all 21 abnormal, under the frozen protocol | **model outcomes** | Second scoring of the test block. EXP-004 is explicitly written as a **confirmation of C4** (`EXP-004/README.md:238` "E13 is reproduced under the frozen protocol, and strengthened") |
| C7 | 09-28 ~06 | `critic`, writing `G3_audit.md` | 472–598, own re-runs | **model outcomes** (GR-05: *"when I ran it, B reaches F1 = 1.0000 at n = 7–8"*) | Forced GR-01/05/06 artifacts; GR-02 forced the threshold amendment |
| C8 | 09-28 18:14 `fcbc667` | lead, G3 REVISE | 472–598 re-scored under a **new** threshold rule; sensitivity split B test 520–598; channel-removal variants | **model outcomes** | `fit_policy_amended`; B_MCD rises to a tie with B; R2c rewritten. See §2, Event 5 |
| C9 | 09-28 ~18 | `critic`, `G3_reaudit.md` | 472–598, independent recomputation of channel removal under 4 rule/budget combinations | **model outcomes** | RA-01…RA-15; ruled both disagreements for the revision |

**Recoverable prototype code: none.** `git log --all`, `git stash list` (empty), `git fsck --lost-found`
(two dangling commits, both amend-parents of `f8d2a59` and `fcbc667`, no code), the session scratchpads
under `/tmp/claude-0/-home-claude-kampchae0/*` (only G3-era executed notebooks) and the session logs
(`grep -c R_LOW /tmp/claude-code*.log` = 0) contain no C4 artifact. `G2_gate_summary.md:15` states the
reason plainly: the prototype's numbers *"were never written to a CSV."* **The C4 read is therefore
documented but not reproducible.** That is itself a finding: the project's design pivot rests on a
measurement no one can re-run.

---

## 2. The four suspected events (plus one the brief did not name)

### Event 1 — The G2 critic prototype evaluated A/B on the normal nominal test block, including R_LOW and non-R_LOW — **CONFIRMED**

`research/proposals/PIPELINE_v2.md:31` (evidence row E13, written into the proposal's §1 inventory):

> **E13** | Prototype of A (one-sided upper `ln RMS₄(AI0)`) and B (Mahalanobis on `v₄`), single fit on 0–351,
> threshold at 1/120 on validation: **both raise 0 false alarms in `R_LOW` (0/86) and 0 in the rest of test
> (0/39)**; B still raises 0/86 at budgets up to 48%. B's median score: train 12.3, validation 14.9,
> **`R_LOW` 7.0**, R_HIGH-test 11.0; `R_LOW` max 12.9 vs validation max 85.5. Same sign at n = 3, 4, 5, 10.

`research/reviews/G2_gate_summary.md:129-146` §6 confirms the mechanics and the intent:

> While reviewing `PIPELINE_v1.md`, the critic **executed a diagnostic prototype** of candidates A and B. …
> | A and B false alarms in `R_LOW` at a 1/120 threshold | **0 / 86** |
> | B median score: train / validation / `R_LOW` / R_HIGH-test | 12.3 / 14.9 / **7.0** / 11.0 |
> | `R_LOW` max score vs validation max | 12.9 vs 85.5 |

R_LOW = 472–559 and "the rest of test" = 560–598. Together that is **the entire frozen test block
472–598**, scored and read. `0/86` versus the frozen 88 indicates the prototype's own evaluability filter;
EXP-004 later measured 0/88 (`G2_gate_summary.md:252`). The count discrepancy does not affect the verdict.

This is a direct breach of `rules/DATA.md` §D5 line 58 — *"test is touched once for reporting"* — and of
`PIPELINE_v2.md` §7's own budget, which the same document states at line 256:

> no threshold, feature, arm, hyper-parameter or card choice may be made using any statistic computed on
> normal bursts 472–598.

That sentence is 225 lines below E13 in the same file and is falsified by it.

### Event 2 — The observed R_LOW result affected the decision to vacate the C slot and move EXP-004 forward — **CONFIRMED**

Four independent, mutually corroborating records:

- Commit `f8d2a59` message: *"A critic prototype of candidates A and B raises ZERO false alarms in R_LOW
  (0/86) … **Consequently the C one-spoon slot stays EMPTY** (§K1 requires this anyway) **and EXP-004 is
  moved to the front** as the experiment that decides whether it is refilled."*
- `research/DECISIONS.md:79-80` (the G2 gate entry, team-facing): *"**The finding that drove the revision
  `[VERIFIED-critic]`:** a critic prototype of A and B raises **zero false alarms in `R_LOW` (0/86), at
  budgets up to 48%**."*
- `research/proposals/PIPELINE_v2.md:307`, PR-01, verdict **ACCEPT (blocker)**: *"C slot **vacated pending
  EXP-004**; EXP-004 moved to the front; B's justification (3) retracted and rewritten; §3 tension table
  corrected; unconditioned **two-sided** arm added to §7."*
- `research/HYPOTHESES.md:9`: A1 marked **SUSPENDED** — *"its premise … is contradicted by
  `[VERIFIED-critic]` E13"*; line 12 registers A4 (the anti-sensitivity hypothesis) as UNDER TEST, sourced
  to *"critic prototype of `PIPELINE_v1.md`, E13"*.

Note the partial defence in the commit message and in `G2_gate_summary.md:111` — §K1 forbids filling the C
slot at Pass #1 **anyway**. That is true and it matters: the *empty slot* was over-determined. What the
test read actually decided was **(a)** that the front-runner's premise was declared *suspended* rather than
merely untested, **(b)** the experiment ordering (EXP-004 first, EXP-002 conditional), and **(c)** the
arm roster (TS created; B2 added; GB promoted — `PIPELINE_v2.md:307` and PR-10 at line 316, whose stated
premise is *"B's rationale rested on a falsified prediction"*, the falsification being E13). Items (b) and
(c) are ordinary model/experiment selection decisions made from a test-block readout.

### Event 3 — G2 artifacts contained abnormal-side model outcomes such as 13/21 and B miss IDs 3, 5, 8, 18 — **CONFIRMED**

`research/proposals/PIPELINE_v2.md:144`, inside the arm definition for candidate A:

> **A — baseline** … `ln RMS₄(AI0)`; probability by Platt (§6). **Prototype: 13/21 at 0 test FP.** Expected
> to miss ids 3, 19, 20.

`research/proposals/PIPELINE_v2.md:65`:

> it moves the search for B's real failure to where the *misses* are (**B missed ids 3, 5, 8, 18 in the
> prototype**).

Also `PIPELINE_v2.md:347`, `research/DECISIONS.md:91`, and `STATE.md` at `f8d2a59` line 41.

The frozen abnormal protocol (§E2) is a 3-fold rotation in which *"Each abnormal burst is therefore reported
exactly once by a model that never saw it."* A pooled `13/21` with per-burst miss IDs means **all 21
abnormal bursts — every rotation report block — were scored and read outside that rotation**, before any
approved experiment ran. `rules/EVALUATION.md` §E2 permits an all-21 descriptive result only as
`[exploratory]`, *"never as the headline"*; it does not contemplate one being used to order experiments.

### Event 4 — Those outcomes influenced, or were intended to influence, later failure-driven design — **CONFIRMED**

Intent is stated in the design document itself, `research/proposals/PIPELINE_v2.md:346-347`:

> Pass #2 then re-opens from B's actual measured failure — most likely its *misses* (**prototype: ids 3, 5,
> 8, 18**) rather than its false alarms — and the C slot stays vacant.

and repeated as a gate-level commitment at `research/DECISIONS.md:90-91`.

Effect is visible at HEAD. `STATE.md:69`, the live instruction to the next session:

> **C slot stays EMPTY; Pass #2 re-opens from B's misses — ids 3, 8, 18.**

The set narrowed from {3, 5, 8, 18} to {3, 8, 18} when EXP-004 measured it under the policy
(`EXP-004/README.md:242`), but the *direction of Pass #2* — the entire not-yet-run G4 intervention — was
fixed at G2 by a read of abnormal report blocks and is still the standing instruction today.

### Event 5 (not in the brief, found during the audit) — the threshold amendment was designed after the holdout had been read twice, and the test block was then re-scored under it — **CONFIRMED**

`research/DECISIONS.md:124-128` and `G3_revision_response.md:44-52` describe `fit_policy_amended` as
validation-only and as preserving *"test-blind selection"*. The computation is validation-only; the
**decision to change the rule** was not. It was triggered by GR-02, raised after the EXP-003 test tables
existed, and `DECISIONS.md:127` records that *"every affected comparison was re-run under it"* — i.e. the
test block was scored a second time under a policy chosen with the first scoring in hand. The consequence
is a ranking change on the R2 row: `DECISIONS.md:133-135`, *"B's F1 lead at the primary operating point was
an artifact of the degenerate threshold … B_MCD rises 17/21 → 18/21 and ties B at F1 0.9231."*

This does **not** make the amendment wrong — the re-audit ruled correctly that shared-`q` was already
non-compliant with §E3's own wording, and the amendment moves toward the frozen rule rather than away from
it. But the post-amendment table is not a first, independent readout of the test block, and the phrase
*"test-blind selection"* should not be applied to it without that qualifier.

---

## 3. Block classification

Classification is at **project level** (researcher knowledge), not at module level (code). A block can be
`model-held-out` and simultaneously `consumed by design feedback`; where both apply the stronger label wins,
because the stronger label is the one that constrains what may be claimed.

| Block | Burst IDs | n | Classification | Basis |
|---|---|---:|---|---|
| Normal train | 0–351 | 352 | `selection/development` | By design (§E2, §D5). Fits every arm |
| Normal validation | 352–471 | 120 | `selection/development` | By design. Sets every threshold, both rules |
| **Normal test — R_LOW** | **472–559** | **88** | **`retrospective/report data already consumed by design feedback`** | C4 read `0/86`, medians, maxima, 48% sweep (Event 1); outcome changed C-slot status, experiment order and arm roster (Event 2) |
| **Normal test — non-R_LOW** | **560–598** | **39** | **`retrospective/report data already consumed by design feedback`** | C4 read `0/39` and the R_HIGH-test median 11.0 (Event 1); same design consequences |
| **Abnormal, block A** | 0–6 | 7 | **`retrospective/report data already consumed by design feedback`** | Pooled `13/21` and miss IDs 3, 5, 8 span blocks A and B (Event 3) |
| **Abnormal, block B** | 7–13 | 7 | **`retrospective/report data already consumed by design feedback`** | idem (miss id 8) |
| **Abnormal, block C** | 14–20 | 7 | **`retrospective/report data already consumed by design feedback`** | idem (miss id 18; "expected to miss ids 3, 19, 20") |
| Sensitivity split B — test | 520–598 | 79 | **`retrospective/report data already consumed by design feedback`** | Strict subset of the consumed primary test block. RA-05 already flags the overlap; this audit adds that the overlap was **first** consumed at G2, not at G3 |
| Sensitivity split B — validation | 400–519 | 120 | mixed: 400–471 `selection/development`, **472–519 consumed** | Its threshold-fitting block contains primary-test bursts 472–519 (RA-05) |
| Legal low-amplitude run (inside 0–351) | per EXP-001 | 20 | `selection/development` | Declared *not* a proxy for R_LOW (`PIPELINE_v2.md:260-263`) |
| **Any block still `untouched`** | — | **0** | — | **No block in this dataset qualifies as `untouched`.** |

**On the low-amplitude regime specifically.** R_LOW is **acceptable** in exactly one framing: *a
pre-identified operating regime, held out from every model fit, whose descriptive properties were known to
the researcher at G1 and whose model behaviour was read once before the frozen protocol ran.* It is **not
acceptable** to describe R_LOW as blind, unseen-to-the-researcher, or an independent holdout for any design
decision taken after 09-28 04:39.

---

## 4. Is G1 still valid?

**Yes.** I looked for any §E1–§E5 value chosen after seeing model performance and found none.

| Frozen item | Justification on record | Model-driven? |
|---|---|---|
| Burst gap rule `dt > 0.2 s` | `data_contract_v1.md:546` row 1 — segmentation identical for every threshold in 0.11–1.54 s; within-burst `dt` exactly 0.100 s | No — segmentation arithmetic |
| Canonicalization (§D2.1) | row 4 — leakage probe separates the files 100.00% vs 0.18% *before* any model | No — a probe on raw values |
| Normal split 352/120/127 at burst 472 | row 2 + §11.1 — R_LOW regime edge from RMS AI0; §E2 criterion 4 (≥20 bursts per regime per block); 60/20/20 rejected for leaving 7 regime bursts in validation | No — regime geometry |
| Abnormal blocks A/B/C + 3-fold rotation | row 3 — blocks not exchangeable, burst mean current drifts −142 → +272 | No — descriptive drift |
| Primary prefix **n = 4** (team override of n = 5) | row 5 + `DECISIONS.md` G1 entry — evaluable fractions 575/599 and 20/21 vs 570/599 and 18/21 | No, **and explicitly disclaimed**: *"The genuine cost of n = 4 is less signal per decision … whose effect on discriminative power is a model result and **was not known at G1**."* |
| Reported prefixes {3, 4, 5, 10}, common subset len ≥ 10 | rows 6, 7 — evaluable-fraction table | No |
| Alarm budget 1/120 + secondary 6/120 | row 8 — 120 validation bursts → 0.83% resolution | No — arithmetic of the split size |
| Rotation blocks / seeds | rows 3, 9 | No |
| §E5 probability plan | lead, pre-model; bin edges *"pre-declared before any table was seen"* (`G2_gate_summary.md:196`) | No |

Corroborating chronology: at `b08fab1` the entire `src/` tree is `data_audit.py`, `data_relations.py`,
`data_audit_figs.py` — **no scoring code existed**, and the commit message states *"No model has run."*

> **G1 remains valid as a data/protocol contract; the problem begins with later holdout consumption, not
> with burst construction or the frozen data split itself.**

One caveat that is *not* a G1 defect but must be stated once: the val/test boundary at 472 was placed using
a descriptive statistic of the test block's own content (the RMS AI0 regime edge). That is legitimate,
model-blind, regime-aware splitting under §E2 criterion 2 — and it is the reason R_LOW must be called
**pre-identified**, never **unseen**.

---

## 5. Unsupported "blind / untouched / independent holdout" wording still in the repository

**Nine statements the evidence does not support as written**, plus three that need one qualifying word.

| # | file:line | Text | Why it is not supported | Severity |
|---|---|---|---|---|
| W-01 | `research/proposals/PIPELINE_v2.md:256` | "no threshold, feature, **arm**, hyper-parameter or **card choice** may be made using any statistic computed on normal bursts 472–598" | The same document's §1 E13 (line 31) is such a statistic, and PR-01/PR-10 (lines 307, 316) change the arm roster and the card status because of it | **BLOCKER** (self-contradiction in the governing design doc) |
| W-02 | `research/experiments/EXP-004/README.md:50` | "The test block is scored **once** to produce the tables below; the R_LOW breakdown is a **one-shot** readout" | It is the second scoring. Lines 28, 238 and 242 of the same README cite the first one | **MAJOR** |
| W-03 | `research/experiments/EXP-010/README.md:260` | split B "was pre-registered at G1 and **had never been read by any module**" | True of modules, false of researchers: 520–559 was inside C4's `0/86` and 560–598 was C4's `0/39` | **MAJOR** |
| W-04 | `src/kamp/exp010_robustness.py:187` | same claim in the `sensitivity_split_protocol` docstring | idem | **MAJOR** |
| W-05 | `research/DECISIONS.md:126` | the amendment "preserves the G1-frozen split … and **test-blind selection**" | Validation-only in computation; chosen with the first test tables in hand and followed by a re-score (Event 5) | **MAJOR** |
| W-06 | `research/reviews/G3_revision_response.md:50` | "preserves every G1-frozen item — … **test-blind selection**" | idem | **MAJOR** |
| W-07 | `research/experiments/EXP-003b/README.md:76` | "same causal inputs, same **test-blind selection**" | idem | **MAJOR** |
| W-08 | `research/proposals/PIPELINE_v2.md:248` | within-day control: "validation and test **untouched**" | Scope-true for that one control, scope-false for the document; no scope word present | **MINOR** |
| W-09 | `research/experiments/EXP-010/README.md:209` | "Validation (352–471) and test (472–598) are **never read** (guarded and recorded)" | True inside check 3 only; checks 1, 2 and 4 of the same experiment read the test block | **MINOR** |
| Q-01 | `research/ideation/brief_v1.md:149` (and `:105`) | "R_LOW is an **unseen-regime stress test**" | True when written (pre-C4); now needs "model-unseen, as of 2026-09-28 04:39" | qualifier |
| Q-02 | `research/data_contract_v1.md:404-405` | "keeps the regime **cleanly unseen**" / "regime **unseen** until test" | G1-era and model-level; needs the word **model-** | qualifier |
| Q-03 | `research/experiments/EXP-004/README.md:259` | "88 consecutive **unseen-regime** normal bursts" | model-unseen, researcher-seen; needs **model-** | qualifier |

**Explicitly NOT flagged** (correct uses): `G2_gate_summary.md:40,42` and `CLAUDE.md:93`,
`rules/CREATIVITY.md:35` — *blind ideators*, a different and accurate sense; `data_contract_v1.md:395`
"**Blind to models**" — correct at G1 and still correct; every use of "blind" meaning *a detector is
insensitive to a regime* (`PIPELINE_v2.md:95`, `G2_gate_summary.md:105,123,150`). `LESSONS.md:32` and
`rules/CLAIMS.md:48` already state the governing rule — *"'Blind' only for tests frozen before the data was
seen"* — and W-01…W-09 are violations of a rule the project already wrote down.

**Already correctly handled, for the record:** `STATE.md` carries the RA-05 caveat
(*"Sensitivity split B overlaps the primary test block — pre-registered and legal, but never independent
confirmation"*), and `G2_gate_summary.md:3-5, 237-240` separates the frozen G2 record from its retrospective
provenance note. The project's disclosure hygiene is good; its **vocabulary** is what is wrong.

---

## 6. The correct wording, and what it costs

Not *"the experiment is invalid"*. The required sentence is:

> The affected result remains useful as retrospective/development evidence, but it is not a pristine
> independent holdout evaluation for design choices made after that read.

Applied honestly, that means the following have to be restated in the report:

- **B's EXP-003/EXP-003b R2 row** is a valid, fairly-run comparison of seven arms under one protocol. It is
  **not** an independent holdout confirmation of a backbone chosen *before* the test block was read — B's
  selection in `PIPELINE_v1.md:246-256` predates C4 and rests on data-contract grounds (21 positives,
  date-collinear label, monotone extrapolation), which is genuinely clean. But **the R2 roster that B is
  compared against (TS, B2, GB) was assembled after C4**, and B's surviving rationale
  (`PIPELINE_v2.md:155-158`, *"kept because its behaviour is predictable and now measured"*) is written in
  the language of the consumed read. Stated plainly: **the project's backbone-selection story is clean at
  its origin and contaminated in its justification and in the composition of its comparison set.**
- **EXP-004's R_LOW result** is a reproducible, protocol-compliant confirmation of a finding already known
  from the test block. It is strong evidence about B's behaviour and weak evidence about anything
  pre-registered.
- **The Pass #2 target (miss ids 3, 8, 18)** is a design direction derived from abnormal report blocks. Any
  G4 intervention aimed at it cannot later be evaluated on those same bursts as if they were held out.

---

## 7. What this means for G4

| Evidence | May still be used for | Must not be used for |
|---|---|---|
| Normal test 472–598 (all readings) | R2 reporting under §E2-6, R3 FN/FP concentration with exposure, T1 false-alarm reporting, limitations | Any *new* selection at G4 — no C mechanism, hyper-parameter, prefix or budget may be chosen from it; no OFF/ON ablation may be *decided* on it |
| Abnormal 21 bursts / ids 3, 8, 18 | Naming the Pass #2 target (already public, already in `STATE.md`) | Claiming a G4 intervention was validated on held-out positives if it was designed against those IDs. If C is built for {3, 8, 18}, the headline recall gain on those three bursts is **in-sample by construction** and must be labelled so |
| Sensitivity split B (520–598) | Stability check only (RA-05) | Independent confirmation; final-model selection |
| G2 prototype numbers (E13, E3a, 13/21, miss IDs) | Provenance and narrative only | Any results table. They are `[VERIFIED-critic/provisional]`, unreproducible, and superseded |
| Validation 352–471, train 0–351, legal low-amplitude run | All G4 selection, thresholds, ablation design | — |

**The one thing G4 can still do cleanly:** an OFF/ON ablation of a C mechanism at a matched normal-alarm
budget, *pre-registered in writing before it runs*, with its success criterion stated on
train+validation, and the test read reported as **one further readout of an already-consumed block** rather
than as a holdout. That is an honest and defensible R5 story. What is no longer available is the sentence
"C was validated on data we had never looked at."

---

## Objections, for the team's disposition

| ID | Affected claim | Severity | Smallest decisive check |
|---|---|---|---|
| **HC-01** | `PIPELINE_v2.md` §7 test-read budget (line 256) | **BLOCKER** | Add one sentence to §7: "This budget was breached once, at G2, by the diagnostic prototype recorded as E13; every decision listed in §11's delta is downstream of that breach." No re-run |
| **HC-02** | `EXP-004/README.md:50` "scored once … one-shot" | MAJOR | Change to "scored once **under the frozen protocol**; the block had already been read at G2 (E13)". No re-run |
| **HC-03** | W-03/W-04 "never been read by any module" | MAJOR | Append "by any module; bursts 520–598 were read by the G2 prototype". One-line edit in README and docstring |
| **HC-04** | W-05/W-06/W-07 "test-blind selection" | MAJOR | Replace with "validation-only threshold construction". The claim as written is stronger than the fact |
| **HC-05** | R2c selection rationale | MAJOR | Add one clause: the comparison roster (TS/B2/GB) was assembled after a test-block read; B's own selection predates it |
| **HC-06** | Pass #2 target {3, 8, 18} | MAJOR | Pre-register, before G4 runs, that any recall gain on ids 3, 8, 18 is reported separately from pooled recall and labelled in-sample-by-design |
| **HC-07** | The C4 prototype is unreproducible | MINOR | Limitations only. Do not rebuild it — EXP-004 supersedes it |
| **HC-08** | Q-01…Q-03 "unseen" | MINOR | Insert the word **model-**. Limitations, not a branch |

**Verdict on the audited artifacts:** **PARTIALLY SUPPORTED.** No fabricated number, no code-level test
fitting, no hidden read — the project documented every one of these reads itself. What it did not do is
call them what they are. The results stand as retrospective/development evidence; the *vocabulary* of
blindness attached to them does not.

**Recommendation:** **REVISE** — eight wording/disclosure fixes (HC-01…HC-08), none requiring a re-run,
none changing a headline number. **G1 is not reopened.**
