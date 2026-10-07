# 역할: 표 2-7a 특징 보강(전류 형상, 단일 샘플 영향 제거)의 전체 판독
"""G4 full reads for the iterations whose premise held (I3, I5), each with its registered rival.

Common rule K1-K4 and the arms are fixed in preregistration/candidate_variants_rules.md. Every train-fitted quantity is
refitted on the region passed to score_region (frozen train, or a within-day fit region).
Run: PYTHONPATH=src python -m kamp.candidate_full_reads -> outputs/sec2_load_mode_feature_variants/full_*.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import kamp.candidate_common_read as ev
from kamp.data_audit import SIGNALS
from kamp.pace_model import POLICY_NS, ModelB
from kamp.features import FEATURE_COLS

OUT = Path(__file__).resolve().parents[2] / "outputs" / "sec2_load_mode_feature_variants"


def prefixes(samples):
    P = {}
    for rec, s in samples.items():
        tag = "N" if rec == "normal" else "A"
        for b, g in s.groupby("burst", sort=True):
            P[f"{tag}{int(b):03d}"] = g[SIGNALS].to_numpy(float)
    return P


def _region(v, lo, hi):
    return (v.recording == "normal") & v.burst.between(lo, hi) & v.evaluable


def _assemble(vs, scores: dict) -> pd.DataFrame:
    base = vs[POLICY_NS[-1]][["burst_id", "recording", "burst"]].copy()
    for k in POLICY_NS:
        base = base.merge(pd.DataFrame({"burst_id": vs[k].burst_id, f"score_n{k}": scores[k],
                                        f"eval_n{k}": vs[k].evaluable.to_numpy()}), on="burst_id")
    return base


def _maha(v, X, fit_mask):
    m = ModelB(X[fit_mask])
    ok = v.evaluable.to_numpy()
    s = np.full(len(v), np.nan)
    s[ok] = m.score(X[ok])
    return s


# ------------------------------------------------------------------ I3 annihilator
def _prony(P, ids, per):
    c = np.cos(2 * np.pi / per)
    X = np.array([P[i][:4, 2] for i in ids])
    return X[:, 3] - (1 + 2 * c) * X[:, 2] + (1 + 2 * c) * X[:, 1] - X[:, 0]


def make_i3(P, rival=False):
    def score_region(vs, lo, hi):
        scores = {}
        for k in POLICY_NS:
            v = vs[k]
            X = v[FEATURE_COLS].to_numpy(float)
            if k == 4:
                ok = v.evaluable.to_numpy()
                ids = v.burst_id[ok].tolist()
                fit_ids = v.burst_id[_region(v, lo, hi)].tolist()
                if rival:
                    extra = np.full((len(v), 4), np.nan)
                    extra[ok] = np.array([P[i][:4, 2] for i in ids])
                else:
                    best = min(np.arange(8.0, 30.0001, 0.1), key=lambda p: np.mean(_prony(P, fit_ids, p) ** 2))
                    sig = np.sqrt(np.mean(_prony(P, fit_ids, best) ** 2))
                    extra = np.full((len(v), 1), np.nan)
                    extra[ok, 0] = _prony(P, ids, best) / sig
                X = np.c_[X, extra]
            scores[k] = _maha(v, X, _region(v, lo, hi).to_numpy())
        return _assemble(vs, scores)
    return score_region


# ------------------------------------------------------------------ I5 leverage guard
def _stats(x):
    return [x.mean(), x.std(ddof=1), x.min(), x.max(), np.abs(np.diff(x)).mean()]


def _feats(a):
    return np.array([s for ch in range(3) for s in _stats(a[:, ch])])


def make_i5(P, rival=False):
    def subsets(a, k):
        return [np.delete(a[:k], 0, axis=0)] if rival else [np.delete(a[:k], i, axis=0) for i in range(k)]

    def score_region(vs, lo, hi):
        scores = {}
        for k in POLICY_NS:
            v = vs[k]
            if k == 2:
                scores[k] = _maha(v, v[FEATURE_COLS].to_numpy(float), _region(v, lo, hi).to_numpy())
                continue
            fit_ids = v.burst_id[_region(v, lo, hi)].tolist()
            ref = ModelB(np.array([_feats(s) for i in fit_ids for s in subsets(P[i], k)]))
            ok = v.evaluable.to_numpy()
            s = np.full(len(v), np.nan)
            s[ok] = [ref.score(np.array([_feats(t) for t in subsets(P[i], k)])).min() for i in v.burst_id[ok]]
            scores[k] = s
        return _assemble(vs, scores)
    return score_region


def verdict(cmp: pd.DataFrame, ref: dict, cand: dict) -> str:
    k1 = all(len(r.later_or_lost) == 0 for r in cmp.itertuples())
    k2 = all(cand[(d, b)] <= ref[(d, b)] for d in ("forward_fit_early_report_late", "backward_fit_late_report_early")
             for b in ev.BUDGETS)
    k3a = all(len(r.earlier) >= 2 for r in cmp.itertuples())
    k3b = all(cand[("forward_fit_early_report_late", b)] <= 0.75 * ref[("forward_fit_early_report_late", b)]
              for b in ev.BUDGETS)
    k3 = k3a or k3b
    tag = "KEEP" if (k1 and k2 and k3) else ("KILL — along the curve" if (k3 and not k2) else "KILL")
    return f"{tag} (K1 {k1}, K2 {k2}, K3a {k3a}, K3b {k3b})"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    samples, _, vs = ev.load_vs()
    P = prefixes(samples)
    ref = ev.readout(ev.b_score_region, vs)
    arms = {"I3_ON_annihilator": make_i3(P), "I3_rival_raw4_current": make_i3(P, rival=True),
            "I5_ON_jackknife_min": make_i5(P), "I5_rival_drop_sample1": make_i5(P, rival=True)}
    tables, verdicts = [], []
    for name, fn in arms.items():
        cand = ev.readout(fn, vs)
        cmp = ev.compare(name, cand, ref)
        tables.append(cmp)
        verdicts.append({"arm": name, "verdict": verdict(cmp, ref, cand)})
    full = pd.concat(tables, ignore_index=True)
    full.to_csv(OUT / "full_reads.csv", index=False)
    pd.DataFrame(verdicts).to_csv(OUT / "full_verdicts.csv", index=False)
    with pd.option_context("display.width", 300, "display.max_colwidth", 60):
        print(full.drop(columns=["candidate"]).assign(arm=full.candidate).to_string())
        print(pd.DataFrame(verdicts).to_string())


if __name__ == "__main__":
    main()
