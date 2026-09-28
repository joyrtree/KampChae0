# EXP-005 — the Run-All safety net: one notebook regenerates everything from `data/raw/`

Card: `research/proposals/PIPELINE_v2.md` §9, row EXP-005, **ESSENTIAL (R6, Z1 safety net)** (team-approved at
G2, 2026-09-28). Run by `model-engineer`.

This card has been run **twice**, against two different artefact sets. Both records are kept.

| Record | Artefact set | Determinism result | Status |
|---|---|---|---|
| **§A — pre-revision** (2026-09-28, first run) | EXP-001 / 004 / 003 only — 51 files | **50 / 50** md5-identical, 1 declared non-deterministic | superseded as a *claim*, kept as history |
| **§B — post-revision** (2026-09-28, this run) | adds EXP-003b and EXP-010 — **88 files** | **86 / 86** md5-identical, **2** declared non-deterministic | **CURRENT** |

The "47/47" figure that appears in older `STATE.md` text and the "50/50" figure in §A both describe **smaller
artefact sets** than the pipeline now produces. Only §B describes the current Run-All.

---

# §B — CURRENT RECORD (post G3 REVISE): 86 / 86

Status: **RUN and VERIFIED — the determinism rerun PASSED.**

Headline: `notebooks/RUN_ALL.ipynb` executes top-to-bottom from the two raw CSVs and regenerates **88 output
files**; two clean-kernel executions produced **86 / 86** md5-identical files. The 2 files not in that
denominator are `results/g3/exp003_runtime.csv` and `results/g3/exp010_runtime.csv`, both **declared**
non-deterministic with a written reason inside the manifest itself.

## Reproduction

| Item | Value |
|---|---|
| Command | `jupyter notebook notebooks/RUN_ALL.ipynb` → **Kernel > Restart & Run All**. Headless equivalent actually used, twice, each from a fresh kernel: `jupyter nbconvert --to notebook --execute notebooks/RUN_ALL.ipynb --output <run1\|run2>.ipynb` |
| Commit at run time | `3aaeb3b113561fa0bf57cde45953268efe46520f` (branch `kampye`; working tree adds `src/kamp/exp003b_r2_table_revised.py`, `src/kamp/exp010_robustness.py`, `src/kamp/run_all_manifest.py`, the revised `RUN_ALL.ipynb`, `notebooks/EXP-003b.ipynb`, `notebooks/EXP-010.ipynb`) |
| Logic | none in the notebook. Every algorithm is in `src/kamp/`: `data_audit.py`, `features.py`, `exp001_pipeline.py`, `exp004_failure_readout.py`, `exp003_r2_table.py`, `exp003b_r2_table_revised.py`, `exp010_robustness.py`, and `run_all_manifest.py` for the hashing/labelling. The notebook's code cells only import, call `main()`, read results back from disk, and call the manifest builder |
| Config | module-level constants in each module, quoted in the respective experiment README |
| Seeds | `SEEDS = (0, 1, 2)` for the three stochastic arms (EXP-003, EXP-003b, EXP-010); `PERM_SEED = 20260928`, `PERM_REPEATS = 20` for EXP-010's permutation importance. The deterministic arms and the whole feature/threshold path use no randomness |
| Runtime | **423 s (7 min 3 s)** run 1 and **346 s (5 min 46 s)** run 2, wall clock, CPU only, single core (card budget: < 20 min). The increase over §A's 1 min 55 s is EXP-003b's n = 2…10 × 2-threshold-rule sweep plus EXP-010 |
| Environment files | `environment.yml` (conda, `name: kamp2026`), `requirements.txt` (pip) |
| Python / libs | Python 3.11.15, linux-64 x86_64; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1, matplotlib 3.10.9, ipykernel 7.3.0, nbconvert 7.17.1 |
| Outputs | `results/g3/run_all_manifest.csv` (88 rows), `results/g3/exp005_determinism_rerun.csv` (the two-run comparison, 88 rows), `results/g3/test_predictions.csv`, plus everything EXP-001 / 004 / 003 / 003b / 010 write |

## What the notebook now runs, and in what order

Execution order is a **dependency order**, not a preference:

* EXP-003b reads `results/g3/exp003_pooled_contingency.csv` for its reproduction check → **EXP-003 must run first**;
* `kamp.exp010_robustness` imports `fit_policy_amended` and the amended-rule constants from
  `kamp.exp003b_r2_table_revised` → **EXP-003b must be importable first**.

