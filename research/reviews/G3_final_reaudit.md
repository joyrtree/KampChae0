# G3 FINAL RE-AUDIT — independent check before the G3 re-gate

**Review target and exact version/ID:** the G3 re-gate package `research/gates/G3_2026-09-28.md` and the
repository it describes, branch `kampye`, commit **`1dd07bd`** (the tree I audited is the working tree at
`82f5614` + the G3 final revision, which the coordinator reports was committed as `1dd07bd` during this
audit; no file content changed between my read and that commit).

Reviewed in a fresh context. I did not read the lead's scores before checking code and artifacts.
`G3_audit.md` and `G3_reaudit.md` were not touched. The only file I wrote is this one. I did not commit.

**Verdict for the G3 re-gate: REVISE (narrow, documentation-integrity).**

The science is sound and the reproducibility claim is real — I reproduced it myself, from scratch, in a
separate directory. What holds APPROVE-READY back is **not** a measurement: it is that
`G3_corrections_register.md` records three items as closed that the artifacts do not show closed
(FA-05, FA-13), that eight of the holdout audit's twelve wording items are still uncorrected at their
own file:line with no pointer (FA-06), that `research/DECISIONS.md` has **no entry at all** for the
second G3 REVISE although two live files say it does (FA-07), and that the gate's own headline
trade-off (B vs B_MCD) is stated from two operating points that do not correspond to the same
false-alarm rate (FA-01/FA-11).

None of these changes a headline number. All are hours, not days, and all fit before the 2026-10-02 freeze.

---

## 0. What I verified myself (so the rest of this file is auditable)

| Check | How | Result |
|---|---|---|
| **Determinism, 115/115** | Copied the repo to a scratch directory, **deleted every output** (`results/g3/*`, all `EXP-*/results.csv`), ran `jupyter nbconvert --to notebook --execute notebooks/RUN_ALL.ipynb` from a clean kernel (7 m 43 s, 2 cores), then md5-diffed against the committed tree | **exit 0. Manifest 118 rows, 115 `must_be_identical`, 3 `declared_non_deterministic`. 115/115 byte-identical to the repository tree. 0 differ, 0 missing.** `revision_status` counts reproduce exactly: `shared_unrevised` 29, `historical_pre_revision` 21, `current_post_revision` 38, `retrospective_development_audit` 30. **The claim holds, on a third operator and a third machine.** |
| Threshold fitting is validation-only | code read of every `fit_policy_amended` call site + `results/g3/exp010_test_read_guard.csv` | **clean.** 39 guarded contexts, `n_primary_test_bursts = 0` in every one, `burst_min = 176`, `burst_max = 471`. No normal burst 472–598 reaches a threshold, a scaler or a calibrator in the primary analysis. |
| Causal prefix features | code read of `src/kamp/features.py` | **clean.** `v_n` reads `g.iloc[:n]` of its own burst only. `n_samples` and the manifest's whole-burst `rms_*`, `regime`, `load_proxy`, `t_start_min` are bookkeeping; `FEATURE_COLS` contains none of them. `build_v_n` asserts the loading path still agrees with the manifest's burst lengths. |
| Forbidden inputs | grep of `rms_AI|load_proxy|regime|t_start_min|n_samples` across `exp003b`, `exp010`, `exp011` | **clean.** The only model-side use of `n_samples` is EXP-011's `burst_length` **reporting** slice in the declared sensitivity grid (§E11 allows burst length as a reporting proxy; it is not in `FEATURE_COLS`). |
| §E11 grid edges are train-only | code read `exp011_backbone_decision.py::grid_coords` | **clean.** `tr = normal & burst ∈ [0,351] & evaluable`; both axes are causal prefix RMS at n = 4; `reads_validation_or_test = False` is written into `exp011_grid_boundaries.csv`. |
| §E5 split preserved | code read + `probability_source` column | **clean.** LR/GB `predict_proba`; A/TS/B/B_MCD/B2_IF Platt. Uniform-Platt stays in the sensitivity file. |
| Matched budgets across arms | `policy_val_alarms_achieved` per row | **clean.** Every arm spends exactly its budget on validation at both points under the amended rule. |
| Seeds | `exp011_*`, `exp010_*` | **clean.** 3 seeds for B_MCD/B2_IF/GB, mean ± sd; B/A/TS/LR declared deterministic and rerun-verified. |
| RA-02 column copy | `exp003b_r2_comparison_table.csv` columns | **done.** `threshold_vs_test_max_per_check` **and** `zero_report_fp_reading` are present, and the zero-FP caveat string is strong and correct ("must NOT be read as proved robustness"). |
| 0%/100%/zero-alarm trips (§E9) | `exp003b_sanity_checks.csv`, `threshold_order_sanity_checks.csv`, `exp011_sanity_checks.csv` | **explained, not hidden.** B's 0/381 is attributed to the threshold sitting above the whole test block at 3/3 prefixes; the threshold audit's identical-TP cells are shown to come from *different* threshold vectors, not a stuck search. |
| Miss-set structure (my own derivation) | `results/g3/early_detection_frontier.csv` | **new fact, see §C1:** on `selection/development` evidence, ids **3, 8 and 18 are missed by all six arms** (B, B_MCD, B2_IF, A, TS, LR). B's miss set is a **strict subset of every other arm's**. |

**Not verified by me (stated plainly):** the G2 prototype numbers (no code survives — unreproducible by
construction, correctly disclosed); the figures' visual content beyond their byte-hashes; any GUI
"Restart & Run All" (H-04); cross-platform determinism.

---

## A — Code-level validity

No leakage. No future information inside a burst. No threshold, scaler or calibrator fitted outside
train/validation. No test reuse for selection in the primary analysis. Seeds and declared determinism
hold under my own execution. **I found nothing in section A that blocks the gate.** The two findings
below are about how measurements are *compared*, not about how they are computed.

