# EXP-005 — the Run-All safety net: one notebook regenerates everything from `data/raw/`

Card: `research/proposals/PIPELINE_v2.md` §9, row EXP-005, **ESSENTIAL (R6, Z1 safety net)** (team-approved at
G2, 2026-09-28). Run by `model-engineer`.

This card has been run **three times**, against three different artefact sets. All three records are kept.

| Record | Artefact set | Determinism result | Status |
|---|---|---|---|
| **§A — pre-revision** (2026-09-28, first run) | EXP-001 / 004 / 003 only — 51 files | **50 / 50** md5-identical, 1 declared non-deterministic | superseded as a *claim*, kept as history |
| **§B — post-revision** (2026-09-28, second run) | adds EXP-003b and EXP-010 — 88 files | **86 / 86** md5-identical, 2 declared non-deterministic | superseded as a *claim*, kept as history |
| **§C — + retrospective development audit** (2026-09-28, third run) | adds EXP-011 and the threshold-order audit — **118 files** | **115 / 115** md5-identical, **3** declared non-deterministic | **CURRENT** |

Every one of these numerators describes a **different denominator**. The "47/47" figure in older `STATE.md`
text, §A's "50/50" and §B's "86/86" all describe **smaller artefact sets** than the pipeline now produces,
and §C's first figure ("115/115 over 118 files") predates the earliness–false-alarm frontier producer.
**Quote only the current figure below: 118/118 over 121 files.** Nothing earlier may be quoted or "extended".

---

# §C — CURRENT RECORD (post G3 REVISE, + retrospective development audit): 115 / 115

Status: **RUN and VERIFIED — the determinism rerun PASSED.**

Headline: `notebooks/RUN_ALL.ipynb` executes top-to-bottom from the two raw CSVs and regenerates **121 output
files**; two clean-kernel executions, each from an **emptied** output tree, produced **115 / 115**
md5-identical files. The 3 files not in that denominator are `results/g3/exp003_runtime.csv`,
`results/g3/exp010_runtime.csv` and `results/g3/exp011_runtime_determinism.csv`, all **declared**
non-deterministic with a written reason inside the manifest itself.

## Reproduction

| Item | Value |
|---|---|
| Command | `jupyter notebook notebooks/RUN_ALL.ipynb` → **Kernel > Restart & Run All**. Headless equivalent actually used, twice, each from a fresh kernel and an emptied `results/g3/` + deleted `EXP-*/results.csv`: `PYTHONPATH=src jupyter nbconvert --to notebook --execute notebooks/RUN_ALL.ipynb --output <run1\|run2>.ipynb --ExecutePreprocessor.timeout=3600` |
| Commit at run time | `82f5614` (branch `kampye`) **plus uncommitted work**: the new `src/kamp/exp011_backbone_decision.py`, `src/kamp/threshold_order_audit.py`, `notebooks/EXP-011.ipynb`, the `order=` parameter added to `fit_policy_amended`, and this card's own changes (two new `GROUPS` entries + the `retrospective_development_audit` label in `run_all_manifest.py`, two new RA-02 columns in `exp003b_r2_table_revised.py`, the EXP-011 wall-clock split and `WITHIN_DAY` import, and the two new RUN_ALL sections). **Not committed by this card.** |
| Logic | none in the notebook. Every algorithm is in `src/kamp/`: `data_audit.py`, `features.py`, `exp001_pipeline.py`, `exp004_failure_readout.py`, `exp003_r2_table.py`, `exp003b_r2_table_revised.py`, `exp010_robustness.py`, `exp011_backbone_decision.py`, `threshold_order_audit.py`, and `run_all_manifest.py` for the hashing/labelling. The notebook's code cells only import, call `main()`, read results back from disk, and call the manifest builder |
| Config | module-level constants in each module, quoted in the respective experiment README. Frozen protocol values (§E1–§E5) unchanged by this card |
| Seeds | `SEEDS = (0, 1, 2)` for the three stochastic arms (EXP-003, EXP-003b, EXP-010, EXP-011, threshold-order audit); `PERM_SEED = 20260928`, `PERM_REPEATS = 20` for EXP-010's permutation importance. The deterministic arms and the whole feature/threshold path use no randomness |
| Runtime | **466 s (7 min 46 s)** run 1 and **473 s (7 min 53 s)** run 2, wall clock, CPU only, single core (card budget: < 20 min). The increase over §B's 423 s / 346 s is EXP-011 (~90 s) plus the threshold-order audit |
| Environment files | `environment.yml` (conda, `name: kamp2026`), `requirements.txt` (pip) |
| Python / libs | Python 3.11.15, linux-64 x86_64; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1, matplotlib 3.10.9, ipykernel 7.3.0, nbconvert 7.17.1 |
| Outputs | `results/g3/run_all_manifest.csv` (118 rows), `results/g3/exp005_determinism_rerun.csv` (the two-run comparison, 118 rows), `results/g3/test_predictions.csv`, plus everything EXP-001 / 004 / 003 / 003b / 010 / 011 and the threshold-order audit write |

