# Raw Data (immutable)

This folder holds the two supplied CSVs, unchanged. In the harness package they are **empty placeholder files (0 bytes)**; overwrite them with the real files using the same names. Claude cannot edit this folder (`.claude/settings.json`); rules in `rules/DATA.md` §D1. If a file here is empty or its hash does not match, the data engineer stops.

| File | Size (bytes) | SHA-256 (recorded in harness v1) |
|---|---:|---|
| `press_data_normal.csv` | 1211960 | `F2D61CB3B3108F49A3305D2966B3A31F26942AC8AF8FFC9EB531B432B945B0A7` |
| `outlier_data.csv` | 38823 | `9FAD8C238E63DBA3257D8BE32A32362548955C772171A95C0D2AF61B0435ED2E` |

## Direct file check recorded in harness v1 (re-verify at G1)
- Columns: unnamed row index, `TimeStamp`, `AI0_Vibration`, `AI1_Vibration`, `AI2_Current`, `Equipment_state`.
- `press_data_normal.csv`: 20,000 rows, all `Equipment_state = 0`, 2022-07-12 00:00:00.019 → 01:16:55.828.
- `outlier_data.csv`: 600 rows, all `Equipment_state = 1`, 2022-07-17 10:51:07.943 → 10:53:53.540.
- Provisional gap rule `dt > 0.2 s`: 599 normal bursts, 21 abnormal bursts — a segmentation, not 599 runs or 21 failures.
- Dates and states are confounded; there is no observed normal→failure transition and no failure time.

Verify with `sha256sum data/raw/*.csv` (Linux/macOS) or `Get-FileHash data\raw\*.csv` (PowerShell).
