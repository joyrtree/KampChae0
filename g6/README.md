# G6 — final report and submission package

Built 2026-10-07 from branch `kampye` (with `kampye-b-next` merged at `2c91748`). The submitted model is the frozen G3 B, presented as **PACE** = classical Mahalanobis distance + four team modules. No model, threshold, feature or calibration was changed at G6.

## What to submit

| Item | Path |
|---|---|
| Source-code ZIP (code + env file + training data + README + test predictions) | `submission/KAMP_PACE_submission.zip` (194 files, 2.9 MB, SHA-256 `72ad54ad321777a5f0496bdfca15ce8075058018b7e66710968f4f9d817cbad8`) |
| Same package, unzipped | `submission/KAMP_PACE_submission/` |
| Final report (PDF, A4, 22 pages) | `report/FINAL_REPORT.pdf` |
| Final report (editable Word) | `report/FINAL_REPORT.docx` (equations are Word OMML objects; LibreOffice does not draw them) |
| Final report (source) | `report/FINAL_REPORT.md` + `report/figures/` (`report/make_figures.py` regenerates the figures from committed results) |

## Verification

`verification/FRESH_RUN.md`: the package copy was re-run from `data/raw/` with headless nbconvert (7 min 39 s, 0 errors). 118/118 deterministic files md5-identical to the shipped files, `test_predictions.csv` identical, EXP-022 ablation rerun 7/7 files identical.

## Gate

`G6_GATE.md` — compliance checklist and the open items the team must decide. Claude does not approve its own gate.