| Section | What runs | Writes | `revision_status` |
|---|---|---|---|
| 0 | records Python and library versions; verifies both raw CSVs against the SHA-256 hashes in `data/raw/README.md` and **asserts** on mismatch (`rules/DATA.md` §D1) | — | — |
| 1 | `kamp.exp001_pipeline.main()` — canonicalize → duplicate drop → bursts (`dt > 0.2 s`) → `v_n` for n = 2…10 → split-manifest join; leakage and causality probes; E3a slopes; the legal low-amplitude run | `results/g3/exp001_*.csv`, `EXP-001/results.csv` (15 files) | `shared_unrevised` |
| 2 | `kamp.exp004_failure_readout.main()` — model B's failure readout, thresholds from validation normals only, six budgets, R_LOW breakdown | `results/g3/exp004_*.csv`, `EXP-004/results.csv` (14 files) | `shared_unrevised` |
| 3 | `kamp.exp003_r2_table.main()` — the seven R2 arms under the **historical shared-`q`** threshold rule, the figure, the test prediction file | `results/g3/exp003_*.csv`, `test_predictions.csv`, `fig_exp003_r2.png`, `EXP-003/results.csv` (21 files) | `historical_pre_revision` |
| 3b | displays the historical R2 table and the prediction file, read back from disk | — | — |
| 4 | `kamp.exp003b_r2_table_revised.main()` — the same seven arms under **both** threshold rules across the full n = 2…10 sweep; `distinct_FP_bursts_of_127`, `degenerate_operating_point`, the unified probability evaluation, the §E9 F1 = 1.0000 decomposition | `results/g3/exp003b_*.csv`, `EXP-003b/results.csv` (17 files) | `current_post_revision` |
| 5 | `kamp.exp010_robustness.main()` — §E11 channel removal, permutation importance, index-only adversarial control, within-day control, sensitivity split B | `results/g3/exp010_*.csv`, `EXP-010/results.csv` (21 files) | `current_post_revision` |
| 6 | displays the current EXP-003b R2 table and the EXP-010 channel-removal summary, read back from disk | — | — |
| 7 | `kamp.run_all_manifest.build_manifest(ROOT)` — hashes and labels all 88 outputs | `results/g3/run_all_manifest.csv` | — |

Preprocessing → training → inference → result generation all live inside sections 1–5; nothing is done by hand
between them, and no cell depends on state left by a previous session (verified by the clean-kernel runs).

## Historical versus current, on disk

`results/g3/` holds two generations of R2 tables and **both** are regenerated by the one pass. The distinction
is machine-readable in `results/g3/run_all_manifest.csv`, column **`revision_status`** (and is repeated in
`exp005_determinism_rerun.csv`), with a `producer` column naming the module that writes each file:

| `revision_status` | Files | Count | Meaning |
|---|---|---:|---|
| `shared_unrevised` | `exp001_*`, `exp004_*`, `EXP-001/results.csv`, `EXP-004/results.csv` | 29 | preprocessing, features and the failure readout. Untouched by the revision; consumed by both generations |
| `historical_pre_revision` | `exp003_*`, `test_predictions.csv`, `fig_exp003_r2.png`, `EXP-003/results.csv` | 21 | the R2 table **as submitted to the G3 gate**, under the shared-`q` rule. This is what `research/reviews/G3_audit.md` audited; kept verbatim so the audit stays checkable, and EXP-003b diffs against it |
| `current_post_revision` | `exp003b_*`, `exp010_*`, `EXP-003b/results.csv`, `EXP-010/results.csv` | 38 | the post-REVISE R2 table (amended threshold rule, full sweep) and the robustness artefacts |

No historical file was deleted or renamed to achieve this labelling.

**One consequence the team must decide on, not a defect of this card:** `results/g3/test_predictions.csv` —
the Z1 submission prediction file — is still written by the **pre-revision** `kamp.exp003_r2_table` module
(detector B at n = 4, shared-`q` rule). EXP-003b writes its own `exp003b_predictions.csv`, but no
post-revision *submission* prediction file has been commissioned. The notebook states this in section 3b.

## Results `[VERIFIED]`

### 1. The determinism rerun — PASSED, 86 / 86

`results/g3/exp005_determinism_rerun.csv` (88 rows: `path`, `producer`, `revision_status`, `determinism`,
`bytes_run1`, `md5_run1`, `bytes_run2`, `md5_run2`, `identical`, `note`).

