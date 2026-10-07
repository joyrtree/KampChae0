# 역할: 적응형 기준 실험의 판정을 저장된 결과만으로 독립 재계산
"""EXP-020 independent verdict recomputation (aggregation/decision check only).

Reads only stored per-burst / per-check / per-case CSVs of one run (scores, evaluable flags,
thresholds) and the fixed card definitions written out below. Re-derives every alarm with its
own strict-> sequential policy, then criteria 1-8 and the outcome, and compares them with the
run's stored alarms, cell tables and verdict.json. It does NOT import kamp.adaptive_center_tracking and does
not re-run any detector: it is not an independent reproduction of the models.

Usage: python outputs/sec2_adaptive_center_tracking/recompute_verdict.py outputs/sec2_adaptive_center_tracking/run1
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NS = (2, 3, 4)
BUD = ("1/120", "6/120")
DIRS = ("forward", "backward")
SEVS = (0.25, 0.5, 1.0, 2.0)
P_STARTS, P_LEN = (20, 45, 70, 95, 120, 145), 20
R_STARTS, R_LEN = (20, 45, 70, 95, 120), 50
BLOCK = 176
problems = []


def need(cond, msg):
    if not cond:
        problems.append(msg)
    return cond


def rd(p):
    return pd.read_csv(p, float_precision="round_trip")


def policy(df, thr):
    """alarm = any evaluable check n with score > thr[n]; first = smallest such n."""
    hit = np.zeros(len(df), bool)
    first = np.full(len(df), np.nan)
    for n in NS:
        h = df[f"eval_n{n}"].to_numpy(bool) & (df[f"score_n{n}"].to_numpy(float) > thr[n])
        first[h & ~hit] = n
        hit |= h
    return hit, first


def main(run: Path):
    T = rd(run / "thresholds.csv")
    thr = {(r.context, r.arm, r.budget): {n: getattr(r, f"thr_n{n}") for n in NS} for r in T.itertuples()}
    need(len(thr) == 18 and len(T) == 18, "thresholds: expected 18 unique rows")
    out = {}

    # ---------------- base bursts: recompute alarms, check stored
    BB = rd(run / "base_bursts.csv")
    need(not BB.duplicated(["context", "block", "arm", "burst"]).any(), "base_bursts duplicates")
    base_alarm = {}
    mism = 0
    for (ctx, blk, arm), g in BB.groupby(["context", "block", "arm"]):
        g = g.sort_values("pos")
        for b in BUD:
            a, f = policy(g, thr[(ctx, arm, b)])
            bb = b.split("/")[0]
            mism += int((a != g[f"alarm_b{bb}"].to_numpy(bool)).sum())
            mism += int((~np.isclose(np.nan_to_num(f, nan=-1), np.nan_to_num(g[f"first_b{bb}"].to_numpy(float), nan=-1), rtol=0, atol=0)).sum())
            base_alarm[(ctx, blk, arm, b)] = (g.burst.to_numpy(int), a, f)
    out["base_alarm_mismatches_vs_stored"] = mism
    need(mism == 0, "base alarms differ from stored")

    crit, det = {}, {}
    # 1 real
    c1 = []
    for b in BUD:
        ids, aB, fB = base_alarm[("frozen", "abnormal", "B", b)]
        _, aT, fT = base_alarm[("frozen", "abnormal", "B-TRACK", b)]
        need(len(ids) == 21 and sorted(ids) == list(range(21)), "abnormal block incomplete")
        D = [i for i in range(21) if aB[i]]
        lost = [int(ids[i]) for i in D if not aT[i]]
        later = [int(ids[i]) for i in D if aT[i] and fT[i] > fB[i]]
        c1.append({"budget": b, "B_detected": len(D), "lost": lost, "later": later})
    crit["1"] = "PASS" if all(not r["lost"] and not r["later"] for r in c1) else "FAIL"
    det["1"] = c1
    # 2 within-day FA
    FA = {}
    for d in DIRS:
        for arm in ("B", "B-TRACK"):
            for b in BUD:
                ids, a, _ = base_alarm[(d, "evaluation", arm, b)]
                need(len(ids) == BLOCK, f"evaluation block {d} size")
                FA[(arm, d, b)] = int(a.sum())
    crit["2"] = "PASS" if all(FA[("B-TRACK", d, b)] <= FA[("B", d, b)] for d in DIRS for b in BUD) else "FAIL"
    det["2"] = {f"{d}|{b}": [FA[("B", d, b)], FA[("B-TRACK", d, b)]] for d in DIRS for b in BUD}

    # ---------------- single shot
    SC = rd(run / "single_shot_cases.csv")
    need(not SC.duplicated(["arm", "direction", "budget", "parent_burst", "card_id", "severity", "sign", "onset"]).any(),
         "single-shot duplicates")
    ss_mism = 0
    TP, P03 = {}, {}
    for (arm, d, b), g in SC.groupby(["arm", "direction", "budget"]):
        g = g.copy()
        for n in NS:
            g[f"eval_n{n}"] = True
        a, f = policy(g, thr[(d, arm, b)])
        detected = np.where(g.card_id.eq("SC-P04").to_numpy(), np.isin(f, [3, 4]), a)
        ss_mism += int((a != g.alarm.to_numpy(bool)).sum()) + int((detected != g.detected.to_numpy(bool)).sum())
        g["a"], g["det"] = a, detected
        if arm in ("B", "B-TRACK"):
            for (c, s), h in g.groupby(["card_id", "severity"]):
                if c == "SC-P03":
                    need(len(h) == 167 and h.parent_burst.nunique() == 167, "P03 cell size")
                    P03[(arm, d, b)] = int(h.a.sum())
                else:
                    need(len(h) == 334 and h.parent_burst.nunique() == 167 and (h.groupby("parent_burst").size() == 2).all(),
                         f"single-shot cell size {c} {s}")
                    TP[(arm, d, b, c, float(s))] = (int(h.det.sum()), len(h))
    out["single_shot_mismatches_vs_stored"] = ss_mism
    need(ss_mism == 0, "single-shot alarms differ from stored")
    crit["3"] = "PASS" if all(P03[("B-TRACK", d, b)] <= P03[("B", d, b)] for d in DIRS for b in BUD) else "FAIL"
    det["3"] = {f"{d}|{b}": [P03[("B", d, b)], P03[("B-TRACK", d, b)]] for d in DIRS for b in BUD}
    c4 = []
    for c in ("SC-P01", "SC-P02", "SC-P04"):
        for s in SEVS:
            for d in DIRS:
                for b in BUD:
                    (tb, den), (tt, _) = TP[("B", d, b, c, s)], TP[("B-TRACK", d, b, c, s)]
                    c4.append(100 * (tb - tt) <= 2 * den)
    need(len(c4) == 48, "criterion 4 comparisons != 48")
    crit["4"] = "PASS" if all(c4) else "FAIL"

    # ---------------- sequences
    SB = rd(run / "seq_bursts.csv")
    need(not SB.duplicated(["direction", "scenario", "replay", "arm", "pos"]).any(), "seq_bursts duplicates")
    seq_mism = 0
    parts = []
    for (d, arm), g in SB.groupby(["direction", "arm"]):
        g = g.copy()
        for b in BUD:
            a, f = policy(g, thr[(d, arm, b)])
            bb = b.split("/")[0]
            seq_mism += int((a != g[f"alarm_b{bb}"].to_numpy(bool)).sum())
            g[f"A{bb}"], g[f"F{bb}"] = a, f
        parts.append(g)
    SB = pd.concat(parts)
    out["sequence_mismatches_vs_stored"] = seq_mism
    need(seq_mism == 0, "sequence alarms differ from stored")
    S = SB[SB.arm.isin(["B", "B-TRACK"])]

    def window(fam, d, arm, rep, c, sev=None):
        q = S[(S.family == fam) & (S.direction == d) & (S.arm == arm) & (S.replay == rep) & (S.card_id == c) & S.in_window]
        if fam == "persistent":
            q = q[q.severity == sev]
        return q

    # 5 persistent
    c5 = []
    for c in ("SC-P01", "SC-P02"):
        for s in (1.0, 2.0):
            for d in DIRS:
                for b in BUD:
                    bb = b.split("/")[0]
                    cnt = {}
                    for arm in ("B", "B-TRACK"):
                        q = window("persistent", d, arm, "injected", c, s)
                        need(len(q) == 6 * 2 * P_LEN and (q.groupby("k").size() == 12).all(), f"persistent window {c} {s} {d}")
                        cnt[arm] = q.groupby("k")[f"A{bb}"].sum().reindex(range(P_LEN)).to_numpy()
                    ok = True
                    for ks in ([0], range(0, 20), range(10, 20)):
                        nb_, nt = int(cnt["B"][list(ks)].sum()), int(cnt["B-TRACK"][list(ks)].sum())
                        ok &= 100 * (nb_ - nt) <= 2 * 12 * len(list(ks))
                    c5.append(ok)
    need(len(c5) == 16, "criterion 5 cells != 16")
    crit["5"] = "PASS" if all(c5) else "FAIL"
    # 6a / 6b
    cells6 = []
    for d in DIRS:
        for b in BUD:
            bb = b.split("/")[0]
            tB, tT = thr[(d, "B", b)], thr[(d, "B-TRACK", b)]
            for c in ("SC-P01", "SC-P02"):
                for st in R_STARTS:
                    for sg in (-1, 1):
                        get = {}
                        for arm in ("B", "B-TRACK"):
                            for rep in ("clean", "injected"):
                                q = window("ramp", d, arm, rep, c)
                                q = q[(q.start == st) & (q.sign == sg)].sort_values("k")
                                need(len(q) == R_LEN and list(q.k) == list(range(R_LEN)), f"ramp cell incomplete {d} {b} {c} {st} {sg}")
                                get[(arm, rep)] = q
                        C = []
                        for k in range(R_LEN):
                            rb, rt = get[("B", "clean")].iloc[k], get[("B-TRACK", "clean")].iloc[k]
                            for n in NS:
                                if not bool(rb[f"eval_n{n}"]):
                                    continue
                                if all(not (rb[f"score_n{m}"] > tB[m]) and not (rt[f"score_n{m}"] > tT[m]) for m in NS if m <= n):
                                    C.append((k, n))
                        iB, iT = get[("B", "injected")], get[("B-TRACK", "injected")]
                        fB = next(((k, n) for k, n in C if iB.iloc[k][f"score_n{n}"] > tB[n]), None)
                        fT = next(((k, n) for k, n in C if iT.iloc[k][f"score_n{n}"] > tT[n]), None)
                        res = "NOT VERIFIABLE" if not C else ("MET" if (fB is None or (fT is not None and fT <= fB)) else "NOT MET")
                        cells6.append({"direction": d, "budget": b, "card_id": c, "start": st, "sign": sg, "C_size": len(C),
                                       "result": res})
    need(len(cells6) == 80, "criterion 6a cells != 80")
    c6 = pd.DataFrame(cells6)
    s6a = "FAIL" if (c6.result == "NOT MET").any() else ("NOT VERIFIABLE" if (c6.result == "NOT VERIFIABLE").any() else "PASS")
    c6b = []
    for c in ("SC-P01", "SC-P02"):
        for d in DIRS:
            for b in BUD:
                bb = b.split("/")[0]
                v = {}
                for arm in ("B", "B-TRACK"):
                    q = window("ramp", d, arm, "injected", c)
                    q = q[(q.k >= 25) & (q.k <= 49)]
                    need(len(q) == 25 * 10, "late ramp size")
                    v[arm] = int(q[f"A{bb}"].sum())
                c6b.append(100 * (v["B"] - v["B-TRACK"]) <= 2 * 250)
    s6b = "PASS" if all(c6b) else "FAIL"
    crit["6"] = "FAIL" if "FAIL" in (s6a, s6b) else ("NOT VERIFIABLE" if "NOT VERIFIABLE" in (s6a, s6b) else "PASS")
    det["6"] = {"6a": s6a, "6b": s6b, "6a_NOT_MET": int((c6.result == "NOT MET").sum()),
                "6a_NV": int((c6.result == "NOT VERIFIABLE").sum())}
    # 7
    a7 = all(4 * FA[("B-TRACK", "forward", b)] <= 3 * FA[("B", "forward", b)] for b in BUD if FA[("B", "forward", b)] > 0) \
        and any(FA[("B", "forward", b)] > 0 for b in BUD)
    b7 = any(all(100 * (TP[("B-TRACK", d, b, c, s)][0] - TP[("B", d, b, c, s)][0]) >= 10 * TP[("B", d, b, c, s)][1]
                 for d in DIRS for b in BUD) for c in ("SC-P01", "SC-P02", "SC-P04") for s in (1.0, 2.0))
    crit["7"] = "PASS" if (a7 or b7) else "FAIL"
    det["7"] = {"7a": a7, "7b": b7}
    # 8 post-window (B-TRACK)
    cells8 = []
    P = SB[(SB.arm == "B-TRACK") & ~SB.in_window]
    scen = [("persistent", c, s, st, P_LEN) for c in ("SC-P01", "SC-P02") for s in (1.0, 2.0) for st in P_STARTS] + \
           [("ramp", c, None, st, R_LEN) for c in ("SC-P01", "SC-P02") for st in R_STARTS]
    for d in DIRS:
        for b in BUD:
            bb = b.split("/")[0]
            for fam, c, s, st, L in scen:
                for sg in (-1, 1):
                    q = P[(P.direction == d) & (P.family == fam) & (P.card_id == c) & (P.start == st) & (P.sign == sg)]
                    if fam == "persistent":
                        q = q[q.severity == s]
                    exp_post = min(20, BLOCK - (st + L))
                    qi, qc = q[q.replay == "injected"].sort_values("pos"), q[q.replay == "clean"].sort_values("pos")
                    need(len(qi) == len(qc) == exp_post and list(qi.pos) == list(qc.pos), f"post-window set {d} {b} {fam} {c} {s} {st} {sg}")
                    ti, tc = int(qi[f"A{bb}"].sum()), int(qc[f"A{bb}"].sum())
                    res = "NOT VERIFIABLE" if exp_post == 0 else ("PASS" if ti <= tc else "FAIL")
                    cells8.append({"direction": d, "budget": b, "family": fam, "card_id": c, "severity": s, "start": st,
                                   "sign": sg, "post": exp_post, "inj": ti, "clean": tc, "result": res})
    need(len(cells8) == 272, "criterion 8 cells != 272")
    c8 = pd.DataFrame(cells8)
    crit["8"] = "FAIL" if (c8.result == "FAIL").any() else ("NOT VERIFIABLE" if (c8.result == "NOT VERIFIABLE").any() else "PASS")
    det["8"] = {"cells": len(c8), "fail": int((c8.result == "FAIL").sum()), "nv": int((c8.result == "NOT VERIFIABLE").sum()),
                "post_length_counts": c8.post.value_counts().sort_index().to_dict()}
    outcome = "KEEP" if all(v == "PASS" for v in crit.values()) else ("KILL" if "FAIL" in crit.values() else "NOT VERIFIABLE")

    # ---------------- compare with the run
    V = json.loads((run / "verdict.json").read_text())
    s6 = rd(run / "crit6a_cells.csv")
    s8 = rd(run / "crit8_cells.csv")
    m6 = c6.merge(s6[["direction", "budget", "card_id", "start", "sign", "C_size", "result"]],
                  on=["direction", "budget", "card_id", "start", "sign"], suffixes=("", "_run"), how="outer", validate="one_to_one")
    s8k = s8.assign(severity=s8.severity.where(s8.family == "persistent"))
    m8 = c8.assign(severity=c8.severity.astype(float)).merge(
        s8k[["direction", "budget", "family", "card_id", "severity", "start", "sign", "post_bursts", "injected_total", "clean_total", "result"]],
        on=["direction", "budget", "family", "card_id", "severity", "start", "sign"], suffixes=("", "_run"), how="outer", validate="one_to_one")
    cmp = {
        "criteria_equal": {k: crit[k] == V["criteria"][k] for k in crit},
        "outcome_equal": outcome == V["outcome"],
        "crit6a_cells_equal": int(((m6.result == m6.result_run) & (m6.C_size == m6.C_size_run)).sum()),
        "crit8_cells_equal": int(((m8.result == m8.result_run) & (m8.inj == m8.injected_total) & (m8.clean == m8.clean_total)
                                  & (m8.post == m8.post_bursts)).sum()),
    }
    need(all(cmp["criteria_equal"].values()) and cmp["outcome_equal"], "criteria/outcome differ from run")
    need(cmp["crit6a_cells_equal"] == 80 and cmp["crit8_cells_equal"] == 272, "cell tables differ from run")
    res = {"run": str(run), "criteria": crit, "outcome": outcome, "detail": det, "checks": out, "comparison_with_run": cmp,
           "problems": problems, "agreement": not problems,
           "scope": "aggregation/decision recomputation from stored scores and thresholds; not a detector reproduction"}
    (run.parent / f"recompute_{run.name}.json").write_text(json.dumps(res, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({"criteria": crit, "outcome": outcome, "agreement": not problems, "problems": problems}, indent=1))
    return 0 if not problems else 6


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
