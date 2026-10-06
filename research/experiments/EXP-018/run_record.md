# EXP-018 — run record

The card (`card.md`) is frozen; this file records execution only. Results and reading: `report.md`.

## Card freeze
- `card.md` SHA-256 `678aa56e673872db5699d3eec81a2a830af846b19706953b793108307e33634d`, fixed 2026-10-05T16:36:47+09:00 (`card.sha256`), before the audit module existed or ran.
- Checked inside every run, before and after (`run_meta.json` → `card_hash_ok_before_after = [true, true]` in run1, run2, run3), and again at the end of the session (see Preservation).
- No `card_v2.md`: no correction was needed.

## Order of events (KST, 2026-10-05)
| Time | Event |
|---|---|
| 16:31:48 | `git fetch origin`; `origin/kampye-b-improve` = `6386fdabc8b2bbb47903030469a36437bcc6d5fd` (expected base). Start: branch `kampye` @ `0ca7556`, clean tree, no local `kampye-b-improve` |
| 16:32 | `git checkout -b kampye-b-improve origin/kampye-b-improve`; HEAD = origin = `6386fda…`. Start snapshot of all 783 tracked files (index, size/mtime; SHA-256 of the 780 non-raw files) saved outside the repo; 0 untracked files at start |
| 16:36:47 | card frozen (hash above) |
| 16:40:03–16:40:09 | **run1**, module SHA-256 `012ae4b735a9860fe953e7dd9a752d7233b4e185a076db8ed7ffd8367f077d5d` (v1) → A1–A9 PASS 9 / MISMATCH 0 / NOT VERIFIABLE 0 |
| 16:40:53–16:40:57 | **run2**, same module v1 → same statuses; `--compare run1 run2`: **20/20 files byte-identical** (`results/exp018/determinism_run1_vs_run2.json`) |
| ~16:41 | module edited (v2 `47fe90e7dbd573555a630c4d83dde8a62c373b318ad54316761bb730939201e3`): **additive** `--independent` function only (reason: standing verification rule "independent recomputation of key numbers"; added after run1, not a card criterion); `run`/`compare` code unchanged. `--independent results/exp018/run1` → **22/22 checks pass** (`results/exp018/independent_recomputation.json`) |
| 16:42:02 | **run3** with module v2 → same statuses; `--compare run1 run3`: **20/20 byte-identical** (`determinism_run1_vs_run3.json`), i.e. the edit did not change the run path |

No run failed; no implementation error had to be fixed. No criterion, budget, procedure or data range was changed.

## Commands
```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp018_p4_audit --out results/exp018/run1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp018_p4_audit --out results/exp018/run2
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp018_p4_audit --compare results/exp018/run1 results/exp018/run2
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp018_p4_audit --independent results/exp018/run1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp018_p4_audit --out results/exp018/run3
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv>/bin/python -m kamp.exp018_p4_audit --compare results/exp018/run1 results/exp018/run3
```
(`compare` writes `determinism.json`; each was renamed to the `determinism_runX_vs_runY.json` names above.)

## Environment
- `<venv>`: a virtualenv **outside the repository** (session scratchpad), Python 3.11.15, numpy 2.4.4, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.17.1 (= `requirements.txt` pins). The container's system Python had no pandas. Platform string in each `run_meta.json`.
- Runtime ≈ 4–6 s wall per run (CPU).

## Determinism contract (fixed in the card before running)
- Compared byte-for-byte: every CSV and `audit_status.json`, `input_range_evidence.json`, `input_manifest_restricted.csv` (20 files per run). Floats written with `%.17g` (round-trip exact), fixed row order.
- Excluded: `run_meta.json` (timestamps, wall-clock, argv, module hash).

## Input-range evidence (`results/exp018/run1/input_range_evidence.json`)
- Normal raw file: 944,721 of 1,211,960 bytes consumed by an unbuffered 1-byte reader that stopped after the header + 15,630 data rows (raw `row_index` 0–15,629; last timestamp `2022-07-12 00:59:45.319` = manifest `end_ts` of burst 471). Burst 472's start time is known from manifest metadata only.
- All structure checks true: burst ids exactly 0–471; per-burst length, start and end timestamps equal the manifest; 15,629 kept samples = manifest sum; the one dropped duplicate is the documented raw row 11,565.
- Manifest: 620 rows, 127 skipped (normal 472–598) in the full-column pass; `v_n` frames contain 472 normal + 21 abnormal bursts at every n; every frame is asserted to contain no normal burst > 471.
- Full-file loaders were not called. The abnormal file was read in full (existing loader), used for A10 and the independent check.
- During preparation (before the card), `head -c 300` and `file` read the first ≤ 300 bytes of the normal file (header + rows 0–2, burst 0, inside the allowed range).
- Raw-file hashes were not recomputed (would read test rows); integrity is cited from `results/g1/01_integrity.csv`.

## Reused code and reference files (SHA-256 at base commit `6386fda`)
| File | SHA-256 |
|---|---|
| `src/kamp/exp003b_r2_table_revised.py` | `ee4fc57ac614f8acbe330731dfe8a7368ee02ccf896c1cc0923f8275595b534e` |
| `src/kamp/exp004_failure_readout.py` | `0be0906b105fa7fc380d05f0ba45ad29d0ca230292e81352c1566387b0355553` |
| `src/kamp/exp010_robustness.py` | `013454b77e40fa78960ea24605e5b50305ce77b66c53cc3bc1f13e002a3f708f` |
| `research/g4/iter/g4_iter_eval.py` | `023b065aa62e19dcf84067e107bd260805cea62061b7ee07e868f0168828a5f1` |
| `src/kamp/threshold_order_audit.py` | `1bc020860ff5a2e4a4d0954b33be95799e654f32a0771ae3a7ea446656237423` |
| `src/kamp/features.py` | `757491eb3cf7e599b1182be7b6b0cdff5488eab1d339d77332a23d66a3c67fe1` |
| `src/kamp/data_audit.py` | `989ead5b31b764e3189364419e38ebc3835c0c0cf396b16a2218179fe1b11b7b` |
| `results/g3/threshold_order_thresholds.csv` | `eb567ac6f2278e92578d1381e7ee8579ca18d168e7eea9f6332868421898b128` |
| `results/g3/threshold_order_budget_attribution.csv` | `88625af4410f1c7bb41c721bf8ead14abea32ee5e568b4f1250470c578d8dda1` |
| `results/g3/threshold_order_desc_vs_asc.csv` | `1014a630ed6e799f6f5558e6e3c4e52ceec2075d027cc75c3845a751bada7370` |
| `results/g3/exp010_within_day_control.csv` | `820f10973356558d638375aa8d29e5b7329eba296a1c7e5e34dbdc9f1a6d7f94` |
| `results/g3/exp003b_r2_comparison_table.csv` | `d1a838b67326665d27d6846d32c00eb1119c1e2bb4934fda0c39c570a7828231` |
| `data/processed/split_manifest_v1.csv` | `214cbfe2b5f3d5c57af318797749f27f8cfe25af1ad1c913966effa021cbde10` |

No existing module's `main()` and no existing Run-All was executed; no existing output was regenerated.

## Preservation
See `results/exp018/preservation_check.txt` (written at the end of the session).