| | count | denominator |
|---|---:|---|
| output files regenerated and compared | 88 | files the notebook writes |
| files required to be identical | **86** | 88 − 2 declared |
| of those, **byte-identical (md5)** | **86** | **86 / 86 = 100%** |
| declared non-deterministic | 2 | listed below |

Identity holds in every `revision_status` group: 29/29 `shared_unrevised`, 20/20 `historical_pre_revision`
(the 21st is `exp003_runtime.csv`), 37/37 `current_post_revision` (the 38th is `exp010_runtime.csv`).

### 2. The declared non-deterministic files and why

Both are wall clock, and the declaration is **measured, not asserted** — each one really does differ between
the two runs, so the declaration is not covering for a silent failure elsewhere:

| File | Reason | run 1 | run 2 |
|---|---|---|---|
| `results/g3/exp003_runtime.csv` | wall-clock CPU time per burst decision (§E4). The timings were moved out of every substantive EXP-003 table into this file (see §A) so the tables stay byte-identical | 4356 B, `645b6c77…` | 4361 B, `0ed5bdb8…` |
| `results/g3/exp010_runtime.csv` | wall-clock runtime of the EXP-010 pass (§E4). Only the `wall_seconds` column varies; the seed columns `seeds_stochastic_arms = (0, 1, 2)`, `perm_seed = 20260928`, `perm_repeats = 20` are fixed constants | 142 B, `0bd9818b…` | 142 B, `6f056cd1…` |

EXP-003b writes **no** runtime file — its timings are printed only — so it contributes nothing to this list.

Nothing stochastic is on this list. The three stochastic arms (`B_MCD`, `B2_IF`, `GB`) and EXP-010's
permutation importance are all seeded and reproduce byte-for-byte under their declared seeds;
`results/g3/exp010_determinism.csv` additionally records a within-run rerun check
(`max_abs_score_diff_on_rerun = 0.0` for all seven arms, n = 595 scored bursts).

### 3. Coverage is enforced, not trusted

`kamp.run_all_manifest.build_manifest` **asserts** that every file under `results/g3/` and every
`research/experiments/EXP-*/results.csv` is either matched by a producer group or listed in `META_EXCLUDED`.
A future output therefore cannot avoid the determinism check by being forgotten. Two meta-outputs are
deliberately excluded, with the reason recorded in the module:

| Excluded meta-output | Reason |
|---|---|
| `results/g3/run_all_manifest.csv` | the manifest cannot contain its own hash |
| `results/g3/exp005_determinism_rerun.csv` | written by `compare_manifests()` **after** both executions, so it is an output of neither |
| `results/g3/exp005_determinism_rerun_pre_revision.csv` | frozen copy of the §A comparison, kept as history; not regenerated |

§A's manifest counted `exp005_determinism_rerun.csv` as one of its 51 rows and declared it "must be
identical", which was vacuous — it was not rewritten between the two runs, so the check could not fail. That
is one of the three row-count differences between 51 and 88.

### 4. The Run-All reproduces the standalone EXP-003b and EXP-010 runs exactly

Before the two executions, `results/g3/` and all `EXP-*/results.csv` were **emptied**, so this was a
regeneration from `data/raw/` and `data/processed/split_manifest_v1.csv` only, not an overwrite in place.
Comparing what came back against the snapshot taken from the standalone `notebooks/EXP-003b.ipynb` and
`notebooks/EXP-010.ipynb` runs: **every file is md5-identical** except the two runtime files, the
determinism-comparison file and the manifest (the latter two changed format in this card). In particular all
five `research/experiments/EXP-*/results.csv` are identical. The Run-All path and the per-experiment
notebooks therefore produce the same science, not merely similar numbers.

### 5. Raw-data integrity gate

Section 0 recomputes both SHA-256 hashes and asserts against `data/raw/README.md`
(`press_data_normal.csv` `f2d61cb3…`, `outlier_data.csv` `9fad8c23…`). Both matched on both runs.

## Success / rejection criterion (§9, verbatim) and whether it was met

> **Reject if** a clean-kernel Run All does not reproduce the tables exactly