### FA-01 — **MAJOR** — the gate's headline B-vs-B_MCD trade-off is read from two operating points that do not correspond to the same false-alarm rate

**Affected claim:** `research/gates/G3_2026-09-28.md` §2 and "Risks" — *"B_MCD raises ≈38% fewer
within-day false alarms at the price of 0.1 s on 3 of 21 bursts"*; the same sentence in `STATE.md` and
`EXP-011/README.md` §7.

The same-budget comparison is legal under §E6 and the arithmetic is right. But the artifact
(`results/g3/exp011_pareto_criteria.csv`) shows something the write-up does not:

| | B | B_MCD |
|---|---|---|
| earliness counters (not-alarmed-by n2/n3/n4), **1/120** | **9, 5, 3** | 9, 8, 3 |
| earliness counters, **6/120** | **9, 5, 3** | 9, 8, 3 |
| within-day forward FP (% of 176), 1/120 | 4.55 | **2.08 ± 0.66** |
| within-day forward FP (% of 176), 6/120 | 12.50 | **7.76 ± 1.31** |

**B's earliness is identical at both budgets while its within-day false-alarm rate nearly triples.**
Therefore **B at the primary 1/120 point attains 4.55% — lower than B_MCD at the secondary 6/120 point
(7.76%) — with strictly better earliness (9,5,3) vs (9,8,3).** The "38% fewer" is a property of the
budget *label*, not of a matched false-alarm rate. The genuine B_MCD advantage exists only at the
tightest point (2.08% vs 4.55%), and there it still costs 3 bursts of earliness.

This does not make the package wrong; it makes the gate's central risk paragraph overstate the case
against B, in the one direction that could flip a backbone decision.

**Smallest decisive check:** see **FA-11** (the frontier). Until it is run, restate §2 as: *"at each
frozen budget B_MCD has the lower within-day rate; because B's earliness is budget-invariant across the
two frozen points, B at 1/120 achieves a lower within-day rate than B_MCD at 6/120 with better
earliness. The trade-off is narrower than a single-budget comparison suggests."*

### FA-02 — **MINOR** — `threshold_order_audit.md` §3.4 contradicts its own §4.1 and its own artifact

§3.4: *"The first-alarm distribution is identical under all 6 orders for every arm except GB."*
§4.1: *"`B_MCD` at 1/120 reaches 18/21 only under the two orders that visit k = 4 first; otherwise 17/21."*

Both cannot be true: a TP change of 17→18 necessarily moves one burst out of the "no alarm" bucket.
`results/g3/threshold_order_spread.csv` resolves it: for B_MCD at 1/120, `TP_min/TP_max = 17/18`,
`first_alarm_n2_spread = 0`, `mean_first_min/max = 2.5294/2.6111`. **Only the n = 2 count is
order-invariant; the full distribution is not.** The audit's §3.4 sentence is written about `first_n2`
and reads as if it were about the whole distribution.

**Smallest decisive check:** change §3.4 to "the **first-alarm-at-n = 2 count** is identical under all
6 orders for every arm except GB; for B_MCD at 1/120 the later buckets move with the order". No re-run.

### FA-03 — **MINOR** — the gate package's §2 "tie on misses" row lacks the qualifier its own §5 supplies

§2 prints *"Misses … B 18/21 · B_MCD 18/21 · **tie**"* with no budget or order qualifier, while §5 of
the same document states that B_MCD's 18/21 holds only under a `k = 4`-first descent order. Per the
artifact the tie is unconditional at **6/120** and order-dependent at **1/120** (17/21 under 4 of 6
orders, all 3 seeds). A team member reading §2 alone gets a different fact from one reading §5.

**Smallest decisive check:** add "(6/120; at 1/120 the tie holds only under the declared `N→2` order)"
to the §2 row. No re-run.

### FA-04 — **MINOR** — a unit error in the number that carries the whole B_MCD argument

`STATE.md` and the gate package §2 print **"B_MCD 7.77% ± 2.31"**. The artifact
(`exp011_pareto_criteria.csv`) gives **7.763% with sd 1.311 percentage points** (= 2.31 bursts of 176).
The `± 2.31` is an sd in **bursts** appended to a **percentage** — the exact §E7 defect this project has
corrected twice already (RA-10, GR-04). `EXP-011/README.md` gets it right (7.76% ± 1.31).

**Smallest decisive check:** write `7.76% ± 1.31 pp (13.67 ± 2.31 of 176 bursts)` in both places.

---

## B — Historical evaluation governance

This is where the package is weakest. The **substance** of the holdout audit has been absorbed: the
classification is right, G1 is correctly not reopened, code-level fitting and researcher-level
consumption are kept apart, and the backbone was genuinely re-decided on allowed evidence. The
**bookkeeping around it** claims more than the files show.

### FA-05 — **MAJOR** — the corrections register records RA-11 and RA-12 as "ANNOTATED"; no annotation exists

`G3_corrections_register.md` Part 2: *"**RA-11 / RA-12 | ANNOTATED** | Historical READMEs are not
rewritten. Correction annotations are added where a README contradicts its own artifact or says Run-All
was unmodified when it now is."*

Checked at the files:

- `research/experiments/EXP-003/README.md:385` still reads *"§E9 before interpreting | yes | yes,
  **49 checks**; 3 trips investigated"*. `results/g3/exp003_sanity_checks.csv` has **45 data rows**
  (46 lines incl. header), and line 253 of the same README says 45. **No annotation anywhere in the file.**
