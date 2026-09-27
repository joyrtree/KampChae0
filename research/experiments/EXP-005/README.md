# EXP-005 — the Run-All safety net: one notebook regenerates everything from `data/raw/`

Card: `research/proposals/PIPELINE_v2.md` §9, row EXP-005, **ESSENTIAL (R6, Z1 safety net)** (team-approved at
G2, 2026-09-28). Run by `model-engineer`. Status: **RUN and VERIFIED — the determinism rerun PASSED.**

Headline: `notebooks/RUN_ALL.ipynb` executes top-to-bottom from the two raw CSVs and regenerates **51 output
files**; two clean-kernel executions produced **50/50 md5-identical** files (the 51st is excluded, below). The only output excluded is
`results/g3/exp003_runtime.csv`, which holds wall-clock CPU timings and is declared non-deterministic.

## Reproduction

| Item | Value |
|---|---|
| Command | `jupyter notebook notebooks/RUN_ALL.ipynb` → **Kernel > Restart & Run All**. Headless equivalent actually used: `jupyter nbconvert --to notebook --execute notebooks/RUN_ALL.ipynb` |
| Commit at run time | `f8d2a592c2f9e95b3a41ee7027ce9586a78ca309` (branch `kampye`; working tree adds the four experiment modules, the notebook, `environment.yml`, `requirements.txt`) |
| Logic | none in the notebook. Every algorithm is in `src/kamp/`: `data_audit.py`, `features.py`, `exp001_pipeline.py`, `exp004_failure_readout.py`, `exp003_r2_table.py`. The notebook's code cells only import, call `main()`, read results back from disk, and hash the outputs |
| Config | module-level constants in each module, quoted in the respective experiment README |
| Seeds | `SEEDS = (0, 1, 2)` for the three stochastic arms; the deterministic arms and the whole feature/threshold path use no randomness |
| Runtime | **1 min 55 s** wall for a full clean-kernel Run All, CPU only, single core (card budget: < 20 min) |
| Environment files | `environment.yml` (conda, `name: kamp2026`), `requirements.txt` (pip). Both pin the versions actually used |
| Python / libs | Python 3.11.15, linux-64; numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1, matplotlib 3.10.9, ipykernel 7.3.0, nbconvert 7.17.1 |
| Outputs | `results/g3/run_all_manifest.csv` (the output manifest with md5s), `results/g3/exp005_determinism_rerun.csv` (the two-run comparison), `results/g3/test_predictions.csv` (the test prediction file), plus everything EXP-001/003/004 write |

## Question

