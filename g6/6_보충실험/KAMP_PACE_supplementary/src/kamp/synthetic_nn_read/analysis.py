# 역할: 표 2-6·3-3, 3.6절: AUROC, 시드 범위, 조건별 미탐·오경보(사이클 길이 등) 집계
"""G5R additions to the fixed read: the reporting the registered EXP-016 tables omitted.

Each table answers a rules/EVALUATION.md obligation the original read did not meet;
none fits, tunes, re-thresholds or selects anything.

  retrospective_headline   E4 TP/FP/FN/TN, precision, recall, F1, class ratio; E2 per-block k/7
  threshold_free           E4 secondary AUROC/AUPRC at n=4 on evaluable bursts
  operating_points         E9/E6 cap vs achieved and degenerate thresholds, every scope
  condition_slices         E1/E11 normal alarms and misses per proxy slice with in/out exposure (E7)
  interaction_grid         E11 two-proxy FP and FN grid with exposure
  latency                  E4 cumulative detection by decision prefix (samples and seconds)
  reliability_real         E4/E5 reliability bins with counts on the real blocks (uncalibrated outputs)
  seed_stability           E1/E8 seed disagreement of decisions (variability, not uncertainty)
  locked_headline          compact locked-synthetic target/counter/corruption table
  runtime                  E4 CPU time per burst decision

The original G3 B (submission fallback; fit 0-351, thresholds 352-471) is included
as ``B-G3.s0`` from the G4R EXP-013 bridge. Bin edges for burst length are set
here, after earlier reads of these blocks, and are labelled exploratory (E7).
Normal bursts are one day of operation and the abnormal bursts one recording:
counts are reported as k/n; no bootstrap interval is formed (E8).
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from kamp.data_audit import ROOT
from kamp.pace_model import RELIABILITY_BINS
from kamp.synthetic_nn_train.common import DEV_THRESHOLD, NS, OUT as G4R_OUT, RETRO_THRESHOLD, mode_of, save_csv, score_raw, subset_frames
from kamp.synthetic_nn_read.read import G5R

ANALYSIS = G5R / "analysis"
MANIFEST = ROOT / "data" / "processed" / "burst_split_manifest.csv"
LENGTH_BINS = [0, 4, 20, 40, 10 ** 6]
LENGTH_LABELS = ["1-3 (n4 undefined)", "4-19", "20-39", "40+"]
SLICE_STATUS = "proxy variable predeclared in E11; bin edges set in G5R after earlier reads (exploratory)"
BLOCKS = {"A": (0, 6), "B": (7, 13), "C": (14, 20)}


def _manifest():
    m = pd.read_csv(MANIFEST)[["burst_id", "recording", "burst", "n_samples", "regime", "load_proxy", "rotation_block"]]
    m["length_bin"] = pd.cut(m.n_samples, LENGTH_BINS, right=False, labels=LENGTH_LABELS).astype(str)
    return m


def retrospective_n4(final):
    """One row per detector/seed/budget/burst at decision prefix 4, including original G3 B."""
    p = final["retrospective"]
    p = p[p.prefix.eq(4)][["detector", "seed", "budget", "case_id", "label", "alarm", "first_alarm_prefix",
                           "abstain", "score", "probability"]]
    b = pd.read_csv(G4R_OUT / "pace_score_bridge" / "policy_predictions.csv")
    b = b[(b.recording.eq("abnormal") | b.burst.between(472, 598)) & b.run_id.str.startswith("primary")]
    g3 = pd.DataFrame({"detector": "B-G3.s0", "seed": 0, "budget": b.budget, "case_id": b.burst_id,
                       "label": b.label, "alarm": b.alarm.astype(int), "first_alarm_prefix": b.first_alarm_n,
                       "abstain": b.abstained.astype(int), "score": b.score_n4, "probability": np.nan})
    out = pd.concat([p, g3], ignore_index=True).merge(_manifest().rename(columns={"burst_id": "case_id"}),
                                                      on="case_id", validate="many_to_one")
    counts = out.groupby(["detector", "budget"]).size()
    if not counts.eq(148).all():
        raise AssertionError("retrospective cohort is not 21 abnormal + 127 normal bursts for every detector")
    return out


def headline(r):
    rows = []
    for (d, s, b), g in r.groupby(["detector", "seed", "budget"]):
        pos, neg = g[g.label.eq(1)], g[g.label.eq(0)]
        tp, fp = int(pos.alarm.sum()), int(neg.alarm.sum())
        fn, tn = len(pos) - tp, len(neg) - fp
        row = dict(detector=d, mode=d.rsplit(".s", 1)[0], seed=s, budget=f"{b}/120", TP=tp, FN=fn, FP=fp, TN=tn,
                   precision=tp / (tp + fp) if tp + fp else np.nan, recall=tp / len(pos),
                   F1=2 * tp / (2 * tp + fp + fn) if tp else 0., class_ratio=f"{len(pos)}:{len(neg)}",
                   abstained_abnormal=int(pos.abstain.sum()), abstained_normal=int(neg.abstain.sum()),
                   unit="burst; one abnormal recording")
        for block, (lo, hi) in BLOCKS.items():
            k = pos[pos.burst.between(lo, hi)]
            row[f"block_{block}_detected"] = f"{int(k.alarm.sum())}/{len(k)}"
        rows.append(row)
    t = pd.DataFrame(rows)
    seeds = t.groupby(["mode", "budget"]).agg(seeds=("seed", "size"), TP_mean=("TP", "mean"), TP_min=("TP", "min"),
                                              TP_max=("TP", "max"), FP_mean=("FP", "mean"), FP_min=("FP", "min"),
                                              FP_max=("FP", "max"), F1_mean=("F1", "mean"), F1_sd=("F1", "std"),
                                              recall_mean=("recall", "mean"), precision_mean=("precision", "mean"))
    return t, seeds.reset_index()


def threshold_free(r):
    rows = []
    for (d, s), g in r[r.budget.eq(1)].groupby(["detector", "seed"]):
        ok = g.score.notna()
        y, x = g.loc[ok, "label"], g.loc[ok, "score"]
        rows.append(dict(detector=d, seed=s, prefix=4, evaluable_abnormal=int(y.sum()), evaluable_normal=int((1 - y).sum()),
                         undefined_abnormal=int((~ok & g.label.eq(1)).sum()), undefined_normal=int((~ok & g.label.eq(0)).sum()),
                         AUROC=roc_auc_score(y, x), AUPRC=average_precision_score(y, x),
                         AUPRC_chance=float(y.mean()), note="evaluable n=4 bursts only; threshold-free secondary metric"))
    return pd.DataFrame(rows)


def operating_points(models, frames):
    """Cap use and degeneracy of every fixed threshold vector (locked and retrospective)."""
    caps = pd.read_csv(G5R / "final" / "thresholds.csv")
    rows = []
    for r in caps.itertuples():
        fits = models[(r.detector, r.seed)]
        bounds = DEV_THRESHOLD if r.scope == "locked_synthetic" else RETRO_THRESHOLD
        val = score_raw(fits, subset_frames(frames, bounds))
        exact = json.loads(r.thresholds_full_precision)  # thr_n* columns are rounded to 12 significant digits
        at_max = all(exact[str(n)] == val.loc[val[f"eval_n{n}"], f"score_n{n}"].max() for n in NS)
        rows.append(dict(scope=r.scope, detector=f"{r.detector}.s{r.seed}", budget=f"{r.budget}/120",
                         applied_cap=f"{r.actual_cap}/{r.denominator}", achieved=f"{r.achieved}/{r.denominator}",
                         cap_fully_used=bool(r.achieved == r.actual_cap), zero_cap=bool(r.actual_cap == 0),
                         thresholds_at_fit_maximum_all_prefixes=bool(at_max),
                         degenerate=bool(at_max or (r.achieved == 0 and r.actual_cap >= 1))))
    return pd.DataFrame(rows)


def _slice_rows(g, outcome, var, value, keys):
    inside, outside = g[g[var].astype(str).eq(value)], g[~g[var].astype(str).eq(value)]
    k_in, n_in = int(inside[outcome].sum()), len(inside)
    k_out, n_out = int(outside[outcome].sum()), len(outside)
    rate_in = k_in / n_in if n_in else np.nan
    rate_out = k_out / n_out if n_out else np.nan
    return dict(**keys, variable=var, value=value, events=k_in, exposure=n_in, rate=rate_in, events_outside=k_out,
                exposure_outside=n_out, rate_outside=rate_out,
                rate_ratio=rate_in / rate_out if rate_out and rate_out > 0 else np.nan, status=SLICE_STATUS)


def condition_slices(r):
    r = r.assign(miss=(r.label.eq(1) & r.alarm.eq(0)).astype(int))
    rows = []
    for (d, s, b), g in r.groupby(["detector", "seed", "budget"]):
        keys = dict(detector=d, seed=s, budget=f"{b}/120")
        normal, abnormal = g[g.label.eq(0)], g[g.label.eq(1)]
        for var in ("regime", "load_proxy", "length_bin"):
            for value in sorted(normal[var].astype(str).unique()):
                rows.append(dict(_slice_rows(normal, "alarm", var, value, keys), outcome="false_alarm_normal"))
        for var in ("rotation_block", "length_bin"):
            for value in sorted(abnormal[var].astype(str).unique()):
                rows.append(dict(_slice_rows(abnormal, "miss", var, value, keys), outcome="missed_abnormal"))
    return pd.DataFrame(rows)


def interaction_grid(r):
    r = r.assign(miss=(r.label.eq(1) & r.alarm.eq(0)).astype(int))
    rows = []
    for (d, s, b), g in r.groupby(["detector", "seed", "budget"]):
        for (a, l), c in g[g.label.eq(0)].groupby(["regime", "length_bin"]):
            rows.append(dict(detector=d, seed=s, budget=f"{b}/120", outcome="false_alarm_normal", row_proxy="regime",
                             row=a, column_proxy="length_bin", column=l, events=int(c.alarm.sum()), exposure=len(c)))
        for (a, l), c in g[g.label.eq(1)].groupby(["rotation_block", "length_bin"]):
            rows.append(dict(detector=d, seed=s, budget=f"{b}/120", outcome="missed_abnormal", row_proxy="rotation_block",
                             row=a, column_proxy="length_bin", column=l, events=int(c.miss.sum()), exposure=len(c)))
    t = pd.DataFrame(rows)
    t["rate"] = t.events / t.exposure
    t["status"] = SLICE_STATUS
    return t


def latency(r, final):
    rows = []
    for (d, s, b), g in r[r.label.eq(1)].groupby(["detector", "seed", "budget"]):
        for n in NS:
            k = int((g.first_alarm_prefix <= n).sum())
            rows.append(dict(scope="retrospective_real", detector=d, seed=s, budget=f"{b}/120", decision_prefix=n,
                             seconds_observed=round((n - 1) * .1, 1), cell="abnormal recording",
                             detected=f"{k}/{len(g)}", detection_rate=k / len(g)))
    res = pd.read_csv(G5R / "final" / "locked" / "results.csv")
    res = res[res.label.eq(1)].assign(mode=mode_of(res.detector))
    cells = res.groupby(["mode", "budget", "family", "severity", "onset", "prefix"]).agg(
        detection_rate=("parent_mean_alarm", "mean"), seeds=("seed", "nunique"),
        parents=("unique_parents", "first")).reset_index()
    for row in cells.itertuples():
        rows.append(dict(scope="locked_synthetic", detector=row.mode, seed="mean of seeds", budget=f"{row.budget}/120",
                         decision_prefix=row.prefix, seconds_observed=round((row.prefix - 1) * .1, 1),
                         cell=f"{row.family} s={row.severity:g} onset={row.onset}",
                         detected=f"parent mean over {row.parents} parents", detection_rate=row.detection_rate))
    return pd.DataFrame(rows)


def reliability_real(r):
    rows = []
    syn = r[r.detector.str.startswith("SYN") & r.budget.eq(1)]
    for (d, s), g in syn.groupby(["detector", "seed"]):
        ok = g.probability.notna()
        p, y = g.loc[ok, "probability"].to_numpy(float), g.loc[ok, "label"].to_numpy(int)
        idx = np.digitize(p, RELIABILITY_BINS[1:-1], right=True)
        brier = float(np.mean((p - y) ** 2))
        for b in range(len(RELIABILITY_BINS) - 1):
            m = idx == b
            rows.append(dict(detector=d, seed=s, prefix=4, bin_lo=RELIABILITY_BINS[b], bin_hi=RELIABILITY_BINS[b + 1],
                             bursts=int(m.sum()), abnormal=int(y[m].sum()),
                             mean_probability=float(p[m].mean()) if m.any() else np.nan,
                             observed_rate=float(y[m].mean()) if m.any() else np.nan,
                             brier_all_evaluable=brier, evaluable=int(ok.sum()), undefined=int((~ok).sum()),
                             evaluable_prevalence=f"{int(y.sum())}/{len(y)}",
                             status=("uncalibrated synthetic-objective sigmoid; real blocks already consumed; "
                                     "not a field failure probability")))
    return pd.DataFrame(rows)


def seed_stability(final):
    rows = []
    for scope, pred in final.items():
        p = pred[pred.prefix.eq(4) & ~pred.detector.eq("B-MATCHED.s0")].assign(mode=lambda t: mode_of(t.detector))
        for (mode, b), g in p.groupby(["mode", "budget"]):
            wide = g.pivot_table(index="case_id", columns="seed", values="alarm", aggfunc="first")
            votes = wide.sum(axis=1)
            rows.append(dict(scope=scope, mode=mode, budget=f"{b}/120", cases=len(wide), seeds=wide.shape[1],
                             all_seeds_alarm=int((votes == wide.shape[1]).sum()), no_seed_alarms=int((votes == 0).sum()),
                             seeds_disagree=int(((votes > 0) & (votes < wide.shape[1])).sum()),
                             disagreement_rate=float(((votes > 0) & (votes < wide.shape[1])).mean()),
                             note="seed variability of fixed candidates (E1/E8), not uncertainty about new failures"))
    return pd.DataFrame(rows)


def locked_headline():
    res = pd.read_csv(G5R / "final" / "locked" / "results.csv")
    res = res[res.prefix.eq(4)].assign(mode=mode_of(res.detector))
    cells = {"P01 current shift onset1": res.family.eq("AI2_constant_shift") & res.onset.eq(1),
             "P02 vibration-1 shift onset1": res.family.eq("AI1_constant_shift") & res.onset.eq(1),
             "P04 held-family AI0 sample3": res.family.eq("AI0_localized_sample3_shift"),
             "P03 gain corruption (assumed normal)": res.family.eq("all_channel_gain"),
             "locked actual normals": res.family.eq("normal")}
    rows = []
    for name, m in cells.items():
        g = res[m]
        for (mode, b, sev), c in g.groupby(["mode", "budget", "severity"]):
            per_seed = c.groupby("seed").agg(rate=("parent_mean_alarm", "mean"), alarms=("alarms", "sum"),
                                             children=("children", "sum"))
            rows.append(dict(mode=mode, budget=f"{b}/120", cell=name, severity=sev,
                             alarm_rate_seed_mean=float(per_seed.rate.mean()), alarm_rate_seed_min=float(per_seed.rate.min()),
                             alarm_rate_seed_max=float(per_seed.rate.max()),
                             alarms_per_seed="/".join(f"{int(a)}/{int(n)}" for a, n in zip(per_seed.alarms, per_seed.children)),
                             meaning=("false alarm rate" if name.startswith(("P03", "locked")) else
                                      "parent-mean detection rate at n=4")))
    return pd.DataFrame(rows)


def runtime(models, frames, repeats=20):
    allowed = subset_frames(frames, (472, 598))
    rows = []
    for (mode, seed), fits in models.items():
        if seed != 0:
            continue
        start = time.process_time()
        for _ in range(repeats):
            score_raw(fits, allowed)
        seconds = (time.process_time() - start) / (repeats * len(allowed[4]))
        rows.append(dict(mode=mode, cpu_seconds_per_burst_decision=seconds, bursts=len(allowed[4]), repeats=repeats,
                         note="scores n=2,3,4 for one burst incl. frame assembly; single process, this machine"))
    return pd.DataFrame(rows)


def run(models, frames, final) -> dict:
    r = retrospective_n4(final)
    per_seed, seeds = headline(r)
    tables = {"retrospective_headline": per_seed, "retrospective_headline_by_mode": seeds,
              "threshold_free": threshold_free(r), "operating_points": operating_points(models, frames),
              "condition_slices": condition_slices(r), "interaction_grid": interaction_grid(r),
              "latency": latency(r, final), "reliability_real": reliability_real(r),
              "seed_stability": seed_stability(final), "locked_headline": locked_headline(),
              "runtime": runtime(models, frames)}
    for name, table in tables.items():
        save_csv(table, ANALYSIS / f"{name}.csv")
    return tables
