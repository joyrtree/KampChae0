# 역할: 표 2-7a 공분산 축소 추정(Ledoit-Wolf) vs PACE, 4.7절 학습 구간 진단
"""EXP-017 — P3: B vs B-LW (Ledoit-Wolf shrinkage), with B-DROP2 as an explanatory ablation.

Card (fixed before any result): preregistration/covariance_shrinkage_card.md.
Reuses, unchanged: ModelB, fit_policy_amended (N->2), policy_alarm, the within-day split
scheme, the G4 iteration read-out (src/kamp/candidate_common_read.py) and the existing
chronological-control generator (kamp.scenarios.prefix_scenarios.generate_for_parents).
Reads normal bursts 0-471 and the abnormal recording through the frozen first-alarm read-out
only; never normal 472-598. Deterministic; no seeds.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.covariance import ledoit_wolf
from sklearn.metrics import roc_auc_score

from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import POLICY_NS, TRAIN, VAL, ModelB, policy_alarm
from kamp.robustness import WITHIN_DAY
from kamp.features import FEATURE_COLS
from kamp.scenarios.prefix_scenarios import case_features, generate_for_parents

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "sec2_covariance_shrinkage"
_spec = importlib.util.spec_from_file_location("candidate_common_read", ROOT / "src/kamp/candidate_common_read.py")
G4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G4)

ARMS = ("B", "B-LW", "B-DROP2")
BUDGETS = (1, 6)
DIRS = {"forward": "forward_fit_early_report_late", "backward": "backward_fit_late_report_early"}
CUR = np.array([c.startswith("AI2") for c in FEATURE_COLS])
GAIN_COMBOS = [("SC-P02", 1.0), ("SC-P02", 2.0), ("SC-P04", 1.0), ("SC-P04", 2.0)]
TOL = 1e-12


class Arm:
    """One detector at one prefix n. Standardization, centring and S are ModelB's own."""

    def __init__(self, arm: str, X: np.ndarray, n: int):
        self.base = b = ModelB(X)
        self.arm, self.n = arm, n
        self.alpha, self.drop_cur_load = np.nan, None
        S, p = b.cov_, b.cov_.shape[0]
        w, U = np.linalg.eigh(S)
        self.retained = np.where(w > b.RCOND * w.max())[0]          # ascending order
        self.w, self.U = w, U
        if arm == "B":
            self.P = b.prec_
        elif arm == "B-LW":
            Z = (X - b.mu_) / b.sd_
            self.alpha = float(ledoit_wolf(Z)[1])
            self.tau = float(np.trace(S) / p)
            self.P = np.linalg.inv((1 - self.alpha) * S + self.alpha * self.tau * np.eye(p))
        elif arm == "B-DROP2":
            if n == 2:
                self.P = b.prec_
            else:
                drop, kept = self.retained[:2], self.retained[2:]
                self.drop_cur_load = [float((U[CUR, j] ** 2).sum()) for j in drop]
                self.P = (U[:, kept] / w[kept]) @ U[:, kept].T
        else:
            raise ValueError(arm)

    def z(self, X):
        b = self.base
        return (X - b.mu_) / b.sd_ - b.center_

    def score(self, X):
        Z = self.z(X)
        return np.einsum("ij,jk,ik->i", Z, self.P, Z)


def fit_models(vs, fit_ids, arm):
    ids = set(int(i) for i in fit_ids)
    out = {}
    for n in POLICY_NS:
        v = vs[n]
        fit = v[(v.recording == "normal") & v.burst.isin(ids) & v.evaluable]
        out[n] = Arm(arm, fit[FEATURE_COLS].to_numpy(float), n)
    return out


def score_frame(vs, models):
    base = None
    for n in POLICY_NS:
        v = vs[n]
        ok = v.evaluable.to_numpy()
        s = np.full(len(v), np.nan)
        s[ok] = models[n].score(v.loc[ok, FEATURE_COLS].to_numpy(float))
        col = v[["burst_id", "recording", "burst"]].copy()
        col[f"score_n{n}"], col[f"eval_n{n}"] = s, ok
        base = col if base is None else base.merge(col[["burst_id", f"score_n{n}", f"eval_n{n}"]], on="burst_id")
    return base


def region_scorer(arm):
    return lambda vs, lo, hi: score_frame(vs, fit_models(vs, range(lo, hi + 1), arm))


