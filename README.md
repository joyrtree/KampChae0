# KampChae0 — KAMP 2026 pump anomaly study

Original G3/raw records are preserved. G4 EXP013 reproduces B; EXP014 is a retained failed paper-equation approximation; EXP015 executes pinned-source adaptations of LfF, CAPMix and IMPACT with chronological controls. This is not a reproduction of their complete published architectures.

EXP015 fails its original alarm-first acceptance rule. HSEQ lowers held actual-normal synthetic-objective BCE relative to uniform HCAP, but the extra-normal HMORE rival has lower loss. Normal loss preference was introduced after the first primary observation and is labelled post-observation. Original G3 B remains the submission fallback. G5 characterizes every fixed candidate; it is not a selection or tuning round.

## Run the G4/G5 reproduction

Use Python3.12.14, CPU, with the exact versions in requirements_g4_g5.txt. Anaconda setup:

```bash
conda env create -f environment_g4_g5.yml
conda activate kamp-g4-g5
python -m ipykernel install --user --name kamp-g4-g5 --display-name "KAMP G4/G5"
python -m nbconvert --to notebook --execute notebooks/G4_G5_RUN_ALL.ipynb --ExecutePreprocessor.timeout=3600 --output G4_G5_RUN_ALL_executed.ipynb --output-dir results/g5/reproduction
```

A non-conda environment can install requirements_g4_g5.txt and use the same notebook. The recorded check uses a fresh source copy inside the installed pinned environment; fresh conda installation and GUI execution are separate, unverified claims. The notebook rebuilds baseline checks, synthetic construction, training, controls, fixed evaluation and reports in an isolated temporary checkout, compares scientific bytes and writes results/g5/reproduction/audit.json. Wall-clock/local-HEAD exceptions are declared before execution in src/kamp/g4_g5_reproduce.py.

The reference snapshot must include results/g5/final_v3/freeze_manifest.json. For a paused pre-G5 checkpoint, complete the fixed freeze/evaluation first according to research/experiments/EXP-016/card.md; do not run the reproduction notebook against an incomplete reference.

Pinned original source retrieval is specified by configs/paper_sources.json and performed by kamp.paper_code; network is needed when its verified cache is absent. Original unlicensed full sources are not rehosted as project-owned code. The exact source substitutions and tests are recorded in research/experiments/EXP-015/card.md and research/reviews/.

Large result files are stored losslessly as .parts directories. Consumers restore complete files and verify every part and full SHA256. To restore manually:

```bash
PYTHONPATH=src python -m kamp.artifact_storage results
```

G3 uses its existing notebooks/RUN_ALL.ipynb and environment files. G4/G5 never overwrite the G3 outputs. The study is not a complete competition submission ZIP.

## Read the evidence

- research/gates/G4_G5_2026-10-02_execution.md: fixed-candidate results, after G5 execution.
- results/g4/sequential_v3/acceptance_checks.csv and development_verdict.json: all registered failures.
- results/g4/sequential_v3/normal_loss_priority_summary.csv: loss, seed variability and all-parent alarms.
- results/g4/sequential_v3/sensitivity_seed_summary.csv: family/severity/onset/prefix sensitivity.
- results/g4/sequential_v3/normal_loss_alarm_tradeoff.png: normal loss versus alarms.
- research/reviews/EXP015_recovered_result_checks.py: independent arithmetic implementation; execution is not an independent human/agent acceptance verdict.
- research/g4/AFTER_FAILURE_RESEARCH_2026-10-02.md: evidence-based next question, not another executed configuration.

There are three measured channels and a timestamp; no separate voltage. Twenty-one abnormal bursts come from one recording. Synthetic shifts are controllable hypotheses, not validated physical failures. n2/n3/n4 means0.1/0.2/0.3seconds of burst observation, with no known physical fault onset or demonstrated maintenance lead time. Real-report outcomes were already consumed during prior research and remain retrospective/date-confounded. Synthetic-objective sigmoid loss is not calibrated field-health probability.
