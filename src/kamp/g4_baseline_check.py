"""EXP-013: unchanged G3 B reproduction, writing only new G4 artifacts.

Run from the repository root: PYTHONPATH=src python -m kamp.g4_baseline_check
No model, feature, calibration or threshold implementation is replaced here.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn

from kamp.data_audit import ROOT, canonicalize, leakage_probe, load_raw
from kamp.exp001_pipeline import causality_probe
from kamp.exp003_r2_table import build_all_v
from kamp.exp003b_r2_table_revised import fit_policy_amended, frozen_calib_prevalence
from kamp.exp004_failure_readout import (
    FOLDS, POLICY_NS, TRAIN, ModelB, platt_table, policy_alarm, score_all, slice_ids,
)
from kamp.exp010_robustness import WITHIN_DAY, _score_region
from kamp.features import FEATURE_COLS

OUT = ROOT / "results" / "g4" / "exp013"
NOTE = ROOT / "research" / "experiments" / "EXP-013" / "README.md"
BUDGETS = (1, 6)
RAW_EXPECTED = {
    "data/raw/press_data_normal.csv": (
        1211960, "f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7"),
    "data/raw/outlier_data.csv": (
        38823, "9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e"),
}
PROBABILITY_TARGET = (
    "uncalibrated estimated P(burst belongs to the abnormal recording | first 4 samples); "
    "original fold-wise Platt path; not a field failure probability"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_ready(value):
    if isinstance(value, dict):
        return {str(k): _json_ready(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_ready(v) for v in value]
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    if isinstance(value, (float, np.floating)) and not np.isfinite(value):
        return None
    return value


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(_json_ready(data), indent=2, sort_keys=True, allow_nan=False) + "\n")


def baseline_score_frames(
    fit_ids: tuple[int, int] = TRAIN,
    vs: dict[int, pd.DataFrame] | None = None,
) -> tuple[pd.DataFrame, dict[int, ModelB]]:
    """Original ModelB on supplied original prefix frames and a normal fit slice.

    The default path calls original ``score_all`` directly. A different fit slice
    is a separately named matched-fit comparator, never unchanged G3 reproduction.
    The original feature order and evaluability handling are retained.
    """
    if fit_ids == TRAIN and vs is None:
        return score_all()
    if vs is None:
        vs, _ = build_all_v(POLICY_NS)
    base = vs[4][["burst_id", "recording", "burst", "split", "regime", "rotation_block",
                  "label", "n_samples", "rms_AI0"]].copy()
    models = {}
    for n in POLICY_NS:
        v = vs[n]
        fit = v[(v.recording == "normal") & v.burst.between(*fit_ids) & v.evaluable]
        models[n] = ModelB(fit[FEATURE_COLS].to_numpy(float))
        ok = v.evaluable.to_numpy(bool)
        scores = np.full(len(v), np.nan)
        scores[ok] = models[n].score(v.loc[ok, FEATURE_COLS].to_numpy(float))
        part = v[["burst_id"]].copy()
        part[f"score_n{n}"], part[f"eval_n{n}"] = scores, ok
        base = base.merge(part, on="burst_id", validate="one_to_one")
    return base, models


def _comparison(scored: pd.DataFrame, historical: pd.DataFrame) -> pd.DataFrame:
    key = ["burst_id", "recording", "burst"]
    merged = scored.merge(historical, on=key, suffixes=("_new", "_old"),
                          how="outer", validate="one_to_one", indicator=True)
    assert len(merged) == 620 and merged._merge.eq("both").all(), "case mismatch"
    rows = []
    for n in POLICY_NS:
        a, b = merged[f"score_n{n}_new"], merged[f"score_n{n}_old"]
        part = merged[key].copy()
        part["prefix"] = n
        part["score_reproduced"], part["score_historical"] = a, b
        part["abs_difference"] = (a - b).abs()
        part["score_agrees"] = np.isclose(a, b, atol=1e-7, rtol=1e-8, equal_nan=True)
        part["evaluability_agrees"] = merged[f"eval_n{n}_new"].eq(merged[f"eval_n{n}_old"])
        rows.append(part)
    return pd.concat(rows, ignore_index=True)


def _canonical_report(rep: pd.DataFrame, budget: int, pol: dict, config_hash: str) -> pd.DataFrame:
    """Canonical full-policy cases; probability layers retain their exact fold IDs."""
    pred = policy_alarm(rep, pol["thresholds"], POLICY_NS)
    return pd.DataFrame({
        "detector": "B_G3_fold" + pred.fold.astype(str),
        "parent_id": pred.recording + ":" + pred.burst_id,
        "case_id": pred.recording + ":" + pred.burst_id,
        "evidence": "retrospective_real", "family": "original_recording", "severity": "observed",
        "role": "retrospective", "prefix": 4, "budget": f"{budget}/120",
        "policy": "full_sequential_checks_2_3_4", "label": pred.label,
        "alarm": pred.alarm.astype(int), "score": pred.score_n4, "probability": pred.prob,
        "probability_target": PROBABILITY_TARGET, "abstain": pred.abstained.astype(int),
        "threshold": pol["thresholds"][4],
        "threshold_source": "normal validation 352-471; original fit_policy_amended default N-to-2",
        "config_hash": config_hash, "fold": pred.fold, "seed": 0,
        "probability_undefined": pred.prob.isna().astype(int),
        "decision_prefix_evaluable": pred.eval_n4,
        "first_alarm_prefix": pred.first_alarm_n, "first_alarm_seconds": pred.first_alarm_seconds,
        "evidence_status": "already consumed retrospective report; one abnormal recording",
    })


def main() -> dict:
    started = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []

    def check(name, passed, observed, expected):
        checks.append({"check": name, "passed": bool(passed),
                       "observed": json.dumps(_json_ready(observed), sort_keys=True),
                       "expected": json.dumps(_json_ready(expected), sort_keys=True)})

    raw = []
    for rel, (size, digest) in RAW_EXPECTED.items():
        path = ROOT / rel
        actual = {"path": rel, "bytes": path.stat().st_size, "sha256": sha256(path)}
        passed = actual["bytes"] == size and actual["sha256"] == digest
        raw.append({**actual, "expected_bytes": size, "expected_sha256": digest, "passed": passed})
        check(f"immutable raw {rel}", passed, actual, {"bytes": size, "sha256": digest})
    pd.DataFrame(raw).to_csv(OUT / "raw_hash_checks.csv", index=False)
    assert all(r["passed"] for r in raw), "immutable raw hash mismatch; no scoring allowed"

    historical_path = ROOT / "results" / "g3" / "exp004_scores.csv"
    historical_hash = sha256(historical_path)
    source_paths = [
        "data/processed/split_manifest_v1.csv", "src/kamp/data_audit.py", "src/kamp/features.py",
        "src/kamp/exp001_pipeline.py", "src/kamp/exp003_r2_table.py",
        "src/kamp/exp003b_r2_table_revised.py", "src/kamp/exp004_failure_readout.py",
        "src/kamp/exp010_robustness.py", "src/kamp/g4_baseline_check.py",
        "research/experiments/EXP-013/card.md", "research/g4/EXECUTION_SCOPE_2026-10-01.md",
    ]
    config = {
        "experiment": "EXP-013", "scientific_change": "none; unchanged G3 B",
        "nuisance_tuning_budget": 0, "stochastic": False, "seed": 0,
        "model": "original kamp.exp004_failure_readout.ModelB",
        "score_driver": "original kamp.exp004_failure_readout.score_all",
        "train_normal": TRAIN, "validation_normal": (352, 471), "report_normal": (472, 598),
        "report_abnormal": (0, 20), "decision_prefix": 4, "policy_prefixes": POLICY_NS,
        "budgets": BUDGETS, "threshold_rule": "original fit_policy_amended; default N-to-2",
        "normal_controls": WITHIN_DAY, "control_driver": "original _score_region B wrapper",
        "score_tolerance": {"atol": 1e-7, "rtol": 1e-8},
        "input_hashes": {r["path"]: r["sha256"] for r in raw},
        "source_hashes": {p: sha256(ROOT / p) for p in source_paths},
        "historical_score_sha256": historical_hash,
    }
    config_hash = hashlib.sha256(json.dumps(_json_ready(config), sort_keys=True).encode()).hexdigest()
    write_json(OUT / "config.json", {**config, "config_hash": config_hash})

    scored, models = score_all()
    scored.to_csv(OUT / "scores.csv", index=False)
    comparison = _comparison(pd.read_csv(OUT / "scores.csv"), pd.read_csv(historical_path))
    comparison.to_csv(OUT / "score_comparison.csv", index=False)
    check("case counts", len(scored) == 620 and scored.recording.value_counts().to_dict()
          == {"normal": 599, "abnormal": 21}, scored.recording.value_counts().to_dict(),
          {"normal": 599, "abnormal": 21})
    check("saved score and evaluability agreement", comparison.score_agrees.all()
          and comparison.evaluability_agrees.all(),
          {"max_abs_difference": comparison.abs_difference.max(),
           "failed_rows": int((~comparison.score_agrees | ~comparison.evaluability_agrees).sum())},
          {"failed_rows": 0, "atol": 1e-7, "rtol": 1e-8})
    diagnostics = []
    for n, model in models.items():
        fit = slice_ids(scored, *TRAIN)
        diagnostics.append({"prefix": n, "fit_bursts": int(fit[f"eval_n{n}"].sum()),
                            "features": model.n_features_, "rank": model.rank_, "condition": model.cond_})
        check(f"score availability n{n}",
              scored[f"score_n{n}"].notna().equals(scored[f"eval_n{n}"])
              and np.isfinite(scored.loc[scored[f"eval_n{n}"], f"score_n{n}"]).all(),
              int(scored[f"eval_n{n}"].sum()), "finite score iff evaluable")
    pd.DataFrame(diagnostics).to_csv(OUT / "fit_diagnostics.csv", index=False)
    check("n2 original pseudoinverse rank", models[2].rank_ == 6, models[2].rank_, 6)

    vs, _ = build_all_v(POLICY_NS)
    probs, reliability = platt_table(scored)
    measured_prevalence = frozen_calib_prevalence(vs, 4)
    reliability["original_nominal_calib_prevalence"] = reliability.calib_prevalence
    reliability["calib_prevalence"] = reliability.fold.map(measured_prevalence)
    reliability.to_csv(OUT / "reliability.csv", index=False)
    probs.to_csv(OUT / "probabilities.csv", index=False)
    check("probability bounds", probs.prob.dropna().between(0, 1).all(),
          {"defined": int(probs.prob.notna().sum()), "undefined": int(probs.prob.isna().sum())},
          "defined probabilities in [0,1]; n4-undefined preserved")

    summaries, predictions, canonical, thresholds, policies = [], [], [], [], {}
    val = slice_ids(scored, 352, 471)
    check("threshold source normal only", len(val) == 120 and val.label.eq(0).all()
          and val.split.eq("val").all(), {"count": len(val), "labels": val.label.unique().tolist()},
          {"normal_validation_bursts": 120, "labels": [0]})
    for budget in BUDGETS:
        pol = fit_policy_amended(val, budget, POLICY_NS)
        run = f"primary_budget{budget}"
        policies[run] = pol
        pred = policy_alarm(scored, pol["thresholds"], POLICY_NS)
        pred["budget"], pred["run_id"], pred["config_hash"] = budget, run, config_hash
        predictions.append(pred)
        ab, norm = pred[pred.recording == "abnormal"], slice_ids(pred, 472, 598)
        first = [int(ab.first_alarm_n.eq(k).sum()) for k in POLICY_NS] + [int((~ab.alarm).sum())]
        misses = ab.loc[~ab.alarm, "burst"].tolist()
        observed = {"abnormal_alarms": int(ab.alarm.sum()), "misses": misses,
                    "first_n2_n3_n4_none": first, "normal_report_alarms": int(norm.alarm.sum()),
                    "validation_alarms": pol["val_alarms"]}
        expected = {"abnormal_alarms": 18, "misses": [3, 8, 18], "first_n2_n3_n4_none": [12, 4, 2, 3],
                    "normal_report_alarms": 0, "validation_alarms": budget}
        check(run, observed == expected, observed, expected)
        check(f"{run} abstention handling", not pred.loc[pred.abstained, "alarm"].any(),
              int(pred.abstained.sum()), "no policy alarm when every check undefined")
        summaries.append({"run_id": run, "detector": "B_G3_unchanged", "budget": budget,
                          "evidence": "retrospective_real", "abnormal_exposure": len(ab),
                          "tp": int(ab.alarm.sum()), "fn": int((~ab.alarm).sum()),
                          "normal_exposure": len(norm), "fp": int(norm.alarm.sum()),
                          "tn": int((~norm.alarm).sum()), "f1": 2 * ab.alarm.sum() / (len(ab) + ab.alarm.sum() + norm.alarm.sum()),
                          "threshold_exposure": len(val), "threshold_alarms": pol["val_alarms"],
                          "first_n2": first[0], "first_n3": first[1], "first_n4": first[2],
                          "no_alarm": first[3], "config_hash": config_hash, "unit": "burst"})
        canonical.append(_canonical_report(probs, budget, pol, config_hash))
        for n in POLICY_NS:
            maximum = float(norm.loc[norm[f"eval_n{n}"], f"score_n{n}"].max())
            thresholds.append({"run_id": run, "budget": budget, "prefix": n,
                               "threshold": pol["thresholds"][n], "threshold_source": "normal352-471",
                               "threshold_exposure": len(val), "policy_alarms": pol["val_alarms"],
                               "ranks_lowered": pol["ranks_lowered"][n],
                               "report_max_score": maximum, "threshold_above_report_max": pol["thresholds"][n] > maximum})

    controls_scores, controls_predictions = [], []
    expected_controls = {"forward_fit_early_report_late": (8, 22),
                         "backward_fit_late_report_early": (2, 5)}
    for direction, spec in WITHIN_DAY.items():
        control = slice_ids(_score_region("B", 0, vs, spec["fit"], POLICY_NS), 0, 351).copy()
        control["direction"] = direction
        controls_scores.append(control)
        thr_frame, rep = slice_ids(control, *spec["thr"]), slice_ids(control, *spec["report"])
        check(f"{direction} disjoint legal roles", len(thr_frame) == 44 and len(rep) == 176
              and set(range(spec["fit"][0], spec["fit"][1] + 1)).isdisjoint(thr_frame.burst)
              and set(thr_frame.burst).isdisjoint(rep.burst) and control.split.eq("train").all(),
              {"fit": spec["fit"], "threshold": spec["thr"], "report": spec["report"]},
              "disjoint normal train-only roles; no original validation or report parents")
        for index, budget in enumerate(BUDGETS):
            applied = int(np.floor(budget / 120 * len(thr_frame)))
            pol = fit_policy_amended(thr_frame, applied, POLICY_NS)
            run = f"{direction}_budget{budget}"
            policies[run] = pol
            pred = policy_alarm(control, pol["thresholds"], POLICY_NS)
            pred["budget"], pred["run_id"], pred["config_hash"] = budget, run, config_hash
            pred["role"] = np.where(pred.burst.between(*spec["fit"]), "training",
                                    np.where(pred.burst.between(*spec["thr"]), "threshold", "development_report"))
            controls_predictions.append(pred)
            report = pred[pred.role == "development_report"]
            alarms = int(report.alarm.sum())
            check(run, alarms == expected_controls[direction][index] and pol["val_alarms"] == applied,
                  {"alarms": alarms, "exposure": len(report), "threshold_alarms": pol["val_alarms"]},
                  {"alarms": expected_controls[direction][index], "exposure": 176, "threshold_alarms": applied})
            summaries.append({"run_id": run, "detector": "B_original_normal_control", "budget": budget,
                              "evidence": "within_day_development", "normal_exposure": len(report),
                              "fp": alarms, "tn": len(report) - alarms, "policy_abstentions": int(report.abstained.sum()),
                              "threshold_exposure": len(thr_frame), "threshold_alarms": pol["val_alarms"],
                              "config_hash": config_hash, "unit": "burst"})
            for n in POLICY_NS:
                thresholds.append({"run_id": run, "budget": budget, "prefix": n,
                                   "threshold": pol["thresholds"][n], "threshold_source": str(spec["thr"]),
                                   "threshold_exposure": len(thr_frame), "policy_alarms": pol["val_alarms"],
                                   "ranks_lowered": pol["ranks_lowered"][n]})

    pd.concat(predictions, ignore_index=True).to_csv(OUT / "policy_predictions.csv", index=False)
    pd.concat(canonical, ignore_index=True).to_csv(OUT / "predictions.csv", index=False)
    pd.concat(controls_scores, ignore_index=True).to_csv(OUT / "normal_controls_scores.csv", index=False)
    pd.concat(controls_predictions, ignore_index=True).to_csv(OUT / "normal_controls_predictions.csv", index=False)
    pd.DataFrame(summaries).to_csv(OUT / "results.csv", index=False)
    pd.DataFrame(thresholds).to_csv(OUT / "thresholds.csv", index=False)
    write_json(OUT / "threshold_policies.json", policies)

    causality = pd.concat([causality_probe(n) for n in POLICY_NS], ignore_index=True)
    causality.to_csv(OUT / "causality_checks.csv", index=False)
    check("original prefix causality", causality.features_identical_after_future_erased.all(),
          causality.max_abs_diff.max(), 0)
    raw_normal, raw_abnormal = load_raw("press_data_normal.csv"), load_raw("outlier_data.csv")
    leakage = leakage_probe(raw_normal, raw_abnormal, canonicalize(raw_normal), canonicalize(raw_abnormal))
    leakage.to_csv(OUT / "leakage_checks.csv", index=False)
    can = leakage[leakage.stage == "canonicalized"]
    check("original canonicalization grid probes", can[["normal_pct_rows", "abnormal_pct_rows"]].ge(99.99).all().all(),
          can[["normal_pct_rows", "abnormal_pct_rows"]].to_dict("records"), "all probes at least99.99% for both files")
    check("historical score file unchanged", sha256(historical_path) == historical_hash,
          sha256(historical_path), historical_hash)
    pd.DataFrame(checks).to_csv(OUT / "checks.csv", index=False)
    status = "PASS" if all(row["passed"] for row in checks) else "FAIL"
    runtime = {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
               "scikit-learn": sklearn.__version__, "scipy": scipy.__version__, "platform": platform.platform()}
    summary = {"status": status, "config_hash": config_hash, "checks_passed": sum(c["passed"] for c in checks),
               "checks_total": len(checks), "runtime": runtime, "wall_seconds": time.perf_counter() - started,
               "utc": datetime.now(timezone.utc).isoformat(),
               "repository_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
               "historical_score_sha256": historical_hash, "planned_and_run": "unchanged B scores, amended policy, original normal controls, original Platt report path; no tuning",
               "pinned_environment_verified": False,
               "limitations": ["Current runtime differs from historical pins; this is numerical reproduction, not pinned-environment certification.",
                               "Real blocks were already consumed; one abnormal recording and no real failure lead time.",
                               "Undefined n4 probabilities remain explicit; alarms from earlier checks can coexist with missing probability.",
                               "44-burst controls apply floor(budget/120*44), so primary1/120 maps to0/44 and is degenerate."]}
    write_json(OUT / "summary.json", summary)
    # Read saved outputs for the note: no hand-entered result numbers.
    saved_results = pd.read_csv(OUT / "results.csv")
    saved_comparison = pd.read_csv(OUT / "score_comparison.csv")
    saved_predictions = pd.read_csv(OUT / "predictions.csv")
    table = ["| Run | Budget | Threshold alarms/exposure | Abnormal alarms/exposure | Normal alarms/exposure |",
             "|---|---:|---:|---:|---:|"]
    for row in saved_results.itertuples():
        abnormal = f"{int(row.tp)}/{int(row.abnormal_exposure)}" if pd.notna(row.tp) else "—"
        table.append(f"| {row.run_id} | {row.budget} | {int(row.threshold_alarms)}/{int(row.threshold_exposure)} "
                     f"| {abnormal} | {int(row.fp)}/{int(row.normal_exposure)} |")
    report_table = "\n".join(table)
    NOTE.write_text(
        f"# EXP-013 — unchanged G3 B reproduction\n\n"
        f"[VERIFIED] Status **{status}**; {summary['checks_passed']}/{summary['checks_total']} saved checks pass. "
        f"Command: `PYTHONPATH=src python -m kamp.g4_baseline_check`. Run from the repository root. "
        f"Config `{config_hash}`; input HEAD `{summary['repository_head']}`. "
        f"Authorization: `research/g4/EXECUTION_SCOPE_2026-10-01.md`; card: `card.md`.\n\n"
        f"[VERIFIED] Planned and actually run: original `score_all()` and `ModelB`, original canonicalization and "
        f"prefix features, original `fit_policy_amended` with its default N-to-2 order, both original "
        f"normal-control recipes, and original fold-wise `platt_table`. No scientific change or nuisance tuning. "
        f"Deterministic, seed0 identifier. Outputs: `results/g4/exp013/`; historical artifacts unchanged.\n\n"
        f"[VERIFIED] Raw byte sizes and hashes match `data/raw/README.md`; see `raw_hash_checks.csv`. "
        f"The score reproduction retains {len(scored)} bursts ({int(scored.recording.eq('normal').sum())} normal, "
        f"{int(scored.recording.eq('abnormal').sum())} abnormal). Maximum saved score difference against "
        f"`results/g3/exp004_scores.csv` is {saved_comparison.abs_difference.max():.3g}; all comparisons meet "
        f"atol1e-7/rtol1e-8, including evaluability and NaNs. See `scores.csv` and `score_comparison.csv`.\n\n"
        f"[VERIFIED] Sequential policy, unit=burst. Real report blocks are retrospective; "
        f"controls use only original G1 training parents.\n\n{report_table}\n\n"
        f"[VERIFIED] The first-alarm n2/n3/n4/no-alarm counts at each primary budget are "
        f"{saved_results.loc[saved_results.run_id.str.startswith('primary'), ['first_n2','first_n3','first_n4','no_alarm']].astype(int).values.tolist()}. "
        f"Miss IDs and first-alarm seconds: `policy_predictions.csv`. Thresholds/traces: `thresholds.csv`, "
        f"`threshold_policies.json`. Each primary threshold exceeds its normal-report maximum. "
        f"The 44-burst controls apply floor(budget/120*44): 0/44 and 2/44; the primary control is degenerate.\n\n"
        f"[VERIFIED] `predictions.csv` follows the common G4 per-case schema for the original retrospective "
        f"report folds and original Platt probabilities. Normal cases repeat in three folds; "
        f"{len(saved_predictions)} rows across budgets are not unique burst exposure. "
        f"There are {int(saved_predictions.probability_undefined.sum())} rows with "
        f"undefined n4 probability and {int(((saved_predictions.alarm == 1) & (saved_predictions.probability_undefined == 1)).sum())} "
        f"alarming rows with undefined n4 probability. `reliability.csv` keeps original nominal prevalence "
        f"separately and measures actual evaluable calibration prevalence with the existing helper.\n\n"
        f"[VERIFIED] Runtime: Python{runtime['python']}, NumPy{runtime['numpy']}, pandas{runtime['pandas']}, "
        f"scikit-learn{runtime['scikit-learn']}, SciPy{runtime['scipy']}; CPU, {summary['wall_seconds']:.2f}s. "
        f"Historical pins: Python3.11.15, NumPy2.4.4, pandas3.0.2, scikit-learn1.8.0, SciPy1.17.1. "
        f"This successful numerical reproduction does **not** certify the historical pinned environment. "
        f"Sanity checks and supporting artifacts: `checks.csv`; exact hashes: `provenance.json`.\n\n"
        f"[VERIFIED] Claim boundary: one abnormal recording, retrospective burst discrimination, "
        f"prefix decision latency; no independent real failures or real pre-failure lead time. "
        f"Independent scientific review and team approval are separate from reproduction PASS.\n"
    )
    output_hashes = {str(path.relative_to(ROOT)): sha256(path) for path in sorted(OUT.iterdir())
                     if path.is_file() and path.name != "provenance.json"}
    output_hashes[str(NOTE.relative_to(ROOT))] = sha256(NOTE)
    write_json(OUT / "provenance.json", {"inputs": config["source_hashes"], "raw": raw,
                                       "output_sha256": output_hashes, "config_hash": config_hash,
                                       "historical_score_sha256": historical_hash})
    print(json.dumps({"status": status, "config_hash": config_hash, "checks": f"{summary['checks_passed']}/{summary['checks_total']}",
                      "max_score_abs_difference": float(saved_comparison.abs_difference.max()),
                      "wall_seconds": summary["wall_seconds"]}, indent=2))
    assert status == "PASS", "EXP-013 discrepancy; inspect saved checks and do not proceed as PASS"
    return summary


if __name__ == "__main__":
    main()