# ------------------------------------------------------------------ within-day + synthetic
def within_day(vs, arm, dkey):
    spec = WITHIN_DAY[DIRS[dkey]]
    fit_ids = list(range(spec["fit"][0], spec["fit"][1] + 1))
    rep_ids = list(range(spec["report"][0], spec["report"][1] + 1))
    models = fit_models(vs, fit_ids, arm)
    sc = score_frame(vs, models)
    nrm = sc[sc.recording == "normal"]
    t, r = nrm[nrm.burst.between(*spec["thr"])], nrm[nrm.burst.between(*spec["report"])]
    meta, vals, params = generate_for_parents(fit_ids, rep_ids, include_held=True)
    kid = meta.copy()
    for n in POLICY_NS:
        kid[f"score_n{n}"] = models[n].score(case_features(vals, n))
        kid[f"eval_n{n}"] = True
    fp_rows, syn_rows, kid_rows = [], [], []
    for b in BUDGETS:
        nb = int(np.floor(b / 120 * len(t)))
        thr = fit_policy_amended(t, nb, POLICY_NS)["thresholds"]
        ra = policy_alarm(r, thr, POLICY_NS)
        fp_rows.append({"arm": arm, "direction": dkey, "budget": f"{b}/120", "thr_budget": f"{nb}/{len(t)}",
                        "thr_alarms_achieved": int(policy_alarm(t, thr, POLICY_NS).alarm.sum()),
                        "fp": int(ra.alarm.sum()), "n_eval": len(r), "abstained": int(ra.abstained.sum()),
                        **{f"thr_n{n}": thr[n] for n in POLICY_NS}})
        ka = policy_alarm(kid, thr, POLICY_NS)
        p04 = ka.card_id.eq("SC-P04")
        ka["detected"] = np.where(p04, ka.first_alarm_n.isin([3, 4]), ka.alarm)
        ka["pre_injection_alarm"] = p04 & ka.first_alarm_n.eq(2)
        ka["arm"], ka["direction"], ka["budget"] = arm, dkey, f"{b}/120"
        kid_rows.append(ka[["arm", "direction", "budget", "case_id", "parent_burst", "card_id", "severity",
                            "sign", "onset", "alarm", "first_alarm_n", "detected", "pre_injection_alarm"]])
        for (card, sev, onset), g in ka.groupby(["card_id", "severity", "onset"]):
            per_parent = g.groupby("parent_burst").detected.mean()   # mean over signs within parent
            row = {"arm": arm, "direction": dkey, "budget": f"{b}/120", "card_id": card, "severity": sev,
                   "onset": onset, "M_parents": int(per_parent.size), "injections": len(g),
                   "R": float(per_parent.mean()),
                   "pre_injection_alarm_rate": float(g.pre_injection_alarm.mean())}
            for sg in sorted(g.sign.unique()):
                row[f"rate_sign{int(sg):+d}"] = float(g[g.sign == sg].detected.mean())
            syn_rows.append(row)
    # secondary: partial AUROC at n=4 (threshold-free, report normals vs children)
    rn4 = r[r.eval_n4]
    pa = []
    for (card, sev, onset), g in kid.groupby(["card_id", "severity", "onset"]):
        if card == "SC-P03":
            continue
        y = np.r_[np.zeros(len(rn4)), np.ones(len(g))]
        s = np.r_[rn4.score_n4.to_numpy(), g.score_n4.to_numpy()]
        pa.append({"arm": arm, "direction": dkey, "card_id": card, "severity": sev, "onset": onset,
                   "pAUROC_maxfpr0.05": float(roc_auc_score(y, s, max_fpr=0.05)),
                   "AUROC": float(roc_auc_score(y, s))})
    diag = [{"arm": arm, "fit": dkey, "n": n, "alpha": models[n].alpha,
             "drop2_current_loading": models[n].drop_cur_load} for n in POLICY_NS]
    return (pd.DataFrame(fp_rows), pd.DataFrame(syn_rows), pd.concat(kid_rows), pd.DataFrame(pa),
            pd.DataFrame(diag), models, (r, kid, meta), params)


# ------------------------------------------------------------------ decomposition (explanatory)
def decompose(models_b, models_lw, groups):
    """B-LW minus B score, split into the two smallest retained directions and the rest.
    Exact because spherical shrinkage keeps B's eigenvectors."""
    rows = []
    for n in (3, 4):
        mb, ml = models_b[n], models_lw[n]
        w, U, ret = mb.w, mb.U, mb.retained
        wl = (1 - ml.alpha) * w + ml.alpha * ml.tau
        two, rest = ret[:2], ret[2:]
        for name, X in groups(n).items():
            if len(X) == 0:
                continue
            A = mb.z(X) @ U
            dB = A[:, ret] ** 2 / w[ret]
            dL = A[:, ret] ** 2 / wl[ret]
            dlt = dL - dB
            rows.append({"n": n, "group": name, "cases": len(X),
                         "B_score_median": float(np.median(dB.sum(1))),
                         "LW_score_median": float(np.median(dL.sum(1))),
                         "delta_two_dirs_median": float(np.median(dlt[:, :2].sum(1))),
                         "delta_rest_median": float(np.median(dlt[:, 2:].sum(1))),
                         "B_two_dir_share_median": float(np.median(dB[:, :2].sum(1) / dB.sum(1)))})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ training-amount diagnostic