- `research/experiments/EXP-003b/README.md:366-367` still reads *"**`notebooks/RUN_ALL.ipynb` was not
  modified.** … the existing manifest globs `exp00*`, so the new files will be hashed by the next
  Run-All"*. Both statements are false of the committed tree (the notebook was rewired; the manifest is
  `src/kamp/run_all_manifest.py` with explicit producer groups and an enforced coverage assertion).
  **No annotation.**

The only retrospective annotation in the repository is the banner at the top of
`research/proposals/PIPELINE_v2.md` (which is good, and does correctly name the W-01 self-contradiction).
`grep -rn "corrections_register\|RETROSPECTIVE ANNOTATION"` returns hits in exactly three files:
`PIPELINE_v2.md`, `STATE.md`, and the gate package. **A register that says "ANNOTATED" when nothing was
annotated is the one failure mode a corrections register exists to prevent.**

**Smallest decisive check:** either add the two one-line annotations, or change the register rows to
`OPEN — annotation not applied`. Either is minutes; the second is honest even if the first is skipped.

### FA-06 — **MAJOR** — 8 of the holdout audit's 12 wording items are still uncorrected at their own file:line, with no pointer

`STATE.md` says *"9 unsupported … instances + 3 needing a qualifier are listed with file:line.
Corrections are append-only in `G3_corrections_register.md`."* The register's C-05 restates the
principle but names no file:line and applies no fix. Verified at HEAD:

| Item | File:line | Still present? |
|---|---|---|
| W-01 | `PIPELINE_v2.md:256` | **ADDRESSED** — named in the top banner |
| W-02 | `EXP-004/README.md:50` "scored **once** … **one-shot** readout" | **present, unannotated**. The same README's §"Test-read discipline" also still asserts *"No threshold, feature **or choice** uses any statistic of normal bursts 472–598"* — which the holdout audit falsified at project level |
| W-03 | `EXP-010/README.md:260` "had **never been read by any module**" | **present, unqualified** |
| W-04 | `src/kamp/exp010_robustness.py:187` docstring "has never been read by any module" | **present** — and this one **ships inside the Z1 source ZIP** |
| W-05 | `research/DECISIONS.md:126` "test-blind selection" | **present** (append-only file; the correcting entry that should supersede it does not exist — FA-07) |
| W-06 | `G3_revision_response.md:50` "test-blind selection" | **present** (historical response, acceptable if superseded — it is not) |
| W-07 | `EXP-003b/README.md:76` "same test-blind selection" | **present** — this is a **current** artifact README, not history |
| W-08 | `PIPELINE_v2.md:248` | **ADDRESSED** by the banner |
| W-09 | `EXP-010/README.md:209` "Validation … and test … are never read" | **present**, scope-true for check 3 only |
| Q-01 | `brief_v1.md:149` "unseen-regime stress test" | present, no "model-" qualifier |
| Q-02 | `data_contract_v1.md:404-405` "cleanly unseen" / "unseen until test" | present, no "model-" qualifier |
| Q-03 | `EXP-004/README.md:259` "88 consecutive **unseen-regime** normal bursts" | present, no "model-" qualifier |

**Ones the holdout audit missed, which I add:** `EXP-004/README.md`'s *"No threshold, feature or choice
uses any statistic of normal bursts 472–598"* (stronger than W-02 and in the same file), and
`src/kamp/exp010_robustness.py`'s docstring being **shipped code**, which makes W-04 a submission-facing
claim rather than an internal note.

The register's own governing sentence — *"The affected result remains useful as
retrospective/development evidence, but it is not a pristine independent holdout evaluation for design
choices made after that read"* — is correct and is exactly what should sit at each of these sites.

**Smallest decisive check:** insert the word **model-** at Q-01…Q-03 (3 edits), append
"; bursts 520–598 were read by the G2 prototype" at W-03/W-04 (2 edits), replace "test-blind selection"
with "validation-only threshold construction" at W-07 (1 edit in a *current* README), and add one
sentence to `EXP-004/README.md`'s test-read-discipline paragraph. **7 edits, no re-run, no number moves.**
W-05/W-06 are historical and are superseded by FA-07's missing entry, not by editing them.

### FA-07 — **MAJOR** — there is no `research/DECISIONS.md` entry for the second G3 REVISE, although two live files say there is

- `G3_corrections_register.md` Part 3: *"This register is referenced from a **new append-only entry**
  rather than by editing an old one."*
- `STATE.md` "Last Gate Decision": *"**2026-09-28 — G3 REVISE (second)**, under which the
  holdout-consumption audit, EXP-011, the threshold-order audit and the R3 interaction view were
  produced. **Full record: `research/DECISIONS.md`.**"*

`research/DECISIONS.md` ends with the **first** G3 REVISE entry followed by the blank entry template.
`grep -n "corrections_register" research/DECISIONS.md` → no match. The decision log's last substantive
content still asserts "88 output files, 86 required identical, 86/86 match" (superseded by 115/115),
"test-blind selection" (C-03 corrects it), compliance "REVISE R2b" (now PASS) and "R3 still BLOCK"
(now delivered).

`CLAUDE.md` §7 makes the entry mandatory ("append to `research/DECISIONS.md` if a gate was decided").
Two documents pointing at a record that does not exist is worse than no pointer.

**Smallest decisive check:** append one entry using the template already at the bottom of the file,
citing the holdout audit, the corrections register, EXP-011, the threshold-order audit and the 115/115
determinism denominator, and stating that the 86/86 figure in the prior entry describes a smaller
artifact set. **One append. No re-run. No history rewritten.**

### FA-08 — **no action; recorded as a pass** — the backbone choice now rests on allowed development evidence

