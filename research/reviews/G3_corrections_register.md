# G3 corrections register — append-only

Opened 2026-09-28 by the lead under the team's FINAL REVISE instruction. **History is preserved.** Nothing
in `PIPELINE_v1.md`, `PIPELINE_v2.md`, `G3_audit.md`, `G3_reaudit.md`, `EXP-003`, `EXP-004` or earlier
`DECISIONS.md` entries is rewritten to read as though the project had always used the final method. Every
correction below is recorded here and, where a living file carries the claim (`STATE.md`), applied there.

Three sources feed this register:
- `research/reviews/G2_holdout_consumption_audit.md` — the historical holdout-consumption audit (HC items);
- `research/reviews/G3_reaudit.md` — the fresh re-audit (RA items);
- `research/reviews/threshold_order_audit.md` — the order-dependence audit (TO items).

---

## Part 1 — Claims of mine that were wrong, and the corrections

### C-01 — Three headline claims were **order-dependent**, not consequences of the amendment

`research/reviews/threshold_order_audit.md` ran all 6 descent orders at n = 4 across 7 arms, 2 budgets,
3 seeds, 3 folds. The outcome is fully determined by which prefix descends first, and **17 of 26 development
cells land on more than one distinct threshold vector**. Three sentences I wrote attribute to "the
amendment" an effect produced by the **descent order**:

| Claim as written | Where | Correction |
|---|---|---|
| "the amendment costs the loud arms (TS 3 → 6 FP)" | `STATE.md`, `G3_revision_response.md` §2, `DECISIONS.md` G3-REVISE entry | **6/381 only under an order that visits k = 4 first; 3/381 under any other.** Dev-side TP (14/21) and the first-alarm distribution are identical across orders. Strike "the amendment costs"; say "under the current descent order" |
| "B_MCD rises to 18/21 and **ties** B at F1 0.9231" | `STATE.md`, `G3_revision_response.md` §2, `DECISIONS.md` | **18/21 only when k = 4 descends first; otherwise 17/21, F1 0.8947 — no tie**, on all 3 seeds. The tie is a property of the order, not of the models |
| "it helps GB 8 → 13 TP at 1/120" | `G3_revision_response.md` §2 | 8 under k = 2-first, 9 under k = 3-first, 13 under k = 4-first |

**Not order-dependent, and therefore safe:** the degeneracy fix itself (0/156 cells exceed budget under any
order), LR's 13 FP at 6/120, and — importantly — **model B, which is invariant on every axis across all six
orders** (18/21, first-alarm n2 12 / n3 4 / n4 2 / none 3, 0/381, F1 0.9231; at 6/120 all six orders give B
the identical threshold vector).

### C-02 — "the amended rank-descent is the most sensitive §E3 solution" overstates

The rule guarantees only a **deterministic, coordinate-wise (locally) maximal configuration under its
declared order**. It does not find *the* most sensitive admissible configuration. Corrected wording is in
`threshold_order_audit.md`; the owning rule text is prepared but **not applied** pending the team's
ratification (see RA-06 below).

### C-03 — "test-blind selection" overstates; the computation is validation-only, the **decision** was not

`fit_policy_amended` computes thresholds from validation normal bursts only — that is verified and stands.
But the rule was *chosen* after GR-02, which was raised once the EXP-003 tables existed, and every
comparison was re-scored under it. Three places say "test-blind selection": `DECISIONS.md:126`,
`G3_revision_response.md:50`, `EXP-003b/README.md:76`. The accurate statement is **"validation-only
computation; the decision to amend followed a test read."**

### C-04 — The AI2 wording was too broad

| As written | Corrected |
|---|---|
| "The current dependence is **specific to B, not to the data**" | **"Among the tested arms, B's detection behaviour is particularly sensitive to the `AI2_Current` channel."** B2_IF loses nothing without AI2 and LR's largest loss is AI1 — that supports the narrow claim about *the tested arms*, not a universal claim about the data |