def training_amount(vs, arm):
    rows = []
    sets = {"full 0-351": range(0, 352), "thinned even 0-351": range(0, 352, 2), "shortened 0-175": range(0, 176)}
    for name, ids in sets.items():
        sc = score_frame(vs, fit_models(vs, ids, arm))
        val = sc[(sc.recording == "normal") & sc.burst.between(*VAL)]
        abn = sc[sc.recording == "abnormal"]
        for b in BUDGETS:
            thr = fit_policy_amended(val, b, POLICY_NS)["thresholds"]
            a = policy_alarm(abn, thr, POLICY_NS).set_index("burst")
            nt = [i for i in a.index if i not in G4.IN_SAMPLE]
            rows.append({"arm": arm, "fit_set": name, "fit_bursts": len(list(ids)), "budget": f"{b}/120",
                         "val_alarms": int(policy_alarm(val, thr, POLICY_NS).alarm.sum()),
                         "non_target_TP_of_18": int(a.loc[nt, "alarm"].sum()),
                         "first_k_counts": {int(k): int((a.loc[nt, "first_alarm_n"] == k).sum()) for k in POLICY_NS}})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ verdict (card C1-C5)
def verdict(real_cmp, fp, syn):
    def fpv(arm, d, b):
        return int(fp[(fp.arm == arm) & (fp.direction == d) & (fp.budget == f"{b}/120")].fp.iloc[0])

    def R(arm, card, sev, onset, d, b):
        q = syn[(syn.arm == arm) & (syn.card_id == card) & (syn.severity == sev) & (syn.onset == onset)
                & (syn.direction == d) & (syn.budget == f"{b}/120")]
        assert len(q) == 1, (arm, card, sev, onset, d, b)
        return float(q.R.iloc[0])

    rc = real_cmp[real_cmp.candidate == "B-LW"]
    c1 = {r.budget: {"lost": list(r.lost), "later_or_lost": list(r.later_or_lost)} for r in rc.itertuples()}
    C1 = all(len(v["lost"]) == 0 and len(v["later_or_lost"]) == 0 for v in c1.values())
    c2 = {f"{d}@{b}": (fpv("B-LW", d, b), fpv("B", d, b)) for d in DIRS for b in BUDGETS}
    C2 = all(l <= bb for l, bb in c2.values())
    c3 = {f"{d}@{b}": (R("B-LW", "SC-P03", 0.02, 1, d, b), R("B", "SC-P03", 0.02, 1, d, b)) for d in DIRS for b in BUDGETS}
    C3 = all(l <= bb + TOL for l, bb in c3.values())
    c4 = {f"s{s}|{d}@{b}": R("B", "SC-P01", s, 1, d, b) - R("B-LW", "SC-P01", s, 1, d, b)
          for s in (0.25, 0.5, 1.0, 2.0) for d in DIRS for b in BUDGETS}
    C4 = all(v <= 0.02 + TOL for v in c4.values())
    c5a = {f"forward@{b}": (fpv("B-LW", "forward", b), fpv("B", "forward", b)) for b in BUDGETS}
    C5a = all(bb > 0 and l <= 0.75 * bb + TOL for l, bb in c5a.values())
    onset_of = {"SC-P02": 1, "SC-P04": 3}
    c5b = {f"{c}|s{s}": {f"{d}@{b}": R("B-LW", c, s, onset_of[c], d, b) - R("B", c, s, onset_of[c], d, b)
                         for d in DIRS for b in BUDGETS} for c, s in GAIN_COMBOS}
    C5b = any(all(v >= 0.10 - TOL for v in cell.values()) for cell in c5b.values())
    keep = C1 and C2 and C3 and C4 and (C5a or C5b)
    return {"C1_real_no_loss_no_later": C1, "C1_detail": c1,
            "C2_within_day_fp_le_B": C2, "C2_detail_LW_vs_B": c2,
            "C3_P03_le_B": C3, "C3_detail_LW_vs_B": c3,
            "C4_P01_loss_le_0.02": C4, "C4_detail_loss": c4,
            "C5a_forward_fp_le_75pct_nonzero": C5a, "C5a_detail": c5a,
            "C5b_single_combo_gain_ge_0.10": C5b, "C5b_detail_gain": c5b,
            "verdict": "KEEP" if keep else "KILL"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    vs = G4.load_vs()[2]
    # frozen protocol, real (selection-view regression check) + within-day counts from the G4 read-out
    reads = {a: G4.readout(region_scorer(a), vs) for a in ARMS}
    real_cmp = pd.concat([G4.compare(a, reads[a], reads["B"]) for a in ARMS[1:]])
    real_cmp.to_csv(OUT / "real_frozen_protocol_compare.csv", index=False)
    fps, syns, kids, pas, diags, models, data = [], [], [], [], [], {}, {}
    for a in ARMS:
        for d in DIRS:
            fp, syn, kid, pa, dg, m, dat, params = within_day(vs, a, d)
            fps.append(fp); syns.append(syn); kids.append(kid); pas.append(pa); diags.append(dg)
            models[(a, d)], data[(a, d)] = m, dat
            if a == "B":
                (OUT / f"generator_params_{d}.json").write_text(json.dumps(params, indent=1, default=str))
    fp, syn, pa = pd.concat(fps), pd.concat(syns), pd.concat(pas)
    fp.to_csv(OUT / "within_day_normal_fp.csv", index=False)
    syn.to_csv(OUT / "synthetic_detection_rates.csv", index=False)
    pd.concat(kids).to_csv(OUT / "synthetic_case_alarms.csv.gz", index=False)
    pa.to_csv(OUT / "secondary_partial_auroc_n4.csv", index=False)
    # frozen-protocol alpha / drop2 loadings too
    for a in ("B-LW", "B-DROP2"):
        m = fit_models(vs, range(TRAIN[0], TRAIN[1] + 1), a)
        diags.append(pd.DataFrame([{"arm": a, "fit": "frozen 0-351", "n": n, "alpha": m[n].alpha,
                                    "drop2_current_loading": m[n].drop_cur_load} for n in POLICY_NS]))
    pd.concat(diags).to_csv(OUT / "diagnostics_alpha_drop2.csv", index=False)
    # sanity: B within-day FP from this code == G4 read-out == historical 8/22/2/5
    sanity = []
    for a in ARMS:
        for d, key in DIRS.items():
            for b in BUDGETS:
                mine = int(fp[(fp.arm == a) & (fp.direction == d) & (fp.budget == f"{b}/120")].fp.iloc[0])
                sanity.append({"arm": a, "direction": d, "budget": b, "this_code": mine, "g4_readout": reads[a][(key, b)]})
    sanity = pd.DataFrame(sanity)
    sanity.to_csv(OUT / "sanity_within_day_crosscheck.csv", index=False)
    assert (sanity.this_code == sanity.g4_readout).all(), "within-day FP mismatch between code paths"
    hist = {("forward", 1): 8, ("forward", 6): 22, ("backward", 1): 2, ("backward", 6): 5}
    for (d, b), v in hist.items():
        got = int(sanity[(sanity.arm == "B") & (sanity.direction == d) & (sanity.budget == b)].this_code.iloc[0])
        assert got == v, f"B {d}@{b}: {got} != historical {v}"
    # explanatory decomposition: forward within-day normals + synthetic, frozen protocol abnormal
    mb, ml = models[("B", "forward")], models[("B-LW", "forward")]
    r, kid, meta = data[("B", "forward")]
    from kamp.scenarios.prefix_scenarios import case_features as cf
    _, vals, _ = generate_for_parents(list(range(0, 132)), list(range(176, 352)), include_held=True)

    def groups_fwd(n):
        v = vs[n]
        rn = v[(v.recording == "normal") & v.burst.between(176, 351) & v.evaluable][FEATURE_COLS].to_numpy(float)
        g = {"forward eval normals": rn}
        for c, s, o in [("SC-P01", 2.0, 1), ("SC-P02", 2.0, 1), ("SC-P04", 2.0, 3), ("SC-P03", 0.02, 1)]:
            idx = np.where((meta.card_id == c) & (meta.severity == s) & (meta.onset == o))[0]
            g[f"{c} s{s} o{o}"] = cf(vals[idx], n)
        return g
    dec = decompose(mb, ml, groups_fwd)
    mbf = fit_models(vs, range(0, 352), "B"); mlf = fit_models(vs, range(0, 352), "B-LW")

    def groups_abn(n):
        v = vs[n]
        return {"abnormal 21 (consumed, descriptive)": v[(v.recording == "abnormal") & v.evaluable][FEATURE_COLS].to_numpy(float),
                "validation normals 352-471": v[(v.recording == "normal") & v.burst.between(*VAL) & v.evaluable][FEATURE_COLS].to_numpy(float)}
    dec = pd.concat([dec.assign(fit="forward 0-131"), decompose(mbf, mlf, groups_abn).assign(fit="frozen 0-351")])
    dec.to_csv(OUT / "explanatory_score_decomposition.csv", index=False)
    pd.concat([training_amount(vs, a) for a in ARMS]).to_csv(OUT / "diagnostic_training_amount.csv", index=False)
    v = verdict(real_cmp, fp, syn)
    (OUT / "verdict.json").write_text(json.dumps(v, indent=1, default=str))
    print(json.dumps({k: v[k] for k in v if not k.endswith("detail") and "detail" not in k}, indent=1))


if __name__ == "__main__":
    main()
