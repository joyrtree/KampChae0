# 역할: 표 2-7a 앙상블: 채널별 합집합 경보와 PACE 비교(DX-0~3)
"""G4 discriminating checks DX-0..DX-3 for the hypotheses registered in research/HYPOTHESES.md
("G4 competing hypotheses", read rules fixed before this script ran).

Development evidence only: normal train 0-351, normal validation 352-471, and the 21 abnormal
bursts as fold selection-block reads (B is fold-invariant). No normal test burst (472-598) is
read: every frame passed to a threshold or a report is asserted to be <= 471.
Ids 3, 8, 18 were read at G2 -> in-sample; they are reported apart from every read rule.

DX-1  G4-H1  per-channel marginal-distance union policy vs B (frozen fit and within-day forward)
DX-2  G4-H2  HIGH-current normal alarm rate by prefix phase-extremity tercile
DX-3  G4-H3  AI2 feature spread in HIGH-current bursts, late vs early train
DX-0  G4-H0  in-sample count of legal n<=4 statistics beyond every validation burst for 3, 18

Nothing here is the proposed module; the union policy is a diagnostic of B's own fit.
Run:  PYTHONPATH=src python -m kamp.channel_union_ensemble   (writes outputs/sec2_channel_union_ensemble/)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import SIGNALS
from kamp.baseline_models import prefix_rms
from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import POLICY_NS, TRAIN, VAL, ModelB, policy_alarm, score_all
from kamp.robustness import WITHIN_DAY
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

OUT = Path(__file__).resolve().parents[2] / "outputs" / "sec2_channel_union_ensemble"
CH = {c: [FEATURE_COLS.index(f"{c}__{s}") for s in ("mean", "sd", "min", "max", "mad1")] for c in SIGNALS}
CURRENT_EDGES = (89.210055, 131.1248)  # inputs/main_package_tables/early_grid_boundaries.csv (train-derived)
IN_SAMPLE = (3, 8, 18)
NON_TARGET_LATE = (2, 4, 15, 19, 20)
FWD = WITHIN_DAY["forward_fit_early_report_late"]


def no_test(df: pd.DataFrame, what: str) -> None:
    bad = df[(df.recording == "normal") & (df.burst > VAL[1])]
    assert bad.empty, f"{what}: normal test burst read"


# ------------------------------------------------------------------ DX-1 helpers
def marginals(model: ModelB, v: pd.DataFrame) -> pd.DataFrame:
    """Per-channel squared Mahalanobis on the 5x5 block of the SAME fit (pinv, same rcond)."""
    out = v[["burst_id", "recording", "burst"]].copy()
    ok = v["evaluable"].to_numpy()
    Z = ((v.loc[ok, FEATURE_COLS].to_numpy(float) - model.mu_) / model.sd_) - model.center_
    for c, j in CH.items():
        P = np.linalg.pinv(model.cov_[np.ix_(j, j)], rcond=model.RCOND, hermitian=True)
        d = np.full(len(v), np.nan)
        d[ok] = np.einsum("ij,jk,ik->i", Z[:, j], P, Z[:, j])
        out[c] = d
    return out


def union_frame(models: dict, vs: dict) -> pd.DataFrame:
    base = None
    for k in POLICY_NS:
        m = marginals(models[k], vs[k]).rename(columns={c: f"{c}_k{k}" for c in SIGNALS})
        base = m if base is None else base.merge(m, on=["burst_id", "recording", "burst"])
    return base


CHECKS = [(k, c) for k in POLICY_NS for c in SIGNALS]  # evaluation order: k ascending
DESCENT = [(k, c) for k in sorted(POLICY_NS, reverse=True) for c in SIGNALS]  # k 4->2, AI0->AI1->AI2


def union_alarm(df: pd.DataFrame, thr: dict) -> pd.DataFrame:
    alarm = np.zeros(len(df), bool)
    first = np.full(len(df), np.nan)
    first_ch = np.full(len(df), "", dtype=object)
    for k in POLICY_NS:
        hit_k = np.zeros(len(df), bool)
        chs = [[] for _ in range(len(df))]
        for c in SIGNALS:
            s = df[f"{c}_k{k}"].to_numpy(float)
            h = np.nan_to_num(s, nan=-np.inf) > thr[(k, c)]
            for i in np.where(h & ~alarm)[0]:
                chs[i].append(c)
            hit_k |= h
        new = hit_k & ~alarm
        first[new] = k
        for i in np.where(new)[0]:
            first_ch[i] = "+".join(chs[i])
        alarm |= new
    return pd.DataFrame({"burst_id": df.burst_id.to_numpy(), "burst": df.burst.to_numpy(),
                         "alarm": alarm, "first_k": first, "first_channel": first_ch})


def fit_union(val: pd.DataFrame, budget: int) -> dict:
    """§E3-style rank descent for the 9-check union policy, validation bursts only."""
    grids = {}
    thr = {}
    for kc in CHECKS:
        s = val[f"{kc[1]}_k{kc[0]}"].to_numpy(float)
        s = s[~np.isnan(s)]
        grids[kc] = np.sort(np.unique(s))[::-1]
        thr[kc] = float(grids[kc][0])  # validation max; strict '>' -> no alarm
    for kc in DESCENT:
        while True:
            below = grids[kc][grids[kc] < thr[kc]]
            if below.size == 0:
                break
            trial = dict(thr)
            trial[kc] = float(below[0])
            if union_alarm(val, trial).alarm.sum() <= budget:
                thr = trial
            else:
                break
    n = int(union_alarm(val, thr).alarm.sum())
    assert n <= budget
    return thr


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    samples = load_all_canonical_bursts()
    man = load_manifest()
    vs = {k: build_v_n(k, samples, man) for k in POLICY_NS}
    scored, models = score_all()
    summary = []

    # ============================================================== DX-1 frozen fit
    U = union_frame(models, vs)
    uval = U[(U.recording == "normal") & U.burst.between(*VAL)]
    no_test(uval, "DX-1 val")
    abnB = scored[scored.recording == "abnormal"]
    valB = scored[(scored.recording == "normal") & scored.burst.between(*VAL)]
    rows, thr_rows = [], []
    for bud in (1, 6):
        thrU = fit_union(uval, bud)
        for kc, t in thrU.items():
            thr_rows.append({"fit": "frozen_train_0_351", "budget": f"{bud}/120", "k": kc[0], "channel": kc[1],
                             "threshold": t, "val_max": float(np.nanmax(uval[f"{kc[1]}_k{kc[0]}"]))})
        ua = union_alarm(U[U.recording == "abnormal"], thrU).set_index("burst")
        uv = union_alarm(uval, thrU)
        ba = policy_alarm(abnB, fit_policy_amended(valB, bud, POLICY_NS)["thresholds"], POLICY_NS).set_index("burst")
        for b in range(21):
            rows.append({"budget": f"{bud}/120", "abnormal_burst": b, "in_sample_G2": b in IN_SAMPLE,
                         "B_first_k": ba.loc[b, "first_alarm_n"], "union_first_k": ua.loc[b, "first_k"],
                         "union_first_channel": ua.loc[b, "first_channel"]})
        summary.append({"check": "DX-1", "set": "validation (frozen fit)", "budget": f"{bud}/120",
                        "value": f"union val alarms {int(uv.alarm.sum())}/120: "
                                 f"{sorted(uv.loc[uv.alarm, 'burst'].tolist())} via {uv.loc[uv.alarm, 'first_channel'].tolist()}"})
    dx1 = pd.DataFrame(rows)
    dx1["earlier"] = (dx1.union_first_k < dx1.B_first_k) | (dx1.B_first_k.isna() & dx1.union_first_k.notna())
    dx1["later_or_lost"] = (dx1.union_first_k > dx1.B_first_k) | (dx1.B_first_k.notna() & dx1.union_first_k.isna())
    dx1.to_csv(OUT / "dx1_union_vs_B_per_burst.csv", index=False)
    pd.DataFrame(thr_rows).to_csv(OUT / "dx1_union_thresholds.csv", index=False)

    # ============================================================== DX-1 within-day forward
    fwd_models, fwd_B = {}, {}
    for k in POLICY_NS:
        v = vs[k]
        fit = v[(v.recording == "normal") & v.burst.between(*FWD["fit"]) & v.evaluable]
        fwd_models[k] = ModelB(fit[FEATURE_COLS].to_numpy(float))
    Uf = union_frame(fwd_models, vs)
    Uf = Uf[Uf.recording == "normal"]
    thr_f, rep_f = Uf[Uf.burst.between(*FWD["thr"])], Uf[Uf.burst.between(*FWD["report"])]
    no_test(thr_f, "DX-1 fwd thr"); no_test(rep_f, "DX-1 fwd rep")
    # B on the same forward fit (reproduces EXP-010: 8/176 and 22/176)
    Bf = vs[4][["burst_id", "recording", "burst"]].copy()
    for k in POLICY_NS:
        v = vs[k]
        ok = v.evaluable.to_numpy()
        s = np.full(len(v), np.nan)
        s[ok] = fwd_models[k].score(v.loc[ok, FEATURE_COLS].to_numpy(float))
        Bf = Bf.merge(pd.DataFrame({"burst_id": v.burst_id, f"score_n{k}": s, f"eval_n{k}": ok}), on="burst_id")
    Bf = Bf[Bf.recording == "normal"]
    fwd_rows = []
    for bud in (1, 6):
        b = int(np.floor(bud / 120 * len(thr_f)))
        tu = fit_union(thr_f, b)
        ua = union_alarm(rep_f, tu)
        tb = fit_policy_amended(Bf[Bf.burst.between(*FWD["thr"])], b, POLICY_NS)["thresholds"]
        ba = policy_alarm(Bf[Bf.burst.between(*FWD["report"])], tb, POLICY_NS)
        fwd_rows.append({"nominal_budget": f"{bud}/120", "thr_slice_admissible": f"{b}/{len(thr_f)}",
                         "B_alarms": int(ba.alarm.sum()), "union_alarms": int(ua.alarm.sum()),
                         "exposure": len(rep_f),
                         "union_first_channel_counts": ua.loc[ua.alarm, "first_channel"].value_counts().to_dict()})
    fwd = pd.DataFrame(fwd_rows)
    fwd.to_csv(OUT / "dx1_within_day_forward.csv", index=False)

    for bud in ("1/120", "6/120"):
        d = dx1[dx1.budget == bud]
        nt = d[d.abnormal_burst.isin(NON_TARGET_LATE)]
        lost = d[d.B_first_k.notna() & d.union_first_k.isna()]
        f = fwd[fwd.nominal_budget == bud].iloc[0]
        summary.append({"check": "DX-1", "set": "abnormal selection reads", "budget": bud,
                        "value": f"TP B {int(d.B_first_k.notna().sum())}/21, union {int(d.union_first_k.notna().sum())}/21; "
                                 f"non-target late earlier {int(nt.earlier.sum())}/5 {nt.loc[nt.earlier, 'abnormal_burst'].tolist()}; "
                                 f"later-or-lost {int(d.later_or_lost.sum())} {d.loc[d.later_or_lost, 'abnormal_burst'].tolist()}; "
                                 f"lost {lost.abnormal_burst.tolist()}; in-sample 3/8/18 union first_k "
                                 f"{d.set_index('abnormal_burst').loc[list(IN_SAMPLE), 'union_first_k'].tolist()}"})
        summary.append({"check": "DX-1", "set": "within-day forward report 176-351", "budget": bud,
                        "value": f"B {f.B_alarms}/{f.exposure}, union {f.union_alarms}/{f.exposure} (threshold slice {f.thr_slice_admissible})"})

    # ============================================================== DX-2
    smp = samples["normal"]
    wb = smp.groupby("burst")["AI2_Current"].agg(["mean", "std"]).rename(columns={"mean": "wb_mean", "std": "wb_sd"})
    v4 = vs[4][vs[4].recording == "normal"].set_index("burst")
    R = prefix_rms(vs[4][vs[4].recording == "normal"], 4)
    cur = pd.Series(R[:, 2], index=v4.index)
    high = cur > CURRENT_EDGES[1]
    ext = ((v4["AI2_Current__mean"] - wb["wb_mean"]).abs() / wb["wb_sd"]).rename("extremity")
    train_high = ext[high & (ext.index <= TRAIN[1])].dropna()
    edges = tuple(np.quantile(train_high, [1 / 3, 2 / 3]))
    terc = pd.Series(np.where(ext <= edges[0], "T1_low", np.where(ext <= edges[1], "T2_mid", "T3_high")), index=ext.index)
    dx2 = []
    thrB6 = fit_policy_amended(valB, 6, POLICY_NS)["thresholds"]
    aval = policy_alarm(valB, thrB6, POLICY_NS).set_index("burst")["alarm"]
    b2 = int(np.floor(6 / 120 * 44))
    afwd = policy_alarm(Bf[Bf.burst.between(*FWD["report"])],
                        fit_policy_amended(Bf[Bf.burst.between(*FWD["thr"])], b2, POLICY_NS)["thresholds"],
                        POLICY_NS).set_index("burst")["alarm"]
    ratios = {}
    for name, al in (("validation B 6/120", aval), ("within-day forward B 2/44", afwd)):
        ids = [i for i in al.index if high.get(i, False)]
        g = pd.DataFrame({"alarm": al.loc[ids], "tercile": terc.loc[ids]})
        r = {}
        for t in ("T1_low", "T2_mid", "T3_high"):
            gg = g[g.tercile == t]
            r[t] = (int(gg.alarm.sum()), len(gg))
            dx2.append({"set": name, "tercile": t, "alarms": r[t][0], "exposure": r[t][1],
                        "rate": r[t][0] / r[t][1] if r[t][1] else np.nan})
        lo = r["T1_low"][0] / r["T1_low"][1] if r["T1_low"][1] else np.nan
        hi = r["T3_high"][0] / r["T3_high"][1] if r["T3_high"][1] else np.nan
        ratios[name] = np.inf if lo == 0 and hi > 0 else (hi / lo if lo else np.nan)
        summary.append({"check": "DX-2", "set": name, "budget": "",
                        "value": f"HIGH-current terciles {r}; top/bottom ratio {ratios[name]}"})
    pd.DataFrame(dx2).to_csv(OUT / "dx2_phase_extremity.csv", index=False)
    summary.append({"check": "DX-2", "set": "tercile edges (train HIGH-current)", "budget": "",
                    "value": f"{np.round(edges, 4).tolist()} from {len(train_high)} bursts"})

    # ============================================================== DX-3
    ai2 = [f"AI2_Current__{s}" for s in ("mean", "sd", "min", "max", "mad1")]
    ok4 = v4.evaluable & high
    early = v4.loc[ok4 & (v4.index <= 131), ai2]
    late = v4.loc[ok4 & (v4.index >= 220) & (v4.index <= 351), ai2]
    dx3 = pd.DataFrame({"feature": ai2, "sd_early_0_131": early.std(ddof=1).to_numpy(),
                        "sd_late_220_351": late.std(ddof=1).to_numpy()})
    dx3["ratio_late_over_early"] = dx3.sd_late_220_351 / dx3.sd_early_0_131
    dx3["n_early"], dx3["n_late"] = len(early), len(late)
    dx3.to_csv(OUT / "dx3_ai2_spread_late_vs_early.csv", index=False)
    summary.append({"check": "DX-3", "set": "HIGH-current train bursts", "budget": "",
                    "value": f"n early {len(early)}, late {len(late)}; ratios "
                             f"{dict(zip(dx3.feature.str.replace('AI2_Current__', ''), dx3.ratio_late_over_early.round(3)))}; "
                             f">=1.25: {int((dx3.ratio_late_over_early >= 1.25).sum())}/5"})

    # ============================================================== DX-0 (in-sample)
    def r1(x):
        x = np.asarray(x, float)
        if len(x) < 3:
            return np.nan
        d = x - x.mean()
        den = (d ** 2).sum()
        return np.nan if den == 0 else (d[1:] * d[:-1]).sum() / den

    stats = {}
    for rec in ("normal", "abnormal"):
        s = samples[rec]
        for b, g in s.groupby("burst"):
            key = ("N" if rec == "normal" else "A") + f"{b:03d}"
            for n in (3, 4):
                if len(g) >= n:
                    for c in SIGNALS:
                        stats.setdefault(key, {})[f"r1_{c}_n{n}"] = r1(g[c].to_numpy()[:n])
    S = pd.DataFrame.from_dict(stats, orient="index")
    F = vs[4].set_index("burst_id")[FEATURE_COLS]
    T = F.join(S)
    val_ids = [f"N{b:03d}" for b in range(VAL[0], VAL[1] + 1)]
    Tv = T.loc[val_ids].dropna(how="all")
    dx0 = []
    for bid in ("A003", "A008", "A018"):
        for col in T.columns:
            x = T.loc[bid, col]
            vv = Tv[col].dropna()
            if np.isnan(x) or vv.empty:
                continue
            dx0.append({"burst_id": bid, "statistic": col, "value": x, "val_min": vv.min(), "val_max": vv.max(),
                        "beyond_all_val": bool(x > vv.max() or x < vv.min()), "n_val": len(vv)})
    dx0 = pd.DataFrame(dx0)
    dx0.to_csv(OUT / "dx0_in_sample_legal_statistics.csv", index=False)
    for bid, g in dx0.groupby("burst_id"):
        summary.append({"check": "DX-0 (in-sample)", "set": bid, "budget": "",
                        "value": f"{int(g.beyond_all_val.sum())}/{len(g)} statistics beyond all validation: "
                                 f"{g.loc[g.beyond_all_val, 'statistic'].tolist()}"})

    pd.DataFrame(summary).to_csv(OUT / "dx_summary.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 220):
        print(pd.DataFrame(summary).to_string())


if __name__ == "__main__":
    main()