The required limitation is unchanged and must travel with every mention:
> B obtains additional separation from current-channel features, but the supplied normal and abnormal
> recordings were acquired on different dates; the data cannot distinguish true fault information from
> acquisition/date differences in that separation.

No physical fault mechanism may be inferred.

### C-05 — Evidence labels: **no block in this dataset is `untouched`**

The holdout audit confirmed all four suspected events. Normal test 472–598 (both halves), all three abnormal
rotation blocks, and sensitivity split B's overlapping portions are
**`retrospective/report data already consumed by design feedback`**. Train 0–351 and validation 352–471 are
`selection/development` by design. `R_LOW` is acceptable only as a **pre-identified, model-held-out operating
regime** — never as "blind" or "unseen to the researcher".

The audit lists 9 unsupported instances of "blind / untouched / independent holdout" plus 3 needing a
qualifier, with file:line. The headline one is a **self-contradiction inside the governing design
document**: `PIPELINE_v2.md` §7's test-read budget forbids exactly what the same document's §1 evidence row
E13 records having done. That document is historical and is **annotated, not rewritten** (see Part 3).

Correct framing wherever contamination applies:
> The affected result remains useful as retrospective/development evidence, but it is not a pristine
> independent holdout evaluation for design choices made after that read.

### C-06 — G1 is **not** reopened

The audit found no evidence that any §E1–§E5 value was chosen after seeing model performance; at `b08fab1`
the entire `src/` tree is the three audit scripts and the commit says "No model has run."
> G1 remains valid as a data/protocol contract; the problem begins with later holdout consumption, not with
> burst construction or the frozen data split itself.

---

## Part 2 — Re-audit items RA-02 … RA-15

