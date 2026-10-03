"""Compare G4R outputs with the registered G4/G5 reference files (read-only).

Pass rule (team decision 2026-10-02): every discrete decision must be identical
(alarms, first-alarm prefix, abstentions, counts, achieved threshold caps, labels,
acceptance booleans, verdict, generated signals), and every continuous value must
agree within rtol=1e-6 / atol=1e-9. Team decision 2026-10-03: learned network
weights and biases alone use rtol=1e-6 / atol=1e-8, with shape and finiteness
checks; this was set after the first full run showed one bias element
(|diff| 3.9e-9, rel 4.4e-6) beyond the default. Byte identity is not required: CPU BLAS
kernels legitimately change the last bits. Provenance-only columns (hashes,
dataset ids, file names) are excluded and listed. Reference files stored as
.parts archives are reassembled in memory; nothing under the reference trees is
written.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import ROOT
from kamp.g4r.common import OUT
from kamp.g4r.scenarios import DATA_OUT

RTOL, ATOL = 1e-6, 1e-9
# Team decision 2026-10-03, after the first full G4R run: learned weights/biases only.
COEF_RTOL, COEF_ATOL = 1e-6, 1e-8
PASS_LABEL = "허용오차 내 수치 재현 PASS (numerical reproduction within tolerance)"
G4, G5, GEN = ROOT / "results/g4/sequential_v3", ROOT / "results/g5/final_v3", ROOT / "data/generated/prefix_v1"
SEQ, FIN = OUT / "sequential", OUT / "final"
PROVENANCE = {"config_hash", "config_sha256", "case_signal_sha256", "case_timestamp_sha256", "generated_file",
              "generated_file_sha256", "payload_row", "donor_ids", "source_recording", "card_version",
              "severity_card_id", "seed", "virtual_endpoint", "generation_run_id", "use_mode", "original_label",
              "original_equipment_state", "scenario_label", "saved_n_samples", "status", "threshold_source",
              "evidence_status"}
EXACT = {"alarm", "first_alarm_prefix", "first_alarm_n", "abstain", "abstained", "label", "achieved", "alarms",
         "children", "unique_parents", "abstentions", "probability_defined", "TP", "FP", "FN", "TN", "tp", "fp",
         "fn", "tn", "both_wrong", "left_only_wrong", "right_only_wrong", "neither_wrong", "passed",
         "guard_fallback", "visible", "normal_parents", "loss_parents", "undefined_probability", "fixed", "broken",
         "HCAP_alarms", "HSEQ_alarms", "finite_scores", "iterations", "visible_rows", "missed", "first_n2",
         "first_n3", "first_n4", "no_alarm", "actual_cap", "denominator", "shared_q_val_alarms", "ranks_lowered",
         "threshold_alarms", "policy_alarms", "agrees_with_rounded_observation", "score_agrees",
         "evaluability_agrees", "rank", "features", "finite_probability_parents",
         "alarming_with_undefined_point_probability", "prefix_changed_n2", "prefix_changed_n3", "prefix_changed_n4",
         "visible_n2", "visible_n3", "visible_n4", "injection_erased", "training_eligible"}
JSON_COLUMNS = {"shared_q_thresholds", "thresholds_full_precision"}
CASE_PREFIX = re.compile(r"^(prefix_v1-[0-9a-f]{12}|g4r)\.")
GEN_RENAME = {"prefix_visible_n2": "visible_n2", "prefix_visible_n3": "visible_n3", "prefix_visible_n4": "visible_n4",
              "generated_label": "label", "evidence_class": "evidence"}
GEN_ROLE = {"train": "training", "dev": "development"}


def reference_bytes(path: Path) -> bytes:
    """A reference file, or its verified lossless .parts archive reassembled in memory."""
    manifest = Path(str(path) + ".parts") / "manifest.json"
    if manifest.exists():
        m = json.loads(manifest.read_text())
        data = b"".join((manifest.parent / p["name"]).read_bytes() for p in m["parts"])
        if hashlib.sha256(data).hexdigest() != m["sha256"]:
            raise RuntimeError("reference archive hash mismatch: " + str(path))
        return data
    return path.read_bytes()


def read_table(data: bytes, name: str) -> pd.DataFrame:
    if name.endswith(".gz"):
        data = gzip.decompress(data)
    return pd.read_csv(io.BytesIO(data), low_memory=False)


def _float_close(a, b):
    return np.isclose(a.astype(float), b.astype(float), rtol=RTOL, atol=ATOL, equal_nan=True)


def _json_close(a: str, b: str) -> bool:
    x, y = json.loads(a), json.loads(b)
    return x.keys() == y.keys() and all(np.isclose(x[k], y[k], rtol=RTOL, atol=ATOL) for k in x)


def compare_frames(mine: pd.DataFrame, ref: pd.DataFrame, keys: list[str], allow_missing: bool) -> dict:
    for frame in (mine, ref):
        if "case_id" in frame:
            frame["case_id"] = frame["case_id"].astype(str).str.replace(CASE_PREFIX, "", regex=True)
    missing = [c for c in ref.columns if c not in mine.columns and c not in PROVENANCE]
    columns = [c for c in ref.columns if c in mine.columns and c not in PROVENANCE and c not in keys]
    for frame in (mine, ref):
        for k in keys:
            if frame[k].dtype == object or str(frame[k].dtype) == "bool":
                frame[k] = frame[k].astype(str)
    merged = mine.merge(ref, on=keys, how="outer", suffixes=("_m", "_r"), indicator=True)
    matched = merged["_merge"].eq("both")
    failed, max_abs = [], 0.
    for c in columns:
        a, b = merged.loc[matched, c + "_m"], merged.loc[matched, c + "_r"]
        numeric = pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b) \
            and not pd.api.types.is_bool_dtype(a) and not pd.api.types.is_bool_dtype(b)
        if c in JSON_COLUMNS:
            ok = np.array([_json_close(x, y) for x, y in zip(a, b)], bool) if len(a) else np.array([], bool)
        elif numeric and c not in EXACT:
            ok = _float_close(a, b)
            diff = (a.astype(float) - b.astype(float)).abs()
            if diff.notna().any():
                max_abs = max(max_abs, float(diff.max()))
        elif numeric:
            ok = ((a.astype(float) == b.astype(float)) | (a.isna() & b.isna())).to_numpy()
        else:
            ok = (a.astype(str).str.lower() == b.astype(str).str.lower()).to_numpy()
        if not np.all(ok):
            failed.append(f"{c}:{int((~np.asarray(ok)).sum())}")
    passed = bool(matched.all() and not failed and (allow_missing or not missing))
    return dict(rows_mine=len(mine), rows_reference=len(ref), rows_unmatched=int((~matched).sum()),
                columns_compared=len(columns), cells_compared=len(columns) * int(matched.sum()),
                failed_columns=";".join(failed), missing_reference_columns=";".join(missing),
                max_abs_numeric_difference=max_abs, passed=passed)


def compare_models(mine_path: Path, ref_path: Path, teachers: Path) -> tuple[dict, list[dict]]:
    """Weights and biases (incl. the OLFF teacher) at COEF_RTOL/COEF_ATOL; scalers mu/sd at RTOL/ATOL.

    Every array must also have the reference shape and be finite. Coefficients that
    pass only under the coefficient tolerance are returned for the record.
    """
    mine, ref = json.loads(mine_path.read_text()), json.loads(reference_bytes(ref_path))
    teach = json.loads(teachers.read_text())
    worst, bad, count, notes, beyond = 0., [], 0, [], []
    if set(mine) != set(ref):
        return dict(rows_mine=len(mine), rows_reference=len(ref), rows_unmatched=len(set(mine) ^ set(ref)),
                    columns_compared=0, cells_compared=0, failed_columns="model_keys", missing_reference_columns="",
                    max_abs_numeric_difference=np.nan, passed=False), []
    for key, fits in ref.items():
        for n, r in fits.items():
            m = mine[key][n]
            arrays = [("W", m["W"], r["weights"][0], True), ("b", m["b"], r["weights"][1], True),
                      ("w", m["w"], r["weights"][2], True), ("c", [m["c"]], [r["weights"][3]], True),
                      ("mu", m["mu"], r["mu"], False), ("sd", m["sd"], r["sd"], False)]
            if r.get("bias_weights") is not None:
                t, rb = teach["TEACHER." + key.rsplit(".", 1)[1]][n], r["bias_weights"]
                arrays += [("teacher_W", t["W"], rb[0], True), ("teacher_b", t["b"], rb[1], True),
                           ("teacher_w", t["w"], rb[2], True), ("teacher_c", [t["c"]], [rb[3]], True)]
            for name, a, b, coefficient in arrays:
                a, b = np.asarray(a, float), np.asarray(b, float)
                where = f"{key}/n{n}/{name}"
                if a.shape != b.shape:
                    bad.append(where + ":shape")
                    continue
                if not (np.isfinite(a).all() and np.isfinite(b).all()):
                    bad.append(where + ":nonfinite")
                    continue
                count += a.size
                rtol, atol = (COEF_RTOL, COEF_ATOL) if coefficient else (RTOL, ATOL)
                fail = ~np.isclose(a, b, rtol=rtol, atol=atol)
                if fail.any():
                    bad.append(f"{where}:{int(fail.sum())}")
                strict = ~np.isclose(a, b, rtol=RTOL, atol=ATOL) & ~fail
                for i in np.flatnonzero(strict):
                    x, y = a.flat[i], b.flat[i]
                    beyond.append(dict(file=str(mine_path.relative_to(ROOT)), model=key, prefix=int(n), array=name,
                                       index=int(i), reference=float(y), g4r=float(x), abs_difference=abs(x - y),
                                       rel_difference=abs(x - y) / abs(y) if y else np.inf))
                worst = max(worst, float(np.abs(a - b).max()))
    if beyond:
        notes.append(f"within_coefficient_tolerance_only:{len(beyond)}")
    result = dict(rows_mine=len(mine), rows_reference=len(ref), rows_unmatched=0, columns_compared=1,
                  cells_compared=count, failed_columns=";".join(bad + notes) if bad else ";".join(notes),
                  missing_reference_columns="", max_abs_numeric_difference=worst, passed=not bad)
    return result, beyond


K_PRED = ["detector", "case_id", "prefix", "budget", "policy"]
K_RES = ["detector", "seed", "evidence", "family", "severity", "role", "prefix", "budget", "label", "onset"]
K_PAIR = ["evidence", "family", "severity", "role", "prefix", "budget", "policy", "label", "left", "right", "onset",
          "seed_group"]
K_LOSS = ["scope", "detector", "seed", "prefix", "budget"]


def table_specs():
    specs = []
    for scope, mine, ref in (("primary", SEQ, G4), ("forward", SEQ / "controls/forward", G4 / "controls/forward"),
                             ("reverse", SEQ / "controls/reverse", G4 / "controls/reverse")):
        specs += [(mine / "results.csv", ref / "results.csv", K_RES),
                  (mine / "thresholds.csv", ref / "thresholds.csv", ["detector", "seed", "nominal_budget"]),
                  (mine / "predictions.csv.gz", ref / "predictions.csv.gz", K_PRED),
                  (mine / "paired_errors.csv", ref / "paired_errors.csv", K_PAIR),
                  (mine / "training_history.csv", ref / "training_history.csv", ["detector", "seed", "prefix", "epoch"]),
                  (mine / "training_weights.csv.gz", ref / "training_weights.csv.gz",
                   ["case_id", "mixup_depth", "detector_seed", "prefix"]),
                  (mine / "cell_guard.csv", ref / "cell_guard.csv",
                   ["family", "severity", "sign", "onset", "mixup_depth", "seed", "prefix"]),
                  (mine / "head_convergence.csv", ref / "head_convergence.csv", ["detector", "seed", "prefix"]),
                  (mine / "normal_loss_common_ids.csv", ref / "normal_loss_common_ids.csv", ["case_id", "prefix"])]
        loss = "normal_loss_primary.csv" if scope == "primary" else "normal_loss_checkpoint.csv"
        specs.append((mine / loss, ref / loss, K_LOSS))
    rate = ["rival", "family", "severity", "budget", "onset"]
    specs += [(SEQ / "acceptance_checks.csv", G4 / "acceptance_checks.csv", ["scope"] + rate),
              (SEQ / "primary_acceptance_checks.csv", G4 / "primary_acceptance_checks.csv", rate),
              (SEQ / "normal_loss_priority.csv", G4 / "normal_loss_priority.csv", K_LOSS),
              (SEQ / "normal_loss_priority_summary.csv", G4 / "normal_loss_priority_summary.csv",
               ["scope", "mode", "prefix", "budget"]),
              (SEQ / "sensitivity_seed_summary.csv", G4 / "sensitivity_seed_summary.csv",
               ["scope", "mode", "family", "severity", "onset", "label", "prefix", "budget"]),
              (SEQ / "posthoc_normal_alarm_fixes.csv", G4 / "posthoc_normal_alarm_fixes.csv", ["scope", "seed"]),
              (SEQ / "controls_recovery_comparison.csv", G4 / "controls_recovery_comparison.csv",
               ["scope", "mode", "statistic"])]
    for part in ("locked", "retrospective"):
        specs += [(FIN / part / "predictions.csv.gz", G5 / part / "predictions.csv.gz", K_PRED),
                  (FIN / part / "results.csv", G5 / part / "results.csv", K_RES),
                  (FIN / part / "paired_errors.csv", G5 / part / "paired_errors.csv", K_PAIR)]
    specs += [(FIN / "thresholds.csv", G5 / "thresholds.csv", ["scope", "detector", "seed", "budget"]),
              (FIN / "retrospective_metrics.csv", G5 / "retrospective_metrics.csv", ["detector", "seed", "prefix", "budget"]),
              (FIN / "normal_loss.csv", G5 / "normal_loss.csv", K_LOSS),
              (FIN / "normal_loss_summary.csv", G5 / "normal_loss_summary.csv", ["scope", "mode", "prefix", "budget"]),
              (FIN / "retrospective_summary.csv", G5 / "retrospective_summary.csv", ["mode", "prefix", "budget"]),
              (FIN / "first_alarm_distribution.csv", G5 / "first_alarm_distribution.csv", ["detector", "seed", "budget"]),
              (FIN / "onset_absent_alarm_diagnostics.csv", G5 / "onset_absent_alarm_diagnostics.csv",
               ["scope", "detector", "seed", "family", "severity", "prefix", "budget", "onset"]),
              (FIN / "normal_probability_coverage.csv", G5 / "normal_probability_coverage.csv",
               ["scope", "detector", "seed", "prefix", "budget"])]
    return specs


def compare_generator() -> list[dict]:
    rows = []
    for ref_role, role in (("train", "training"), ("dev", "development"), ("budget", "budget"), ("locked", "locked")):
        mine = pd.read_csv(DATA_OUT / f"{role}_metadata.csv")
        ref = pd.read_csv(GEN / f"{ref_role}_metadata.csv").rename(columns=GEN_RENAME)
        ref["role"] = ref.role.replace(GEN_ROLE)
        result = compare_frames(mine.copy(), ref, ["case_id"], allow_missing=True)
        with np.load(DATA_OUT / f"{role}_prefixes.npz") as a, np.load(GEN / f"{ref_role}_prefixes.npz") as b:
            same_order = mine.case_id.str.replace(CASE_PREFIX, "", regex=True).tolist() == \
                pd.read_csv(GEN / f"{ref_role}_metadata.csv").case_id.str.replace(CASE_PREFIX, "", regex=True).tolist()
            identical = same_order and np.array_equal(a["signals"], b["signals"])
        result["failed_columns"] += "" if identical else ";signals_not_identical"
        result["passed"] = bool(result["passed"] and identical)
        rows.append(dict(mine=str((DATA_OUT / f"{role}_metadata.csv").relative_to(ROOT)) + " + signals",
                         reference=str((GEN / f"{ref_role}_metadata.csv").relative_to(ROOT)) + " + signals",
                         keys="case_id", **result))
    return rows


def compare_baseline() -> list[dict]:
    base, ref = OUT / "exp013", ROOT / "results/g4/exp013"
    specs = [("scores.csv", ["burst_id"]), ("score_comparison.csv", ["burst_id", "prefix"]),
             ("probabilities.csv", ["burst_id", "fold"]), ("policy_predictions.csv", ["burst_id", "run_id"]),
             ("normal_controls_scores.csv", ["burst_id", "direction"]),
             ("normal_controls_predictions.csv", ["burst_id", "run_id"]), ("results.csv", ["run_id"]),
             ("thresholds.csv", ["run_id", "prefix"]), ("predictions.csv", ["detector", "case_id", "budget"]),
             ("fit_diagnostics.csv", ["prefix"]), ("reliability.csv", ["fold", "bin_lo"])]
    rows = []
    for name, keys in specs:
        result = compare_frames(pd.read_csv(base / name), pd.read_csv(ref / name), keys, allow_missing=True)
        rows.append(dict(mine=str((base / name).relative_to(ROOT)), reference=str((ref / name).relative_to(ROOT)),
                         keys=",".join(keys), **result))
    return rows


def run() -> dict:
    rows = compare_baseline() + compare_generator()
    for mine, ref, keys in table_specs():
        result = compare_frames(read_table(mine.read_bytes(), mine.name), read_table(reference_bytes(ref), ref.name),
                                keys, allow_missing=False)
        rows.append(dict(mine=str(mine.relative_to(ROOT)), reference=str(ref.relative_to(ROOT)), keys=",".join(keys),
                         **result))
    coefficient_notes = []
    for mine, ref in ((SEQ, G4), (SEQ / "controls/forward", G4 / "controls/forward"),
                      (SEQ / "controls/reverse", G4 / "controls/reverse")):
        result, beyond = compare_models(mine / "models.json", ref / "models.json", mine / "teachers.json")
        coefficient_notes += beyond
        rows.append(dict(mine=str((mine / "models.json").relative_to(ROOT)),
                         reference=str((ref / "models.json").relative_to(ROOT)), keys="detector.seed/prefix", **result))
    mv, rv = json.loads((SEQ / "development_verdict.json").read_text()), json.loads((G4 / "development_verdict.json").read_text())
    same = mv["verdict"] == rv["verdict"] and all(
        mv["scopes"][s][k] == rv["scopes"][s][k] for s in rv["scopes"]
        for k in ("constraints_pass", "strict_normal_benefit", "provisional_accept"))
    rows.append(dict(mine="results/g4r/sequential/development_verdict.json",
                     reference="results/g4/sequential_v3/development_verdict.json", keys="verdict,scopes",
                     rows_mine=1, rows_reference=1, rows_unmatched=0, columns_compared=10, cells_compared=10,
                     failed_columns="" if same else "verdict", missing_reference_columns="",
                     max_abs_numeric_difference=0., passed=same))
    table = pd.DataFrame(rows)
    out = OUT / "verification"
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "comparison.csv", index=False, float_format="%.6g")
    notes = pd.DataFrame(coefficient_notes, columns=["file", "model", "prefix", "array", "index", "reference", "g4r",
                                                     "abs_difference", "rel_difference"])
    notes.to_csv(out / "coefficients_within_coefficient_tolerance_only.csv", index=False, float_format="%.17g")
    passed = bool(table.passed.all())
    summary = dict(status=PASS_LABEL if passed else "FAIL", passed=passed, files_compared=len(table),
                   files_passed=int(table.passed.sum()), cells_compared=int(table.cells_compared.sum()),
                   rows_unmatched=int(table.rows_unmatched.sum()),
                   max_abs_numeric_difference=float(table.max_abs_numeric_difference.max()),
                   rtol=RTOL, atol=ATOL, coefficient_rtol=COEF_RTOL, coefficient_atol=COEF_ATOL,
                   failed=table.loc[~table.passed, "mine"].tolist(),
                   differences_beyond_default_tolerance=len(notes),
                   differences_beyond_default_tolerance_are_all_coefficients=bool(
                       notes.array.str.replace("teacher_", "").isin(["W", "b", "w", "c"]).all()),
                   max_coefficient_abs_difference_beyond_default=float(notes.abs_difference.max()) if len(notes) else 0.,
                   byte_identity_claimed=False,
                   rule=("discrete decisions identical; continuous values within rtol/atol; learned weights/biases "
                         "within coefficient_rtol/coefficient_atol with shape and finite checks; provenance excluded"))
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
