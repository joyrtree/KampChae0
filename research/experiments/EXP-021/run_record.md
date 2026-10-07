# EXP-021 — run record

Card `research/experiments/EXP-021/card.md`, approved SHA-256 `9d16fa0228cde768a9f52fa15107f5096125ebc88dd854b9379c56d5944b70ba` (user approval message, 2026-10-07). The card and `card.sha256` were not modified. Results: `report.md`.

## Pre-run checks (2026-10-07 KST)
- `card.md` SHA-256 recomputed = approved value = first line of `card.sha256` (`sha256sum -c` OK); rechecked inside every run (before/after, `results/exp021/logs/*_meta.json`: `card_ok_before_after = [true, true]`).
- Branch `kampye-b-next`, HEAD `090cee7a4547debbf737d765be7c44c2d616728c`; tracked diff empty; untracked at start: EXP-021 card 2 files, EXP-018/EXP-020 review ZIPs.
- All 12 reference files of card §11 match their recorded SHA-256.
- Start snapshot (959 files; SHA-256 of all non-raw files; size/mtime of raw files only) saved outside the repository for the preservation check.
- No exception (validation-parser exception of the approval message) was used: no verification failed.

## Environment
Python 3.11.15, numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1 (= `requirements.txt` pins), virtualenv outside the repository. `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`.

## Code
- `src/kamp/exp021_bseq.py` — SHA-256 `c23a58c77b3c8c188afe041eebd2ab113435a9bed6a89a71be9e838c8edf2434` (single version; used by preverify, run1, run2; no change after creation).
- Reuses unchanged: `kamp.exp020_btrack.load_samples / burst_features / Fit / score_rows` (restricted EXP-018 reader inside `load_samples`), `fit_policy_amended`, `policy_alarm`, `WITHIN_DAY`, `_transform`, `frozen_config`, `SEVERITIES`, `case_features`.
- `results/exp021/recompute_verdict.py` — SHA-256 `85bb8a06a74f6aa5823e52e64f67396d26623bd4ae719d2c0117c9dfc0e82f90`. One correction before its first execution: the expected `thresholds.csv` row count was written as 27 and corrected to 18 (3 contexts × 3 arms × 2 budgets); the script had not been run before the correction.

## Order of events (KST, 2026-10-07)
| Time | Event |
|---|---|
| 00:26 | pre-run checks; start snapshot |
| 00:29:00–00:29:12 | `--preverify` (`results/exp021/preverify/`): all 7 verification items PASS; no criterion metric computed |
| 00:29:27 | science-file comparison list (23 files) written to `results/exp021/compared_files.txt` before the first full run |
| 00:29:31–00:29:44 | **run1** (`results/exp021/run1/`), verification PASS, outcome KILL |
| 00:29:45–00:29:59 | **run2** (`results/exp021/run2/`), same code hash |
| ~00:30 | `--compare run1 run2`: **23/23 byte-identical**, no file present in only one run (`results/exp021/determinism.json`) |
| ~00:31 | `recompute_verdict.py` on run1 and run2: criteria 1-5, A/B/C and outcome equal the run; stored alarms reproduced; completeness checks passed (`results/exp021/recompute_run{1,2}.json`) |

## Commands
```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp021_bseq --preverify --out results/exp021/preverify
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp021_bseq --print-science-files   # -> compared_files.txt
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp021_bseq --out results/exp021/run1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp021_bseq --out results/exp021/run2
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp021_bseq --compare results/exp021/run1 results/exp021/run2 --list results/exp021/compared_files.txt
PYTHONDONTWRITEBYTECODE=1 <venv>/bin/python results/exp021/recompute_verdict.py results/exp021/run1   # and run2
```
Runtime ≈ 12–14 s wall per run (CPU). Run metadata is in `results/exp021/logs/` only.

## Verification summary (card §8; `run1/verification_status.json`)
b_n finite and positive (9/9 context × n); B reference values (14/14 items); generator inputs (scales bit-exact, lists equal, M = 167 per direction); B synthetic cases vs EXP-017 (16,700/16,700 cases, 52/52 rate rows, reference CSVs read with `float_precision="round_trip"`); B-MONO = B (16/16 block × budget and case-set comparisons, 28,550 decisions); prefix causality (54/54 checks); boundary handling (short bursts undefined and kept in denominators, no missing value on evaluable bursts, log-floor hits 0, no alarm on bursts undefined at every check).

## Input restriction
Normal data through the EXP-018 restricted reader inside `load_samples` (header + 15,630 rows, bursts 0-471; evidence `run1/input_evidence.json`). No normal 472-598 data, score or prediction row was read or produced; the raw normal file was not hashed. The abnormal recording was read with the existing loader. The preservation check used SHA-256 of non-raw files and size/mtime of raw files only.

## Reading record carried over from card §12
- During the first card draft (2026-10-06) `results/exp018/run1/A10_abnormal_detected.csv` was processed with `awk -F,` over all rows; only column 2 (abnormal_burst) and column 4 (first_alarm_prefix) were printed for rows with budget "1/120" and first_alarm_prefix ≠ 2. awk read entire rows, so the score, threshold and ratio columns were read by the process but were not output or used.
- The score, threshold and ratio columns of that file had already been viewed while writing the EXP-018 report (2026-10-05).
- During the card revision only the header line of the same file was read again.
- During this execution that file was not read.

## Implementation choices (no effect on any card definition)
- Per-burst features via the existing `_prefix_stats` arithmetic (`burst_features`); single-shot children via `case_features` (as EXP-017).
- Budget-curve thresholds at c = 0 and 2 are asserted equal to the main operating-point thresholds.
- Gain and loss comparisons in exact integer arithmetic.
- Single-shot P01/P02 onset-3 children are produced and reported but are not decision cells (card §5).