## What the notebook now runs, and in what order

Execution order is a **dependency order**, not a preference:

* EXP-003b reads `results/g3/exp003_pooled_contingency.csv` for its reproduction check → **EXP-003 must run first**;
* `kamp.exp010_robustness`, `kamp.exp011_backbone_decision` and `kamp.threshold_order_audit` all import
  `fit_policy_amended` / the amended-rule constants from `kamp.exp003b_r2_table_revised` → **EXP-003b must be
  importable first**;
* `kamp.exp011_backbone_decision` imports `WITHIN_DAY` from `kamp.exp010_robustness` → **EXP-010 before EXP-011**.

Order: **001 → 004 → 003 → 003b → 010 → 011 → threshold-order → manifest.**

| Section | What runs | Writes | `revision_status` |
|---|---|---|---|
| 0 | records Python and library versions; verifies both raw CSVs against the SHA-256 hashes in `data/raw/README.md` and **asserts** on mismatch (`rules/DATA.md` §D1) | — | — |
| 1 | `kamp.exp001_pipeline.main()` | `results/g3/exp001_*.csv`, `EXP-001/results.csv` (15 files) | `shared_unrevised` |
| 2 | `kamp.exp004_failure_readout.main()` | `results/g3/exp004_*.csv`, `EXP-004/results.csv` (14 files) | `shared_unrevised` |
| 3 | `kamp.exp003_r2_table.main()` | `results/g3/exp003_*.csv`, `test_predictions.csv`, `fig_exp003_r2.png`, `EXP-003/results.csv` (21 files) | `historical_pre_revision` |
| 3b | displays the historical R2 table and the prediction file, read back from disk | — | — |
| 4 | `kamp.exp003b_r2_table_revised.main()` | `results/g3/exp003b_*.csv`, `EXP-003b/results.csv` (17 files) | `current_post_revision` |
| 5 | `kamp.exp010_robustness.main()` | `results/g3/exp010_*.csv`, `EXP-010/results.csv` (21 files) | `current_post_revision` |
| 6 | displays the current EXP-003b R2 table and the EXP-010 channel-removal summary, read back from disk | — | — |
| **7 (new)** | `kamp.exp011_backbone_decision.main()` — the selection-safe backbone decision audit (4 axes + Pareto view), the early-detection frontier, the §E11 two-variable interaction grid and its two figures | `results/g3/exp011_*.csv`, `early_detection_frontier.csv`, `fig_exp011_interaction_2d_{development,report}.png`, `EXP-011/results.csv` (23 files) | `retrospective_development_audit` |
| **8 (new)** | `kamp.threshold_order_audit.main()` — all 6 descent orders at n = 4 for all 7 arms at both budgets; **the default order is unchanged**, so sections 4–6 are unaffected | `results/g3/threshold_order_*.csv` (7 files) | `retrospective_development_audit` |
| 9 | `kamp.run_all_manifest.build_manifest(ROOT)` — hashes and labels all 121 outputs | `results/g3/run_all_manifest.csv` | — |

