# EXP-020 — run record

Card `research/experiments/EXP-020/card.md`, approved SHA-256 `6d8c1871d244ab2ebbda694abc216406446fc47e62eb065615b08bb6ab4b519e` (user approval message, 2026-10-05). The card and `card.sha256` were not modified. Results: `report.md`.

## Pre-run checks (2026-10-05, KST)
- `card.md` SHA-256 recomputed = approved value = first line of `card.sha256` (`sha256sum -c` OK). Rechecked inside every run (before/after, `results/exp020/logs/*_meta.json`).
- Branch `kampye-b-improve`, HEAD `6386fdabc8b2bbb47903030469a36437bcc6d5fd`; tracked diff empty; 77 untracked files present at start (EXP-018 73, EXP-018 backup 2, EXP-020 card 2).
- All 12 reference files of card §13 match their recorded SHA-256 (including the EXP-018 restricted-loader module `src/kamp/exp018_p4_audit.py` = `47fe90e7…`).
- Start snapshot (860 files; SHA-256 of all non-raw files; size/mtime of raw files) saved outside the repository for the preservation check. The raw normal file was not hashed or read in full.

## Environment
Python 3.11.15, numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1 (= `requirements.txt` pins), virtualenv outside the repository (session scratchpad). `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`.

## Code
- `src/kamp/exp020_btrack.py` — final SHA-256 `e4361b83c332b398a0a69164803dcede677856bc1dac547057dfe0809badb5ac` (used by preverify, run1, run2).
- `results/exp020/recompute_verdict.py` — SHA-256 `b4b9280e7e92c16e466cac71e43a4b45dc5ef85897117e8bb5c9940d8b7b207f` (independent aggregation/decision check; does not import the main module).

## Order of events (KST)
| Time | Event |
|---|---|
| 22:32 | pre-run checks above; start snapshot |
| 22:38:19–22:38:41 | `--preverify` attempt 1 (module `376e8d53…`): V1, V2, V2-F, V3, V5, V6a, V7 PASS; **V6b FAIL** → stopped, no criterion metric computed. Output kept in `results/exp020/preverify_attempt1_V6b_parser/` |
| ~22:39 | diagnosis (below); fix in the new code only; module → `e4361b83…` |
| 22:39:36–22:39:57 | `--preverify` attempt 2: all 8 verification items PASS (`results/exp020/preverify/`) |
| 22:40:21 | V4 science-file list (29 files) written to `results/exp020/v4_compared_files.txt` before the first full run |
| 22:40:22–22:40:50 | **run1** full (`results/exp020/run1/`), verification PASS again, verdict KILL |
| 22:40:51–22:41:18 | **run2** full (`results/exp020/run2/`), same code hash |
| 22:41 | `--compare run1 run2`: **29/29 byte-identical**, no file present in only one run (`results/exp020/v4_determinism.json`) |
| 22:42 | `recompute_verdict.py` on run1 and run2: criteria 1-8 and outcome equal the run; 80/80 criterion-6a cells and 272/272 criterion-8 cells equal; stored alarms reproduced (0 mismatches) (`results/exp020/recompute_run{1,2}.json`) |

## Implementation error found before any verdict (fixed, recorded)
- **Symptom (attempt 1):** V6b case level 16,700/16,700 equal (alarm, first_alarm_n, detected); aggregated `M_parents` and `injections` equal; `R` bit-exact in only 9/52 rows (max |diff| 1.1e-16).
- **Cause:** the verification code read the EXP-017 reference CSVs with pandas' default float parser, which does not reproduce every stored repr exactly: on `synthetic_detection_rates.csv` 54/252 R values equal Python `float()` of the stored text with the default parser, 252/252 with `float_precision="round_trip"`. With round-trip parsing, the EXP-017 file's R equals a re-aggregation of its own B cases bit-exactly (84/84). The difference was in reading the reference file, not in B's results.
- **Fix:** `float_precision="round_trip"` for both EXP-017 reference reads (new code only). No criterion, tolerance, lambda, gate, split, data range or aggregation unit was changed. V6b then passes bit-exactly (52/52, 16,700/16,700).
- No other code change was made after verification; no error was found after verification.

## Commands
```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp020_btrack --preverify --out results/exp020/preverify
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp020_btrack --print-science-files   # -> v4_compared_files.txt
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp020_btrack --out results/exp020/run1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp020_btrack --out results/exp020/run2
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp020_btrack --compare results/exp020/run1 results/exp020/run2 --list results/exp020/v4_compared_files.txt
PYTHONDONTWRITEBYTECODE=1 <venv>/bin/python results/exp020/recompute_verdict.py results/exp020/run1   # and run2
```
Runtime ≈ 21–28 s wall per run (CPU). Run metadata (times, argv, module hash, card hash before/after) are in `results/exp020/logs/`, never in a science file.

## Input restriction evidence (`run1/input_evidence.json`)
Normal raw file: 944,721 of 1,211,960 bytes consumed by the EXP-018 restricted reader (header + 15,630 rows); burst ids 0-471, lengths, start/end timestamps equal the manifest; the only dropped duplicate is raw row 11,565. Manifest read with bookkeeping columns only, filtered to normal 0-471. No normal 472-598 data, score or prediction row was read or produced. The abnormal recording was read with `load_canonical_bursts("abnormal")`.

## Implementation choices (no effect on any card definition)
- Per-burst features use the existing `_prefix_stats` arithmetic (`kamp.features`) for base runs, clean and injected replays; single-shot children use `case_features` (as EXP-017). V5 shows clean replay = base run with feature/score/state differences of exactly 0.
- `_transform` results are memoized by (burst, card, severity, sign); a pure-function cache, values unchanged.
- Gate index ceil(0.99 m) computed in exact integer arithmetic.
- "Longest consecutive block run" counts consecutive gate blocks among evaluable bursts (non-evaluable bursts neither break nor extend a run).
- Loss / gain thresholds evaluated in exact integer arithmetic (e.g. 100 × (TP_B − TP_T) ≤ 2 × 2M).
- B scores use the `ModelB.score` expression with the center as an argument; lambda = 0 reproduces it exactly (V1 max diff 0).