| ID | Status | What was done |
|---|---|---|
| **RA-01** | **CLOSED** | §E11 two-variable interaction view run for **B and B_MCD** — `results/g3/exp011_interaction_2d.csv`, grid predeclared in `EXP-011/README.md` (current level × vibration level, edges at the 1/3 and 2/3 quantiles of normal **train** 0–351), every cell carries exposure, low-exposure cells flagged, one labelled sensitivity grid only. **FP concentration is real and one-celled** (HIGH current × HIGH vibration, 6/38 = 15.79% inside vs 0/78 outside, marked exploratory per §E7 because the focus cell was chosen after seeing alarms). **FN concentration is not demonstrable** — B's three misses fall in three different cells and no abnormal cell reaches 10 bursts. That is the honest answer for 21 bursts over 8 cells |
| **RA-02** | **CLOSED (carry-over pending)** | `threshold_vs_test_max_per_check` is computed. For any zero-FP row the caveat must say both: the operating point is **non-degenerate on validation** *and* the threshold **may still sit above the entire normal report/test block**. Zero report FP is **not** proved robustness. The column copy into `exp003b_r2_comparison_table.csv` is the one mechanical step left |
| **RA-03** | **CLOSED, and it grew** | The within-day non-stationarity limitation now enters R2c/T1 with its exact context (different fit size, within-train control, not a field FP estimate) **and with B_MCD included**. Measured at the 6/120-equivalent point on 176-burst exposure: **B 22/176 = 12.50% forward vs 5/176 = 2.84% backward (4.40×, one-sided)** · **B_MCD 7.77% ± 2.31 bursts vs 7.39% (1.05×, roughly symmetric by EXP-010's own ≥2.0 rule)** · B2_IF 15.91% vs 7.39% (2.15×). **B_MCD is the only backbone without the asymmetry, and has the lower forward rate.** This is a live counter-argument to the current R2c sentence |
| **RA-04** | **CLOSED** | The index-only control cannot produce a true positive at all (both recordings index from 0), so TP 0/21 is structural and proves nothing about position-reading. It remains a valid forbidden-input adversarial control and can never become a candidate |
| **RA-05** | **CLOSED** | Sensitivity split B is a **pre-registered stability/sensitivity check only**. Not independent confirmation, not a final-model selection argument. Its validation overlaps primary test 472–519 and its test block is a subset of primary test |
| **RA-06** | **PREPARED, not applied** | The repository must not end with amended headline code, shared-`q` prose in `PIPELINE_v2.md` §6.1, and no owning rule. The amendment text and the pointer change are drafted in `threshold_order_audit.md`; **the ownership change into `rules/EVALUATION.md` §E3 is applied only after the team ratifies the threshold order at the gate** |
| **RA-07** | **CLOSED with measured numbers** | Calibration prevalence is computed from the **evaluable calibration set per fold**: **7/123 = 5.69%, 7/123 = 5.69%, 6/122 = 4.92%**. The hardcoded `7/127 = 5.5%` was wrong in all three folds |
| **RA-08** | **CLOSED** | Brier is reported mean ± sd across declared seeds in the decision artifact: development view B 0.0121, B_MCD 0.0145, B2_IF 0.0267 ± 0.0013; report view B 0.0084, B_MCD 0.0119 ± 0.0000, B2_IF 0.0201 ± 0.0003. Ordering is the same in both views |
| **RA-09** | **CLOSED by C-01** | The TS FP increase is descent-order dependent, not an intrinsic consequence of the amendment. Every sentence implying otherwise is corrected above |
| **RA-10** | **CLOSED** | Every count states whether it is **per fold**, **pooled decisions**, or **distinct normal bursts**. Corrected instances: the earlier "0/40 `R_LOW`" and "3/39" were decisions, not bursts — 0/120 and 3/117 |
| **RA-11 / RA-12** | **ANNOTATED** | Historical READMEs are not rewritten. Correction annotations are added where a README contradicts its own artifact or says Run-All was unmodified when it now is |
| **RA-13** | **OPEN — needs a decision** | `kamp.run_all_manifest.build_manifest` **currently fails its coverage assertion**: the 20 `exp011_*` files, `early_detection_frontier.csv`, 2 `fig_exp011_*.png`, `EXP-011/results.csv` and 6 `threshold_order_*.csv` are uncovered. Wiring producers into `GROUPS` puts them into Run-All — handled in the integration step. The manifest changing when it hashes declared wall-clock files is documented |
| **RA-14** | **CLOSED as disclosure** | A submission-reader-facing note explains the mismatch: a sequential alarm may fire at n = 2 or 3 while §E5 defines the probability at the decision prefix n = 4, so 14/804 rows carry an alarm with no probability (2 of them `alarm = True`, both A005). **The §E5 target is not silently redefined** — filling the probability would be a protocol change and is left for the team |
| **RA-15** | **PRESERVED** | Disclosure only |

---

## Part 3 — What was annotated rather than rewritten

- **`research/proposals/PIPELINE_v2.md`** — historical decision artifact. It carries a gate-status
  annotation only. Its §7 test-read budget contradicts its own §1 evidence row E13; that contradiction is
  **recorded here and in the holdout audit**, and the document is left as the record of what was decided at
  the time. Its §6.1 still describes shared-`q`; the pointer change waits on RA-06's ratification.
- **`research/reviews/G3_audit.md`, `G3_reaudit.md`** — independent audit records, never edited.
- **`research/experiments/EXP-003/`, `EXP-004/`** — historical evidence, preserved byte-for-byte.
- **Earlier `research/DECISIONS.md` entries** — preserved. This register is referenced from a new
  append-only entry rather than by editing an old one.

## Part 4 — What this means for G4 (not started)

- Any C built against miss ids **3, 8, 18** targets bursts whose identity was read at G2. A recall gain on
  those specific bursts is **in-sample by construction** and must be reported separately from any other gain.
- For fold-invariant arms (B, B_MCD, B2_IF, A, TS) the selection-block and report-block views give
  **identical per-burst decisions** (42/42, 126/126, 126/126, 42/42, 42/42), so the detection and earliness
  axes are fully reconstructable from allowed evidence. **LR is the exception — 12/42 agree**, so a
  supervised arm's report number is the one that most overstates development support.
- **No development evidence about `R_LOW` exists at all.** It lies entirely in the test block, so every
  statement about detector behaviour on that operating change is `retrospective/report` by construction.
