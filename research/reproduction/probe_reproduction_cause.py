"""Bounded controlled BLAS probe; no source-network or head training."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "research/reproduction/cause_probe"
VARIANTS = (("haswell_2", "HASWELL", 2),
            ("haswell_2_repeat", "HASWELL", 2),
            ("haswell_1", "HASWELL", 1),
            ("sandybridge_2", "SANDYBRIDGE", 2),
            ("sandybridge_1", "SANDYBRIDGE", 1))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def protected():
    roots = [REPO/"results", REPO/"data/generated/prefix_v1",
             REPO/"research/reproduction/strict_mismatch_diagnostic"]
    manifest = {str(p.relative_to(REPO)):sha(p) for root in roots
                if root.exists() for p in sorted(root.rglob("*")) if p.is_file()}
    if (REPO/"COMPETITION.md").is_file(): manifest["COMPETITION.md"]=sha(REPO/"COMPETITION.md")
    return manifest


def contrast(a, b):
    import numpy as np
    with np.load(OUT/(a+".npz"), allow_pickle=False) as left, \
         np.load(OUT/(b+".npz"), allow_pickle=False) as right:
        if set(left.files) != set(right.files):
            raise RuntimeError("child output key sets differ")
        rows = {}
        for name in sorted(left.files):
            x, y = left[name], right[name]
            if x.shape != y.shape or x.dtype != y.dtype:
                raise RuntimeError("child output shape/dtype differs: "+name)
            numeric = x.dtype.kind in "biufc"
            same = np.array_equal(x,y,equal_nan=True) if numeric else np.array_equal(x,y)
            finite = (np.isfinite(x) & np.isfinite(y)) if numeric else None
            delta = np.abs(x[finite].astype(float)-y[finite].astype(float)) if numeric else np.array([])
            changed = ((x!=y) & ~(np.isnan(x)&np.isnan(y))) if numeric else (x!=y)
            rows[name] = dict(shape=list(x.shape), identical=bool(same),
                changed_elements=int(np.count_nonzero(changed)),
                max_absolute_difference=float(delta.max()) if len(delta) else 0.,
                reference_array_sha256=hashlib.sha256(x.tobytes(order="C")).hexdigest(),
                variant_array_sha256=hashlib.sha256(y.tobytes(order="C")).hexdigest())
    return dict(reference=a, variant=b, arrays=rows,
                changed_arrays=sum(not r["identical"] for r in rows.values()),
                identity_changes=sum(r["changed_elements"] for k,r in rows.items()
                                     if k.startswith(("fit_ids__","eval_ids__"))))


def probe():
    from kamp.artifact_storage import archive_file, restore_all
    from kamp.g4_g5_reproduce import verify_freeze
    if OUT.exists():
        raise RuntimeError("probe evidence already exists")
    OUT.mkdir(parents=True)
    restore_all(REPO/"results")
    frozen = verify_freeze()
    before = protected()
    (OUT/"protected_before.json").write_text(json.dumps(before,indent=2)+"\n")
    source_head = git("rev-parse","HEAD")
    import cause_probe_math
    inputs = cause_probe_math.prepare(REPO, OUT)
    start = time.monotonic()
    contexts = {}
    for name, core, threads in VARIANTS:
        env = os.environ.copy()
        env.update(OPENBLAS_CORETYPE=core, OPENBLAS_NUM_THREADS=str(threads),
                   OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONHASHSEED="0")
        with (OUT/(name+"_stdout.txt")).open("w") as log:
            subprocess.run([sys.executable, str(REPO/"research/reproduction/cause_probe_math.py"),
                            "child", name], cwd=REPO, env=env, stdout=log,
                           stderr=subprocess.STDOUT, check=True, timeout=180)
        contexts[name] = json.loads((OUT/(name+"_context.json")).read_text())
        pools = [p for p in contexts[name]["threadpools"] if p.get("internal_api")=="openblas"]
        if not pools:
            raise RuntimeError("child did not expose OpenBLAS runtime")
        if any(p.get("num_threads")!=threads or p.get("architecture","").upper()!=core
               for p in pools):
            raise RuntimeError("requested BLAS controls were not applied: "+name)
    pairs = [("repeatability","haswell_2","haswell_2_repeat"),
             ("threads_haswell","haswell_2","haswell_1"),
             ("threads_sandybridge","sandybridge_2","sandybridge_1"),
             ("kernel_2_threads","haswell_2","sandybridge_2"),
             ("kernel_1_thread","haswell_1","sandybridge_1")]
    comparisons = {label:contrast(a,b) for label,a,b in pairs}
    after = protected()
    if before != after:
        raise RuntimeError("probe changed protected scientific references")
    verify_freeze()
    (OUT/"protected_reference_manifest.json").write_text(json.dumps(before,indent=2)+"\n")
    repeated = comparisons["repeatability"]["changed_arrays"]==0
    if not repeated:
        raise RuntimeError("same controlled process configuration was not repeatable")
    report = dict(status="COMPLETED", source_head=source_head,
        run_id=os.environ.get("GITHUB_RUN_ID"), seconds=time.monotonic()-start,
        no_network_or_head_optimization=True, closed_form_baseline_reconstructed=True,
        inputs=inputs, contexts=contexts, contrasts=comparisons,
        same_configuration_repeatability_passed=repeated,
        protected_files_verified=len(before), frozen_inputs_verified=len(frozen["hashes"]),
        frozen_reference_changed=False, strict_comparison_unchanged=True,
        original_strict_verdict="MISMATCH",
        interpretation_limits=[
            "Controlled backend sensitivity does not identify every historical first differing operation.",
            "Feature arrays and saved networks are fixed; closed-form ModelB statistics are reconstructed.",
            "There is no network/head optimization, selection or tolerance change.",
            "Probe does not compute threshold alarms; discrete equality belongs to the prior actual full replay.",
            "G4 remains REJECT; original G3 B remains fallback."])
    (OUT/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.suffix==".npz" and p.stat().st_size>2000000:
            archive_file(p);p.unlink()
    print(json.dumps(dict(status=report["status"], seconds=report["seconds"],
        contrasts={k:dict(changed_arrays=v["changed_arrays"],identity_changes=v["identity_changes"])
                   for k,v in comparisons.items()}, protected_files_verified=len(before))))


def publish():
    report = json.loads((OUT/"report.json").read_text())
    if report["status"]!="COMPLETED" or report["frozen_reference_changed"]:
        raise RuntimeError("no completed preserved probe to publish")
    guard = json.loads((OUT/"protected_reference_manifest.json").read_text())
    if protected()!=guard:
        raise RuntimeError("protected references changed before publication")
    expected = git("rev-parse","HEAD")
    remote = git("ls-remote","origin","refs/heads/kampye").split()[0]
    if remote!=expected:
        raise RuntimeError("kampye advanced; refusing to overwrite")
    git("add","--","research/reproduction/cause_probe")
    staged = git("diff","--cached","--name-only").splitlines()
    if not staged or any(not p.startswith("research/reproduction/cause_probe/") for p in staged):
        raise RuntimeError("unexpected staged path")
    git("-c","user.name=KAMP reproduction","-c","user.email=reproduction@local",
        "commit","-m","Publish controlled no-training BLAS cause probe evidence")
    git("push","origin","HEAD:refs/heads/kampye")
    published=git("rev-parse","HEAD")
    print(published)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a") as stream: stream.write("sha="+published+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("probe","publish"))
    args = parser.parse_args()
    if args.phase=="probe":
        try:
            probe()
        finally:
            if (OUT/"protected_before.json").is_file():
                guard=json.loads((OUT/"protected_before.json").read_text())
                unchanged=protected()==guard
                (OUT/"preservation_check.json").write_text(json.dumps(dict(unchanged=unchanged,protected_files=len(guard)),indent=2)+"\n")
                if not unchanged: raise RuntimeError("probe changed protected files")
    else:
        publish()
