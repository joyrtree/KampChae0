# 역할: 합성 학습 판독 결과의 독립 재계산
"""Independent arithmetic audit of the G5R read, run inside the Run-All.

Does not import the producer's feature, scoring, threshold or policy code. From the
raw CSVs (through the one mandatory common canonicalizer) it rebuilds bursts and
causal v_n, evaluates every serialized network straight from models.json, refits
B-MATCHED from parents 0..219, re-derives every threshold trace with its own
shared-q + N->2 descent search, and recomputes every sequential decision, the
retrospective metrics and the frozen-input hashes. The registered EXP-016 run had
the same kind of audit only as a separate reviewer step.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
from scipy.special import expit

from kamp.data_audit import ROOT, canonicalize
from kamp.synthetic_nn_train.pipeline import FREEZE, SEQ
from kamp.synthetic_nn_train.scenarios import DATA_OUT
from kamp.synthetic_nn_read.read import FINAL, G5R

CH = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"]
NS = (2, 3, 4)
RTOL, ATOL = 1e-10, 1e-12


class Audit:
    def __init__(self):
        self.checks, self.max_error = {}, {}

    def close(self, name, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        if a.shape != b.shape or not np.allclose(a, b, rtol=RTOL, atol=ATOL, equal_nan=True):
            raise AssertionError("audit mismatch: " + name)
        m = np.isfinite(a) & np.isfinite(b)
        self.max_error[name] = max(self.max_error.get(name, 0.), float(np.abs(a[m] - b[m]).max()) if m.any() else 0.)

    def same(self, name, a, b):
        if not np.array_equal(np.asarray(a), np.asarray(b)):
            raise AssertionError("audit mismatch: " + name)
        self.checks[name] = self.checks.get(name, 0) + 1


def bursts(file):
    df = canonicalize(pd.read_csv(ROOT / "data" / "raw" / file))
    df = df.drop_duplicates(["TimeStamp"] + CH).reset_index(drop=True)
    gap = pd.to_datetime(df.TimeStamp).diff().dt.total_seconds().fillna(0) > .2
    return {int(b): g[CH].to_numpy(float) for b, g in df.groupby(gap.cumsum())}


def v(x, n):
    x = x[:, :n]
    return np.concatenate([np.column_stack([x[:, :, c].mean(1), x[:, :, c].std(1, ddof=1), x[:, :, c].min(1),
                                            x[:, :, c].max(1), np.abs(np.diff(x[:, :, c], axis=1)).mean(1)])
                           for c in range(3)], axis=1)


def raw_v(parents, n):
    X = np.full((len(parents), 15), np.nan)
    ids = [b for b, x in parents.items() if len(x) >= n]
    X[ids] = v(np.stack([parents[b][:n] for b in ids]), n)
    return X


def search(S, cap):
    """Shared-q upper-tail thresholds, then one-rank descent at prefixes 4, 3, 2 under the policy cap."""
    finite = np.isfinite(S)

    def alarms(t):
        return int(np.any(finite & (S > t), axis=1).sum())

    grid = {1.}
    for j in range(3):
        k = int(finite[:, j].sum())
        grid.update(i / k for i in range(k + 1))
    best = None
    for q in sorted(grid, reverse=True):
        t = np.array([np.quantile(S[finite[:, j], j], q, method="higher") for j in range(3)])
        if alarms(t) > cap:
            break
        best = (q, t, alarms(t))
    q, start, start_alarms = best
    t, ranks = start.copy(), [0, 0, 0]
    for j in (2, 1, 0):
        for lower in sorted(set(S[finite[:, j], j]), reverse=True):
            if lower >= t[j]:
                continue
            trial = t.copy()
            trial[j] = lower
            if alarms(trial) > cap:
                break
            t, ranks[j] = trial, ranks[j] + 1
    return dict(q=q, start=start, start_alarms=start_alarms, thresholds=t, ranks=ranks, achieved=alarms(t))


def run() -> dict:
    a = Audit()
    freeze = json.loads(FREEZE.read_text())
    for path, digest in freeze["hashes"].items():
        a.same("frozen_input_hash", hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest)
    parents = {"normal": bursts("press_data_normal.csv"), "abnormal": bursts("outlier_data.csv")}
    a.same("recording_bursts", [len(parents["normal"]), len(parents["abnormal"])], [599, 21])
    models = json.loads((SEQ / "models.json").read_text())
    meta = pd.read_csv(DATA_OUT / "locked_metadata.csv")
    with np.load(DATA_OUT / "locked_prefixes.npz") as z:
        values = z["signals"].copy()
    a.same("locked_children_parents", [len(meta), meta.parent_id.nunique()], [2419, 59])
    a.same("locked_parent_range", bool(meta.parent_burst.between(412, 471).all()), True)
    X = {(rec, n): raw_v(p, n) for rec, p in parents.items() for n in NS}
    X.update({("generated", n): v(values, n) for n in NS})

    def scores(detector):
        out = {}
        for n in NS:
            for rec in ("normal", "abnormal", "generated"):
                x = X[(rec, n)]
                if detector == "B-MATCHED.s0":
                    fit = X[("normal", n)][:220]
                    fit = fit[np.isfinite(fit).all(1)]
                    mu, sd = fit.mean(0), fit.std(0, ddof=1)
                    z = (fit - mu) / sd
                    prec = np.linalg.pinv(np.cov(z, rowvar=False, ddof=1), rcond=1e-10, hermitian=True)
                    d = (x - mu) / sd - z.mean(0)
                    out[(rec, n)] = np.einsum("ij,jk,ik->i", d, prec, d)
                else:
                    m = models[detector][str(n)]
                    h = np.tanh(((x - np.asarray(m["mu"])) / np.asarray(m["sd"])) @ np.asarray(m["W"]) + np.asarray(m["b"]))
                    out[(rec, n)] = expit(h @ np.asarray(m["w"]) + m["c"])
        return out

    detectors = sorted(models) + ["B-MATCHED.s0"]
    S = {d: scores(d) for d in detectors}
    traces = pd.read_csv(FINAL / "thresholds.csv")
    thr = {}
    for r in traces.itertuples():
        d = f"{r.detector}.s{r.seed}"
        lo, hi = (352, 412) if r.scope == "locked_synthetic" else (352, 472)
        res = search(np.column_stack([S[d][("normal", n)][lo:hi] for n in NS]), r.actual_cap)
        a.close("threshold_full_precision", [json.loads(r.thresholds_full_precision)[str(n)] for n in NS], res["thresholds"])
        a.close("threshold_shared_q", r.shared_q, res["q"])
        a.same("threshold_ranks", [json.loads(r.ranks_lowered)[str(n)] for n in NS], res["ranks"])
        a.same("threshold_achieved", [r.achieved, r.shared_q_val_alarms], [res["achieved"], res["start_alarms"]])
        thr[(r.scope, d, r.budget)] = res["thresholds"]
    a.checks["threshold_traces"] = len(traces)
    metrics = []
    for scope, trace_scope, lo, hi in (("locked", "locked_synthetic", 412, 471), ("retrospective", "retrospective_real", 472, 598)):
        p = pd.read_csv(FINAL / scope / "predictions.csv.gz")
        a.same(scope + "_detectors", sorted(p.detector.unique()), sorted(detectors))
        cases = [("normal", b, f"N{b:03d}") for b in range(lo, hi + 1)]
        if scope == "locked":
            cases += [("generated", i, c) for i, c in enumerate(meta.case_id)]
        else:
            cases += [("abnormal", b, None) for b in range(21)]
        for (d, seed, n, budget), g in p.groupby(["detector", "seed", "prefix", "budget"]):
            rows = g.reset_index(drop=True)
            if scope == "retrospective":
                key = rows.case_id.to_numpy()
                order = [("abnormal" if c.startswith("A") else "normal", int(c[1:])) for c in key]
            else:
                index = {c: i for i, c in enumerate(meta.case_id)}
                order = [("generated", index[c]) if c in index else ("normal", int(c[1:])) for c in rows.case_id]
            M = np.array([[S[d][(rec, k)][i] for k in NS] for rec, i in order])
            t = thr[(trace_scope, d, budget)]
            a.close("score", rows.score, M[:, n - 2])
            a.close("threshold", rows.threshold, np.full(len(rows), t[n - 2]))
            hit = np.isfinite(M[:, :n - 1]) & (M[:, :n - 1] > t[:n - 1])
            alarm = hit.any(1)
            a.same("alarm", rows.alarm.to_numpy(), alarm.astype(int))
            a.close("first_alarm_prefix", rows.first_alarm_prefix, np.where(alarm, hit.argmax(1) + 2, np.nan))
            a.same("abstain", rows.abstain.to_numpy(), (~np.isfinite(M[:, :n - 1]).any(1)).astype(int))
            if scope == "retrospective":
                pos = rows.label.eq(1).to_numpy()
                tp, fp = int(alarm[pos].sum()), int(alarm[~pos].sum())
                metrics.append(dict(detector=d, seed=seed, prefix=n, budget=budget, TP=tp, FP=fp,
                                    FN=int(pos.sum()) - tp, TN=int((~pos).sum()) - fp))
        a.checks[scope + "_prediction_rows"] = len(p)
    published = pd.read_csv(FINAL / "retrospective_metrics.csv").set_index(["detector", "seed", "prefix", "budget"]).sort_index()
    mine = pd.DataFrame(metrics).set_index(["detector", "seed", "prefix", "budget"]).sort_index()
    a.same("retrospective_metrics", published[["TP", "FP", "FN", "TN"]].to_numpy(), mine[["TP", "FP", "FN", "TN"]].to_numpy())
    for path, digest in freeze["hashes"].items():
        a.same("frozen_input_hash_after", hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest)
    result = dict(status="PASS", rtol=RTOL, atol=ATOL, checks=a.checks, max_absolute_errors=a.max_error,
                  boundary=("independent recomputation from raw data and serialized models; shares only the "
                            "G3 canonicalizer; no fit, tuning or selection"))
    (G5R / "audit").mkdir(parents=True, exist_ok=True)
    (G5R / "audit" / "independent_recomputation.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
