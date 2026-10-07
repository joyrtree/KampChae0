# G6 fresh Run-All of the submission package

Target: a copy of `g6/submission/KAMP_PACE_submission/` with `results/g3/`, `results/exp022/` and `test_predictions.csv` moved out first, so every compared file was regenerated from `data/raw/`.

- Command: `cd notebooks && python -m nbconvert --to notebook --execute RUN_ALL.ipynb --ExecutePreprocessor.timeout=3600` (headless; GUI Restart & Run All not demonstrated).
- Environment: Python 3.11.17 (pinned 3.11.15), numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1, matplotlib 3.10.9, CPU only.
- Runtime: 21:17:48 → 21:25:27 KST, 2026-10-07 (7 min 39 s). Notebook errors: 0. Both raw SHA-256 checks OK.

| Check | Result |
|---|---|
| Manifest rows (fresh vs shipped) | 121 / 121, no missing or extra paths |
| `must_be_identical` files with equal md5 | **118 / 118** |
| Declared wall-clock files (3) | differ, as declared |
| `test_predictions.csv` md5 fresh = shipped | **yes** (`3f7d6b12f5888f812554920b1b9b8f3e`) |
| EXP-022 ablation rerun in the package (`--out results/exp022/fresh`) vs shipped `run1` | **7 / 7 files identical** |

`run_all_manifest.csv` itself differs only because it lists the md5 of the three wall-clock files. `exp005_determinism_rerun.csv` is a shipped historical file that the notebook does not regenerate.

Files: `fresh_run_comparison.json`, `fresh_run_manifest_comparison.csv`, `fresh_run_nbconvert.log`, `fresh_exp022.log`.