Does one entry notebook run top-to-bottom from `data/raw/` and regenerate every EXP-003 table and figure plus
a test prediction file — and does a clean-kernel Run All reproduce them exactly? This is rubric **R6**
("automatically execute everything from data preprocessing through training, inference and result generation in
the same environment") and the **Z1** submission row, and it is the G3 safety net: from the end of this card
the project is submittable.

## Method

**Notebook structure** (`notebooks/RUN_ALL.ipynb`, 7 code cells, no logic):

| Section | What runs | Writes |
|---|---|---|
| 0 | records Python and library versions; verifies both raw CSVs against the SHA-256 hashes in `data/raw/README.md` and **asserts** on mismatch (`rules/DATA.md` §D1) | — |
| 1 | `kamp.exp001_pipeline.main()` — canonicalize → duplicate drop → bursts (`dt > 0.2 s`) → `v_n` for n = 2…10 → join to the split manifest; leakage and causality probes; E3a slopes; freezes the legal low-amplitude run | `results/g3/exp001_*.csv` |
| 2 | `kamp.exp004_failure_readout.main()` — model B's failure readout, thresholds from validation normals only, six budgets, R_LOW breakdown | `results/g3/exp004_*.csv`, `EXP-004/results.csv` |
| 3 | `kamp.exp003_r2_table.main()` — the seven R2 arms, all four prefixes, both operating points, three folds; contingencies, latency, slices, reliability, §E9 checks, the R2 table, the figure, the test prediction file | `results/g3/exp003_*.csv`, `test_predictions.csv`, `fig_exp003_r2.png`, `EXP-003/results.csv` |
| 4 | reads the R2 table and the prediction file **back from disk** and displays them, so what a reader sees is what is on disk | — |
| 5 | md5 of every regenerated file | `results/g3/run_all_manifest.csv` |

Preprocessing → training → inference → result generation are all inside sections 1–3; nothing is done by hand
between them, and no cell depends on state left by a previous session (verified by the clean-kernel runs).

**Test prediction file** — `results/g3/test_predictions.csv`, written by
`kamp.exp003_r2_table.test_prediction_file()`. **804 rows** = 2 operating points × 3 folds × (127 normal test
bursts + 7 abnormal report bursts). "Test data" is defined as exactly the bursts the pooled contingency is
computed over: the normal test block (ids 472–598) plus the fold's abnormal report block. Detector = the
recommended arm **B** at the primary prefix n = 4. Columns the card asked for, plus provenance:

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

**A gap in the prediction file, stated rather than papered over.** The §E5 probability is defined on the score
**at the decision prefix n = 4**, but the §6.1 policy can alarm at n = 2 or n = 3. Three bursts are therefore
missing a probability while still carrying an alarm decision: **14 of 804 rows (1.7%)** have
`predicted_probability` = NaN —

| burst | samples | consequence |
|---|---:|---|
| `N530` (normal test) | 1 | abstains at every check → `alarm = False`, no probability. Internally consistent |
| `N554` (normal test) | 3 | evaluable at n = 2, 3 but not 4 → `alarm = False`, **no probability** |
| `A005` (abnormal, block A, fold 2) | 3 | **`alarm = True` at n = 2, but no probability** — it is counted as a TP and has no probability |

`A005` is the §6.6 footnote burst made concrete: it is detected, at n = 3 under the policy, and it has no
probability because it is undefined at n = 4. All three rows stay in every denominator (§E4), so no metric is
affected, but a reader of the prediction file alone would see an alarm with a blank probability. Closing this
would mean defining the probability at the first evaluable prefix instead of at n = 4, which changes the §E5
target wording and is a **protocol change requiring a gate decision** (§E0) — so it is reported here, not
patched.

**Determinism rerun.** Two full `nbconvert --execute` runs of `notebooks/RUN_ALL.ipynb`, each starting a fresh
kernel, with the output manifest copied after each. The two manifests were joined on `path` and compared by
md5.

## Results `[VERIFIED]`

### 1. The determinism rerun — PASSED

`results/g3/exp005_determinism_rerun.csv` (51 rows: `path`, `determinism`, `bytes_run1`, `md5_run1`,
`bytes_run2`, `md5_run2`, `identical`, `note`).

| | count |
|---|---:|
| output files compared | 51 |
| files required to be identical | **50** |
| of those, **byte-identical (md5)** | **50 / 50 = 100%** |
| declared non-deterministic and excluded | 1 |

**The one excluded file and why.** `results/g3/exp003_runtime.csv` holds the §E4-required CPU time per burst
decision. That is wall clock, so it changes on every run (4368 bytes in run 1, 4361 in run 2). Rather than
drop a required metric or let it break reproducibility, the timings were moved out of every substantive table
into this single file, which the notebook's manifest marks `excluded — wall clock`. Before that change, three
files differed between runs (`exp003_pooled_contingency.csv`, `exp003_r2_comparison_table.csv`,
`EXP-003/results.csv`) and column-wise diffing showed the *only* differing columns were
`cpu_ms_per_burst_decision` and `fit_seconds_per_fold` — no numeric result differed. That diagnosis is what
justified the split; it was not assumed.

Files verified identical include every EXP-001, EXP-003 and EXP-004 CSV, the figure PNG
`fig_exp003_r2.png`, the test prediction file, and all three
`research/experiments/EXP-00*/results.csv`.

### 2. EXP-004's outputs are unchanged by the EXP-003 refactor

EXP-003 needed four EXP-004 functions (`_q_grid`, `fit_policy`, `policy_alarm`, `platt_table`) at prefixes
other than 4, so each gained an optional argument defaulting to the old hard-coded value. The EXP-004 md5s in
the manifest (e.g. `exp004_feature_shift.csv` `c0ff3c2e…`, `exp004_results.csv` `ef909e4c…`) are **identical to
the snapshot taken before the refactor**, so EXP-004's published numbers stand as written.

### 3. Raw-data integrity gate

Section 0 recomputes both SHA-256 hashes and asserts against `data/raw/README.md`
(`press_data_normal.csv` `f2d61cb3…`, `outlier_data.csv` `9fad8c23…`). Both matched on both runs. A Run All on
a different or corrupted data file stops at the first cell instead of silently producing tables.

### 4. Environment files

`environment.yml` (conda, `name: kamp2026`) and `requirements.txt` (pip) pin the exact versions listed under
"Reproduction". **Stated honestly:** the measurement environment had `ipykernel` and `nbconvert` but **not**
`notebook` or `jupyterlab`, so the recorded determinism check is headless `nbconvert --execute`, not a GUI
Kernel > Restart & Run All. `environment.yml` adds `notebook>=7.0` so a judge following the competition's
"Anaconda + Jupyter Notebook" instruction gets a working front end; that added pin is the one line in the env
files that was **not** exercised by the recorded run.

## Success / rejection criterion (§9, verbatim) and whether it was met

> **Reject if** a clean-kernel Run All does not reproduce the tables exactly

**Met, and the card is not rejected.** Two independent clean-kernel Run Alls reproduced 50/50 of the files
required to be identical, byte for byte by md5. The single non-identical file is the wall-clock timing file,
which is declared non-deterministic in the notebook itself, in the module docstring, and here — it is not a
table and it carries no result. No output was patched by hand at any point; the one change made
(moving the timing columns into their own file) is a change to the **code**, after which both runs were
repeated from scratch.

## What the result implies

1. **G3's safety net is in place: the project is submittable from here.** One command regenerates
   preprocessing, training, inference, every table, the figure and the test prediction file, from the
   immutable raw CSVs, in under 2 minutes on one CPU core. R6 has an artifact; Z1 has a prediction file.
2. **Reproducibility is measured, not asserted.** The md5 manifest is itself a regenerated output, so any
   future change that perturbs a number shows up as a changed hash rather than as a quiet drift. A `/retro`
   or a Pass #2 intervention can be checked against `results/g3/exp005_determinism_rerun.csv`.
3. **One real reproducibility hazard was found and fixed, not hidden.** Timings inside result tables made
   three tables non-reproducible. That is exactly the class of defect this card exists to catch, and the fix
   keeps the §E4 metric while restoring byte-identity.
4. **A gap the team should close before submission.** The ZIP row (Z1) also needs a README and the training
   data packaged. This card delivers the code, env files and prediction file; the README/ZIP audit is the
   `reporter`'s row and is still OPEN.

## Planned vs actually run

| Card item | Planned | Run |
|---|---|---|
| one entry notebook running top-to-bottom from `data/raw/` | yes | yes — `notebooks/RUN_ALL.ipynb`, 1 min 55 s |
| regenerates every EXP-003 table and figure | yes | yes, plus every EXP-001 and EXP-004 output |
| imports from `src/kamp/`, no duplicated logic | yes | yes — the notebook's code cells only import, call `main()`, read back, and hash |
| `environment.yml` and `requirements.txt` pinning versions actually used | yes | yes, with the `notebook` caveat stated above |
| test prediction file in `results/g3/` with burst id, split, probability, alarm, alarm prefix | yes | yes — `test_predictions.csv`, 804 rows, plus probability target/status/source columns |
| determinism rerun with clean kernel, md5 comparison, report what is and is not identical | yes | yes — 50/50 identical; 1 file excluded with the reason measured column-by-column |
| **not in the card, added** | — | the raw-data SHA-256 assertion in section 0; `run_all_manifest.csv` as a regenerated output; the pre/post-refactor EXP-004 md5 comparison |
| **not in the card, changed** | — | CPU timings moved out of the result tables into `exp003_runtime.csv` so the tables are byte-reproducible (diagnosed, not guessed — see Results §1) |

## Limitations

The determinism claim covers **this** environment (Python 3.11.15, linux-64, the pinned versions) and two
runs; it is not a cross-platform or cross-version guarantee — `MinCovDet`, `IsolationForest` and
`HistGradientBoosting` results can differ across BLAS or sklearn builds even at a fixed seed, which is why the
three stochastic arms are reported as mean ± sd rather than as single numbers. The GUI "Restart & Run All"
path was not exercised (no `notebook` package in the run environment); the headless equivalent was. The
notebook regenerates results but does not build the submission ZIP.
