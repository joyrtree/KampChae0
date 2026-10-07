# 역할: 표 2-7a 개선 후보 공통 판독: PACE와 같은 분할·임계값·같은 날 운전변화로 후보를 읽는 함수
"""Shared read-out for G4 bounded design iterations (team directive 2026-09-30).

A candidate is a function `score_region(vs, fit_lo, fit_hi) -> DataFrame` that fits on normal bursts
fit_lo..fit_hi only and returns, for every burst, `burst_id, recording, burst, score_n{k}, eval_n{k}`
for k in POLICY_NS. B itself is scored through the same interface (`b_score_region`) so the reference
and the candidate share the evaluation code (§E6).

Read-out, all development or selection-view evidence, no normal test burst:
- frozen protocol: fit 0-351, thresholds = fit_policy_amended on validation 352-471 at 1/120 and 6/120;
  first-alarm k for the 21 abnormal bursts (selection-block view; consumed at G2 -> not fresh);
- within-day forward (fit 0-131, thr 132-175, report 176-351) and backward (fit 220-351, thr 176-219,
  report 0-175), admissible alarms floor(b/120*44) = 0 and 2.
Ids 3, 8, 18 are in-sample and reported apart from every read.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import POLICY_NS, TRAIN, VAL, ModelB, policy_alarm
from kamp.robustness import WITHIN_DAY
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

IN_SAMPLE = (3, 8, 18)
BUDGETS = (1, 6)


def load_vs():
    samples = load_all_canonical_bursts()
    man = load_manifest()
    return samples, man, {k: build_v_n(k, samples, man) for k in POLICY_NS}


def mahalanobis_region(frames: dict, cols: list[str], fit_lo: int, fit_hi: int) -> pd.DataFrame:
    """ModelB on arbitrary per-k feature frames (same class, same pinv, same standardization)."""
    base = None
    for k in POLICY_NS:
        v = frames[k]
        fit = v[(v.recording == "normal") & v.burst.between(fit_lo, fit_hi) & v.evaluable]
        m = ModelB(fit[cols].to_numpy(float))
        ok = v.evaluable.to_numpy()
        s = np.full(len(v), np.nan)
        s[ok] = m.score(v.loc[ok, cols].to_numpy(float))
        col = v[["burst_id", "recording", "burst"]].copy()
        col[f"score_n{k}"], col[f"eval_n{k}"] = s, ok
        base = col if base is None else base.merge(col[["burst_id", f"score_n{k}", f"eval_n{k}"]], on="burst_id")
    return base


def b_score_region(vs, fit_lo, fit_hi):
    return mahalanobis_region(vs, FEATURE_COLS, fit_lo, fit_hi)


def _no_test(df, what):
    assert df[(df.recording == "normal") & (df.burst > VAL[1])].empty, f"{what}: test read"


def readout(score_region, vs) -> dict:
    out = {}
    sc = score_region(vs, *TRAIN)
    val = sc[(sc.recording == "normal") & sc.burst.between(*VAL)]
    abn = sc[sc.recording == "abnormal"]
    _no_test(val, "val")
    for b in BUDGETS:
        thr = fit_policy_amended(val, b, POLICY_NS)["thresholds"]
        a = policy_alarm(abn, thr, POLICY_NS).set_index("burst")["first_alarm_n"]
        out[("first_k", b)] = a
        out[("val_alarms", b)] = int(policy_alarm(val, thr, POLICY_NS).alarm.sum())
    for name, spec in WITHIN_DAY.items():
        s = score_region(vs, *spec["fit"])
        s = s[s.recording == "normal"]
        t, r = s[s.burst.between(*spec["thr"])], s[s.burst.between(*spec["report"])]
        _no_test(t, name); _no_test(r, name)
        for b in BUDGETS:
            nb = int(np.floor(b / 120 * len(t)))
            thr = fit_policy_amended(t, nb, POLICY_NS)["thresholds"]
            out[(name, b)] = int(policy_alarm(r, thr, POLICY_NS).alarm.sum())
            out[(name + "_n", b)] = len(r)
    return out


def compare(name: str, cand: dict, ref: dict) -> pd.DataFrame:
    rows = []
    for b in BUDGETS:
        fc, fr = cand[("first_k", b)], ref[("first_k", b)]
        ns = [i for i in fr.index if i not in IN_SAMPLE]
        lost = [i for i in ns if not np.isnan(fr[i]) and np.isnan(fc[i])]
        gained = [i for i in ns if np.isnan(fr[i]) and not np.isnan(fc[i])]
        earlier = [i for i in ns if not np.isnan(fc[i]) and (np.isnan(fr[i]) or fc[i] < fr[i])]
        later = [i for i in ns if not np.isnan(fr[i]) and (np.isnan(fc[i]) or fc[i] > fr[i])]
        rows.append({
            "candidate": name, "budget": f"{b}/120",
            "val_alarms": f"{cand[('val_alarms', b)]}/120",
            "TP_non_target_cand": int(sum(~np.isnan(fc[i]) for i in ns)),
            "TP_non_target_B": int(sum(~np.isnan(fr[i]) for i in ns)),
            "n_non_target": len(ns),
            "first_k_counts_cand": {int(k): int((fc[ns] == k).sum()) for k in POLICY_NS},
            "first_k_counts_B": {int(k): int((fr[ns] == k).sum()) for k in POLICY_NS},
            "earlier": earlier, "later_or_lost": later, "lost": lost, "gained": gained,
            "in_sample_cand_first_k": [None if np.isnan(fc[i]) else int(fc[i]) for i in IN_SAMPLE],
            "fwd_cand": f"{cand[('forward_fit_early_report_late', b)]}/176",
            "fwd_B": f"{ref[('forward_fit_early_report_late', b)]}/176",
            "bwd_cand": f"{cand[('backward_fit_late_report_early', b)]}/176",
            "bwd_B": f"{ref[('backward_fit_late_report_early', b)]}/176",
        })
    return pd.DataFrame(rows)
