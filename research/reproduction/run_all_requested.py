"""Execute the original fixed Run-All notebook and preserve prior replay evidence.

No notebook cell, scientific reference, comparator, or tolerance is changed.
The original nbconvert error behavior is retained; report.json records the
actual exit code and the new scientific audit before restoring the old audit.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import traceback

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "research/reproduction/run_all_2026_10_03"
REPLAY = REPO / "results/g5/reproduction"
NOTEBOOK = REPO / "notebooks/G4_G5_RUN_ALL.ipynb"
PRESERVED = ("audit.json", "comparison.csv", "stdout.txt")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def run_requested():
    import kamp.g4_g5_reproduce as producer
    from kamp.artifact_storage import restore_all

    if OUT.exists():
        raise RuntimeError("requested Run-All destination already exists; preserve it")
    restore_all(REPO / "results")
    frozen = producer.verify_freeze()
    head = git("rev-parse", "HEAD")
    original = {name: (REPLAY / name).read_bytes() for name in PRESERVED}
    prior_audit = json.loads(original["audit.json"])
    # Guard the complete reference comparison set as well as all frozen inputs.
    reference_paths = set(frozen["hashes"])
    reference_paths.add("results/g5/final_v3/freeze_manifest.json")
    reference_paths.add(str(NOTEBOOK.relative_to(REPO)))
    reference_paths.update(("src/kamp/g4_g5_reproduce.py","requirements_g4_g5.txt","COMPETITION.md"))
    reference_paths.update(row["path"] for row in prior_audit["files"])
    reference_guard = {p: sha(REPO / p) for p in sorted(reference_paths)}
    notebook_sha = sha(NOTEBOOK)
    OUT.mkdir(parents=True)
    write_json(OUT/"protected_reference_manifest.json",reference_guard)
    cpu_context=subprocess.check_output(["lscpu"],text=True)
    for name, data in original.items():
        (OUT / ("prior_" + name)).write_bytes(data)

    command = [
        sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute",
        "notebooks/G4_G5_RUN_ALL.ipynb",
        "--output", "G4_G5_RUN_ALL.executed.ipynb",
        "--output-dir", str(OUT),
        "--ExecutePreprocessor.timeout=-1",
    ]
    started = time.perf_counter()
    exit_code = None
    execution_error = None
    new_audit = None
    new_audit_written = False
    captured_sha256 = {}
    capture_errors = []
    try:
        with (OUT / "notebook_stdout.txt").open("w") as log:
            completed = subprocess.run(
                command, cwd=REPO, stdout=log, stderr=subprocess.STDOUT,
                env=os.environ.copy(), check=False,
            )
        exit_code = completed.returncode
    except Exception:
        execution_error = traceback.format_exc()
        (OUT / "execution_error.txt").write_text(execution_error)
    finally:
        # Capture actual newly written files, including the audit emitted before
        # an unchanged strict comparison raises its expected mismatch exception.
        for name, data in original.items():
            current = REPLAY / name
            try:
                if current.is_file():
                    generated = current.read_bytes()
                    (OUT / name).write_bytes(generated)
                    captured_sha256[name] = hashlib.sha256(generated).hexdigest()
                    if name == "audit.json":
                        new_audit_written = generated != data
                        if new_audit_written:
                            new_audit = json.loads(generated)
            except Exception:
                capture_errors.append({"file": name, "error": traceback.format_exc()})
        # Restore every prior replay file even if one capture failed.
        restore_errors = []
        for name, data in original.items():
            try:
                (REPLAY / name).write_bytes(data)
            except Exception:
                restore_errors.append({"file": name, "error": traceback.format_exc()})
        restored = all((REPLAY / name).is_file() and
                       (REPLAY / name).read_bytes() == data
                       for name, data in original.items())
        changed = [p for p, digest in reference_guard.items()
                   if not (REPO / p).is_file() or sha(REPO / p) != digest]
        frozen_error = None
        try:
            after_frozen = producer.verify_freeze()
            if after_frozen != frozen:
                raise RuntimeError("frozen manifest changed")
        except Exception:
            frozen_error = traceback.format_exc()

        guarded = restored and not changed and frozen_error is None
        if (not guarded or capture_errors or restore_errors or
                execution_error is not None or new_audit is None):
            status = "ERROR"
        elif new_audit["passed"] and exit_code == 0:
            status = "PASS"
        elif not new_audit["passed"] and exit_code != 0:
            status = "MISMATCH"
        else:
            status = "ERROR"
        versions = {}
        for package in ("numpy", "pandas", "scipy", "scikit-learn", "torch",
                        "matplotlib", "nbconvert", "ipykernel"):
            try:
                versions[package] = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError:
                versions[package] = None
        report = {
            "status": status,
            "request": "User explicitly requested original Run-All execution",
            "source_head": head,
            "github_run_id": os.environ.get("GITHUB_RUN_ID"),
            "notebook": str(NOTEBOOK.relative_to(REPO)),
            "original_notebook_sha256": notebook_sha,
            "notebook_cells_changed": False,
            "original_strict_comparison_unchanged": True,
            "nbconvert_command": command,
            "nbconvert_exit_code": exit_code,
            "nbconvert_allow_errors": False,
            "elapsed_seconds": time.perf_counter() - started,
            "fresh_scientific_audit_written": new_audit_written,
            "files_compared": new_audit["files_compared"] if new_audit else None,
            "files_passed": sum(bool(r["passed"]) for r in new_audit["files"])
                            if new_audit else None,
            "failed_paths": [r["path"] for r in new_audit["files"] if not r["passed"]]
                            if new_audit else [],
            "byte_identity_required": new_audit["byte_identity_required"] if new_audit else None,
            "frozen_inputs_verified": len(frozen["hashes"]),
            "scientific_reference_files_guarded": len(reference_guard),
            "changed_reference_paths": changed,
            "reference_artifacts_changed": bool(changed) or frozen_error is not None,
            "original_reproduction_evidence_preserved": restored,
            "prior_replay_sha256": {
                name: hashlib.sha256(data).hexdigest()
                for name, data in original.items()
            },
            "captured_replay_sha256": captured_sha256,
            "executed_notebook_present":
                (OUT / "G4_G5_RUN_ALL.executed.ipynb").is_file(),
            "execution_error": execution_error,
            "capture_errors": capture_errors,
            "restore_errors": restore_errors,
            "frozen_guard_error": frozen_error,
            "environment": {
                "lscpu": cpu_context,
                "python": platform.python_version(),
                "platform": platform.platform(),
                "packages": versions,
                "thread_environment": {
                    key: os.environ.get(key)
                    for key in ("PYTHONHASHSEED", "OMP_NUM_THREADS",
                                "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
                },
            },
            "scientific_disposition": {
                "g4": "REJECT", "fallback": "original G3 B",
                "new_selection": False, "human_scientific_acceptance": False,
            },
            "limitations": [
                "Headless execution is not a GUI interaction.",
                "A failed default nbconvert execution may not write an executed notebook; actual stdout and scientific audit are retained.",
                "This replay uses the installed environment, not a newly created conda environment.",
                "Earlier diagnostic regenerated files remain separate; this run records the new original audit without changing its comparator.",
            ],
        }
        write_json(OUT / "report.json", report)

    print(json.dumps({
        "status": report["status"], "nbconvert_exit_code": exit_code,
        "files_compared": report["files_compared"],
        "failed_paths": report["failed_paths"],
        "frozen_inputs_verified": report["frozen_inputs_verified"],
        "original_reproduction_evidence_preserved": restored,
    }))
    # A comparison mismatch is captured successfully but remains a failed
    # scientific result. The workflow must publish evidence, then fail the job.
    return 0 if report["status"] in ("PASS", "MISMATCH") else 1


def publish():
    report_path = OUT / "report.json"
    if not report_path.is_file():
        raise RuntimeError("no concrete requested Run-All report to publish")
    report = json.loads(report_path.read_text())
    if (not report["original_reproduction_evidence_preserved"] or
            report["reference_artifacts_changed"]):
        raise RuntimeError("reference preservation guard failed; inspect artifact")
    guard=json.loads((OUT/"protected_reference_manifest.json").read_text())
    if any(not (REPO/p).is_file() or sha(REPO/p)!=digest for p,digest in guard.items()):
        raise RuntimeError("protected scientific references changed before publication")
    expected = git("rev-parse", "HEAD")
    if expected != report["source_head"]:
        raise RuntimeError("local HEAD changed since requested Run-All")
    remote = git("ls-remote", "origin", "refs/heads/kampye").split()[0]
    if remote != expected:
        raise RuntimeError("kampye advanced; refusing to overwrite branch")
    if git("diff", "--cached", "--name-only"):
        raise RuntimeError("pre-existing staged changes; refusing mixed publication")
    relative = str(OUT.relative_to(REPO))
    git("add", "--", relative)
    staged = git("diff", "--cached", "--name-only").splitlines()
    if not staged or any(not p.startswith(relative + "/") for p in staged):
        raise RuntimeError("unexpected staged publication path")
    git("-c", "user.name=KAMP reproduction",
        "-c", "user.email=reproduction@local", "commit",
        "-m", "Record requested original Run-All without changing strict references")
    git("push", "origin", "HEAD:refs/heads/kampye")
    print(git("rev-parse", "HEAD"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("run", "publish", "assert-pass"))
    args = parser.parse_args()
    if args.phase == "run":
        sys.exit(run_requested())
    if args.phase == "publish":
        publish()
    else:
        report=json.loads((OUT/"report.json").read_text())
        if report["status"] != "PASS":
            raise SystemExit("Original strict Run-All: "+report["status"])