**Met, and the card is not rejected.** Two independent clean-kernel Run Alls reproduced **86 / 86** of the
files required to be identical, byte for byte by md5, starting from an emptied `results/g3/`. The two
non-identical files are wall-clock timing files, declared non-deterministic in the manifest, in the notebook
narration and here; neither is a table and neither carries a result. **No output was patched by hand at any
point**, and nothing was declared non-deterministic in order to make the check pass — both declared files were
verified to actually differ, and everything else was verified to actually agree.

## Planned vs actually run

| Item | Planned | Run |
|---|---|---|
| wire EXP-003b and EXP-010 into the Run-All path | yes | yes — sections 4 and 5, in dependency order 001 → 004 → 003 → 003b → 010 → manifest |
| keep EXP-001/003/004 cells so the historical run stays reproducible | yes | yes — all four historical sections unchanged; `exp003_*` regenerated md5-identical to the pre-wipe snapshot |
| label historical vs post-revision in the manifest and the narration | yes | yes — `revision_status` + `producer` columns in `run_all_manifest.csv` and `exp005_determinism_rerun.csv`; a table in the notebook's title cell and a label in each section heading |
| recompute the determinism manifest from the revised artefact set | yes | yes — 88 rows, rebuilt from scratch; the §A "50/50" and the older "47/47" claims are **not** reused |
| two clean-kernel executions, hash agreement reported | yes | yes — 86/86, 423 s and 346 s |
| **not in the task, added** | — | `src/kamp/run_all_manifest.py` so the manifest/comparison is module logic rather than notebook code; the coverage assertion; the pre-wipe regeneration test (Results §4); `exp005_determinism_rerun_pre_revision.csv` keeping §A's comparison on disk |
| **not in the task, changed** | — | the title cell's module table and the manifest cell were rewritten. The old notebook also carried a **markdown cell containing a verbatim copy of the manifest code** immediately above the real code cell; it was replaced by the section-7 narration rather than left to drift out of sync |
| **not done** | — | no post-revision *submission* prediction file was commissioned (see "Historical versus current" above); `fit_policy_amended` is not applied to `test_predictions.csv`. That is a science decision for the lead, not a reproducibility fix |

## Limitations

The determinism claim covers **this** environment (Python 3.11.15, linux-64, the pinned versions) and two
runs; it is not a cross-platform or cross-version guarantee — `MinCovDet`, `IsolationForest` and
`HistGradientBoosting` results can differ across BLAS or sklearn builds even at a fixed seed, which is why the
stochastic arms are reported as mean ± sd. The GUI "Restart & Run All" path was not exercised (no `notebook`
package in the run environment); the headless equivalent was. The notebook regenerates results but does not
build the submission ZIP. `data/processed/split_manifest_v1.csv` is treated as an **input** (a G1 data-engineer
artefact), not as something the Run All regenerates.

---

# §A — PRE-REVISION RECORD (2026-09-28, first run): 50 / 50

**Kept as history. Its numbers describe a 51-file artefact set that no longer matches the pipeline — do not
quote "50/50" (or the older "47/47") as the current determinism result; quote §B's 86/86.** The comparison
file itself is preserved at `results/g3/exp005_determinism_rerun_pre_revision.csv`.

Headline as written at the time: `notebooks/RUN_ALL.ipynb` executed top-to-bottom from the two raw CSVs and
regenerated **51 output files**; two clean-kernel executions produced **50 / 50** md5-identical files, the
51st being `results/g3/exp003_runtime.csv`, declared non-deterministic (wall clock).

| Item | Value (as of the first run) |
|---|---|
| Commit at run time | `f8d2a592c2f9e95b3a41ee7027ce9586a78ca309` (branch `kampye`) |
| Sections | 0 env/hash gate, 1 EXP-001, 2 EXP-004, 3 EXP-003, 4 display, 5 manifest |
| Runtime | 1 min 55 s wall, CPU only, single core |
| Seeds | `SEEDS = (0, 1, 2)` for the three stochastic arms |

**The reproducibility hazard found and fixed in that run, still in force.** Before the fix, three files
differed between runs (`exp003_pooled_contingency.csv`, `exp003_r2_comparison_table.csv`,
`EXP-003/results.csv`) and column-wise diffing showed the *only* differing columns were
`cpu_ms_per_burst_decision` and `fit_seconds_per_fold` — no numeric result differed. The timings were
therefore moved into `results/g3/exp003_runtime.csv`, a change to the **code**, after which both runs were
repeated from scratch. That split is why §B has a clean 86/86.