I checked this directly rather than taking it on trust. `EXP-011` computes detection, earliness,
false alarms and Brier from the fold's **selection** blocks and validation only, stamps every row with
`evidence_status`, and measures — rather than assumes — that the selection and report views give
identical per-burst decisions for the fold-invariant arms (B 42/42, B_MCD 126/126, B2_IF 126/126,
A 42/42, TS 42/42) and **disagree for LR (12/42)**. That last number is the honest one and it is
reported. The `revision_status` vocabulary in the manifest is documented, enforced, and reproduced
byte-for-byte in my run. **This part of the governance response is genuinely good work.**

### FA-09 — **MINOR** — `evidence_status` exists only on the audit artifacts, not on the headline R2 table

`exp011_*` and `threshold_order_*` carry `evidence_status` on every row. `exp003b_r2_comparison_table.csv`
(the R2b evidence a judge reads) and every `exp010_*` file do not. The governance note proposes making
the column structural in §E7; until the team rules on that, the table that carries the project's
headline numbers is the one with no evidence label, and its `FP_of_381` / `TP_of_21` columns are
`retrospective/report` by construction.

**Smallest decisive check:** one constant column `evidence_status = "retrospective/report (normal test
472–598 and the abnormal report blocks; consumed at G2 — see G2_holdout_consumption_audit.md)"` on the
R2 table. No re-computation.

### FA-10 — **MINOR** — the gate package forward-cites a critic verdict that did not exist when it was written

`research/gates/G3_2026-09-28.md` lists `G3_final_reaudit.md` under "Reviews" as *"(fresh, independent)"*
and states *"`research/reviews/G3_final_reaudit.md` (fresh, independent) — verdict recorded there."*
That file did not exist until I wrote it. Listing an unwritten critic file as package evidence, in the
package the team approves, invites exactly the reading that the review is a formality.

**Smallest decisive check:** mark it "pending" until it lands, or add it at commit time.

---

## C — The competition objective

Answering the five questions directly, from artifacts only.

### C1. Does the current backbone minimize misses as far as the available development evidence supports?

**Yes — jointly with B_MCD, and more strongly than the package says.** On `selection/development`
evidence at n = 4 (`results/g3/early_detection_frontier.csv`):

| arm | TP/21 | missed ids (dev) |
|---|---:|---|
| **B** | **18** | **[3, 8, 18]** |
| **B_MCD** | **18.00 ± 0.00** | **[3, 8, 18]** |
| B2_IF | 14.33 ± 0.58 / 15.00 ± 1.00 | [3, 8, 15, 18, 19, 20] |
| A | 14 | [2, 3, 8, 15, 18, 19, 20] |
| TS | 14 | [2, 3, 8, 15, 18, 19, 20] |
| LR | 11 | [0, 3, 5, 7, 8, 10, 15, 18, 19, 20] |

**Ids 3, 8 and 18 are missed by all six arms, and B's miss set is a strict subset of every other arm's.**
No tested arm, and no union of tested arms, recovers any of the three. That is a stronger and more
useful statement than "B misses [3, 8, 18]" — it makes {3, 8, 18} a property of the *feature space and
the 0.3 s policy*, not of the detector, and it independently justifies the Pass #2 target. It is
**not stated anywhere in the package** and it belongs in R2c and in the G4 brief.

Caveat that must travel with it: one recording, 21 bursts; ceiling context is the abstention rule
(id 5 has 3 samples, evaluable at n = 2–3 which is inside the policy).

### C2. Among similarly sensitive models, which alarms earlier inside the frozen n = 4 policy?

**B.** At identical TP (18/21) and identical miss set, `exp011_axis2_earliness.csv` gives, on all seeds
and both budgets:

| first alarm | B | B_MCD | B2_IF (s0) | A | TS | LR |
|---|---|---|---|---|---|---|
| n = 2 (0.1 s) | 12/21 | 12/21 | 11/21 | 12/21 | 12/21 | 6/21 |
| n = 3 (0.2 s) | **4/21** | 1/21 | 2/21 | 1/21 | 1/21 | 3/21 |
| n = 4 (0.3 s) | 2/21 | 5/21 | 2/21 | 1/21 | 1/21 | 2/21 |
| none ≤ n = 4 | 3/21 | 3/21 | 6/21 | 7/21 | 7/21 | 10/21 |

B stochastically dominates B_MCD: cumulative not-yet-alarmed (9, 5, 3) vs (9, 8, 3). The median (2.0 for
both) hides it entirely — the package is right to say so. The gain is **3 bursts × 0.1 s**; it should
never be inflated beyond that, and the §C2 wording ("decision latency inside a burst, not a pre-failure
warning") is applied correctly on every row of the artifact.

### C3. What normal-condition false alarms appear under the non-stationarity controls?

The only *independent* development false-alarm number in the project is the train-only within-day
control (`exp011_axis3b_within_day_backbones.csv`, exposure 176 bursts per direction):

| arm | 1/120-equiv forward | 6/120-equiv forward | 6/120 backward | asymmetry |
|---|---|---|---|---|
| B | 8/176 = 4.55% | **22/176 = 12.50%** | 5/176 = 2.84% | 4.40× one-sided |
| B_MCD | 2.08% ± 0.66 | 7.76% ± 1.31 | 7.39% | 1.05× symmetric |
| B2_IF | 11.93% ± 3.46 | 15.91% ± 3.55 | 7.39% ± 3.61 | 2.15× one-sided |

Everything else is uninformative as a ranking: validation false alarms equal the budget by construction
(1 and 6 distinct bursts for every arm), and the report block gives 0/381 for all three Mahalanobis arms
because the threshold sits above the entire test block at 3/3 checked prefixes in all 3 folds. The
package states both facts correctly and the R2 table now carries the caveat string. **And the single
most important gap is stated honestly by the package itself: `R_LOW` lies entirely in the test block, so
there is no development evidence at all about the one large operating change in this dataset.**

The 132-burst-fit caveat must travel with the 12.50% (it is not a field false-alarm rate), and the
label must be **within-day non-stationarity**, not a time trend. Both are correctly applied.

### C4. Is any claimed early-detection gain merely "waiting longer"?

**No — and this is checked properly.** `exp011_sweep_earliness_decomposition.csv` splits every sweep row
into "detected within the frozen policy (first alarm ≤ n = 4)" and "detected only after n = 4". For B at
6/120 the within-policy count is **18/21 at every decision prefix from 4 to 10**; the extra detections at
n = 5…10 are the same three bursts {3, 8, 18} found later. `F1 = 1.0000` at n = 7–8 is therefore **later
detection, not better early detection**, and the card says so in those words. This is the single
cleanest piece of claim discipline in the package.

The one residual risk (**FA-01**) is the mirror image: B's earliness advantage over B_MCD is real at a
fixed budget, but earliness and false-alarm rate are traded along one sensitivity axis and the package
compares the two arms at two points rather than along the curve.

### C5. Does the final selection rationale reflect earliness + FN + FP, not F1 alone?

**Yes, in the gate package's §3 — the ordering is correct** (probability/calibration → misses →
earliest-alarm distribution → normal false alarms *including* the within-day rate → complexity →
date/acquisition limitation), and all three forbidden sentences are explicitly ruled out ("best F1",
"detects the fault earlier", "zero false alarms"). This is a genuine improvement over G3-as-submitted.

