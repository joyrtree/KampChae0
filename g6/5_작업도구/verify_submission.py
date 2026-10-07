"""Compare an executed submission package with the repository outputs it was renamed from.

Each repository output is mapped to its package path and its text is passed through the
same TEXT_MAP as the code (5_작업도구/build_submission.py); the result must be byte-identical to the
package file. Wall-clock files are listed separately.

    python g6/5_작업도구/verify_submission.py <executed package dir> <out json>
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_submission import REPO, rewrite  # noqa: E402

WALL_CLOCK = {"outputs/tables/baseline_runtime.csv", "outputs/tables/robust_runtime.csv",
              "outputs/tables/early_runtime_determinism.csv", "outputs/tables/run_all_manifest.csv"}
SOURCES = [("results/g3", "outputs/tables"), ("results/g1", "outputs/data_diagnosis"),
           ("results/exp022/run1", "outputs/ablation")]
SUMMARIES = {"EXP-001": "preprocessing_checks", "EXP-003": "baseline_models", "EXP-003b": "model_comparison",
             "EXP-004": "pace_model", "EXP-010": "robustness", "EXP-011": "earliness_interaction"}
SKIP = {"results/g3/exp005_determinism_rerun.csv", "results/g3/exp005_determinism_rerun_pre_revision.csv",
        "results/g1/fig_g1_overview.png",
        "results/g1/11_relations.csv"}  # written by a separate G1 script, not part of the pipeline


def md5(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def main(pkg: Path, out: Path) -> dict:
    pairs = []
    for src, dst in SOURCES:
        for f in sorted((REPO / src).iterdir()):
            rel = f"{src}/{f.name}"
            if f.is_file() and rel not in SKIP:
                pairs.append((rel, f"{dst}/{rewrite(f.name)}"))
    for exp, name in SUMMARIES.items():
        pairs.append((f"research/experiments/{exp}/results.csv", f"outputs/summaries/{name}/results.csv"))
    pairs.append(("data/processed/split_manifest_v1.csv", "data/processed/burst_split_manifest.csv"))
    pairs.append(("results/g3/test_predictions.csv", "test_predictions.csv"))

    rows = []
    for old, new in pairs:
        a = (REPO / old).read_bytes()
        p = pkg / new
        if not p.exists():
            rows.append({"repo": old, "package": new, "status": "MISSING"})
            continue
        b = p.read_bytes()
        if new.endswith((".csv", ".json", ".txt", ".md")):
            a = rewrite(a.decode("utf-8")).encode("utf-8")
        same = md5(a) == md5(b)
        status = "identical" if same else ("wall_clock" if new in WALL_CLOCK else "DIFFERENT")
        rows.append({"repo": old, "package": new, "status": status})
    summary = {s: sum(r["status"] == s for r in rows) for s in ("identical", "wall_clock", "DIFFERENT", "MISSING")}
    res = {"package": str(pkg.name), "compared": len(rows), **summary,
           "problems": [r for r in rows if r["status"] in ("DIFFERENT", "MISSING")], "rows": rows}
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(Path(sys.argv[1]), Path(sys.argv[2]))
    print({k: v for k, v in r.items() if k not in ("rows",)})
