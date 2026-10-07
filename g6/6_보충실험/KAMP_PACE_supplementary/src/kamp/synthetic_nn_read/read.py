# 역할: 표 2-6·3-3: 고정된 신경망 10구성과 PACE를 실제 이상 기록·잠금 합성 자료에서 한 번 판독
"""G5R EXP-016 fixed final read of the frozen G4R candidates (registered logic).

All 30 network detectors (10 modes x 3 seeds) and B-MATCHED are scored without
training. Locked synthetic parents 412-471 use thresholds fit only on actual
normals 352-411 (caps 0/3 for nominal 1/6 per 120); the retrospective real read
uses normals 352-471 (caps 1/6), normals 472-598 and the 21 abnormal bursts of
the one abnormal recording. Nothing here fits, tunes or selects.
"""
from __future__ import annotations

import json

import pandas as pd

from kamp.data_audit import ROOT
from kamp.synthetic_nn_train.common import (DEV_THRESHOLD, LOCKED, RETRO_REPORT, RETRO_THRESHOLD, fit_thresholds, group_results,
                             load_models, mode_of, save_csv, save_csv_gz, score_generated, score_raw,
                             sequential_predictions, subset_frames, threshold_row, raw_frames)
from kamp.synthetic_nn_train.pipeline import SCOPES, SEQ, check_freeze, loss_summary, normal_loss, paired_errors
from kamp.synthetic_nn_train.scenarios import load_role

G5R = ROOT / "outputs" / "sec2_synthetic_nn_read"
FINAL = G5R / "final"


