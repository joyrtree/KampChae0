# 역할: 표 2-7a 부하·운전모드 보정, 특징 보강 5종의 전제 점검
"""G4 iteration premise checks PC-I1..PC-I5 (read rules: preregistration/candidate_variants_rules.md, registered first).

Normal train 0-351 and validation 352-471 only. No abnormal burst, no normal test burst is read.
Run: PYTHONPATH=src python -m kamp.candidate_premise_checks  -> outputs/sec2_load_mode_feature_variants/premise_*.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.covariance import LedoitWolf
from sklearn.mixture import GaussianMixture

from kamp.data_audit import SIGNALS
from kamp.baseline_models import prefix_rms
from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import POLICY_NS, TRAIN, VAL, ModelB, policy_alarm, score_all
from kamp.robustness import WITHIN_DAY
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

OUT = Path(__file__).resolve().parents[2] / "outputs" / "sec2_load_mode_feature_variants"
HIGH_CURRENT = 131.1248  # early_grid_boundaries.csv upper current edge (train-derived)
LOW_CURRENT = 89.210055
CUR = [FEATURE_COLS.index(f"AI2_Current__{s}") for s in ("mean", "sd", "min", "max", "mad1")]
FWD = WITHIN_DAY["forward_fit_early_report_late"]


def normal_prefixes(samples):
    """burst -> (n_samples, array[n, 3]) in SIGNALS order, normal recording only."""
    s = samples["normal"]
    return {int(b): g[SIGNALS].to_numpy(float) for b, g in s.groupby("burst", sort=True)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    samples = load_all_canonical_bursts()
    man = load_manifest()
    vs = {k: build_v_n(k, samples, man) for k in POLICY_NS}
    P = normal_prefixes(samples)
    rows = []
    v4 = vs[4][vs[4].recording == "normal"].set_index("burst")
    rms4 = pd.Series(prefix_rms(vs[4][vs[4].recording == "normal"], 4)[:, 2], index=v4.index)
    tr_ids = [b for b in range(TRAIN[0], TRAIN[1] + 1) if len(P[b]) >= 4]

    # ------------------------------------------------------------ PC-I1
    fm = {}
    for k in POLICY_NS:
        v = vs[k]
        fit = v[(v.recording == "normal") & v.burst.between(*FWD["fit"]) & v.evaluable]
        fm[k] = ModelB(fit[FEATURE_COLS].to_numpy(float))
    sc = vs[4][["burst_id", "recording", "burst"]].copy()
    for k in POLICY_NS:
        v = vs[k]; ok = v.evaluable.to_numpy(); s = np.full(len(v), np.nan)
        s[ok] = fm[k].score(v.loc[ok, FEATURE_COLS].to_numpy(float))
        sc = sc.merge(pd.DataFrame({"burst_id": v.burst_id, f"score_n{k}": s, f"eval_n{k}": ok}), on="burst_id")
    sc = sc[sc.recording == "normal"]
    thr = fit_policy_amended(sc[sc.burst.between(*FWD["thr"])], 2, POLICY_NS)["thresholds"]
    al = policy_alarm(sc[sc.burst.between(*FWD["report"])], thr, POLICY_NS)
    al = al[al.alarm]
    shares = []
    for r in al.itertuples():
        k = int(r.first_alarm_n)
        m = fm[k]
        x = vs[k][(vs[k].recording == "normal") & (vs[k].burst == r.burst)][FEATURE_COLS].to_numpy(float)[0]
        z = (x - m.mu_) / m.sd_ - m.center_
        tot = float(z @ m.prec_ @ z)
        Pc = np.linalg.pinv(m.cov_[np.ix_(CUR, CUR)], rcond=m.RCOND, hermitian=True)
        marg = float(z[CUR] @ Pc @ z[CUR])
        cur_lvl = float(np.sqrt(np.mean(P[r.burst][:k, 2] ** 2)))
        shares.append({"burst": r.burst, "alarm_k": k, "D2": tot, "D2_current_block": marg, "share": marg / tot,
                       "prefix_rms_AI2_at_k": cur_lvl, "high_current": cur_lvl > HIGH_CURRENT})
    sh = pd.DataFrame(shares)
    sh.to_csv(OUT / "premise_I1_chain_rule_forward_alarms.csv", index=False)
    hi = sh[sh.high_current]
    med_share = float(hi.share.median()) if len(hi) else np.nan
    rows.append({"iter": "I1", "check": "(a) median current-block share, high-current forward alarms",
                 "value": f"{med_share:.3f} over {len(hi)} of {len(sh)} alarms", "rule": ">= 0.5 -> arm P-D"})
    rng = np.random.default_rng(0)
    w = np.log(rms4.loc[tr_ids].to_numpy())
    het = {}
    for ch in ("AI0_Vibration", "AI1_Vibration"):
        y = np.log(v4.loc[tr_ids, f"{ch}__sd"].to_numpy(float).clip(min=1e-6))

        def dslope(idx):
            X = np.c_[np.ones(len(idx)), w[idx]]
            b = np.linalg.lstsq(X, y[idx], rcond=None)[0]
            e = y[idx] - X @ b
            return np.linalg.lstsq(X, np.log(np.abs(e) + 1e-9), rcond=None)[0][1], b[1]
        d0, b0 = dslope(np.arange(len(y)))
        boots = np.array([dslope(rng.integers(0, len(y), len(y)))[0] for _ in range(1000)])
        lo, hi_ = np.quantile(boots, [0.025, 0.975])
        het[ch] = (d0, lo, hi_)
        rows.append({"iter": "I1", "check": f"(b) {ch}: law slope b, heteroscedastic slope d [95% CI]",
                     "value": f"b={b0:.3f}; d={d0:.3f} [{lo:.3f}, {hi_:.3f}] (n={len(y)})",
                     "rule": "d>0 and CI excludes 0 for >=1 channel -> arm F1"})
    if med_share >= 0.5:
        v1 = "PREMISE HOLDS -> arm P-D"
    elif any(d > 0 and lo > 0 for d, lo, _ in het.values()):
        v1 = "PREMISE HOLDS -> arm F1"
    else:
        v1 = "KILL (premise absent)"
    rows.append({"iter": "I1", "check": "verdict", "value": v1, "rule": ""})

    # ------------------------------------------------------------ PC-I2
    v2 = vs[2][(vs[2].recording == "normal") & vs[2].burst.between(*TRAIN) & vs[2].evaluable]
    gm = GaussianMixture(2, random_state=0).fit(v2[["AI2_Current__mean"]].to_numpy(float))
    pred = gm.predict(v2[["AI2_Current__mean"]].to_numpy(float))
    lab = (man.set_index("burst_id").loc[v2.burst_id, "load_proxy"].to_numpy() == "LOAD_A").astype(int)
    mis = min(np.mean(pred != lab), np.mean(pred == lab))
    rows.append({"iter": "I2", "check": "k=2 prefix-mean mixture vs whole-burst load mode, misassignment",
                 "value": f"{mis:.3f} (n={len(lab)})", "rule": "<= 0.10"})
    rows.append({"iter": "I2", "check": "verdict", "value": "PREMISE HOLDS" if mis <= 0.10 else "KILL (premise absent)", "rule": ""})

    # ------------------------------------------------------------ PC-I3
    X4 = np.array([P[b][:4, 2] for b in tr_ids])
    best = None
    for per in np.arange(8.0, 30.0001, 0.1):
        c = np.cos(2 * np.pi / per)
        r = X4[:, 3] - (1 + 2 * c) * X4[:, 2] + (1 + 2 * c) * X4[:, 1] - X4[:, 0]
        if best is None or np.mean(r ** 2) < best[1]:
            best = (per, np.mean(r ** 2), r)
    per, mr2, r = best
    ratio = mr2 / np.mean(X4.var(axis=1, ddof=1))
    rho = abs(spearmanr(np.abs(r), rms4.loc[tr_ids].to_numpy()).statistic)
    ids = np.array(tr_ids)
    sr = np.sqrt(np.mean(r[(ids >= 176)] ** 2)) / np.sqrt(np.mean(r[(ids <= 131)] ** 2))
    rows.append({"iter": "I3", "check": "fitted period (samples); E[r^2]/E[s4^2]; |Spearman|(|r|, RMS4 AI2); sigma_r late/early",
                 "value": f"{per:.1f}; {ratio:.3f}; {rho:.3f}; {sr:.3f}", "rule": "ratio<=0.25 and |rho|<=0.3 and 0.8<=sr<=1.25"})
    ok3 = ratio <= 0.25 and rho <= 0.3 and 0.8 <= sr <= 1.25
    rows.append({"iter": "I3", "check": "verdict", "value": "PREMISE HOLDS" if ok3 else "KILL (premise absent)", "rule": ""})

    # ------------------------------------------------------------ PC-I4
    Z = np.array([P[b][:4, [2, 0, 1]].reshape(-1) for b in tr_ids])  # time-major, current first
    lw = LedoitWolf().fit(Z)
    L = np.linalg.cholesky(lw.covariance_)
    E = np.linalg.solve(L, (Z - lw.location_).T).T
    lvl = rms4.loc[tr_ids].to_numpy()
    e2h, e2l = np.mean(E[lvl > HIGH_CURRENT] ** 2), np.mean(E[lvl <= LOW_CURRENT] ** 2)
    rows.append({"iter": "I4", "check": "mean squared standardized one-step error, high/low current",
                 "value": f"{e2h:.3f}/{e2l:.3f} = {e2h / e2l:.3f} (n_high={int((lvl > HIGH_CURRENT).sum())}, n_low={int((lvl <= LOW_CURRENT).sum())})",
                 "rule": "ratio <= 2"})
    rows.append({"iter": "I4", "check": "verdict", "value": "PREMISE HOLDS" if e2h / e2l <= 2 else "KILL (premise absent)", "rule": ""})

    # ------------------------------------------------------------ PC-I5
    _, models = score_all()

    def stats(x):
        return [x.mean(), x.std(ddof=1), x.min(), x.max(), np.abs(np.diff(x)).mean()]

    def feats(arr):
        return np.array([v for ch in range(3) for v in stats(arr[:, ch])])

    ok5 = True
    for k in (3, 4):
        trk = [b for b in range(TRAIN[0], TRAIN[1] + 1) if len(P[b]) >= k]
        vak = [b for b in range(VAL[0], VAL[1] + 1) if len(P[b]) >= k]
        loo = lambda b: [feats(np.delete(P[b][:k], i, axis=0)) for i in range(k)]
        ref = ModelB(np.array([f for b in trk for f in loo(b)]))
        s = lambda ids: np.array([ref.score(np.array(loo(b))).min() for b in ids])
        dB = lambda ids: models[k].score(np.array([feats(P[b][:k]) for b in ids]))
        s_tr, d_tr, s_va, d_va = s(trk), dB(trk), s(vak), dB(vak)
        ms, md = np.median(s_tr), np.median(d_tr)
        L_tr = 1 - (s_tr / ms) / (d_tr / md)
        L_va = 1 - (s_va / ms) / (d_va / md)
        top = np.argsort(d_va)[::-1][:5]
        mt, mtr = float(np.median(L_va[top])), float(np.median(L_tr))
        ok5 &= mt >= mtr + 0.2
        rows.append({"iter": "I5", "check": f"k={k}: median L of top-5 validation D2_B vs train median L",
                     "value": f"{mt:.3f} vs {mtr:.3f} (top-5 val bursts {[vak[i] for i in top]})",
                     "rule": "top5 >= train + 0.2 at k=3 and k=4"})
    rows.append({"iter": "I5", "check": "verdict", "value": "PREMISE HOLDS" if ok5 else "KILL (premise absent)", "rule": ""})

    out = pd.DataFrame(rows)
    out.to_csv(OUT / "premise_summary.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 140):
        print(out.to_string())


if __name__ == "__main__":
    main()