Sections 1–5 and 7–8 do all preprocessing, training, inference and result generation; nothing is done by hand
between them, and no cell depends on state left by a previous session (verified by the clean-kernel runs).

## The labelling scheme: historical / current / retrospective-development

`results/g3/` now holds **three kinds** of artefact at once and all of them are regenerated by the one pass.
The distinction is machine-readable in `results/g3/run_all_manifest.csv`, column **`revision_status`**, with
its meaning spelled out per row in the new **`revision_status_meaning`** column and the vocabulary owned by
`kamp.run_all_manifest.REVISION_STATUS`. `build_manifest` **asserts** that no label outside that vocabulary
reaches the manifest.

| `revision_status` | Producer(s) | Count | Meaning |
|---|---|---:|---|
| `shared_unrevised` | `kamp.exp001_pipeline`, `kamp.exp004_failure_readout` | 29 | preprocessing, features and model B's failure readout. Untouched by the G3 REVISE decision and consumed by every later generation |
| `historical_pre_revision` | `kamp.exp003_r2_table` | 21 | the R2 table **as submitted to the G3 gate**, under the shared-`q` rule. What `research/reviews/G3_audit.md` audited; kept verbatim so the audit stays checkable, and EXP-003b diffs against it. **Not the current headline** |
| `current_post_revision` | `kamp.exp003b_r2_table_revised`, `kamp.exp010_robustness` | 38 | the current headline R2 table under the amended validation-only rank-descent rule, plus the robustness artefacts. **These are the numbers the report quotes** |
| **`retrospective_development_audit`** (new) | `kamp.exp011_backbone_decision`, `kamp.threshold_order_audit` | **30** | **development evidence produced AFTER `research/reviews/G2_holdout_consumption_audit.md`** established that no block in this dataset is untouched. They re-derive *how a choice was made* — which backbone (EXP-011), and how much of the amended rule is its arbitrary descent order (RA-09) — on **selection/development evidence only**, and every EXP-011 row carries its own `evidence_status`. They change **no headline number** and set **no threshold**: they are audit artefacts about the development history, not a third R2 result |

No historical file was deleted or renamed to achieve this labelling.

**One consequence the team must decide on, not a defect of this card:** `results/g3/test_predictions.csv` —
the Z1 submission prediction file — is still written by the **pre-revision** `kamp.exp003_r2_table` module
(detector B at n = 4, shared-`q` rule). No post-revision *submission* prediction file has been commissioned.

## Results `[VERIFIED]`

### 1. The determinism rerun — PASSED, 115 / 115

`results/g3/exp005_determinism_rerun.csv` (118 rows: `path`, `producer`, `revision_status`, `determinism`,
`bytes_run1`, `md5_run1`, `bytes_run2`, `md5_run2`, `identical`, `note`). Computed by
`kamp.run_all_manifest.compare_manifests()` joining the two runs' manifests on `path`, then
`verdict()`; numerator = rows with `determinism == must_be_identical` **and** `md5_run1 == md5_run2`,
denominator = rows with `determinism == must_be_identical`.

| | count | denominator |
|---|---:|---|
| output files regenerated and compared | 118 | files the notebook writes |
| files required to be identical | **115** | 118 − 3 declared |
| of those, **byte-identical (md5)** | **115** | **115 / 115 = 100%** |
| declared non-deterministic | 3 | listed below; each verified to actually differ |

Identity holds in every group — `revision_status`: 29/29 `shared_unrevised`, 20/20 `historical_pre_revision`,
37/37 `current_post_revision`, 29/29 `retrospective_development_audit`. By producer: `exp001_pipeline` 15/15,
`exp004_failure_readout` 14/14, `exp003_r2_table` 20/21, `exp003b_r2_table_revised` 17/17,
`exp010_robustness` 20/21, `exp011_backbone_decision` 22/23, `threshold_order_audit` 7/7 (the three
non-identical ones are the declared runtime files). All **three** PNG figures are byte-identical.

### 2. The declared non-deterministic files and why

