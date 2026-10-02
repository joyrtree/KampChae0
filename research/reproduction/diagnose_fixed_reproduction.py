"""Observe an unchanged strict Run-All and preserve actual failed regenerated files.

No scientific source, reference, tolerance or comparison verdict is changed.
The wrapper delegates to the original comparer and records its exact return.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import traceback

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "research/reproduction/strict_mismatch_diagnostic"
REPLAY = REPO / "results/g5/reproduction"
PRESERVED = ("audit.json", "comparison.csv", "stdout.txt")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def json_differences(a, b, prefix="$"):
    rows = []
    if type(a) is not type(b):
        return [dict(path=prefix, expected=a, regenerated=b)]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                rows.append(dict(path=prefix+"."+k, expected=a.get(k), regenerated=b.get(k)))
            else:
                rows.extend(json_differences(a[k], b[k], prefix+"."+k))
    elif isinstance(a, list):
        if len(a) != len(b):
            rows.append(dict(path=prefix+".length", expected=len(a), regenerated=len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            rows.extend(json_differences(x, y, prefix+"["+str(i)+"]"))
    elif a != b:
        rows.append(dict(path=prefix, expected=a, regenerated=b))
    return rows


def csv_differences(expected, regenerated):
    import numpy as np
    import pandas as pd
    options = dict(dtype=str, keep_default_na=False, chunksize=50000)
    rows_a = rows_b = 0
    columns = {}
    a = pd.read_csv(expected, **options)
    b = pd.read_csv(regenerated, **options)
    for x, y in itertools.zip_longest(a, b):
        if x is None or y is None:
            if x is not None: rows_a += len(x)
            if y is not None: rows_b += len(y)
            continue
        rows_a += len(x); rows_b += len(y)
        if list(x.columns) != list(y.columns):
            return dict(expected_rows_so_far=rows_a, regenerated_rows_so_far=rows_b,
                        column_alignment=False, expected_columns=list(x.columns),
                        regenerated_columns=list(y.columns))
        size = min(len(x), len(y))
        for col in x.columns:
            u = x[col].iloc[:size].reset_index(drop=True)
            v = y[col].iloc[:size].reset_index(drop=True)
            different = u.ne(v)
            record = columns.setdefault(col, dict(text_changed_cells=0, numeric_changed_cells=0,
                                                  nonnumeric_changed_cells=0,
                                                  max_absolute_difference=0.0,
                                                  max_relative_difference=0.0,
                                                  examples=[]))
            count = int(different.sum())
            record["text_changed_cells"] += count
            if not count: continue
            uu = pd.to_numeric(u[different], errors="coerce")
            vv = pd.to_numeric(v[different], errors="coerce")
            finite = np.isfinite(uu.to_numpy(float)) & np.isfinite(vv.to_numpy(float))
            numeric_count = int(finite.sum())
            record["numeric_changed_cells"] += numeric_count
            record["nonnumeric_changed_cells"] += count - numeric_count
            if numeric_count:
                ua = uu.to_numpy(float)[finite]; va = vv.to_numpy(float)[finite]
                delta = np.abs(ua-va)
                record["max_absolute_difference"] = max(record["max_absolute_difference"], float(delta.max()))
                relative = delta / np.maximum(np.maximum(np.abs(ua), np.abs(va)), np.finfo(float).tiny)
                record["max_relative_difference"] = max(record["max_relative_difference"], float(relative.max()))
            for ix in different[different].index[:max(0, 3-len(record["examples"]))]:
                record["examples"].append(dict(row=rows_a-len(x)+int(ix), expected=u.loc[ix], regenerated=v.loc[ix]))
    return dict(expected_rows=rows_a, regenerated_rows=rows_b, column_alignment=True,
                changed_columns={k:v for k,v in columns.items() if v["text_changed_cells"]})


def diagnose():
    import numpy as np
    import threadpoolctl
    import torch
    import kamp.g4_g5_reproduce as producer
    from kamp.artifact_storage import archive_file, restore_all
    from kamp.g4_g5_run import FINAL

    if OUT.exists(): raise RuntimeError("diagnostic destination already exists; preserve previous evidence")
    OUT.mkdir(parents=True)
    restore_all(REPO / "results")
    producer.verify_freeze()
    head = run_git("rev-parse", "HEAD")
    reference_files = {name:(REPLAY/name).read_bytes() for name in PRESERVED}
    for name, data in reference_files.items():
        (OUT/("prior_"+name)).write_bytes(data)
    frozen = producer.verify_freeze()
    guard = {p:sha(REPO/p) for p in frozen["hashes"]}
    if guard != frozen["hashes"]: raise RuntimeError("frozen reference guard failed")
    original_compare = producer.compare
    observed = []
    context_before = dict(platform=platform.platform(), machine=platform.machine(),
        python=platform.python_version(), torch_threads=torch.get_num_threads(),
        torch_interop_threads=torch.get_num_interop_threads(), threadpools=threadpoolctl.threadpool_info(),
        environment={k:os.environ.get(k) for k in ("PYTHONHASHSEED","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")})
    try:
        context_before["lscpu"] = subprocess.check_output(["lscpu"], text=True)
    except (OSError, subprocess.CalledProcessError):
        context_before["lscpu"] = None
    with (OUT/"numpy_config.txt").open("w") as f:
        old = sys.stdout
        try: sys.stdout=f; np.show_config()
        finally: sys.stdout=old

    def observed_compare(expected, regenerated, fresh):
        verdict, kind = original_compare(expected, regenerated, fresh)
        rel = str(expected.relative_to(REPO))
        if not verdict:
            row = dict(path=rel, passed=False, comparison=kind,
                       expected_sha256=sha(expected),
                       regenerated_sha256=sha(regenerated) if regenerated.exists() else None)
            if regenerated.exists():
                destination = OUT/"regenerated"/rel
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(regenerated, destination)
                if expected.name.endswith((".csv", ".csv.gz")):
                    row["difference"] = csv_differences(expected, regenerated)
                elif expected.suffix == ".json":
                    row["difference"] = dict(fields=json_differences(
                        json.loads(expected.read_text()), json.loads(regenerated.read_text())))
                if destination.stat().st_size > 2000000:
                    archive_file(destination)
                    destination.unlink()
            observed.append(row)
        return verdict, kind

    producer.compare = observed_compare
    actual_error = None
    diagnostic_audit = None
    try:
        producer.run_fresh()
    except Exception:
        actual_error = traceback.format_exc()
        (OUT/"run_error.txt").write_text(actual_error)
    finally:
        producer.compare = original_compare
        if (REPLAY/"audit.json").read_bytes() != reference_files["audit.json"]:
            diagnostic_audit = json.loads((REPLAY/"audit.json").read_text())
        for name, data in reference_files.items():
            generated = REPLAY/name
            if generated.exists(): shutil.copy2(generated, OUT/("diagnostic_"+name))
            generated.write_bytes(data)
        producer.verify_freeze()

    after = {p:sha(REPO/p) for p in frozen["hashes"]}
    if after != guard: raise RuntimeError("diagnostic changed frozen reference")
    report = dict(status="MISMATCH" if diagnostic_audit is not None and not diagnostic_audit["passed"]
                  else "PASS" if diagnostic_audit is not None else "ERROR",
        source_head=head, run_id=os.environ.get("GITHUB_RUN_ID"),
        original_strict_compare_unchanged=True, frozen_inputs_verified=len(guard),
        frozen_reference_changed=False, original_reproduction_evidence_preserved=True,
        prior_audit_sha256=hashlib.sha256(reference_files["audit.json"]).hexdigest(),
        files_compared=diagnostic_audit["files_compared"] if diagnostic_audit else None,
        failed_files=observed, context_before=context_before,
        context_after=dict(torch_threads=torch.get_num_threads(),
                           torch_interop_threads=torch.get_num_interop_threads(),
                           threadpools=threadpoolctl.threadpool_info()),
        exception_recorded=actual_error is not None,
        scientific_disposition=dict(g4="REJECT", fallback="original G3 B",
                                    new_selection=False, human_scientific_acceptance=False))
    (OUT/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps(dict(status=report["status"], files_compared=report["files_compared"],
                         failed_paths=[r["path"] for r in observed],
                         frozen_inputs_verified=len(guard))))
    if diagnostic_audit is None: raise RuntimeError("diagnostic did not reach comparison; see actual logs")


def publish():
    if not (OUT/"report.json").is_file(): raise RuntimeError("no concrete diagnostic report to publish")
    expected = run_git("rev-parse","HEAD")
    remote = run_git("ls-remote","origin","refs/heads/kampye").split()[0]
    if remote != expected: raise RuntimeError("kampye advanced; refusing to overwrite branch")
    run_git("add","--","research/reproduction/strict_mismatch_diagnostic")
    staged = run_git("diff","--cached","--name-only").splitlines()
    if not staged or any(not p.startswith("research/reproduction/strict_mismatch_diagnostic/") for p in staged):
        raise RuntimeError("unexpected staged path")
    run_git("-c","user.name=KAMP reproduction","-c","user.email=reproduction@local",
            "commit","-m","Preserve exact strict mismatch diagnostics without changing references")
    run_git("push","origin","HEAD:refs/heads/kampye")
    print(run_git("rev-parse","HEAD"))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("diagnose","publish"))
    args=parser.parse_args()
    diagnose() if args.phase=="diagnose" else publish()