Three things still have to land before R2c can close: **FA-01** (the trade-off is narrower than stated),
**FA-03** (the tie needs its budget/order qualifier), and the §C1 fact that {3, 8, 18} defeats every
tested arm.

### FA-11 — **MAJOR** — there is no earliness-vs-out-of-fit-false-alarm frontier, and that is the one measurement the backbone decision actually needs

**Affected claim:** the gate's §2 Pareto verdict ("B and B_MCD trade off; neither dominates"), its
"Risks" paragraph, and its named reversal condition.

Everything needed exists (`fit_policy_amended`, `WITHIN_DAY`, the earliness counters, the scoring cache),
but the two axes are only ever reported at the two frozen budget labels. Since B's earliness is
budget-invariant across those two points while its false-alarm rate is not, two points cannot settle a
trade-off — and read as a frontier the two points already available say B is **not** dominated
(FA-01).

**Smallest decisive check** (development evidence only, ~2 CPU-minutes, no frozen value touched):
for **B and B_MCD only**, over a **pre-registered** validation budget ladder (e.g. 1, 2, 3, 4, 6, 9,
12/120 — EXP-004 already uses a budget ladder, so there is precedent), report per arm
(i) within-day **forward** false-alarm rate on the 176 train bursts and (ii) the earliness counters
(not-alarmed-by n2/n3/n4) on the 21 selection bursts. Read the frontier:
- if B's earliness curve lies below B_MCD's at every attainable within-day rate → **keep B and say why**;
- if they cross → the team has a real choice at a **named** operating point, not a slogan.

The frozen primary 1/120 and secondary 6/120 do not change; this is a §E1-style sensitivity, reported
as one figure plus one CSV. It must be run on development evidence and must not become a budget search
on report data.

### FA-12 — **MINOR** — R3's FP concentration rests on the 6 alarms that define the budget, and "real" overstates it

`exp011_interaction_concentration.csv`: at 6/120, B's focus cell `HIGH current × HIGH vibration` holds
**6/38 = 15.79%** inside vs **0/78 = 0.00%** outside, rate ratio undefined; at 1/120 it is 1/38 vs 0/78.
Those 6 alarms **are** the 6/120 budget — the grid tells you *where* a detector spends its budget, which
is genuine and useful, but it is 6 events and the outside rate is structurally 0. The gate package and
`STATE.md` both write *"FP concentration is **real** and one-celled"*; §E7 already forces the
`exploratory` flag (correctly applied), and §C5 reserves "real"/"demonstrated" for verified results with
ablation.

The FN half is handled exactly right: three misses in three different cells, no abnormal cell reaching
the 10-burst exposure floor, reported as `focus_cell = none (no event in any eligible cell)`. That is the
honest answer, not a gap.

**Smallest decisive check:** replace "real" with "all six development false alarms fall in one cell
(6/38 inside vs 0/78 outside, exploratory per §E7; n = 6 events, and these six *are* the 6/120 budget)".
Optional and cheap, and it would materially strengthen R3: grid the **within-day forward alarms**
(22/176 for B) on the same predeclared axes — a 3.7× larger and more independent FP sample, from
train-only data.

### FA-13 — **MAJOR** — the headline R2 table prints a `calib_prevalence` that the project has itself measured to be wrong in all three folds, while the register lists RA-07 as CLOSED

`exp003b_r2_comparison_table.csv`, every normal-only arm (A, TS, B, B_MCD, B2_IF), both budgets, both
rules: `calib_prevalence = "7/127 = 5.5% (Platt calibration set)"`. The measured values are
**7/123 = 5.69%, 7/123 = 5.69%, 6/122 = 4.92%** (`exp011_axis4_probability_per_fold.csv`, confirmed by
the re-audit). §E5 names prevalence as a mandatory field of the probability plan.

Similarly `brier_mean` in that table is a **single-seed** number with no `sd` column for B_MCD, B2_IF and
GB — while `EXP-011` reports the seeded values and §E1 requires mean ± sd for stochastic arms.

`G3_corrections_register.md` lists **RA-07 "CLOSED with measured numbers"** and **RA-08 "CLOSED"**.
`EXP-011/README.md` §8 item 5 is the honest version: *"RA-07 and RA-08 are closed **inside EXP-011's own
files**. Carrying [them] into `exp003b_r2_comparison_table.csv` is a separate column-copy task."* The
register drops that qualifier, and the R2 table is the R2a/R2b evidence path.