All three are wall clock, and each declaration is **measured, not asserted** — each one really does differ
between the two runs, so no declaration is covering for a silent failure:

| File | Reason | run 1 | run 2 |
|---|---|---|---|
| `results/g3/exp003_runtime.csv` | wall-clock CPU time per burst decision (§E4); timings were moved out of every substantive EXP-003 table into this file (see §A) | 4357 B, `4f71dc01…` | 4361 B, `6949d97d…` |
| `results/g3/exp010_runtime.csv` | wall-clock runtime of the EXP-010 pass (§E4). Only `wall_seconds` varies; the seed columns `seeds_stochastic_arms = (0, 1, 2)`, `perm_seed = 20260928`, `perm_repeats = 20` are fixed constants | 142 B, `9c71ee6d…` | 142 B, `ed9e3671…` |
| **`results/g3/exp011_runtime_determinism.csv`** (new) | wall-clock fit/score time per fold and per burst decision for the three backbones (§E4). Only the four second/millisecond columns vary; `declared_stochastic`, `rerun_reproduces_scores_exactly` and `determinism_note` are fixed | 588 B, `7ac864f1…` | 584 B, `461e88a8…` |

EXP-003b and the threshold-order audit write **no** runtime file — their timings are printed only.

Nothing stochastic is on this list. The stochastic arms (`B_MCD`, `B2_IF`, `GB`) and EXP-010's permutation
importance are all seeded and reproduce byte-for-byte under their declared seeds.

### 3. What had to be fixed to get 115 / 115

**`research/experiments/EXP-011/results.csv` was not deterministic as delivered.** It carried a
`cpu_ms_per_burst_decision` column read straight from the wall-clock timing frame, so a substantive results
table would have differed between runs — EXP-011's own README had already recorded this as "19 of 21 files
byte-identical, the 2 that differ are the wall-clock files **and `results.csv`**".

Rather than declare a results table non-deterministic, the **code** was fixed with exactly the split §A made
for EXP-003: the timing number was removed from the table and replaced by a constant pointer column
`cpu_ms_per_burst_decision_source = "results/g3/exp011_runtime_determinism.csv (wall clock, declared
non-deterministic)"`. Both executions were then run from scratch. Verified column-wise against the pre-fix
snapshot: 12 rows before and after, **every shared column identical**, one column removed, one added. No
EXP-011 number changed.

No output was patched by hand at any point.

### 4. The Run-All reproduces the standalone runs exactly, and touched no other experiment

Before the two executions `results/g3/` and all `EXP-*/results.csv` were **emptied**, so this was a
regeneration from `data/raw/` and `data/processed/split_manifest_v1.csv` only. Comparing run 1's output
against the snapshot taken before this card's code changes (121 files):

| | count | which |
|---|---:|---|
| md5-identical to the pre-change snapshot | **113** | everything EXP-001 / 003 / 004 / 010 write, and 20 of EXP-011's 23 files, and all 7 threshold-order files |
| changed **by design**, verified column-wise | 3 | `exp003b_r2_comparison_table.csv` and `EXP-003b/results.csv` (2 columns added, all 28 rows and every pre-existing column identical); `EXP-011/results.csv` (1 wall-clock column removed, 1 pointer column added, 12 rows, every other column identical) |
| changed because they are wall clock or hash it | 4 | the 3 declared runtime files + `run_all_manifest.csv` |

So the historical run stays reproducible: **every `exp003_*`, `exp004_*`, `exp001_*` and `exp010_*` file came
back byte-identical to what was on disk before this card touched the code.**

### 5. Why the manifest file itself changes between runs (RA-13)

`run_all_manifest.csv` stores the md5 of **every** row, including the three files declared
non-deterministic. Those md5s differ between two clean-kernel runs by construction, so the manifest's own
bytes differ too. This is intended — a manifest that hashed only the reproducible files would hide the
declared ones — but it has two consequences, now written into `kamp.run_all_manifest`'s module docstring and
into `META_EXCLUDED`'s reason strings and narrated in notebook section 9:

