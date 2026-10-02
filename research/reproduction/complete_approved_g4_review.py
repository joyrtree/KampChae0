"""Execute the exact user-approved G4 reviewer without changing scientific references."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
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
REVIEW = "research/reviews/EXP015_2026_10_02_independent_checks_corrected.py"
AUDIT = "research/reviews/EXP015_2026_10_02_independent_audit.json"
RECORD = "research/reproduction/G4_REVIEW_EXECUTION.json"
STDOUT = "research/reproduction/G4_REVIEW_STDOUT.txt"
STDERR = "research/reproduction/G4_REVIEW_STDERR.txt"
MANIFEST = "research/checkpoints/2026-10-02_G5_DELIVERY_MANIFEST.json"
COMPLETED = "research/checkpoints/2026-10-02_G5_COMPLETED.md"
FREEZE = "results/g5/final_v3/freeze_manifest.json"
OLD_AUDIT_SHA = "9d51c100ba009e2c87caa772e3ec8c7094d757942964dd4557276d279fd1e7d1"
EXACT = {
"research/reviews/EXP015_2026_10_02_independent_checks.py": "50563673a254a28e60b111df9eb5e671551df0ed39116b6b05444ebe9b01abbb",
"research/reviews/EXP015_2026_10_02_independent_checks_corrected.py": "17ecf113cc447136511f6c0fdb9f75acb0361bab636c75143656738a2cda12d4",
"research/reviews/EXP015_2026_10_02_review.md": "e593469f5aabd9e825469b17068eac83a6045a1f386ae62a5be3c4bf4092ebb6"
}
ROWS = {"primary": 462210, "forward": 1306278, "reverse": 1306278}
PINS = {"numpy":"2.3.5","pandas":"2.2.3","scipy":"1.17.0","sklearn":"1.8.0",
        "torch":"2.14.1+cpu","matplotlib":"3.10.8","nbconvert":"7.17.1","ipykernel":"7.3.0"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def write_json(path, payload):
    destination = ROOT/path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, allow_nan=False)+"\n")


def versions():
    result = {"python": platform.python_version()}
    result.update({name:importlib.import_module(name).__version__ for name in PINS})
    if result["python"] != "3.12.14" or any(result[k] != v for k,v in PINS.items()):
        raise RuntimeError("Python/dependency pin changed")
    return result


def verify():
    from kamp.artifact_storage import restore_all
    restore_all(ROOT/"results")
    if sha(ROOT/FREEZE) != "2d307bfa7c0a5931963a311d4f6d3cddd284c503383fb0d6cd50187e20da1334":
        raise RuntimeError("different original freeze manifest")
    freeze = json.loads((ROOT/FREEZE).read_text())
    if len(freeze["hashes"]) != 114:
        raise RuntimeError("incomplete frozen reference set")
    manifest = json.loads((ROOT/MANIFEST).read_text())
    guard = {**freeze["hashes"], **EXACT, FREEZE:sha(ROOT/FREEZE)}
    for path, reference in manifest["scientific_file_sha256"].items():
        guard[path] = reference["sha256"]
    if len(manifest["scientific_file_sha256"]) != 16:
        raise RuntimeError("incomplete G5 reference set")
    for path in ("results/g5/reproduction/audit.json",
                 "results/g5/reproduction/comparison.csv",
                 "results/g5/reproduction/stdout.txt",
                 "research/reproduction/G5_NOTEBOOK_REPRODUCTION.json",
                 "research/reproduction/STRICT_MISMATCH_SUMMARY_2026-10-03.json",
                 "research/reproduction/strict_mismatch_diagnostic/report.json"):
        guard[path] = sha(ROOT/path)
    changed = [p for p,h in guard.items() if sha(ROOT/p) != h]
    if changed: raise RuntimeError("reference guard changed: "+repr(changed))
    return guard


def metadata(record):
    manifest = json.loads((ROOT/MANIFEST).read_text())
    manifest["last_updated_date_kst"] = "2026-10-03"
    manifest["pending_exact_review_uploads"] = []
    manifest["approved_exact_review_uploads"] = [
        {"path":p, "sha256":h, "bytes":(ROOT/p).stat().st_size} for p,h in EXACT.items()]
    manifest["approval_review_block"].update(
        resolved_with_explicit_user_approval=True,
        explicit_user_approval_date_kst="2026-10-03",
        new_explicit_payload_approval_received=True)
    manifest["missing_review_files"] = [p for p in manifest["missing_review_files"] if not (ROOT/p).exists()]
    manifest["g4_review_delivery"] = {
        "status":"PASS", "complete_scopes":list(ROWS),
        "reviewer_payloads_exact":True, "audit_path":AUDIT,
        "audit_sha256":record["generated_audit_sha256"],
        "audit_execution_record":RECORD, "workflow_run_id":record["run_id"],
        "audit_generated_this_run":True,
        "original_audit_known_sha256":OLD_AUDIT_SHA,
        "original_audit_hash_matches":record["original_audit_hash_matches"],
        "notebook_reproduction_status":"MISMATCH",
        "scientific_g4_verdict":"REJECT", "submission_fallback":"original G3 B"}
    manifest["notes"] = [
        "All 16 fixed G5 scientific reference outputs and exact recovered G5 reviewer artifacts are delivered.",
        "All 3 exact G4 reviewer source/Markdown payloads were explicitly approved on 2026-10-03 and delivered with matching hashes.",
        "The G4 audit JSON is actual stdout from the unchanged corrected reviewer executed this run; its hash and any match to the known original audit hash are recorded.",
        "All 3 G4 scopes include full prediction counts 462210/1306278/1306278; no missing-prediction skip is accepted.",
        "All 114 frozen references, all 16 saved G5 outputs and prior reproduction evidence are unchanged.",
        "Both prior strict reproduction MISMATCH records remain; arithmetic reviewer PASS does not change G4 REJECT or original G3 B."
    ]
    write_json(MANIFEST, manifest)

    state = (ROOT/"STATE.md").read_text()
    beginning = state.index("Remaining delivery:")
    end = state.index("\n\nUpdated: 2026-09-30", beginning)
    new = (
        "[VERIFIED] Remaining G4 reviewer delivery is complete: all three approved source/Markdown files "
        "match their original SHA256s. The exact corrected reviewer ran on primary/forward/reverse with "
        "all predictions present; independent arithmetic execution PASS, original G4 scientific verdict REJECT. "
        "Actual audit JSON and provenance are in "+AUDIT+" and "+RECORD+". "
        "The audit is execution evidence; any identity with the prior known hash is recorded explicitly. "
        "Both strict reproduction MISMATCH records remain unchanged. No new fit, selection, GUI verification, "
        "submission ZIP or human scientific acceptance is inferred."
    )
    (ROOT/"STATE.md").write_text(state[:beginning]+new+state[end:])

    completed = (ROOT/COMPLETED).read_text()
    old = next(line for line in completed.splitlines() if line.startswith("Three exact G4 reviewer payloads"))
    replacement = (
        "[VERIFIED] The three exact G4 reviewer source/Markdown files are delivered after explicit user approval "
        "on 2026-10-03, with matching recorded hashes. The unchanged corrected reviewer was executed for "
        "all 3 scopes with full prediction counts 462210/1306278/1306278, producing an actual audit JSON at "
        +AUDIT+". Its SHA256 is "+record["generated_audit_sha256"]+"; known original-audit hash match: "
        +str(record["original_audit_hash_matches"])+". This is actual execution evidence; original-byte identity "
        "is claimed only if that recorded hash matches. Arithmetic verification PASS preserves scientific "
        "G4 REJECT, original G3 B and both strict reproduction MISMATCH records. Provenance: "+RECORD+"."
    )
    (ROOT/COMPLETED).write_text(completed.replace(old,replacement))
    decision = (
        "\n## 2026-10-03 — Approved exact G4 review delivery and actual independent audit execution\n\n"
        "- The user explicitly approved the exact two G4 reviewer sources and review Markdown. "
        "All three original file hashes match. Execute the exact corrected reviewer without modifying it.\n"
        "- Actual reviewer execution passed on primary/forward/reverse with prediction counts "
        "462210/1306278/1306278, 31 detector states per scope and no skipped predictions. "
        "Actual JSON: "+AUDIT+"; SHA256 "+record["generated_audit_sha256"]+". "
        "Match to prior known audit SHA256: "+str(record["original_audit_hash_matches"])+". "
        "No audit bytes or hash are invented. Full execution provenance: "+RECORD+".\n"
        "- All 114 frozen input hashes, all 16 saved G5 outputs and previous strict comparison evidence "
        "remain unchanged. Independent arithmetic PASS does not reverse registered G4 REJECT, change "
        "original G3 B, resolve prior strict MISMATCH, introduce new selection or confer human scientific acceptance.\n"
    )
    with (ROOT/"research/DECISIONS.md").open("a") as stream: stream.write(decision)


def audit():
    record = {
        "phase":"exact_approved_G4_independent_review",
        "status":"ERROR", "run_id":os.environ.get("GITHUB_RUN_ID"),
        "source_head":git("rev-parse","HEAD"),
        "started_utc":datetime.now(timezone.utc).isoformat(),
        "user_approval":{"date_kst":"2026-10-03","user_text":"승인",
                         "repository":"joyrtree/KampChae0","branch":"kampye","exact_payloads":EXACT},
        "reviewer_source":REVIEW, "reviewer_source_sha256":EXACT[REVIEW],
        "audit_path":AUDIT, "original_audit_known_sha256":OLD_AUDIT_SHA,
        "scientific_disposition":{"g4":"REJECT","fallback":"original G3 B",
                                  "new_selection":False,"human_scientific_acceptance":False},
        "prior_strict_reproduction_status":"MISMATCH",
        "no_training_or_producer_prediction_regeneration":True}
    guard = None
    try:
        record["versions"] = versions()
        guard = verify()
        if (ROOT/AUDIT).exists(): raise RuntimeError("audit destination already exists; preserve previous evidence")
        (ROOT/STDOUT).parent.mkdir(parents=True, exist_ok=True)
        with (ROOT/STDOUT).open("wb") as out, (ROOT/STDERR).open("wb") as err:
            result = subprocess.run(
                [sys.executable, REVIEW, "--root", ".", "--scope", "all"],
                cwd=ROOT, stdout=out, stderr=err)
        record["reviewer_exit_code"] = result.returncode
        if result.returncode: raise RuntimeError("original corrected reviewer failed; see stdout/stderr")
        payload = json.loads((ROOT/STDOUT).read_text())
        if payload["reviewer_script_sha256"] != EXACT[REVIEW]:
            raise RuntimeError("different executed reviewer source")
        checks = payload["checks"]
        if len(checks) != 3 or {c["scope"] for c in checks} != set(ROWS):
            raise RuntimeError("incomplete G4 audit scopes")
        for check in checks:
            pred = check["predictions"]
            if (pred.get("rows") != ROWS[check["scope"]] or pred.get("detectors") != 31
                or pred.get("unique_identity_and_exact_metadata") is not True
                or pred.get("parent_mean_results_recomputed") is not True):
                raise RuntimeError("missing/skipped/incomplete full predictions: "+check["scope"])
            verdict = check["original_alarm_first"]
            if (verdict["constraints_pass"] is not False
                or verdict["strict_normal_benefit"] is not False
                or verdict["detection_checks_pass"] is not True):
                raise RuntimeError("registered G4 verdict changed: "+check["scope"])
        if payload["recovery"]["agreement"] is not True:
            raise RuntimeError("preserved primary observation disagreement")
        changed = [p for p,h in guard.items() if sha(ROOT/p) != h]
        if changed: raise RuntimeError("reviewer changed reference: "+repr(changed))
        (ROOT/AUDIT).write_bytes((ROOT/STDOUT).read_bytes())
        record.update(status="PASS",frozen_inputs_verified=114,g5_outputs_verified=16,
                      original_reference_guards_unchanged=True,
                      prior_reproduction_evidence_unchanged=True,
                      reviewer_payloads_exact=True,audit_generated_this_run=True,
                      generated_audit_sha256=sha(ROOT/AUDIT),
                      original_audit_hash_matches=sha(ROOT/AUDIT)==OLD_AUDIT_SHA,
                      scopes=[{"scope":c["scope"],"prediction_rows":c["predictions"]["rows"],
                               "detectors":c["predictions"]["detectors"],
                               "shared_loss_denominators":c["shared_loss_denominators"],
                               "guard_cells":c["guard_cells"],
                               "guard_fallback_cells":c["guard_fallback_cells"],
                               "logit_probability_max_abs_difference":c["logit_probability_max_abs_difference"],
                               "threshold_trace_max_abs_difference":c["threshold_trace_max_abs_difference"],
                               "original_alarm_first":c["original_alarm_first"]} for c in checks],
                      recovery=payload["recovery"])
        record["reviewer_arithmetic_passed"] = True
        metadata(record)
    except Exception:
        record["status"] = "ERROR"
        record["error"] = traceback.format_exc()
        if guard is not None:
            record["guard_changes"] = [p for p,h in guard.items() if not (ROOT/p).exists() or sha(ROOT/p) != h]
        write_json(RECORD,record)
        raise
    write_json(RECORD,record)
    print(json.dumps({"G4_independent_review":record["status"],"scopes":list(ROWS),
                      "frozen_inputs":114,"original_audit_hash_matches":record["original_audit_hash_matches"]}))


def publish():
    record = json.loads((ROOT/RECORD).read_text())
    verify()
    paths = [RECORD, STDOUT, STDERR]
    if record["status"] == "PASS":
        paths += [AUDIT, MANIFEST, COMPLETED, "STATE.md", "research/DECISIONS.md"]
    paths = [p for p in paths if (ROOT/p).is_file()]
    current = git("rev-parse","HEAD")
    if git("ls-remote","origin","refs/heads/kampye").split()[0] != current:
        raise RuntimeError("kampye advanced; refusing to overwrite branch")
    subprocess.run(["git","add","--",*paths],cwd=ROOT,check=True)
    staged = git("diff","--cached","--name-only").splitlines()
    if any(p not in paths for p in staged): raise RuntimeError("unexpected staged publication path")
    if not staged:
        print("No new review evidence to publish");return
    subprocess.run(["git","-c","user.name=KAMP independent review",
                    "-c","user.email=reproduction@local","commit","-m",
                    "Publish actual approved G4 independent audit and close reviewer delivery"],cwd=ROOT,check=True)
    subprocess.run(["git","push","origin","HEAD:refs/heads/kampye"],cwd=ROOT,check=True)
    print(git("rev-parse","HEAD"))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("audit","publish"))
    args=parser.parse_args()
    audit() if args.phase=="audit" else publish()