**EXP-004's outputs were unchanged by the EXP-003 refactor.** EXP-003 needed four EXP-004 functions
(`_q_grid`, `fit_policy`, `policy_alarm`, `platt_table`) at prefixes other than 4, so each gained an optional
argument defaulting to the old hard-coded value. The EXP-004 md5s (e.g. `exp004_feature_shift.csv`
`c0ff3c2e…`, `exp004_results.csv` `ef909e4c…`) were identical to the pre-refactor snapshot, and they are
**still** identical in §B's manifest — EXP-004's published numbers stand as written.

**The test prediction file**, `results/g3/test_predictions.csv`, written by
`kamp.exp003_r2_table.test_prediction_file()`: **804 rows** = 2 operating points × 3 folds × (127 normal test
bursts + 7 abnormal report bursts). "Test data" is exactly the bursts the pooled contingency is computed over.
Detector = arm **B** at the primary prefix n = 4. Columns:

| Column | Meaning |
|---|---|
| `burst_id`, `recording`, `burst`, `n_samples` | burst identity (from `data/processed/split_manifest_v1.csv`) |
| `split` | `normal_test` or `abnormal_report_block_{A,B,C}` |
| `regime`, `load_proxy` | `R_HIGH`/`R_LOW` and `LOAD_A`/`LOAD_B` — **proxy** condition slices (§C4) |
| `true_label` | 0 normal recording / 1 abnormal recording |
| `detector`, `decision_prefix_n`, `fold`, `operating_point` | which detector, prefix, fold and budget produced this row |
| `score_at_decision_n` | squared Mahalanobis distance at n = 4 |
| **`predicted_probability`** | the §E5 probability |
| `probability_target` | "P(burst belongs to the abnormal recording \| `v₄` of its first 4 samples) — §E5; NOT a field failure probability" |
| `probability_status` | "uncalibrated estimated probability (§6.4: a reliability bin holds 1–4 bursts)" |
| `probability_source` | "Platt on the score (§E5 normal-only path)" |
| **`alarm`** | the sequential-policy decision |
| **`first_alarm_prefix_n`**, `first_alarm_seconds` | the prefix at which it alarmed (NaN if it never did) |
| `abstained` | true if the burst is evaluable at no check; abstentions count as "no alarm" and stay in the denominator (§E4) |
| `unit` | `burst` |

**A gap in the prediction file, stated rather than papered over — still open.** The §E5 probability is defined
on the score **at the decision prefix n = 4**, but the §6.1 policy can alarm at n = 2 or n = 3. **14 of 804
rows (1.7%)** have `predicted_probability` = NaN:

| burst | samples | consequence |
|---|---:|---|
| `N530` (normal test) | 1 | abstains at every check → `alarm = False`, no probability. Internally consistent |
| `N554` (normal test) | 3 | evaluable at n = 2, 3 but not 4 → `alarm = False`, **no probability** |
| `A005` (abnormal, block A, fold 2) | 3 | **`alarm = True` at n = 2, but no probability** — counted as a TP with no probability |

All three rows stay in every denominator (§E4), so no metric is affected. Closing this would mean defining the
probability at the first evaluable prefix instead of at n = 4, which changes the §E5 target wording and is a
**protocol change requiring a gate decision** (§E0) — so it is reported, not patched.

**Environment-file caveat, still in force.** The measurement environment has `ipykernel` and `nbconvert` but
**not** `notebook` or `jupyterlab`, so the recorded determinism check is headless `nbconvert --execute`, not a
GUI Kernel > Restart & Run All. `environment.yml` adds `notebook>=7.0` so a judge following the competition's
"Anaconda + Jupyter Notebook" instruction gets a working front end; that pin is the one line in the env files
not exercised by either recorded run.

## What §A implied, and what still holds

1. **G3's safety net is in place: the project is submittable.** One command regenerates preprocessing,
   training, inference, every table, the figure and the test prediction file from the immutable raw CSVs.
   Still true, now also covering the post-revision artefacts (§B).
2. **Reproducibility is measured, not asserted.** The md5 manifest is itself a regenerated output, so a change
   that perturbs a number shows up as a changed hash rather than as quiet drift. Strengthened in §B by the
   coverage assertion.
3. **The ZIP row (Z1) still needs a README and the training data packaged.** This card delivers code, env
   files and a prediction file; the README/ZIP audit is the `reporter`'s row and is still OPEN.