1. the manifest can never be a row of itself, which is why it sits in `META_EXCLUDED` rather than in a
   producer group; and
2. **the determinism claim is made over the manifest's ROWS** (by `compare_manifests()`), **never over the
   manifest file's own bytes.** The same applies to `exp005_determinism_rerun.csv`, which copies those
   differing md5 pairs.

Neither file is therefore evidence of drift when its hash changes; only a `must_be_identical` **row** that
differs is.

### 6. Coverage is enforced, not trusted — and the coverage assertion had fired

`build_manifest` **asserts** that every file under `results/g3/` and every
`research/experiments/EXP-*/results.csv` is either matched by a producer group or listed in `META_EXCLUDED`.
Before this card that assertion **was failing**: the 23 EXP-011 outputs and the 7 threshold-order outputs were
in no group. The assertion was doing its job. It was fixed by **wiring the producers in** (two new `GROUPS`
entries, in dependency order after EXP-010), not by widening `META_EXCLUDED`. `META_EXCLUDED` still holds
exactly the same three meta-outputs as in §B.

### 7. RA-02 carry-over into the R2 comparison table

`kamp.exp003b_r2_table_revised` already computed `threshold_vs_test_max_per_check`, but only inside
`exp003b_e9_f1_one_decomposition.csv`, so a reader of `exp003b_r2_comparison_table.csv` alone saw only
`degenerate_operating_point = False` and could read a zero report FP as proved robustness. Two columns were
added to that table (and therefore to `EXP-003b/results.csv`), computed per row over all 3 folds at the
primary prefix, for reporting only — no threshold, no selection, no recomputation of any result:

* **`threshold_vs_test_max_per_check`** — e.g. for B at 6/120, `k=2: thr above the whole normal test block in
  3/3 folds | k=3: … 3/3 folds | k=4: … 3/3 folds`;
* **`zero_report_fp_reading`** — for every `FP_of_381 = 0` row, the sentence
  *"…`degenerate_operating_point = False` is a VALIDATION-only statement (§E3, 120 validation bursts); it does
  not certify the point on the report/test block. The threshold still sits above the ENTIRE normal test block
  at 3/3 checked prefixes in all 3 folds, so a zero report FP here must NOT be read as proved robustness.
  Out-of-fit-region false alarms are reported separately by EXP-010's within-day control."*

All 28 rows and every pre-existing column are unchanged.

### 8. Raw-data integrity gate

Section 0 recomputes both SHA-256 hashes and asserts against `data/raw/README.md`
(`press_data_normal.csv` `f2d61cb3…`, `outlier_data.csv` `9fad8c23…`). Both matched on both runs.

## Success / rejection criterion (§9, verbatim) and whether it was met

> **Reject if** a clean-kernel Run All does not reproduce the tables exactly

**Met, and the card is not rejected.** Two independent clean-kernel Run Alls reproduced **115 / 115** of the
files required to be identical, byte for byte by md5, starting from an emptied `results/g3/`. The three
non-identical files are wall-clock timing files, declared non-deterministic in the manifest, in the notebook
narration and here; none is a table and none carries a result. **No output was patched by hand**, and nothing
was declared non-deterministic in order to make the check pass — the one table that was not reproducible
(`EXP-011/results.csv`) was fixed **in code** and both runs redone from scratch.

## Planned vs actually run

