"""Verify the G5R fixed read against the 16 registered EXP-016 outputs (read-only).

Same rule as G4R: discrete decisions identical, continuous values within
rtol 1e-6 / atol 1e-9, provenance columns excluded; not a byte-identity claim.
"""
from __future__ import annotations

import json

import pandas as pd

from kamp.data_audit import ROOT
from kamp.g4r.verify import ATOL, K_LOSS, K_PAIR, K_PRED, K_RES, PASS_LABEL, RTOL, compare_frames, read_table, reference_bytes
from kamp.g5r.read import FINAL, G5R

REF = ROOT / "results" / "g5" / "final_v3"
SPECS = [("locked/predictions.csv.gz", K_PRED), ("locked/results.csv", K_RES), ("locked/paired_errors.csv", K_PAIR),
         ("locked/normal_loss_common_ids.csv", ["case_id", "prefix"]),
         ("retrospective/predictions.csv.gz", K_PRED), ("retrospective/results.csv", K_RES),
         ("retrospective/paired_errors.csv", K_PAIR), ("retrospective/normal_loss_common_ids.csv", ["case_id", "prefix"]),
         ("thresholds.csv", ["scope", "detector", "seed", "budget"]),
         ("retrospective_metrics.csv", ["detector", "seed", "prefix", "budget"]),
         ("normal_loss.csv", K_LOSS), ("normal_loss_summary.csv", ["scope", "mode", "prefix", "budget"]),
         ("retrospective_summary.csv", ["mode", "prefix", "budget"]),
         ("first_alarm_distribution.csv", ["detector", "seed", "budget"]),
         ("onset_absent_alarm_diagnostics.csv", ["scope", "detector", "seed", "family", "severity", "prefix", "budget", "onset"]),
         ("normal_probability_coverage.csv", ["scope", "detector", "seed", "prefix", "budget"])]


def run() -> dict:
    rows = []
    for name, keys in SPECS:
        mine, ref = FINAL / name, REF / name
        result = compare_frames(read_table(mine.read_bytes(), mine.name), read_table(reference_bytes(ref), ref.name),
                                keys, allow_missing=False)
        rows.append(dict(mine=str(mine.relative_to(ROOT)), reference=str(ref.relative_to(ROOT)), keys=",".join(keys),
                         **result))
    table = pd.DataFrame(rows)
    out = G5R / "verification"
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "comparison.csv", index=False, float_format="%.6g")
    passed = bool(table.passed.all())
    summary = dict(status=PASS_LABEL if passed else "FAIL", passed=passed, files_compared=len(table),
                   files_passed=int(table.passed.sum()), cells_compared=int(table.cells_compared.sum()),
                   rows_unmatched=int(table.rows_unmatched.sum()),
                   max_abs_numeric_difference=float(table.max_abs_numeric_difference.max()), rtol=RTOL, atol=ATOL,
                   failed=table.loc[~table.passed, "mine"].tolist(), byte_identity_claimed=False,
                   rule="16 registered EXP-016 outputs; decisions identical; continuous values within rtol/atol")
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return summary