**Smallest decisive check:** compute `calib_prevalence` from `cal_ok` inside `platt_table`/`calib_meta`
(three lines, already specified by RA-07) and loop `probabilities` over `SEEDS` for `brier_mean ± sd`.
Both re-run in ~165 s and both numbers are already known. If the team prefers no re-run before the gate,
change the register rows to "closed in EXP-011; **not yet carried into the R2 table**".

---

## D — The existing objection set

### RA-01 … RA-15

| ID | Sev (orig) | My verdict at `1dd07bd` | Evidence |
|---|---|---|---|
| **RA-01** | BLOCKER | **RESOLVED** | `exp011_interaction_2d.csv` + `_sensitivity` + `_concentration` + `exp011_grid_boundaries.csv` + 2 figures, for **B and B_MCD**, grid predeclared from normal train 0–351, exposure on every cell, low-exposure flagged, `unevaluable_at_n4` its own row, one sensitivity grid only. Attach **FA-12** (wording, not a gap) |
| **RA-02** | MAJOR | **RESOLVED** | `threshold_vs_test_max_per_check` **and** `zero_report_fp_reading` are in the R2 table; the caveat string explicitly says a zero report FP "must NOT be read as proved robustness" |
| **RA-03** | MAJOR | **RESOLVED, and improved** | Within-day rate now covers B, B_MCD and B2_IF with the 132-burst-fit caveat and the "non-stationarity, not time trend" label; it reaches the gate's §2, §3.4 and Risks. Attach **FA-01** |
| **RA-04** | MAJOR | **RESOLVED as disclosure** | Correctly recorded as structurally incapable of a TP (both recordings index from 0); fenced from candidacy; the inference struck. Option (a) (relative position) was not taken — acceptable, since the re-audit allowed either |
| **RA-05** | MAJOR | **RESOLVED** | Split B labelled a pre-registered stability check that re-uses primary-test bursts; removed from the R2c argument; carried in `STATE.md`. **But** the docstring and README sentences that caused it are still unqualified — **FA-06** (W-03/W-04) |
| **RA-06** | MAJOR (proc.) | **CORRECTLY DEFERRED to the team** | `PIPELINE_v2.md` carries a banner naming §6.1 as superseded; the §E3 rule text is drafted in `threshold_order_audit.md` §6 and **not applied**, pending ratification. This is the right handling — the team owns §E3 |
| **RA-07** | MINOR | **NOT RESOLVED in the R2 table; register says CLOSED** | **FA-13** |
| **RA-08** | MINOR | **NOT RESOLVED in the R2 table; register says CLOSED** | **FA-13** |
| **RA-09** | MINOR | **RESOLVED, thoroughly** | `threshold_order_audit.md` + 7 CSVs: all 6 orders × 7 arms × 2 budgets × 3 seeds × 3 folds; the three order-dependent claims are corrected in `G3_corrections_register.md` C-01; **0/156 cells exceed budget under any order**; B invariant on every axis. Attach **FA-02** (one contradictory sentence) |
| **RA-10** | MINOR | **RESOLVED** | Counts now state per-fold / pooled-decisions / distinct-bursts; `exp011_axis3` spells out "pooled decisions = 3 × distinct" and warns against quoting 18/360. Regression risk: **FA-04** reintroduces a unit error of the same family |
| **RA-11** | MINOR | **NOT RESOLVED; register says ANNOTATED** | **FA-05** — `EXP-003/README.md:385` still "49 checks" vs 45 artifact rows |
| **RA-12** | MINOR | **NOT RESOLVED; register says ANNOTATED** | **FA-05** — `EXP-003b/README.md:366-367` still says Run-All was not modified and the manifest globs `exp00*` |
| **RA-13** | MINOR | **RESOLVED** | `COVERAGE_GLOBS` enforced (I confirmed the assertion fires on uncovered files by code read); EXP-011 and the threshold audit wired into `GROUPS`; `META_EXCLUDED` **not** widened; the manifest's own non-byte-stability is documented in the module docstring with the RA-13 reference. Residual: coverage is still `results/g3/*` only, so an output written to `results/g4/` would escape — worth one line before G4 |
| **RA-14** | MINOR | **RESOLVED as disclosure** | The A005 note exists; the §E5 target is not silently redefined; filling it is correctly left to the team |
| **RA-15** | n/a | **PRESERVED** | My own run was done in a scratch copy precisely so the repository tree was not rewritten this time; the committed tree is untouched by this audit |

### GR-01 … GR-07 — regression check

All seven were regenerated byte-identical in my clean-room Run-All, so none has regressed:

| ID | Status | Evidence at `1dd07bd` |
|---|---|---|
| GR-01 | **holds** | `exp010_channel_removal_summary.csv` (B + LR comparator), `exp010_permutation_importance.csv` (selection-only, guarded). R3's compliance consequence now also cleared by RA-01 |
| GR-02 | **holds** | `degenerate_operating_point`, `checks_at_validation_max`, `precision_interpretation` present; 0/13 degenerate rows at 1/120; and the test-side margin is now disclosed in the row itself (RA-02) |
| GR-03 | **holds** | Three arms at 0/381 both points; the "only arm" claim is corrected in `EXP-003b/README.md` and carried into `STATE.md` |
| GR-04 | **holds** | `distinct_FP_bursts_of_127`, `distinct_FP_burst_ids`, `fp_sets_identical_across_folds`, `fp_counting_note` |
| GR-05 | **holds** | `exp003b_sensitivity_sweep_n2_10.csv` + `exp003b_e9_f1_one_decomposition.csv`; EXP-011 adds the "earlier vs waited longer" split that finally answers *why* F1 = 1.0 at n = 7–8 |
| GR-06 | **holds, with the two known caveats** | All three counter-tests run; index-only is labelled uninformative (RA-04); split B is a stability check (RA-05) |
| GR-07 | **holds** | One `reliability_unified` evaluation path, §E5 split preserved, `probability_source` per row, supervised per-fold prevalence measured. **Normal-only prevalence is still the wrong hardcoded string — FA-13** |

