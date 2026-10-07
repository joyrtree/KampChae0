"""G4 failure-map diagnostics for backbone B (read-only reuse of src/kamp).

Detector: ModelB (kamp.exp004_failure_readout), fit on normal train 0-351 per prefix
k in {2,3,4}; thresholds = fit_policy_amended (kamp.exp003b_r2_table_revised, default
order N->2) on the 120 normal validation bursts; strict '>'; budgets 1/120 and 6/120.

This script re-derives B's per-burst scores and thresholds, checks them against the
existing G3 artifacts, and writes descriptive decompositions. It fits nothing new except
the within-day forward B fit, which re-uses kamp.exp010_robustness._score_region exactly
as EXP-010 did (to recover the alarm IDs that EXP-010 did not save).

Run:  PYTHONPATH=src python research/experiments/EXP-003b/analysis/b_failure_map.py
Writes only under research/experiments/EXP-003b/analysis/out/.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from kamp.exp003_r2_table import prefix_rms
from kamp.exp003b_r2_table_revised import fit_policy_amended
from kamp.exp004_failure_readout import POLICY_NS, TRAIN, VAL, policy_alarm, score_all
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest
from kamp.data_audit import SIGNALS

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / "out"
G3 = ROOT / "results" / "g3"
BUDGETS = (1, 6)
CH = {c: [f"{c}__{s}" for s in ("mean", "sd", "min", "max", "mad1")] for c in SIGNALS}
CURRENT_EDGES = (89.210055, 131.1248)  # exp011_grid_boundaries.csv (train-derived)
VIB_EDGES = (0.076301, 0.137429)


def binlab(x, e):
    return np.where(np.isnan(x), "uneval", np.where(x <= e[0], "LOW", np.where(x <= e[1], "MID", "HIGH")))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []
    scored, models = score_all()
    samples = load_all_canonical_bursts()
    man = load_manifest()
    vs = {k: build_v_n(k, samples, man) for k in POLICY_NS}

    # ---- reproduction check against results/g3/exp004_scores.csv
    old = pd.read_csv(G3 / "exp004_scores.csv")
    m = scored.merge(old, on="burst_id", suffixes=("", "_old"))
    for k in POLICY_NS:
        a, b = m[f"score_n{k}"].to_numpy(float), m[f"score_n{k}_old"].to_numpy(float)
        same = np.allclose(np.nan_to_num(a, nan=-1), np.nan_to_num(b, nan=-1), rtol=0, atol=1e-9)
        checks.append({"check": f"scores k={k} reproduce exp004_scores.csv", "value": f"{len(m)} bursts",
                       "pass": bool(same)})

    val = scored[(scored.recording == "normal") & (scored.burst >= VAL[0]) & (scored.burst <= VAL[1])]
    thr = {}
    for bud in BUDGETS:
        p = fit_policy_amended(val, bud, POLICY_NS)
        thr[bud] = p["thresholds"]
        checks.append({"check": f"amended thresholds {bud}/120", "value": str({k: round(v, 6) for k, v in p["thresholds"].items()}),
                       "pass": p["val_alarms"] == bud})
        for k in POLICY_NS:
            s = val.loc[val[f"eval_n{k}"], f"score_n{k}"].to_numpy(float)
            checks.append({"check": f"{bud}/120 k={k}: threshold rank on val grid (1=max); val evaluable",
                           "value": f"rank {int((s >= p['thresholds'][k]).sum())} of {len(s)}; thr==val max: {np.isclose(p['thresholds'][k], s.max())}",
                           "pass": True})

    # ---- per-burst policy table
    df = scored.copy()
    R4 = prefix_rms(vs[4], 4)
    lv = vs[4][["burst_id"]].copy()
    lv["current_level_n4"] = R4[:, 2]
    lv["vibration_level_n4"] = np.fmax(R4[:, 0], R4[:, 1])
    lv["current_mean_n4"] = vs[4]["AI2_Current__mean"].to_numpy(float)
    df = df.merge(lv, on="burst_id").merge(man[["burst_id", "load_proxy"]], on="burst_id")
    df["cell_n4"] = pd.Series(binlab(df.current_level_n4.to_numpy(float), CURRENT_EDGES)) + " x " + \
        pd.Series(binlab(df.vibration_level_n4.to_numpy(float), VIB_EDGES))
    vals = {k: val.loc[val[f"eval_n{k}"], f"score_n{k}"].to_numpy(float) for k in POLICY_NS}
    for bud in BUDGETS:
        pa = policy_alarm(df, thr[bud], POLICY_NS)
        df[f"alarm_{bud}"] = pa["alarm"].to_numpy()
        df[f"first_k_{bud}"] = pa["first_alarm_n"].to_numpy()
        for k in POLICY_NS:
            df[f"ratio_k{k}_{bud}"] = df[f"score_n{k}"] / thr[bud][k]
    for k in POLICY_NS:
        # validation bursts scoring >= this burst at k (single-check cost of catching it at k)
        s = df[f"score_n{k}"].to_numpy(float)
        df[f"val_ge_k{k}"] = [np.nan if np.isnan(x) else int((vals[k] >= x).sum()) for x in s]
        df[f"val_pct_k{k}"] = [np.nan if np.isnan(x) else round(100 * (vals[k] < x).mean(), 1) for x in s]
    df.to_csv(OUT / "b_per_burst_policy.csv", index=False)

    lat = pd.read_csv(G3 / "exp011_latency_per_burst.csv")
    lat = lat[(lat.arm == "B") & (lat.budget == "1/120") & (lat.evidence_status == "selection/development")]
    ab = df[df.recording == "abnormal"].set_index("burst")
    agree = all((np.isnan(r.first_alarm_n) and np.isnan(ab.loc[r.abnormal_burst, "first_k_1"]))
                or r.first_alarm_n == ab.loc[r.abnormal_burst, "first_k_1"] for r in lat.itertuples())
    checks.append({"check": "first-alarm k per abnormal burst reproduces exp011_latency_per_burst.csv (1/120, dev)",
                   "value": f"{len(lat)} rows", "pass": bool(agree)})

    # ---- per-feature decomposition and per-channel marginal distances
    rows, chrows = [], []
    for k in POLICY_NS:
        mb = models[k]
        v = vs[k].set_index("burst_id")
        ok = v.evaluable
        Z = ((v.loc[ok, FEATURE_COLS].to_numpy(float) - mb.mu_) / mb.sd_) - mb.center_
        PZ = Z @ mb.prec_
        C = Z * PZ
        d = C.sum(axis=1)
        ids = v.index[ok]
        # per-channel marginal Mahalanobis (same fit, marginal covariance block)
        marg = {}
        for c, cols in CH.items():
            j = [FEATURE_COLS.index(x) for x in cols]
            P = np.linalg.pinv(mb.cov_[np.ix_(j, j)], rcond=mb.RCOND, hermitian=True)
            marg[c] = np.einsum("ij,jk,ik->i", Z[:, j], P, Z[:, j])
        is_val = np.array([(bid.startswith("N") and VAL[0] <= int(bid[1:]) <= VAL[1]) for bid in ids])
        for i, bid in enumerate(ids):
            for jj, f in enumerate(FEATURE_COLS):
                rows.append({"burst_id": bid, "k": k, "feature": f, "z": Z[i, jj], "contrib": C[i, jj],
                             "score": d[i]})
            r = {"burst_id": bid, "k": k, "score": d[i]}
            for c in SIGNALS:
                jj = [FEATURE_COLS.index(x) for x in CH[c]]
                r[f"contrib_share_{c}"] = C[i, jj].sum() / d[i]
                r[f"marg_{c}"] = marg[c][i]
                r[f"marg_{c}_val_max"] = marg[c][is_val].max()
                r[f"marg_{c}_val_ge"] = int((marg[c][is_val] >= marg[c][i]).sum())
            r["max_abs_z_feature"] = FEATURE_COLS[int(np.argmax(np.abs(Z[i])))]
            r["max_abs_z"] = float(np.abs(Z[i]).max())
            r["top_contrib_feature"] = FEATURE_COLS[int(np.argmax(C[i]))]
            r["top_contrib_share"] = float(C[i].max() / d[i])
            chrows.append(r)
        checks.append({"check": f"contributions sum to score k={k}", "value": f"max abs diff {np.abs(d - mb.score(v.loc[ok, FEATURE_COLS].to_numpy(float))).max():.2e}",
                       "pass": bool(np.allclose(d, mb.score(v.loc[ok, FEATURE_COLS].to_numpy(float))))})
        checks.append({"check": f"covariance rank / cond at k={k}", "value": f"rank {mb.rank_}/15, cond {mb.cond_:.3g}", "pass": True})
    feat = pd.DataFrame(rows)
    chan = pd.DataFrame(chrows)
    case_ids = set(df[df.recording == "abnormal"].burst_id) | set(
        df[(df.split == "val") & df.alarm_6].burst_id)
    feat[feat.burst_id.isin(case_ids)].to_csv(OUT / "b_case_feature_contrib.csv", index=False)
    chan.to_csv(OUT / "b_channel_decomposition.csv", index=False)

    # ---- nearest correctly-handled case (Euclidean on standardized z at n=4)
    mb = models[4]
    v4 = vs[4].set_index("burst_id")
    Z4 = pd.DataFrame(((v4[FEATURE_COLS].to_numpy(float) - mb.mu_) / mb.sd_) - mb.center_,
                      index=v4.index, columns=FEATURE_COLS)
    near = []
    abn = df[(df.recording == "abnormal")]
    det2 = abn[(abn.first_k_1 == 2) & abn.eval_n4].burst_id.tolist()
    detected = abn[abn.alarm_1 & abn.eval_n4].burst_id.tolist()
    vq = df[(df.split == "val") & ~df.alarm_6 & df.eval_n4].burst_id.tolist()
    for r in df[(df.recording == "abnormal") & ((df.first_k_1 != 2) | ~df.alarm_1)].itertuples():
        if not r.eval_n4:
            continue
        pool = det2 if r.alarm_1 else detected
        dist = np.sqrt(((Z4.loc[pool] - Z4.loc[r.burst_id]) ** 2).sum(axis=1))
        near.append({"case": r.burst_id, "case_type": "FN" if not r.alarm_1 else f"late k={int(r.first_k_1)}",
                     "pool": "abnormal first alarm k=2" if r.alarm_1 else "abnormal detected",
                     "nearest": dist.idxmin(), "dist_z": round(dist.min(), 3)})
    for r in df[(df.split == "val") & df.alarm_6].itertuples():
        dist = np.sqrt(((Z4.loc[vq] - Z4.loc[r.burst_id]) ** 2).sum(axis=1))
        near.append({"case": r.burst_id, "case_type": "val FP 6/120" + (" and 1/120" if r.alarm_1 else ""),
                     "pool": "val not alarmed at 6/120", "nearest": dist.idxmin(), "dist_z": round(dist.min(), 3)})
    pd.DataFrame(near).to_csv(OUT / "b_nearest_cases.csv", index=False)

    # ---- within-day forward alarm ids (EXP-010 driver, re-used unchanged)
    from kamp.exp010_robustness import WITHIN_DAY, _score_region
    spec = WITHIN_DAY["forward_fit_early_report_late"]
    wd = _score_region("B", 0, vs, spec["fit"], POLICY_NS)
    thr_f = wd[(wd.recording == "normal") & wd.burst.between(*spec["thr"])]
    rep_f = wd[(wd.recording == "normal") & wd.burst.between(*spec["report"])]
    fwd_rows = []
    for bud in BUDGETS:
        b = int(np.floor(bud / 120 * len(thr_f)))
        pol = fit_policy_amended(thr_f, b, POLICY_NS)
        a = policy_alarm(rep_f, pol["thresholds"], POLICY_NS)
        ids = a[a.alarm].burst_id.tolist()
        checks.append({"check": f"within-day forward B {bud}/120 reproduces EXP-010", "value": f"{len(ids)}/{len(rep_f)}",
                       "pass": len(ids) == {1: 8, 6: 22}[bud]})
        for bid in rep_f.burst_id:
            fwd_rows.append({"nominal_budget": f"{bud}/120", "burst_id": bid, "alarm": bid in ids,
                             "first_k": a.set_index("burst_id").loc[bid, "first_alarm_n"]})
    fw = pd.DataFrame(fwd_rows).merge(df[["burst_id", "burst", "load_proxy", "current_level_n4",
                                          "vibration_level_n4", "current_mean_n4", "cell_n4", "n_samples"]],
                                      on="burst_id")
    # fit-region (0-131) reference levels for the same proxies
    fit_ref = df[(df.recording == "normal") & df.burst.between(*spec["fit"])]
    fw.to_csv(OUT / "b_within_day_forward_alarms.csv", index=False)
    summ = []
    for bud in ("1/120", "6/120"):
        x = fw[fw.nominal_budget == bud]
        for cell, g in x.groupby("cell_n4"):
            summ.append({"nominal_budget": bud, "cell_n4": cell, "alarms": int(g.alarm.sum()), "exposure": len(g)})
    pd.DataFrame(summ).to_csv(OUT / "b_within_day_forward_by_cell.csv", index=False)
    lv_cmp = pd.DataFrame([{
        "slice": nm, "n_eval_n4": int(g.eval_n4.sum()),
        "current_level_median": round(g.current_level_n4.median(), 2),
        "current_mean_median": round(g.current_mean_n4.median(), 2),
        "vibration_level_median": round(g.vibration_level_n4.median(), 4),
        "share_HIGH_current": round((binlab(g.current_level_n4.to_numpy(float), CURRENT_EDGES) == "HIGH").sum() / max(1, g.eval_n4.sum()), 3)}
        for nm, g in [("normal 0-131 (within-day fit)", fit_ref),
                      ("normal 132-175", df[(df.recording == 'normal') & df.burst.between(132, 175)]),
                      ("normal 176-351", df[(df.recording == 'normal') & df.burst.between(176, 351)]),
                      ("normal train 0-351", df[(df.recording == 'normal') & df.burst.between(*TRAIN)]),
                      ("normal val 352-471", df[(df.recording == 'normal') & df.burst.between(*VAL)]),
                      ("abnormal 0-20", df[df.recording == 'abnormal'])]])
    lv_cmp.to_csv(OUT / "b_level_by_block.csv", index=False)
    pd.DataFrame(checks).to_csv(OUT / "b_sanity_checks.csv", index=False)
    print(pd.DataFrame(checks).to_string())


if __name__ == "__main__":
    main()
