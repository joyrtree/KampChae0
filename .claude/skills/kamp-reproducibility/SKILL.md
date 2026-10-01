---
name: kamp-reproducibility
description: Procedure for the KAMP Run-All path and submission audit — one Anaconda-Jupyter entry notebook calling src/ modules that regenerates predictions, tables, and figures, plus the source-code ZIP inventory required by COMPETITION.md (rubric R6, Z1). Use at G3 (skeleton) and G6 (final).
---

# KAMP Reproducibility And Submission Procedure

Requirements: `COMPETITION.md` §2 (R6) and §4.

## Layout
```
src/kamp/          importable logic: io, split, features, models, calibrate, evaluate, report
notebooks/         EXP-###.ipynb per experiment; main.ipynb = evaluator entry point
configs/           one YAML/JSON per experiment and for main
results/           generated predictions, tables, figures (never hand-edited)
environment.yml    or requirements.txt, pinned versions
README.md          how to run after extraction
```

## Skeleton (G3 — safety net)
As soon as A and B exist, make `notebooks/main.ipynb` run end to end: load raw → split → features → train → probability → threshold → test predictions → tables/figures, with seeds and config. From G3 on, the project is always submittable; later work only swaps the model inside it.

## Test prediction file (submission item)
`results/test_predictions.csv`, one row per test burst (or per reported burst under rotation), columns:
`burst_id, recording, split, true_label, model_id, config_hash, decision_prefix_n, anomaly_probability, alarm, first_alarm_prefix_n, first_alarm_seconds, abstained`.
Generated only by `main.ipynb`; the README explains every column and the probability target (`rules/EVALUATION.md` §E5).

## Rules
- Notebook cells call `src/` functions; no duplicated algorithms with different defaults.
- Relative paths only; no hidden manual steps; no dependence on stale kernel state.
- Provide `environment.yml` (Anaconda, as the notice requires) and a matching `requirements.txt`; pin versions; record Python version; CPU only (e.g. CPU build of PyTorch) unless the team decides otherwise.
- Verify headlessly as well as in Jupyter: `jupyter nbconvert --to notebook --execute notebooks/main.ipynb --output main_executed.ipynb` (install `jupyter`/`nbconvert` if missing). A cloud session without conda uses `requirements.txt` for the check and says so.
- Seeds fixed and logged; results written with config hash.
- For methods adopted from papers, read [paper-code](references/paper-code.md) before implementation: official source pin, actual runtime reuse, explicit substitutions and boundary checks precede performance runs. Merely downloading code is not reuse.

## Audit (critic runs it; G6)
1. Fresh copy of the repo (or extracted ZIP) and fresh environment from the env file.
2. Restart kernel, Run All on `main.ipynb`; record wall time.
3. Compare regenerated prediction file and headline tables with the reported ones (hash or stated tolerance).
4. Check the ZIP contains: source code, env file, training data, README, test-data prediction file; README paths work after extraction.
5. Verdict `PASS / REVISE / BLOCK`. No rerun → `NOT VERIFIED`, never `PASS`.