### The three specific D questions

- **R3's 2-D interaction view with exposure:** **delivered.** Predeclared axes from train only, causal at
  decision time, exposure on every cell, low-exposure flagged, unevaluable row separate, one sensitivity
  grid, §E7 `exploratory` flag applied to the focus cell, no physical causal claim. FN null reported as a
  null. **RA-01 is genuinely closed.**
- **Threshold order disclosed and returned to the team:** **yes, and well.** The audit measures all 6
  orders, states what the rule does and does **not** guarantee, names the three order-dependent claims,
  costs out both options, and explicitly refuses to recommend one — with the correct reason (ranking
  orders on report rows would be selecting a procedure on consumed blocks). The gate package asks for the
  ratification as a separate decision. This is the right shape. One defect: **FA-02**.
- **B_MCD in the main normal-shift robustness comparison:** **yes.** `exp011_axis3b_within_day_backbones.csv`
  adds B_MCD to the within-day control (EXP-010 never ran it), the protocol identity is verified
  (16/16 overlapping rows byte-equal to EXP-010), and B_MCD appears in the gate's §2 table and in the
  Risks paragraph. The omission is fixed. The remaining issue is how the numbers are **compared**
  (FA-01/FA-11), not whether B_MCD is present.

---

## My view on B vs B_MCD

**Keep B — but not for the reason the gate package gives, and the package's own risk paragraph
overstates the case against it.**

What the development evidence actually supports:

1. **Detection: a genuine tie, with a budget/order qualifier.** Both 18/21, identical miss set
   `[3, 8, 18]`, unconditional at 6/120; at 1/120 B_MCD is 17/21 under 4 of the 6 descent orders, all
   3 seeds. B is never worse.
2. **Earliness: B, unambiguously.** (9, 5, 3) vs (9, 8, 3) at both budgets and all seeds — 3 bursts
   0.1 s earlier at equal TP. Small, real, and invisible in the median.
3. **False alarms: B_MCD wins at a matched budget label, but not at a matched rate.** B's earliness is
   identical at 1/120 and 6/120 while its within-day forward rate goes 4.55% → 12.50%. So **B at 1/120
   (4.55%) beats B_MCD at 6/120 (7.76%) on the false-alarm axis *and* on earliness simultaneously.**
   B_MCD's only uncontested advantage is at the tightest point (2.08% vs 4.55%), where it still pays
   3 bursts of earliness. "≈38% fewer" is true at a budget label and misleading as a decision input.
4. **Probability and determinism: B**, on development evidence (Brier 0.0121 vs 0.0145, same ordering in
   both views), closed form, `pinv`-deterministic, no rank warnings.
5. **B_MCD's one qualitative advantage that survives everything:** it is the only backbone without the
   forward/backward asymmetry (1.05× vs 4.40×). That is a statement about drift sensitivity, not about a
   rate, and it is a legitimate reason to keep B_MCD as the named comparator in every robustness table.

**What I would put to the team:**

> Adopt **B**, with the rationale in the gate's §3 order and these three corrections: (a) the detection
> tie carries a budget/order qualifier; (b) **{3, 8, 18} is missed by all six tested arms** — B's miss
> set is a strict subset of every other arm's, which is a stronger statement than any made so far and is
> the real Pass #2 target; (c) the B_MCD false-alarm advantage is stated as *"lower at a matched budget
> label; B at 1/120 already attains a lower within-day rate than B_MCD at 6/120 with better earliness"*,
> **and FA-11's frontier is run before the report is written** so the sentence rests on a curve rather
> than two points. Keep **B_MCD as the standing comparator** in every robustness table on the strength of
> its symmetric within-day behaviour, and record that the reversal condition is unchanged: a
> development-evidence measurement showing B_MCD matching B's earliness *distribution* while keeping a
> lower within-day rate.

I therefore **disagree with the gate package's "neither dominates"** as the framing the team should
inherit — not because B_MCD is worse than stated, but because the comparison has never been made at a
matched false-alarm rate, and the two points that exist already point B's way.

---

## `COMPETITION.md` §5 compliance — my table

Status values per `COMPETITION.md` §5: `MET / OPEN / BLOCKED / NOT YET DUE`. `OPEN` is never silently
treated as `MET`.

