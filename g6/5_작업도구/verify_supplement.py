"""Compare an executed supplementary package with the repository results it was renamed from.

Each repository output is mapped to its package path; its text goes through the same maps as
the code (build_supplement.rewrite) and must then be byte-identical to the package file
(.csv.gz: the decompressed bytes). Files that record wall-clock time, module hashes or the
platform are listed as provenance. For the synthetic-network part (PyTorch, BLAS-dependent)
a file that is not byte-identical is compared numerically: discrete columns must be equal and
continuous values within rtol 1e-6 / atol 1e-9 (the rule the repository used for this track). The same
numeric check is applied to part 1, where three covariance-shrinkage tables differ from the committed
files in the last floating-point digits on a different CPU (the unrenamed repository code gives the same
bytes as the package here).

    python g6/5_작업도구/verify_supplement.py <executed package dir> <out json> [--part 1|2|all]
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_supplement import REPO, rewrite  # noqa: E402

PART1 = [("results/g1/11_relations.csv", "outputs/sec1_channel_relations/channel_relations.csv"),
         ("results/time_axis_check", "outputs/sec1_time_axis_check"),
         ("research/g4/out", "outputs/sec2_channel_union_ensemble"),
         ("research/g4/iter/out", "outputs/sec2_load_mode_feature_variants"),
         ("results/exp017", "outputs/sec2_covariance_shrinkage"),
         ("results/exp018/run1", "outputs/sec2_operating_point_audit/run1"),
         ("results/exp018/independent_recomputation.json", "outputs/sec2_operating_point_audit/independent_recomputation.json"),
         ("results/exp020/run1", "outputs/sec2_adaptive_center_tracking/run1"),
         ("results/exp020/recompute_run1.json", "outputs/sec2_adaptive_center_tracking/recompute_run1.json"),
         ("results/exp021/run1", "outputs/sec2_sequential_score_accumulation/run1"),
         ("results/exp021/recompute_run1.json", "outputs/sec2_sequential_score_accumulation/recompute_run1.json"),
         ("results/alarm_recheck_replay", "outputs/sec4_alarm_recheck_replay")]
PART2 = [("results/g4r", "outputs/sec2_synthetic_nn_train"), ("results/g5r", "outputs/sec2_synthetic_nn_read"),
         ("results/report_numbers_supplementary.csv", "outputs/report_numbers_supplementary.csv")]
SKIP_DIRS = {"logs", "verification"}  # run metadata; reference-file verification is not re-run here
PROVENANCE = {"run_meta.json", "input_evidence.json", "runtime.json", "freeze_manifest.json", "runtime.csv"}
TEXT = (".csv", ".json", ".txt", ".md", ".tsv")
RTOL, ATOL = 1e-6, 1e-9


def pairs(spec) -> list[tuple[str, str]]:
    out = []
    for src, dst in spec:
        p = REPO / src
        if p.is_file():
            out.append((src, dst))
            continue
        for f in sorted(p.rglob("*")):
            rel = f.relative_to(p)
            if f.is_file() and not (set(rel.parts[:-1]) & SKIP_DIRS):
                out.append((f"{src}/{rel.as_posix()}", f"{dst}/{rewrite(rel.as_posix())}"))
    return out


def content(path: Path) -> bytes:
    b = path.read_bytes()
    return gzip.decompress(b) if path.suffix == ".gz" else b


def numeric_match(a: bytes, b: bytes, name: str) -> tuple[bool, str]:
    if not name.endswith((".csv", ".csv.gz")):
        return False, "not a table"
    x = pd.read_csv(io.BytesIO(a), float_precision="round_trip")
    y = pd.read_csv(io.BytesIO(b), float_precision="round_trip")
    if list(x.columns) != list(y.columns) or len(x) != len(y):
        return False, f"shape {x.shape} vs {y.shape}"
    worst, bad = 0.0, []
    for c in x.columns:
        if pd.api.types.is_float_dtype(x[c]) and pd.api.types.is_float_dtype(y[c]):
            u, v = x[c].to_numpy(float), y[c].to_numpy(float)
            same_nan = np.isnan(u) == np.isnan(v)
            ok = same_nan & (np.isnan(u) | np.isclose(u, v, rtol=RTOL, atol=ATOL))
            if not ok.all():
                bad.append(c)
            d = np.abs(u - v)[~np.isnan(u) & ~np.isnan(v)]
            worst = max(worst, float(d.max()) if d.size else 0.0)
        elif not x[c].astype(str).equals(y[c].astype(str)):
            bad.append(c)
    return (not bad), (f"max |diff| {worst:.3g}" if not bad else f"columns differ: {bad[:5]}")


def compare(pkg: Path, spec, tolerant: bool) -> list[dict]:
    rows = []
    for old, new in pairs(spec):
        p = pkg / new
        if not p.exists():
            rows.append(dict(repo=old, package=new, status="MISSING"))
            continue
        a, b = content(REPO / old), content(p)
        if new.endswith(TEXT) or new.endswith(".csv.gz"):
            a = rewrite(a.decode("utf-8")).encode("utf-8")
        if hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest():
            status, note = "identical", ""
        elif Path(new).name in PROVENANCE:
            status, note = "provenance", "run time / platform / module hash"
        elif tolerant:
            ok, note = numeric_match(a, b, new)
            status = "within_tolerance" if ok else "DIFFERENT"
        else:
            status, note = "DIFFERENT", ""
        rows.append(dict(repo=old, package=new, status=status, note=note))
    return rows


def main(pkg: Path, out: Path, part: str = "all") -> dict:
    rows = []
    if part in ("1", "all"):
        rows += [dict(r, part=1) for r in compare(pkg, PART1, tolerant=True)]
    if part in ("2", "all"):
        rows += [dict(r, part=2) for r in compare(pkg, PART2, tolerant=True)]
    keys = ("identical", "within_tolerance", "provenance", "DIFFERENT", "MISSING")
    summary = {k: sum(r["status"] == k for r in rows) for k in keys}
    res = {"package": pkg.name, "part": part, "compared": len(rows), **summary,
           "rule": "text mapped by build_supplement.rewrite; tables that are not byte-identical: discrete columns equal, numeric rtol 1e-6 / atol 1e-9",
           "problems": [r for r in rows if r["status"] in ("DIFFERENT", "MISSING")],
           "not_byte_identical": [r for r in rows if r["status"] not in ("identical",)], "rows": rows}
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    part = args[args.index("--part") + 1] if "--part" in args else "all"
    r = main(Path(args[0]), Path(args[1]), part)
    print({k: v for k, v in r.items() if k not in ("rows", "not_byte_identical")})
    for row in r["not_byte_identical"]:
        print(row["status"], row["package"], row.get("note", ""))
