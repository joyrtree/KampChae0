"""One bounded remote continuation of the frozen G5 read and notebook replay.

No scientific source, candidate configuration or fitting rule is changed here.
This utility lives outside the frozen source/script enumeration.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
FINAL = ROOT / "results/g5/final_v3"
RECORD = ROOT / "research/reproduction"
REVIEW = "research/reviews/EXP016_2026-10-02_independent_checks.py"
MANIFEST = ROOT / "research/checkpoints/2026-10-02_G5_DELIVERY_MANIFEST.json"
SCIENCE = [
    "first_alarm_distribution.csv", "locked/normal_loss_common_ids.csv",
    "locked/paired_errors.csv", "locked/predictions.csv.gz", "locked/results.csv",
    "normal_loss.csv", "normal_loss_summary.csv", "normal_probability_coverage.csv",
    "onset_absent_alarm_diagnostics.csv", "retrospective/normal_loss_common_ids.csv",
    "retrospective/paired_errors.csv", "retrospective/predictions.csv.gz",
    "retrospective/results.csv", "retrospective_metrics.csv",
    "retrospective_summary.csv", "thresholds.csv",
]
EXPECTED = {
    "locked/paired_errors.csv": "a53870a00aa85242056f78ab528c3ee8816b36cc097c90a31cd7e5c8dd0b6e31",
    "locked/predictions.csv.gz": "94f8e377c84dc5757c1465a2bfcffc6b0cfc30bead6c4fa889222b7c8bf986ea",
    "retrospective/predictions.csv.gz": "5b459b05ed5e0229db47b344b66bc02ff511355cd0e88f7efd68cf9f8e2a57db",
    "first_alarm_distribution.csv": "61db53c71dbd6b239866f412b6b7f8501bc6415fd538999514889131fff70fc2",
}
PINS = {
    "numpy": "2.3.5", "pandas": "2.2.3", "scipy": "1.17.0",
    "sklearn": "1.8.0", "matplotlib": "3.10.8", "torch": "2.14.1+cpu",
    "nbconvert": "7.17.1", "ipykernel": "7.3.0",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def verify():
    from kamp.artifact_storage import restore_all
    restored = restore_all(ROOT / "results")
    freeze = json.loads((FINAL / "freeze_manifest.json").read_text())
    if len(freeze["hashes"]) != 114:
        raise RuntimeError("unexpected fixed-input count")
    for path, expected in freeze["hashes"].items():
        if sha(ROOT / path) != expected:
            raise RuntimeError("frozen input changed: " + path)
    if sha(FINAL / "freeze_manifest.json") != "2d307bfa7c0a5931963a311d4f6d3cddd284c503383fb0d6cd50187e20da1334":
        raise RuntimeError("different freeze manifest")
    return restored


def versions():
    if platform.python_version() != "3.12.14":
        raise RuntimeError("Python pin changed")
    actual = {name: importlib.import_module(name).__version__ for name in PINS}
    if actual != PINS:
        raise RuntimeError("dependency pin changed: " + repr(actual))
    return {"python": platform.python_version(), **actual}


def state(paragraphs):
    path = ROOT / "STATE.md"
    old = path.read_text()
    start = old.index("## Latest update")
    end = old.index("Updated: 2026-09-30", start)
    path.write_text(old[:start] + "## Latest update — 2026-10-02 (supersedes historical sections below)\n\n"
                    + paragraphs + "\n\n" + old[end:])


def decision(title, text):
    path = ROOT / "research/DECISIONS.md"
    path.write_text(path.read_text().rstrip() + "\n\n## 2026-10-02 — " + title + "\n\n" + text + "\n")


def scientific_paths():
    return ["results/g5/final_v3/" + name for name in SCIENCE]


def score():
    RECORD.mkdir(parents=True, exist_ok=True)
    installed = versions()
    restored = verify()
    if sha(ROOT / REVIEW) != "eaed268e29d7a788ab1bcb61e4116088ef036b55e0b6f5e21696f53e5ef65703":
        raise RuntimeError("different independent reviewer")
    for test in ("test_paper_code.py", "test_prefix_sequential.py", "test_g4_g5_gate.py"):
        run("scripts/" + test)
    from kamp.g4_g5_run import run_final
    from kamp.g4_g5_report import generate
    from kamp.artifact_storage import archive_file
    run_final()
    generate()
    verify()
    missing = [name for name in SCIENCE if not (FINAL / name).is_file()]
    if missing:
        raise RuntimeError("missing G5 output: " + repr(missing))
    matched = {}
    for name, expected in EXPECTED.items():
        matched[name] = sha(FINAL / name)
        if matched[name] != expected:
            raise RuntimeError("fixed/reference prediction-derived bytes differ: " + name)
    for name in ("locked/paired_errors.csv", "locked/predictions.csv.gz"):
        archive_file(FINAL / name)
    verify()
    run(REVIEW)
    audit = json.loads((ROOT / REVIEW.replace(".py", ".json")).read_text())
    if not audit["checks"]["all_checks_pass"]:
        raise RuntimeError("independent G5 arithmetic audit did not pass")
    files = {p: {"sha256": sha(ROOT / p), "bytes": (ROOT / p).stat().st_size}
             for p in scientific_paths()}
    record = {
        "phase": "fixed_g5", "status": "PASS", "run_id": os.environ.get("GITHUB_RUN_ID"),
        "source_head": git("rev-parse", "HEAD"), "versions": installed,
        "orchestration_sha256": sha(Path(__file__)),
        "fresh_installed_ci_environment": True, "frozen_inputs_verified": 114,
        "original_freeze_unchanged": True, "restored_archive_views": restored,
        "scientific_reference_count": 16, "files": files, "matched_reference_sha256": matched,
        "reviewer_source_sha256": sha(ROOT / REVIEW),
        "independent_g5_audit_sha256": sha(ROOT / REVIEW.replace(".py", ".json")),
        "registered_g4_verdict": "REJECT", "submission_fallback": "original G3 B",
        "new_fitting_or_selection": False, "registered_normal_only_calibration": True,
        "full_reproduction": "NOT_YET_RUN", "human_scientific_acceptance": False,
    }
    write_json(RECORD / "G5_REMOTE_READ.json", record)
    manifest = json.loads(MANIFEST.read_text())
    manifest.update(complete_g5_delivery=True, complete_scientific_reference_set=True,
                    scientific_reference_count=16, scientific_file_sha256=files,
                    delivered_scientific_files=scientific_paths(), missing_scientific_files=[],
                    independent_g5_audit="PASS",
                    remote_fixed_read_record="research/reproduction/G5_REMOTE_READ.json")
    manifest["reproduction"].update(status="PENDING_THIS_RUN", workflow_run_id=os.environ.get("GITHUB_RUN_ID"))
    manifest["missing_review_files"] = [p for p in manifest["missing_review_files"] if not (ROOT / p).exists()]
    manifest["missing_supporting_files"] = [p for p in manifest["missing_supporting_files"] if not (ROOT / p).exists()]
    write_json(MANIFEST, manifest)
    state("The fixed G5 read was re-executed from the unchanged 114-input freeze in a fresh pinned CI environment. "
          "All 16 scientific outputs are present, original locked prediction/pair hashes and retrospective reference hashes agree, "
          "and the exact recovered independent G5 reviewer passes. Large locked files use verified lossless parts. "
          "Evidence: research/reproduction/G5_REMOTE_READ.json.\n\n"
          "Registered G4 REJECT and original G3 B fallback remain. No candidate fitting/selection or outcome-driven tuning occurred; "
          "registered normal-only calibration was used. Prior G4 reviewer delivery gaps remain listed in the delivery manifest.\n\n"
          "Complete-reference headless notebook reproduction is still pending. Do not infer human acceptance, field calibration, "
          "physical lead time, GUI verification, a submission ZIP or compliance closure.")
    decision("Fixed remote G5 read and complete scientific output delivery",
             "Unchanged source/models/raw/configuration and all 114 frozen input hashes were verified before and after execution. "
             "All 16 G5 outputs and exact known reference hashes pass; the recovered original G5 arithmetic reviewer passes. "
             "Runtime and exact artifact hashes are in research/reproduction/G5_REMOTE_READ.json. "
             "The original registered G4 negative result and G3 B remain. Full notebook reproduction is a separate next job.")
    selected = []
    for p in FINAL.rglob("*"):
        if p.is_file() and p.relative_to(FINAL).as_posix() not in {"locked/paired_errors.csv", "locked/predictions.csv.gz"}:
            selected.append(str(p.relative_to(ROOT)))
    selected += [REVIEW.replace(".py", ".json"), "STATE.md", "research/DECISIONS.md",
                 str(MANIFEST.relative_to(ROOT)), "research/gates/G4_G5_2026-10-02_execution.md",
                 "results/g4/sequential_v3/controls_recovery_comparison.csv",
                 "research/reproduction/G5_REMOTE_READ.json"]
    write_json(RECORD / "publish_paths.json", sorted(set(selected)))
    print(json.dumps({"fixed_g5": "PASS", "outputs": 16, "frozen_inputs": 114, "reviewer": "PASS"}))


def require_reference():
    verify()
    record = json.loads((RECORD / "G5_REMOTE_READ.json").read_text())
    if record["status"] != "PASS" or record["scientific_reference_count"] != 16:
        raise RuntimeError("no complete reviewed G5 reference")
    if str(record["run_id"]) != str(os.environ.get("GITHUB_RUN_ID")):
        raise RuntimeError("scientific reference belongs to another workflow run")
    if record["orchestration_sha256"] != sha(Path(__file__)):
        raise RuntimeError("orchestration changed between workflow jobs")
    previous = ROOT / "results/g5/reproduction"
    if previous.exists():
        import shutil
        archive = RECORD / "previous_reproduction" / str(os.environ.get("GITHUB_RUN_ID"))
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(previous), str(archive))
    for path, meta in record["files"].items():
        if sha(ROOT / path) != meta["sha256"]:
            raise RuntimeError("scientific reference changed: " + path)
    print("Complete 16-file reviewed G5 reference verified.")


def collect_replay(outcome):
    verify()
    folder = ROOT / "results/g5/reproduction"
    path = folder / "audit.json"
    started = outcome in {"success", "failure"}
    audit = json.loads(path.read_text()) if started and path.exists() else None
    if audit is not None and outcome == "success" and not audit["passed"]:
        raise RuntimeError("notebook outcome inconsistent with scientific audit")
    status = "PASS" if outcome == "success" and audit and audit["passed"] else ("MISMATCH" if audit and not audit["passed"] else ("ERROR" if started else "NOT_RUN"))
    record = {
        "phase": "headless_notebook_reproduction", "status": status,
        "notebook_step_outcome": outcome, "notebook_started": started,
        "producer_audit_generated_this_run": bool(audit), "run_id": os.environ.get("GITHUB_RUN_ID"),
        "source_head": git("rev-parse", "HEAD"), "versions": versions(),
        "fresh_installed_ci_environment": True,
        "module_report_fresh_environment": audit.get("fresh_environment") if audit else None,
        "module_environment_scope": "fresh source copy within the already installed CI environment",
        "complete_g5_reference_required": True, "scientific_compare_unchanged": True,
        "files_compared": audit.get("files_compared") if audit else None,
        "failed_paths": [r["path"] for r in audit.get("files", []) if not r["passed"]] if audit else [],
        "frozen_inputs_verified": 114, "gui_verified": False, "human_scientific_acceptance": False,
    }
    write_json(RECORD / "G5_NOTEBOOK_REPRODUCTION.json", record)
    manifest = json.loads(MANIFEST.read_text())
    manifest["reproduction"].update(status=status, notebook_step_outcome=outcome,
                                    fresh_installed_ci_environment=True,
                                    evidence_record="research/reproduction/G5_NOTEBOOK_REPRODUCTION.json")
    manifest["reproduction"]["missing_evidence"] = [p for p in manifest["reproduction"]["missing_evidence"] if not (ROOT / p).exists()]
    write_json(MANIFEST, manifest)
    state("Complete fixed G5 scientific outputs and the recovered independent G5 arithmetic audit are committed. "
          "Original G4 REJECT and G3 B fallback remain; all 114 fixed inputs are unchanged.\n\n"
          "Headless execution of the original G4/G5 Run-All notebook has status " + status
          + ". Exact comparison details: results/g5/reproduction/audit.json and comparison.csv when available; "
          "execution context: research/reproduction/G5_NOTEBOOK_REPRODUCTION.json. "
          "The frozen strict comparison was not relaxed. A failure is retained as evidence. "
          "The module's fresh_environment=false describes its inner worker; the outer CI environment was freshly installed.\n\n"
          "No desktop GUI run, submission ZIP, field calibration, physical lead time, human scientific acceptance or compliance closure is inferred. "
          "Remaining prior G4 reviewer delivery gaps are explicit in the delivery manifest.")
    decision("Headless notebook reproduction result: " + status,
             ("The original notebook was executed against the complete reviewed G5 reference set with exact Python/package pins. "
              if started else "The original notebook did not execute in this job; inspect setup/reference step failure evidence. ")
             +
             "No scientific comparison rule was weakened. Actual status and failed paths are recorded in "
             "research/reproduction/G5_NOTEBOOK_REPRODUCTION.json; original audit/comparison/stdout evidence is preserved. "
             "Registered G4 REJECT and original G3 B remain.")
    selected = [str(p.relative_to(ROOT)) for p in folder.rglob("*") if p.is_file()] if folder.exists() else []
    selected += git("ls-files", "--", "results/g5/reproduction").splitlines()
    selected += ["STATE.md", "research/DECISIONS.md", str(MANIFEST.relative_to(ROOT)),
                 "research/reproduction/G5_NOTEBOOK_REPRODUCTION.json"]
    selected += [str(p.relative_to(ROOT)) for p in RECORD.glob("*") if p.name in {"notebook_stdout.txt", "G4_G5_RUN_ALL.executed.ipynb"}]
    selected += [str(p.relative_to(ROOT)) for p in (RECORD / "previous_reproduction").rglob("*") if p.is_file()]
    write_json(RECORD / "publish_paths.json", sorted(set(selected)))
    print(json.dumps({"notebook_reproduction": status, "failed_paths": record["failed_paths"]}))


def publish():
    verify()
    paths = json.loads((RECORD / "publish_paths.json").read_text())
    allowed = ("results/g5/", "research/reviews/EXP016_", "research/gates/G4_G5_", "research/reproduction/")
    special = {"STATE.md", "research/DECISIONS.md", str(MANIFEST.relative_to(ROOT)),
               "results/g4/sequential_v3/controls_recovery_comparison.csv"}
    if any(p not in special and not p.startswith(allowed) for p in paths):
        raise RuntimeError("publish path outside bounded result scope")
    tracked = set(git("ls-files").splitlines())
    paths = [p for p in paths if (ROOT / p).is_file() or p in tracked]
    if not paths:
        raise RuntimeError("empty result publication")
    subprocess.run(["git", "add", "-A", "-f", "--", *paths], cwd=ROOT, check=True)
    staged = git("diff", "--cached", "--name-only").splitlines()
    if any(p not in paths for p in staged):
        raise RuntimeError("unexpected staged path")
    if not staged:
        print("No changed result files.")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a") as stream:
                stream.write("sha=" + git("rev-parse", "HEAD") + "\n")
        return
    if git("ls-remote", "origin", "refs/heads/kampye").split()[0] != git("rev-parse", "HEAD"):
        raise RuntimeError("branch changed during validation; no forced publication")
    subprocess.run(["git", "-c", "user.name=Codex fixed G5 verification",
                    "-c", "user.email=codex-g5@users.noreply.github.com", "commit",
                    "-m", "Record fixed G5 verification results and exact audit evidence"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:refs/heads/kampye"], cwd=ROOT, check=True)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a") as stream:
            stream.write("sha=" + git("rev-parse", "HEAD") + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("score", "reference", "replay-result", "publish"))
    parser.add_argument("--outcome", default="unknown")
    args = parser.parse_args()
    try:
        if args.phase == "score": score()
        elif args.phase == "reference": require_reference()
        elif args.phase == "replay-result": collect_replay(args.outcome)
        else: publish()
    except Exception as exc:
        write_json(RECORD / ("REMOTE_" + args.phase.upper() + "_ERROR.json"),
                   {"status": "ERROR", "phase": args.phase, "error": str(exc),
                    "traceback": traceback.format_exc(), "run_id": os.environ.get("GITHUB_RUN_ID")})
        raise


if __name__ == "__main__":
    main()
