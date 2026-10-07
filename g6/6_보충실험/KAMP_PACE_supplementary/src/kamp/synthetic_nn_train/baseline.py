# 역할: 2.7절 합성 학습 전 PACE 점수 재현 확인(브리지)
"""G4R EXP-013: re-score the approved G3 B from raw data and confirm it before G4.

This is the bridge from G3: original ModelB scores, the frozen sequential policy,
both within-day normal controls and the fold-wise Platt layer are recomputed and
checked against the saved G3 scores and the registered G3 outcomes.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from kamp.data_audit import ROOT, canonicalize, leakage_probe, load_raw
from kamp.preprocessing_checks import causality_probe
from kamp.baseline_models import build_all_v
from kamp.model_comparison import fit_policy_amended, frozen_calib_prevalence
from kamp.pace_model import POLICY_NS, TRAIN, platt_table, policy_alarm, score_all, slice_ids
from kamp.robustness import WITHIN_DAY, _score_region
from kamp.synthetic_nn_train.common import OUT, PROTOCOL_HASH, save_csv, write_json

BASE = OUT / "pace_score_bridge"
RAW = {"press_data_normal.csv": "f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7",
       "outlier_data.csv": "9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e"}
G3_SCORES = ROOT / "inputs" / "main_package_tables" / "pace_scores.csv"
# Registered G3 outcomes (STATE.md, EXP-013 card): B at n=4 with the frozen policy.
EXPECTED_PRIMARY = {"abnormal_alarms": 18, "misses": [3, 8, 18], "first_n2_n3_n4_none": [12, 4, 2, 3],
                    "normal_report_alarms": 0}
EXPECTED_CONTROLS = {"forward_fit_early_report_late": (8, 22), "backward_fit_late_report_early": (2, 5)}
TARGET = ("uncalibrated estimated P(burst belongs to the abnormal recording | first 4 samples); "
          "original fold-wise Platt path; not a field failure probability")


def run() -> dict:
    checks = []

    def check(name, passed, observed, expected):
        checks.append(dict(check=name, passed=bool(passed), observed=str(observed), expected=str(expected)))

    for name, digest in RAW.items():
        actual = hashlib.sha256((ROOT / "data" / "raw" / name).read_bytes()).hexdigest()
        check(f"immutable raw {name}", actual == digest, actual, digest)
    if not all(c["passed"] for c in checks):
        raise AssertionError("raw data hash mismatch; nothing is scored")

    scored, models = score_all()
    save_csv(scored, BASE / "scores.csv")
    old = pd.read_csv(G3_SCORES)
    merged = scored.merge(old, on=["burst_id", "recording", "burst"], suffixes=("_new", "_old"), validate="one_to_one")
    comparison = []
    for n in POLICY_NS:
        a, b = merged[f"score_n{n}_new"], merged[f"score_n{n}_old"]
        comparison.append(pd.DataFrame({"burst_id": merged.burst_id, "recording": merged.recording,
                                        "burst": merged.burst, "prefix": n, "abs_difference": (a - b).abs(),
                                        "score_agrees": np.isclose(a, b, atol=1e-7, rtol=1e-8, equal_nan=True),
                                        "evaluability_agrees": merged[f"eval_n{n}_new"].eq(merged[f"eval_n{n}_old"])}))
    comparison = pd.concat(comparison, ignore_index=True)
    save_csv(comparison, BASE / "score_comparison.csv")
    check("case counts", len(scored) == 620 and len(merged) == 620,
          scored.recording.value_counts().to_dict(), {"normal": 599, "abnormal": 21})
    check("G3 score agreement", comparison.score_agrees.all() and comparison.evaluability_agrees.all(),
          float(comparison.abs_difference.max()), "atol 1e-7, rtol 1e-8")
    check("n2 pseudoinverse rank", models[2].rank_ == 6, models[2].rank_, 6)
    save_csv(pd.DataFrame([dict(prefix=n, features=m.n_features_, rank=m.rank_, condition=m.cond_)
                           for n, m in models.items()]), BASE / "fit_diagnostics.csv")

    vs, _ = build_all_v(POLICY_NS)
    probs, reliability = platt_table(scored)
    reliability["original_nominal_calib_prevalence"] = reliability.calib_prevalence
    reliability["calib_prevalence"] = reliability.fold.map(frozen_calib_prevalence(vs, 4))
    save_csv(reliability, BASE / "reliability.csv")
    save_csv(probs, BASE / "probabilities.csv")
    check("probability bounds", probs.prob.dropna().between(0, 1).all(), int(probs.prob.notna().sum()), "[0,1]")

    val = slice_ids(scored, 352, 471)
    results, preds, canonical, thresholds = [], [], [], []
    for budget in (1, 6):
        pol = fit_policy_amended(val, budget, POLICY_NS)
        pred = policy_alarm(scored, pol["thresholds"], POLICY_NS)
        pred["budget"], pred["run_id"] = budget, f"primary_budget{budget}"
        preds.append(pred)
        ab, norm = pred[pred.recording == "abnormal"], slice_ids(pred, 472, 598)
        observed = {"abnormal_alarms": int(ab.alarm.sum()), "misses": ab.loc[~ab.alarm, "burst"].tolist(),
                    "first_n2_n3_n4_none": [int(ab.first_alarm_n.eq(k).sum()) for k in POLICY_NS]
                    + [int((~ab.alarm).sum())], "normal_report_alarms": int(norm.alarm.sum())}
        check(f"primary_budget{budget}", observed == EXPECTED_PRIMARY and pol["val_alarms"] == budget,
              observed, EXPECTED_PRIMARY)
        tp, fp = int(ab.alarm.sum()), int(norm.alarm.sum())
        results.append(dict(run_id=f"primary_budget{budget}", budget=budget, tp=tp, fn=len(ab) - tp, fp=fp,
                            tn=len(norm) - fp, f1=2 * tp / (len(ab) + tp + fp), abnormal_exposure=len(ab),
                            normal_exposure=len(norm), threshold_alarms=pol["val_alarms"], threshold_exposure=len(val),
                            first_n2=observed["first_n2_n3_n4_none"][0], first_n3=observed["first_n2_n3_n4_none"][1],
                            first_n4=observed["first_n2_n3_n4_none"][2], no_alarm=observed["first_n2_n3_n4_none"][3]))
        rep = policy_alarm(probs, pol["thresholds"], POLICY_NS)
        canonical.append(pd.DataFrame({
            "detector": "B_G3_fold" + rep.fold.astype(str), "case_id": rep.recording + ":" + rep.burst_id,
            "prefix": 4, "budget": f"{budget}/120", "label": rep.label, "alarm": rep.alarm.astype(int),
            "score": rep.score_n4, "probability": rep.prob, "probability_target": TARGET,
            "abstain": rep.abstained.astype(int), "threshold": pol["thresholds"][4], "fold": rep.fold,
            "probability_undefined": rep.prob.isna().astype(int), "first_alarm_prefix": rep.first_alarm_n}))
        for n in POLICY_NS:
            thresholds.append(dict(run_id=f"primary_budget{budget}", budget=budget, prefix=n,
                                   threshold=pol["thresholds"][n], ranks_lowered=pol["ranks_lowered"][n],
                                   policy_alarms=pol["val_alarms"]))

    control_scores, control_preds = [], []
    for direction, spec in WITHIN_DAY.items():
        control = slice_ids(_score_region("B", 0, vs, spec["fit"], POLICY_NS), 0, 351).copy()
        control["direction"] = direction
        control_scores.append(control)
        thr_frame, report = slice_ids(control, *spec["thr"]), slice_ids(control, *spec["report"])
        for index, budget in enumerate((1, 6)):
            cap = int(np.floor(budget / 120 * len(thr_frame)))
            pol = fit_policy_amended(thr_frame, cap, POLICY_NS)
            pred = policy_alarm(control, pol["thresholds"], POLICY_NS)
            pred["budget"], pred["run_id"] = budget, f"{direction}_budget{budget}"
            control_preds.append(pred)
            alarms = int(pred[pred.burst.between(*spec["report"])].alarm.sum())
            check(f"{direction}_budget{budget}", alarms == EXPECTED_CONTROLS[direction][index] and pol["val_alarms"] == cap,
                  alarms, EXPECTED_CONTROLS[direction][index])
            results.append(dict(run_id=f"{direction}_budget{budget}", budget=budget, fp=alarms,
                                tn=len(report) - alarms, normal_exposure=len(report),
                                threshold_alarms=pol["val_alarms"], threshold_exposure=len(thr_frame)))
            for n in POLICY_NS:
                thresholds.append(dict(run_id=f"{direction}_budget{budget}", budget=budget, prefix=n,
                                       threshold=pol["thresholds"][n], ranks_lowered=pol["ranks_lowered"][n],
                                       policy_alarms=pol["val_alarms"]))

    causality = pd.concat([causality_probe(n) for n in POLICY_NS], ignore_index=True)
    check("prefix causality", causality.features_identical_after_future_erased.all(), causality.max_abs_diff.max(), 0)
    rn, ra = load_raw("press_data_normal.csv"), load_raw("outlier_data.csv")
    leak = leakage_probe(rn, ra, canonicalize(rn), canonicalize(ra))
    can = leak[leak.stage == "canonicalized"]
    check("canonical grid probes", can[["normal_pct_rows", "abnormal_pct_rows"]].ge(99.99).all().all(),
          "min %.4f" % can[["normal_pct_rows", "abnormal_pct_rows"]].min().min(), ">= 99.99")

    save_csv(pd.concat(preds, ignore_index=True), BASE / "policy_predictions.csv")
    save_csv(pd.concat(canonical, ignore_index=True), BASE / "predictions.csv")
    save_csv(pd.concat(control_scores, ignore_index=True), BASE / "normal_controls_scores.csv")
    save_csv(pd.concat(control_preds, ignore_index=True), BASE / "normal_controls_predictions.csv")
    save_csv(pd.DataFrame(results), BASE / "results.csv")
    save_csv(pd.DataFrame(thresholds), BASE / "thresholds.csv")
    checks = pd.DataFrame(checks)
    save_csv(checks, BASE / "checks.csv")
    summary = dict(status="PASS" if checks.passed.all() else "FAIL", checks_passed=int(checks.passed.sum()),
                   checks_total=len(checks), protocol_hash=PROTOCOL_HASH,
                   max_score_abs_difference_vs_g3=float(comparison.abs_difference.max()))
    write_json(BASE / "summary.json", summary)
    if summary["status"] != "PASS":
        raise AssertionError("G3 B did not reproduce; G4R stops before any G4 stage: " + str(
            checks[~checks.passed].check.tolist()))
    return summary