def run_read(frames):
    check_freeze()
    models = load_models(SEQ / "models.json", frames)
    abnormal_frames = raw_frames("abnormal")
    ml, vl = load_role("locked")
    locked, retro, traces = [], [], []
    for (mode, seed), fits in models.items():
        budget_normal = score_raw(fits, subset_frames(frames, DEV_THRESHOLD))
        gen = score_generated(fits, ml, vl)
        locked_normal = score_raw(fits, subset_frames(frames, LOCKED)).assign(role="locked")
        raw = score_raw(fits, subset_frames(frames, (RETRO_THRESHOLD[0], RETRO_REPORT[1])))
        report = raw[raw.burst.between(*RETRO_REPORT)].assign(role="retrospective")
        abnormal = score_raw(fits, abnormal_frames).assign(role="retrospective")
        val = raw[raw.burst.between(*RETRO_THRESHOLD)]
        for nominal, cap in ((1, len(budget_normal) // 120), (6, len(budget_normal) * 6 // 120)):
            ft = fit_thresholds(budget_normal, cap)
            for wide in (locked_normal, gen):
                locked.append(sequential_predictions(wide, ft["thresholds"], mode, seed, nominal, "normal352_411_only"))
            traces.append(dict(scope="locked_synthetic", detector=mode, seed=seed, budget=nominal, actual_cap=cap,
                               denominator=len(budget_normal), achieved=ft["val_alarms"], **threshold_row(ft),
                               thresholds_full_precision=json.dumps(ft["thresholds"], sort_keys=True)))
        for nominal in (1, 6):
            ft = fit_thresholds(val, nominal)
            for wide in (report, abnormal):
                retro.append(sequential_predictions(wide, ft["thresholds"], mode, seed, nominal, "original_normal352_471"))
            traces.append(dict(scope="retrospective_real", detector=mode, seed=seed, budget=nominal, actual_cap=nominal,
                               denominator=len(val), achieved=ft["val_alarms"], **threshold_row(ft),
                               thresholds_full_precision=json.dumps(ft["thresholds"], sort_keys=True)))
    final = {}
    for name, items in (("locked", locked), ("retrospective", retro)):
        pred = pd.concat(items, ignore_index=True)
        if pred.duplicated(["detector", "case_id", "prefix", "budget", "policy"]).any():
            raise AssertionError("duplicate final prediction identity")
        save_csv_gz(pred, FINAL / name / "predictions.csv.gz")
        save_csv(group_results(pred), FINAL / name / "results.csv")
        save_csv(paired_errors(pred, name), FINAL / name / "paired_errors.csv")
        final[name] = pred
    caps = pd.DataFrame(traces)
    if not (caps.achieved <= caps.actual_cap).all():
        raise AssertionError("final calibration cap exceeded")
    save_csv(caps, FINAL / "thresholds.csv")
    rows = []
    for (detector, seed, n, budget), g in final["retrospective"].groupby(["detector", "seed", "prefix", "budget"]):
        pos = g.label.eq(1)
        tp, fp = int(g.loc[pos, "alarm"].sum()), int(g.loc[~pos, "alarm"].sum())
        fn, tn = int(pos.sum()) - tp, int((~pos).sum()) - fp
        rows.append(dict(detector=detector, seed=seed, prefix=n, budget=budget, TP=tp, FP=fp, FN=fn, TN=tn,
                         F1=2 * tp / (2 * tp + fp + fn) if tp else 0., abstentions=int(g.abstain.sum()),
                         status="retrospective_one_abnormal_recording"))
    save_csv(pd.DataFrame(rows), FINAL / "retrospective_metrics.csv")
    return models, final


def development_predictions():
    """Saved G4R development predictions (frozen before this read) for the coverage tables."""
    cols = ["detector", "seed", "parent_id", "family", "severity", "prefix", "budget", "onset", "label", "alarm",
            "abstain", "probability", "prefix_visible"]
    return {name: pd.read_csv(path / "predictions.csv.gz", usecols=cols) for name, path in SCOPES.items()}


def final_tables(frames, models, final):
    final_loss = pd.concat([normal_loss(final["locked"], models, frames, LOCKED, "locked", FINAL / "locked"),
                            normal_loss(final["retrospective"], models, frames, RETRO_REPORT, "retrospective",
                                        FINAL / "retrospective")], ignore_index=True)
    save_csv(final_loss, FINAL / "normal_loss.csv")
    development_loss = pd.read_csv(SEQ / "normal_loss_priority.csv")
    summary = loss_summary(pd.concat([development_loss, final_loss], ignore_index=True)).rename(
        columns={"normal_parents": "all_normal_parents"})
    save_csv(summary, FINAL / "normal_loss_summary.csv")

    retro = pd.read_csv(FINAL / "retrospective_metrics.csv").assign(mode=lambda t: mode_of(t.detector))
    rm = retro.groupby(["mode", "prefix", "budget"]).agg(
        TP_mean=("TP", "mean"), TP_sd=("TP", "std"), FP_mean=("FP", "mean"), FP_sd=("FP", "std"),
        FN_mean=("FN", "mean"), TN_mean=("TN", "mean"), F1_mean=("F1", "mean"), F1_sd=("F1", "std"),
        abstentions_mean=("abstentions", "mean")).reset_index()
    save_csv(rm, FINAL / "retrospective_summary.csv")

    p = final["retrospective"]
    timing = [dict(detector=d, seed=s, budget=b, abnormal_bursts=len(g), first_n2=int(g.first_alarm_prefix.eq(2).sum()),
                   first_n3=int(g.first_alarm_prefix.eq(3).sum()), first_n4=int(g.first_alarm_prefix.eq(4).sum()),
                   missed=int((1 - g.alarm).sum()))
              for (d, s, b), g in p[p.prefix.eq(4) & p.label.eq(1)].groupby(["detector", "seed", "budget"])]
    save_csv(pd.DataFrame(timing), FINAL / "first_alarm_distribution.csv")

    coverage, absent = [], []
    for name, pred in {**development_predictions(), **final}.items():
        normal = pred[pred.family.eq("normal")]
        for key, g in normal.groupby(["detector", "seed", "prefix", "budget"]):
            missing = g.probability.isna()
            coverage.append(dict(scope=name, **dict(zip(["detector", "seed", "prefix", "budget"], key)),
                                 normal_parents=len(g), finite_probability_parents=int((~missing).sum()),
                                 undefined_probability=int(missing.sum()), alarms=int(g.alarm.sum()),
                                 alarming_with_undefined_point_probability=int((g.alarm.eq(1) & missing).sum()),
                                 abstentions=int(g.abstain.sum())))
        if name == "retrospective":
            continue
        hidden = pred[pred.label.eq(1) & ~pred.prefix_visible.astype(bool)]
        keys = ["detector", "seed", "family", "severity", "prefix", "budget", "onset"]
        for key, g in hidden.groupby(keys, dropna=False):
            per_parent = g.groupby("parent_id").alarm.mean()
            absent.append(dict(scope=name, **dict(zip(keys, key)), children=len(g), unique_parents=len(per_parent),
                               alarms=int(g.alarm.sum()), parent_mean_alarm=float(per_parent.mean())))
    save_csv(pd.DataFrame(coverage), FINAL / "normal_probability_coverage.csv")
    save_csv(pd.DataFrame(absent), FINAL / "onset_absent_alarm_diagnostics.csv")
    return summary, rm
