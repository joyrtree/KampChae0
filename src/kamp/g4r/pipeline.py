"""G4R orchestration: EXP-015 primary + chronological controls, development close,
freeze, EXP-016 fixed final read and the summary report.

Order of evidence use is the registered one: development outputs are closed and
hashed before any locked-synthetic or retrospective-real score is computed, and
nothing after the freeze fits, tunes or selects.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import time

import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import spearmanr

from kamp.data_audit import ROOT
from kamp.features import FEATURE_COLS
from kamp.g4r import baseline
from kamp.g4r.common import (ALL_MODES, DEV_EVAL, DEV_THRESHOLD, FIT, HEAD_MODES, LOCKED, NS, OUT, PROTOCOL,
                             PROTOCOL_HASH, REFERENCE, RETRO_REPORT, RETRO_THRESHOLD, SEEDS, fit_thresholds,
                             group_results, load_models, mode_of, raw_frames, save_csv, save_csv_gz, save_models,
                             score_generated, score_raw, sequential_predictions, subset_frames, threshold_row,
                             write_json)
from kamp.g4r.heads import train_heads
from kamp.g4r.scenarios import build_primary, control_cases
from kamp.g4r.source_nets import train_source_models

SEQ = OUT / "sequential"
FINAL = OUT / "final"
SCOPES = {"primary": SEQ, "forward": SEQ / "controls" / "forward", "reverse": SEQ / "controls" / "reverse"}
PAIR_CELL = ["evidence", "family", "severity", "role", "prefix", "budget", "policy", "label"]
PAIR_ID = ["parent_id", "case_id"] + PAIR_CELL[:-1]


# ------------------------------------------------------------- development
def train_all(frames, meta, values, fit, reference, out):
    source, history = train_source_models(frames, meta, values, fit=fit)
    heads, audit, cells, convergence = train_heads(source, frames, meta, values, fit=fit, reference=reference)
    models = {k: v for k, v in source.items() if k[0] != "TEACHER"}
    models.update(heads)
    out.mkdir(parents=True, exist_ok=True)
    save_models(models, out / "models.json")
    save_models({("TEACHER", s): f for (m, s), f in source.items() if m == "TEACHER"}, out / "teachers.json")
    save_csv(history, out / "training_history.csv")
    save_csv_gz(audit, out / "training_weights.csv.gz")
    save_csv(cells, out / "cell_guard.csv")
    save_csv(convergence, out / "head_convergence.csv")
    return models


def evaluate(models, frames, meta, values, threshold, report, out):
    """Development read: thresholds from normal `threshold` parents, report on `report` parents + children."""
    allowed = {n: f[f.burst.between(*threshold) | f.burst.between(*report)].copy() for n, f in frames.items()}
    rows, preds = [], []
    for (mode, seed), fits in models.items():
        raw = score_raw(fits, allowed)
        gen = score_generated(fits, meta, values)
        rep, val = raw[raw.burst.between(*report)], raw[raw.burst.between(*threshold)]
        for nominal, cap in ((1, len(val) // 120), (6, len(val) * 6 // 120)):
            fit = fit_thresholds(val, cap)
            rows.append(dict(detector=mode, seed=seed, nominal_budget=nominal, denominator=len(val),
                             achieved=fit["val_alarms"], **threshold_row(fit)))
            source = f"normal_{threshold[0]}_{threshold[1]}"
            preds.append(sequential_predictions(rep, fit["thresholds"], mode, seed, nominal, source))
            preds.append(sequential_predictions(gen, fit["thresholds"], mode, seed, nominal, source))
    pred = pd.concat(preds, ignore_index=True)
    if pred.duplicated(["detector", "case_id", "prefix", "budget", "policy"]).any():
        raise AssertionError("duplicate prediction identity")
    results = group_results(pred)
    save_csv(results, out / "results.csv")
    save_csv(pd.DataFrame(rows), out / "thresholds.csv")
    save_csv_gz(pred, out / "predictions.csv.gz")
    return pred, results


def run_primary(frames, data):
    start = time.time()
    meta, values = data["training"]
    models = train_all(frames, meta, values, FIT, REFERENCE, SEQ)
    md, vd = data["development"]
    keep = md.parent_burst.between(*DEV_EVAL).to_numpy()
    pred, results = evaluate(models, frames, md.loc[keep].reset_index(drop=True), vd[keep],
                             DEV_THRESHOLD, DEV_EVAL, SEQ)
    write_json(SEQ / "scope.json", dict(protocol_hash=PROTOCOL_HASH, phase="development", fit=list(FIT),
                                        reference=list(REFERENCE), evaluation=list(DEV_EVAL),
                                        threshold=list(DEV_THRESHOLD), seconds=time.time() - start))
    return models, pred, results


def run_control(frames, name):
    scope, out, start = PROTOCOL["controls"][name], SCOPES[name], time.time()
    fit = range(scope["fit"][0], scope["fit"][1] + 1)
    meta, values, params = control_cases(fit, fit)
    models = train_all(frames, meta, values, tuple(scope["fit"]), tuple(scope["reference"]), out)
    report = range(scope["evaluation"][0], scope["evaluation"][1] + 1)
    md, vd, _ = control_cases(fit, report, include_held=True)
    pred, results = evaluate(models, frames, md, vd, tuple(scope["threshold"]), tuple(scope["evaluation"]), out)
    write_json(out / "generator_parameters.json", params)
    write_json(out / "scope.json", dict(protocol_hash=PROTOCOL_HASH, phase="chronological_control",
                                        seconds=time.time() - start, **scope))
    return models, pred, results


def acceptance(results, control=False):
    """Registered HSEQ checks on parent-then-seed means at n=4 against each rival."""
    full = results.copy()
    full["mode"] = mode_of(full.detector)
    grid = [(f, s, 1, o) for f in ("AI2_constant_shift", "AI1_constant_shift") for s in (.25, .5, 1., 2.) for o in (1, 3)]
    grid += [("AI0_localized_sample3_shift", s, 1, 3) for s in (.25, .5, 1., 2.)]
    grid += [("all_channel_gain", .02, 0, 1), ("normal", 0., 0, 1)]
    coverage = ["family", "severity", "label", "onset", "prefix", "budget"]
    expected = {(f, s, lab, o, n, b) for f, s, lab, o in grid for n in NS for b in (1, 6)}
    for mode in ALL_MODES:
        got = full[full["mode"].eq(mode)]
        if set(got.seed) != set(SEEDS):
            raise ValueError("missing seed coverage: " + mode)
        for seed in SEEDS:
            g = got[got.seed.eq(seed)]
            ids = list(g[coverage].itertuples(index=False, name=None))
            if len(ids) != len(set(ids)) or set(ids) != expected:
                raise ValueError("missing or duplicated acceptance grid: " + mode)
            if not g.parent_mean_alarm.between(0, 1).all() or (g[["children", "unique_parents"]] <= 0).any().any():
                raise ValueError("undefined acceptance rate or empty exposure")
    grouped = full[full["mode"].isin(ALL_MODES)].groupby(coverage)
    if (grouped.children.nunique() != 1).any() or (grouped.unique_parents.nunique() != 1).any():
        raise ValueError("detectors/seeds have mismatched exposure")
    keys = ["family", "severity", "budget", "label", "onset"]
    n4 = full[full.prefix.eq(4)]
    means = n4.groupby(["mode"] + keys, dropna=False).parent_mean_alarm.mean().reset_index()
    target = means[means["mode"].eq("SYN-HSEQ")].set_index(keys).parent_mean_alarm
    rivals = ["SYN-HCAP", "SYN-HFAIL", "SYN-HINF", "SYN-HSHUFF", "SYN-HMORE", "SYN-OVCE"]
    checks = []
    for rival in rivals:
        rr = means[means["mode"].eq(rival)].set_index(keys).parent_mean_alarm
        for key, value in target.items():
            family, severity, budget, label, onset = key
            detection = (family in ("AI2_constant_shift", "AI1_constant_shift") and onset == 1) \
                or family == "AI0_localized_sample3_shift"
            if not (detection or family in ("normal", "all_channel_gain")):
                continue
            delta = float(value - rr.loc[key])
            passed = delta >= -.02 - 1e-12 if detection else delta <= 1e-12
            checks.append(dict(rival=rival, family=family, severity=severity, budget=budget, onset=onset,
                               check="weak_or_counter_detection" if detection else "normal_risk_nonincrease",
                               hseq=float(value), rival_rate=float(rr.loc[key]), delta=delta, passed=bool(passed),
                               control=control))
    table = pd.DataFrame(checks)
    benefit = all(len(nr) == 2 and bool((nr.delta < -1e-12).all())
                  for nr in (table[table.rival.eq(r) & table.family.eq("normal")] for r in rivals))
    constraints = bool(table.passed.all())
    return table, dict(constraints_pass=constraints, strict_normal_benefit=bool(benefit),
                       provisional_accept=bool(constraints and (control or benefit)))


def paired_errors(pred, role):
    """Pairwise both/left-only/right-only/neither error counts per scenario cell, parent-averaged."""
    out = []
    pred = pred[pred.role.eq(role)]
    for seed in SEEDS:
        selected = pred[pred.seed.eq(seed) | pred.detector.eq("B-MATCHED.s0")]
        for onset in (1, 3):
            sub = selected[selected.onset.eq(onset) | selected.family.eq("normal")]
            if sub.empty:
                continue
            wrong = sub.assign(wrong=(sub.alarm != sub.label).astype(int)).pivot_table(
                index=PAIR_ID + ["label"], columns="detector", values="wrong", aggfunc="first")
            if wrong.isna().any().any():
                raise ValueError("detectors have different case coverage")
            idx = wrong.index.to_frame(index=False)
            names = sorted(wrong.columns)
            for left, right in itertools.combinations(names, 2):
                a, b = wrong[left].to_numpy(), wrong[right].to_numpy()
                cat = np.select([(a == 1) & (b == 1), a == 1, b == 1], [0, 1, 2], 3)
                frame = idx[PAIR_CELL + ["parent_id"]].copy()
                for k, label in enumerate(("both", "left", "right", "neither")):
                    frame[label] = (cat == k).astype(int)
                per_parent = frame.groupby(PAIR_CELL + ["parent_id"], dropna=False).agg(
                    both=("both", "sum"), left=("left", "sum"), right=("right", "sum"),
                    neither=("neither", "sum"), total=("both", "size")).reset_index()
                for k in ("both", "left", "right", "neither"):
                    per_parent["r_" + k] = per_parent[k] / per_parent.total
                cell = per_parent.groupby(PAIR_CELL, dropna=False).agg(
                    children=("total", "sum"), unique_parents=("parent_id", "size"), both_wrong=("both", "sum"),
                    left_only_wrong=("left", "sum"), right_only_wrong=("right", "sum"),
                    neither_wrong=("neither", "sum"), parent_mean_both_wrong=("r_both", "mean"),
                    parent_mean_left_only_wrong=("r_left", "mean"), parent_mean_right_only_wrong=("r_right", "mean"),
                    parent_mean_neither_wrong=("r_neither", "mean")).reset_index()
                cell["parent_mean_left_error"] = cell.parent_mean_both_wrong + cell.parent_mean_left_only_wrong
                cell["parent_mean_right_error"] = cell.parent_mean_both_wrong + cell.parent_mean_right_only_wrong
                cell["diagnostic_oracle_error"] = cell.parent_mean_both_wrong
                cell.insert(len(PAIR_CELL), "left", left)
                cell.insert(len(PAIR_CELL) + 1, "right", right)
                cell["onset"], cell["seed_group"] = onset, seed
                out.append(cell)
    return pd.concat(out, ignore_index=True)


def normal_loss(pred, models, frames, bounds, scope, out=None):
    """Actual-normal BCE/Brier of every stochastic detector on common evaluable prefixes."""
    common = {n: f[f.burst.between(*bounds) & f.evaluable] for n, f in frames.items()}
    all_ids = set(frames[4].loc[frames[4].burst.between(*bounds), "burst_id"])
    if out is not None:
        ids = pd.concat([f[["burst_id"]].rename(columns={"burst_id": "case_id"}).assign(scope=scope, prefix=n)
                         for n, f in common.items()], ignore_index=True)
        save_csv(ids, out / "normal_loss_common_ids.csv")
    normal = pred[pred.family.eq("normal") & pred.detector.ne("B-MATCHED.s0")]
    expected = {(f"{m}.s{s}", s, n, b) for m in ALL_MODES for s in SEEDS for n in NS for b in (1, 6)}
    if set(normal[["detector", "seed", "prefix", "budget"]].itertuples(index=False, name=None)) != expected:
        raise ValueError("normal-loss detector grid incomplete")
    rows = []
    for (detector, seed, n, budget), g in normal.groupby(["detector", "seed", "prefix", "budget"]):
        prob = g.probability.to_numpy(float)
        ok = np.isfinite(prob)
        f = common[n]
        if set(g.case_id) != all_ids or not g.label.eq(0).all() or set(g.loc[ok, "case_id"]) != set(f.burst_id):
            raise ValueError("normal-loss cohort changed")
        mode, s = detector.rsplit(".s", 1)
        z = models[(mode, int(s))][n].logit(f[FEATURE_COLS].to_numpy(float))
        aligned = g.set_index("case_id").loc[f.burst_id, "probability"].to_numpy(float)
        if not np.allclose(expit(z), aligned, rtol=1e-10, atol=1e-12):
            raise ValueError("logits do not reproduce the saved probabilities")
        rows.append(dict(scope=scope, detector=detector, seed=seed, prefix=n, budget=budget, normal_parents=len(g),
                         loss_parents=int(ok.sum()), undefined_probability=int((~ok).sum()),
                         normal_BCE=float(np.logaddexp(0, z).mean()), normal_Brier=float(np.mean(expit(z) ** 2)),
                         alarms=int(g.alarm.sum()), abstentions=int(g.abstain.sum()),
                         status="post_observation_user_priority; synthetic_objective_probability"))
    return pd.DataFrame(rows)


def loss_summary(table):
    t = table.assign(mode=mode_of(table.detector))
    return t.groupby(["scope", "mode", "prefix", "budget"]).agg(
        normal_BCE_mean=("normal_BCE", "mean"), normal_BCE_sd=("normal_BCE", "std"),
        normal_Brier_mean=("normal_Brier", "mean"), normal_Brier_sd=("normal_Brier", "std"),
        alarms_mean=("alarms", "mean"), alarms_sd=("alarms", "std"),
        loss_parents=("loss_parents", "first"), normal_parents=("normal_parents", "first")).reset_index()


def tradeoff_figure(summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    modes = ["SYN-HCAP", "SYN-HFAIL", "SYN-HINF", "SYN-HSEQ", "SYN-HSHUFF", "SYN-HMORE"]
    colors = dict(zip(modes, plt.get_cmap("tab10").colors))
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), constrained_layout=True)
    for ax, scope in zip(axes, SCOPES):
        for mode in modes:
            for budget, marker in ((1, "o"), (6, "s")):
                r = summary[summary.scope.eq(scope) & summary["mode"].eq(mode)
                            & summary.prefix.eq(4) & summary.budget.eq(budget)].iloc[0]
                ax.errorbar(r.normal_BCE_mean, r.alarms_mean, xerr=r.normal_BCE_sd, yerr=r.alarms_sd, marker=marker,
                            color=colors[mode], capsize=2, linestyle="none",
                            label=mode.replace("SYN-", "") if budget == 1 else None)
        ax.set(title=scope, xlabel="Actual-normal BCE (n4)", ylabel="Normal alarms (all parents)")
        ax.grid(alpha=.2)
    axes[-1].legend(fontsize=8)
    fig.suptitle("G4R fixed candidates: mean ± seed SD; circle: budget 1, square: budget 6", fontsize=10)
    fig.savefig(SEQ / "normal_loss_alarm_tradeoff.png", dpi=160, metadata={"Software": "KAMP G4R"})
    plt.close(fig)


def close_development(frames, scoped):
    """Acceptance, paired errors, normal-loss readouts and the registered verdict."""
    checks, summaries, losses, sensitivity = [], {}, [], []
    for name, (models, pred, results) in scoped.items():
        out = SCOPES[name]
        table, summary = acceptance(results, control=name != "primary")
        table["scope"] = name
        checks.append(table)
        summaries[name] = summary
        if name == "primary":
            save_csv(table.drop(columns="scope"), out / "primary_acceptance_checks.csv")
        save_csv(paired_errors(pred, "development"), out / "paired_errors.csv")
        fit = FIT if name == "primary" else tuple(PROTOCOL["controls"][name]["fit"])
        bounds = DEV_EVAL if name == "primary" else tuple(PROTOCOL["controls"][name]["evaluation"])
        loss = normal_loss(pred, models, frames, bounds, name, out)
        save_csv(loss, out / ("normal_loss_primary.csv" if name == "primary" else "normal_loss_checkpoint.csv"))
        losses.append(loss)
        r = results.assign(mode=mode_of(results.detector))
        sensitivity.append(r.groupby(["mode", "family", "severity", "onset", "label", "prefix", "budget"], dropna=False)
                           .agg(parent_detection_mean=("parent_mean_alarm", "mean"),
                                parent_detection_sd=("parent_mean_alarm", "std"),
                                children_per_seed=("children", "first"),
                                parents_per_seed=("unique_parents", "first")).reset_index().assign(scope=name))
    save_csv(pd.concat(checks, ignore_index=True), SEQ / "acceptance_checks.csv")
    loss = pd.concat(losses, ignore_index=True)
    save_csv(loss, SEQ / "normal_loss_priority.csv")
    summary = loss_summary(loss)
    save_csv(summary, SEQ / "normal_loss_priority_summary.csv")
    save_csv(pd.concat(sensitivity, ignore_index=True), SEQ / "sensitivity_seed_summary.csv")
    tradeoff_figure(summary)
    accepted = all(s["provisional_accept"] for s in summaries.values())
    verdict = dict(scopes=summaries, verdict="ACCEPT" if accepted else "REJECT",
                   deployment_recommendation="SYN-HSEQ research candidate only" if accepted else "retain original G3 B",
                   selection_uses_locked_or_report=False)
    write_json(SEQ / "development_verdict.json", verdict)
    posthoc_fixes(scoped)
    recovery_comparison(loss)
    return verdict


def posthoc_fixes(scoped):
    rows = []
    for name, (_, pred, _) in scoped.items():
        q = pred[pred.family.eq("normal") & pred.prefix.eq(4) & pred.budget.eq(1)]
        for seed in SEEDS:
            a = q[q.detector.eq(f"SYN-HCAP.s{seed}")].set_index("case_id")
            b = q[q.detector.eq(f"SYN-HSEQ.s{seed}")].set_index("case_id").loc[a.index]
            ok = a.score.notna() & b.score.notna()
            rows.append(dict(scope=name, seed=seed, normal_parents=len(a), finite_scores=int(ok.sum()),
                             HCAP_alarms=int(a.alarm.sum()), HSEQ_alarms=int(b.alarm.sum()),
                             fixed=int((a.alarm.eq(1) & b.alarm.eq(0)).sum()),
                             broken=int((a.alarm.eq(0) & b.alarm.eq(1)).sum()),
                             score_rank_spearman=float(spearmanr(a.loc[ok, "score"], b.loc[ok, "score"]).statistic)))
    save_csv(pd.DataFrame(rows), SEQ / "posthoc_normal_alarm_fixes.csv")


def recovery_comparison(loss):
    """Agreement with the rounded control observations preserved before the G4 rerun."""
    old = json.loads((ROOT / "research/checkpoints/2026-10-02_controls_observation_partial.json").read_text())
    n4 = loss[loss.prefix.eq(4) & loss.budget.eq(1)].assign(mode=lambda t: mode_of(t.detector))
    means = n4.groupby(["scope", "mode"]).agg(BCE=("normal_BCE", "mean"), alarms=("alarms", "mean"))
    rows = []
    for statistic, field in (("normal_BCE_n4_mean", "BCE"), ("alarms_n4_budget1_mean", "alarms")):
        for scope, modes in old[statistic].items():
            for mode, observed in modes.items():
                actual = float(means.loc[(scope, mode), field])
                rows.append(dict(scope=scope, mode=mode, statistic=statistic, preserved_rounded=observed,
                                 rerun=actual, agrees_with_rounded_observation=abs(actual - observed) <= 5e-7))
    save_csv(pd.DataFrame(rows), SEQ / "controls_recovery_comparison.csv")


# ------------------------------------------------------------------- freeze
FROZEN = ["sequential/models.json", "sequential/development_verdict.json", "sequential/acceptance_checks.csv",
          "sequential/results.csv", "sequential/thresholds.csv", "sequential/controls/forward/results.csv",
          "sequential/controls/reverse/results.csv"]


def freeze():
    paths = [ROOT / "configs/prefix_sequential_v2.json"] + sorted((ROOT / "src/kamp/g4r").glob("*.py")) \
        + [OUT / p for p in FROZEN]
    manifest = dict(experiment="EXP-016 (G4R)", rule="no fit, tuning or selection after this manifest",
                    hashes={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    write_json(FINAL / "freeze_manifest.json", manifest)
    return manifest


def check_freeze():
    manifest = json.loads((FINAL / "freeze_manifest.json").read_text())
    for path, digest in manifest["hashes"].items():
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise RuntimeError("frozen G4R input changed after freeze: " + path)


# -------------------------------------------------------------------- final
def run_final(frames, data):
    check_freeze()
    models = load_models(SEQ / "models.json", frames)
    abnormal_frames = raw_frames("abnormal")
    ml, vl = data["locked"]
    locked, retro, traces = [], [], []
    for (mode, seed), fits in models.items():
        budget_normal = score_raw(fits, subset_frames(frames, DEV_THRESHOLD))
        gen = score_generated(fits, ml, vl)
        locked_normal = score_raw(fits, subset_frames(frames, LOCKED)).assign(role="locked")
        raw = score_raw(fits, subset_frames(frames, (RETRO_THRESHOLD[0], RETRO_REPORT[1])))
        report = raw[raw.burst.between(*RETRO_REPORT)].assign(role="retrospective")
        abnormal = score_raw(fits, abnormal_frames).assign(role="retrospective")
        val = raw[raw.burst.between(*RETRO_THRESHOLD)]
        for nominal, cap in ((1, 0), (6, 3)):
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


def final_tables(frames, models, final, scoped, development_loss):
    final_loss = pd.concat([normal_loss(final["locked"], models, frames, LOCKED, "locked"),
                            normal_loss(final["retrospective"], models, frames, RETRO_REPORT, "retrospective")],
                           ignore_index=True)
    save_csv(final_loss, FINAL / "normal_loss.csv")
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

    scopes = {name: pred for name, (_, pred, _) in scoped.items()}
    coverage, absent = [], []
    for name, pred in {**scopes, **final}.items():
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


def markdown_table(frame):
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "" if not np.isfinite(v) else f"{v:.6g}"
        return str(v)
    lines = ["| " + " | ".join(frame.columns) + " |", "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join(lines)


def write_report(base, verdict, summary, rm):
    picked = summary[summary.prefix.eq(4) & summary.budget.eq(1)
                     & summary["mode"].isin(["SYN-HCAP", "SYN-HINF", "SYN-HSEQ", "SYN-HMORE"])]
    text = ["# G4R — independent re-implementation of the registered G4/G5 run", "",
            f"G3 bridge (EXP-013 re-run): **{base['status']}**, {base['checks_passed']}/{base['checks_total']} checks; "
            f"max |B score − saved G3 score| = {base['max_score_abs_difference_vs_g3']:.3g}.", "",
            f"Development verdict recomputed from the registered acceptance rule: **{verdict['verdict']}** "
            f"→ {verdict['deployment_recommendation']}. G4R is a separate reproducibility track; it does not "
            "replace the registered G4 decision or the G3 B submission model.", "",
            "Actual-normal loss at n=4, budget 1 (seed mean, sample SD):", "",
            markdown_table(picked[["scope", "mode", "normal_BCE_mean", "normal_BCE_sd", "alarms_mean",
                                   "loss_parents", "all_normal_parents"]]), "",
            "Retrospective real read at n=4 (one abnormal recording, 21 bursts; 127 normal bursts):", "",
            markdown_table(rm[rm.prefix.eq(4)][["mode", "budget", "TP_mean", "FP_mean", "FN_mean", "F1_mean", "F1_sd"]]),
            "", "Limits are unchanged from the registered run: synthetic positives are hypotheses, sigmoids are "
            "synthetic-objective outputs and not field probabilities, the real blocks were consumed earlier, and "
            "n2/n3/n4 are 0.1/0.2/0.3 s of burst observation, not physical lead time.", ""]
    (OUT / "REPORT.md").write_text("\n".join(text))


def run_all():
    start = time.time()
    base = baseline.run()
    print("G4R EXP-013 bridge:", base["status"], flush=True)
    frames = raw_frames()
    data = build_primary()
    print("G4R generator built", flush=True)
    scoped = {"primary": run_primary(frames, data)}
    for name in ("forward", "reverse"):
        print("G4R control:", name, flush=True)
        scoped[name] = run_control(frames, name)
    verdict = close_development(frames, scoped)
    print("G4R development verdict:", verdict["verdict"], flush=True)
    freeze()
    models, final = run_final(frames, data)
    summary, rm = final_tables(frames, models, final, scoped, pd.read_csv(SEQ / "normal_loss_priority.csv"))
    write_report(base, verdict, summary, rm)
    write_json(OUT / "runtime.json", dict(seconds=time.time() - start))
    print(f"G4R closed in {time.time() - start:.0f}s", flush=True)
    return dict(baseline=base, verdict=verdict["verdict"])


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2))