| Item | Planned | Run |
|---|---|---|
| wire EXP-011 and the threshold-order audit into the Run-All path, in dependency order | yes | yes — new sections 7 and 8; order 001 → 004 → 003 → 003b → 010 → 011 → threshold-order → manifest |
| keep the EXP-001 / 004 / 003 / 003b / 010 cells exactly as they are | yes | yes — unchanged; all their outputs came back md5-identical to the pre-change snapshot |
| fix the failing coverage assertion by adding producer groups, not exclusions | yes | yes — 2 new `GROUPS` entries; `META_EXCLUDED` unchanged |
| a third `revision_status` label distinguishing retrospective development evidence | yes | yes — `retrospective_development_audit`, plus a `revision_status_meaning` column and a `REVISION_STATUS` vocabulary the builder asserts against |
| document why the manifest itself changes (RA-13) | yes | yes — module docstring, `META_EXCLUDED` reasons, notebook section 9, §C.5 above |
| RA-02 column carry-over into `exp003b_r2_comparison_table.csv` | yes | yes — 2 columns, §C.7 above; no result recomputed |
| import EXP-010's `WITHIN_DAY` into EXP-011 instead of re-declaring it | yes | yes — outputs verified unchanged (all EXP-011 files except `results.csv` are md5-identical to the pre-change snapshot) |
| two clean-kernel executions, hash agreement reported on the **new** denominator | yes | yes — **118 / 118** over 121 files (3 declared wall-clock). Re-verified 2026-09-29 after the earliness–false-alarm frontier producer was added; the earlier 115/115 and §B's 86/86 are **superseded, not extended** |
| **not in the task, had to be done** | — | `EXP-011/results.csv` was not deterministic (wall-clock column); fixed in code and both runs redone (§C.3). `research/experiments/EXP-011/README.md` §0 `Runtime` / `Determinism` rows were corrected to match (its old row said "19 of 21, `results.csv` differs"), and a `Wired into Run-All` row added |
| **not done** | — | no commit (instructed); no post-revision *submission* prediction file commissioned; G4 not started, no C mechanism selected, no experiment's science changed |

## Limitations

The determinism claim covers **this** environment (Python 3.11.15, linux-64, the pinned versions) and two
runs; it is not a cross-platform or cross-version guarantee — `MinCovDet`, `IsolationForest` and
`HistGradientBoosting` results can differ across BLAS or sklearn builds even at a fixed seed, which is why the
stochastic arms are reported as mean ± sd. The GUI "Restart & Run All" path was not exercised (no `notebook`
package in the run environment); the headless equivalent was. The notebook regenerates results but does not
build the submission ZIP. `data/processed/split_manifest_v1.csv` is treated as an **input** (a G1
data-engineer artefact), not as something the Run All regenerates.

---

# §B — POST-REVISION RECORD (2026-09-28, second run): 86 / 86

**Kept as history. Its 88-file artefact set no longer matches the pipeline — quote the current 118/118 over
121 files, not 86/86 and not the superseded 115/115.**

Status as written at the time: RUN and VERIFIED — the determinism rerun PASSED.

Headline as written at the time: `notebooks/RUN_ALL.ipynb` executes top-to-bottom from the two raw CSVs and
regenerates **88 output files**; two clean-kernel executions produced **86 / 86** md5-identical files. The 2 files not in that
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
quote "50/50" (or the older "47/47") as the current determinism result; quote §C's 115/115.** The comparison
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


---

## §D — 2026-09-29 re-verification, after the final re-audit

One producer was added under the final REVISE: the pre-registered earliness-vs-false-alarm frontier
(`results/g3/exp011_earliness_fp_frontier.csv` + figure), built to answer FA-01 — whether B and B_MCD had
ever been compared at a **matched** within-day false-alarm rate. Two corrections also landed in the headline
R2 table (measured per-fold Platt prevalence, Brier mean ± sd, `evidence_status`).

**Re-verified from an emptied output tree, two clean-kernel `nbconvert --execute` runs:**

| | count |
|---|---:|
| files compared | **121** |
| required to be identical | **118** |
| **byte-identical (md5)** | **118 / 118 = 100%** |
| declared non-deterministic (wall-clock, §E4) | 3 |

`revision_status`: `shared_unrevised` 29 · `historical_pre_revision` 21 · `current_post_revision` 39 ·
`retrospective_development_audit` 32.

**No substantive value moved.** Compared against the pre-run snapshot, 110 of 117 comparable files are
byte-identical; the 7 that differ are the 3 declared wall-clock files, the manifest and determinism report
that hash them, and the two tables carrying the prevalence fix — where `calib_prevalence` is the **only**
changed column. No TP/FP/FN/TN, threshold, F1, latency or probability value changed.