| ID | Requirement | Status | Evidence path | What closes it |
|---|---|---|---|---|
| R1 | Data understanding & validation strategy | **OPEN** | `research/data_contract_v1.md`, `results/g1/*`, `results/g3/exp001_*.csv` | Evidence complete and G1-approved; the report chapter is unwritten. `reporter` at G6. Unchanged by this revision |
| R2a | Anomaly-probability model, defined target + calibration check | **OPEN (narrow)** | `results/g3/exp003b_reliability.csv`, `exp003b_calibration_labels.csv`, `exp011_axis4_probability*.csv` | Target defined, §E5 paths preserved, every arm labelled "uncalibrated estimated probability", reliability + Brier present. **Blocked from MET only by FA-13:** the R2 table states a calibration prevalence the project has measured to be wrong in all three folds. 3-line fix, 165 s re-run |
| R2b | ≥2 models incl. baseline, same protocol, F1 with counts/unit | **MET** | `results/g3/exp003b_r2_comparison_table.csv` (43 columns), `exp003b_pooled_contingency.csv`, `exp003b_per_fold_contingency.csv`, `exp003b_distinct_fp_bursts.csv`, `exp003b_sensitivity_sweep_n2_10.csv` | 7 arms incl. baseline A, one protocol, F1 with TP/FP/FN/TN, unit = burst, distinct-FP columns, degeneracy flags, threshold-vs-test-max caveat. Attach FA-09 (missing `evidence_status`) as a MINOR |
| R2c | Final-model selection rationale (F1 + delay + false alarms) | **OPEN** | `research/gates/G3_2026-09-28.md` §3, `research/experiments/EXP-011/README.md` §7 | Order and forbidden sentences are right. Needs FA-01 (matched-rate wording), FA-03 (tie qualifier), the §C1 all-arms miss fact, and the team's backbone confirmation |
| R3 | Influencing variables, interactions, FN/FP concentration with exposure | **MET** | `results/g3/exp011_interaction_2d.csv`, `exp011_interaction_2d_sensitivity.csv`, `exp011_interaction_concentration.csv`, `exp011_grid_boundaries.csv`, `fig_exp011_interaction_2d_*.png`, `exp010_channel_removal_summary.csv`, `exp010_permutation_importance.csv` | §E11's three requirements (channel removal, permutation importance on selection data, one 2-D interaction view with exposure) are all delivered. FN null is an honest null. Attach FA-12 (drop "real"; optionally grid the within-day alarms) as MINOR |
| R4 | Field use: pre-alarm / inspection priority / process check / operator decision | **NOT YET DUE** | — | Writing task at G5/G6. The within-day 12.50% and the {3, 8, 18} common miss are the two facts it must carry |
| R5 | Differentiated method mapped to a named category, with ablation | **NOT YET DUE** | — | C slot deliberately and correctly EMPTY at this gate |
| R6 | Run-All reproduces preprocessing → training → inference → results | **MET** | `notebooks/RUN_ALL.ipynb`, `src/kamp/run_all_manifest.py`, `results/g3/run_all_manifest.csv`, `results/g3/exp005_determinism_rerun.csv`, `research/experiments/EXP-005/README.md` §C | **Independently re-executed by me in a clean room from an emptied output tree: exit 0, 7 m 43 s, 118 manifest rows, 115/115 required files byte-identical to the committed tree, 3 declared wall-clock.** Coverage assertion enforced. Strongest row in the package |
| T1 | Early detection and normal-change false alarms reported | **OPEN** | `results/g3/early_detection_frontier.csv`, `exp011_axis2_earliness.csv`, `exp011_sweep_earliness_decomposition.csv`, `exp011_axis3b_within_day_backbones.csv`, `exp010_within_day_control.csv` | Both axes measured and §C2-clean. Blocked from MET by FA-11 (no matched-rate frontier) and by the within-day limitation not yet existing in report prose |
| Z1 | ZIP: code, env file, training data, README, test prediction file | **OPEN** | `environment.yml`, `requirements.txt`, `data/raw/`, `results/g3/test_predictions.csv`, `research/reviews/HOUSEKEEPING.md` | Root `README.md` is one line (H-02); no ZIP (H-03); GUI Run-All never exercised (H-04); the prediction file is still pre-revision; **and FA-06's W-04 wording ships inside the source ZIP** |

---

## Verdict

### Recommendation for the G3 re-gate: **REVISE**

Not BLOCK, and not far from APPROVE-READY. I looked hard for the five things that would force a BLOCK
and found none: **no leakage, no fabricated number, no test-set tuning, no unreproducible result, and no
frozen value changed.** I verified the last one by executing the whole pipeline myself from an emptied
output tree. RA-01 is genuinely closed, the threshold-order question is measured and correctly handed
back to the team, and B_MCD is now in the robustness comparison it was missing from.

**What must be fixed before APPROVE**, in priority order:

1. **FA-07** — append the missing `research/DECISIONS.md` entry. One append. Two live files currently
   point at a record that does not exist.
2. **FA-05 + FA-13** — make `G3_corrections_register.md` true. Either apply the RA-07/RA-08/RA-11/RA-12
   fixes or change those rows from CLOSED/ANNOTATED to the honest status. A corrections register that
   overstates closure is a worse artifact than an open item.
3. **FA-06** — the 7 site edits, especially W-07 (a *current* README) and W-04 (a docstring that ships
   in the Z1 ZIP).
4. **FA-01 + FA-03 + FA-04** — three wording corrections in the gate package and `STATE.md`, including
   the `± 2.31` unit error.
5. **FA-11** — run the earliness-vs-within-day-false-alarm frontier for B and B_MCD on a pre-registered
   budget ladder, development evidence only. ~2 CPU-minutes. This is the only item here that needs
   compute, and it is the one that turns the backbone decision from a slogan into a measurement.

**Belongs in limitations, not in a new experiment branch:** the date/acquisition confound and §D2.1's
unresolved current-scale risk; one abnormal recording (21 bursts); the unreproducible G2 prototype;
`R_LOW` having no development evidence at all; the 132-burst-fit caveat on the 12.50%; A005's blank
probability; the amended rule's descent-order non-uniqueness; cross-platform determinism; the fact that
no block in this dataset is `untouched`.

**On the second decision (threshold order):** I take no position on which order the team should ratify —
for the same reason the threshold audit gives, which is correct. I note only that the audit's own §3.4
sentence must be fixed first (**FA-02**), because it currently tells the team that first-alarm
distributions are order-invariant when the artifact shows B_MCD's are not.

**Feasibility:** comfortable. Full Run-All is under 8 minutes; every item above is an append, an edit,
or a sub-5-minute computation. The 2026-10-02 freeze is not at risk.

*The critic recommends; the team decides.*
