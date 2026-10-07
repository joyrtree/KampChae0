# 역할: 시점 결합 실험의 판정을 저장된 결과만으로 독립 재계산
"""EXP-021 independent verdict recomputation (aggregation/decision check only).

Reads one run's stored per-burst / per-case scores and thresholds plus the card's fixed definitions,
re-derives alarms, first alarms and detections with its own strict-> sequential policy, then criteria
1-5, gain paths A/B/C and the outcome, and compares them with the run. It does not import
kamp.sequential_score_accumulation and does not recompute any detector score: it is not a reproduction of the models.

Usage: python outputs/sec2_sequential_score_accumulation/recompute_verdict.py outputs/sec2_sequential_score_accumulation/run1
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
NS = (2, 3, 4)
BUD = ("1/120", "6/120")
DIRS = ("forward", "backward")
SEVS = (0.25, 0.5, 1.0, 2.0)
DECISION = (("SC-P01", 1), ("SC-P02", 1), ("SC-P04", 3))
EVAL_RANGE = {"forward": (176, 351), "backward": (0, 175)}
problems = []


def need(cond, msg):
    if not cond:
        problems.append(msg)
    return bool(cond)


def rd(p):
    return pd.read_csv(p, float_precision="round_trip")


def policy(scores, evals, thr):
    hit = np.zeros(len(scores[2]), bool)
    first = np.full(len(hit), np.nan)
    for n in NS:
        h = evals[n] & (np.nan_to_num(scores[n], nan=-np.inf) > thr[n])
        first[h & ~hit] = n
        hit |= h
    return hit, first


def main(run: Path) -> int:
    T = rd(run / "thresholds.csv")
    need(len(T) == 18 and not T.duplicated(["context", "arm", "budget"]).any(), "thresholds: expected 18 unique rows")
    thr = {(r.context, r.arm, r.budget): {n: getattr(r, f"thr_n{n}") for n in NS} for r in T.itertuples()}
    out = {}

    # ---------------- per-burst blocks
    BB = rd(run / "block_bursts.csv")
    need(not BB.duplicated(["context", "block", "burst"]).any(), "block_bursts duplicates")
    miss = 0
    for n in NS:
        defined = BB.n_samples >= n
        need((BB[f"eval_n{n}"] == defined).all(), f"eval_n{n} != (n_samples >= n)")
        for tag in ("B", "SEQ", "MONO"):
            col = BB[f"score_{tag}_n{n}"]
            miss += int((defined & col.isna()).sum())          # observation missing
            need(col[~defined].isna().all(), f"score_{tag}_n{n} defined on a short burst")
    out["missing_scores_on_evaluable_bursts"] = miss
    need(miss == 0, "missing scores on evaluable bursts")
    alarm = {}
    mism = 0
    for (ctx, blk), g in BB.groupby(["context", "block"]):
        g = g.sort_values("pos")
        ev = {n: g[f"eval_n{n}"].to_numpy(bool) for n in NS}
        for arm, tag in (("B", "B"), ("B-SEQ", "SEQ"), ("B-MONO", "MONO")):
            sc = {n: g[f"score_{tag}_n{n}"].to_numpy(float) for n in NS}
            for b in BUD:
                a, f = policy(sc, ev, thr[(ctx, arm, b)])
                bb = b.split("/")[0]
                mism += int((a != g[f"alarm_{tag}_b{bb}"].to_numpy(bool)).sum())
                mism += int((np.nan_to_num(f, nan=-1) != np.nan_to_num(g[f"first_{tag}_b{bb}"].to_numpy(float), nan=-1)).sum())
                alarm[(ctx, blk, arm, b)] = (g.burst.to_numpy(int), a, f)
    out["block_alarm_mismatches_vs_stored"] = mism
    need(mism == 0, "block alarms differ from stored")
    # completeness of blocks
    for d in DIRS:
        ids = alarm[(d, "evaluation", "B", BUD[0])][0]
        lo, hi = EVAL_RANGE[d]
        need(list(ids) == list(range(lo, hi + 1)), f"{d} evaluation block ids incomplete")
    real_ids = alarm[("frozen", "abnormal", "B", BUD[0])][0]
    need(list(real_ids) == list(range(21)), "abnormal block must hold bursts 0-20")

    crit, det = {}, {}
    FA = {(d, arm, b): int(alarm[(d, "evaluation", arm, b)][1].sum()) for d in DIRS for arm in ("B", "B-SEQ") for b in BUD}
    crit["1"] = "PASS" if all(FA[(d, "B-SEQ", b)] <= FA[(d, "B", b)] for d in DIRS for b in BUD) else "FAIL"
    det["1"] = {f"{d}|{b}": [FA[(d, "B", b)], FA[(d, "B-SEQ", b)]] for d in DIRS for b in BUD}

    # ---------------- real record: all 21 bursts, both budgets
    real = {}
    for b in BUD:
        _, aB, fB = alarm[("frozen", "abnormal", "B", b)]
        _, aS, fS = alarm[("frozen", "abnormal", "B-SEQ", b)]
        cnt = dict.fromkeys(["both_none", "added", "lost", "earlier", "same", "later"], 0)
        for i in range(21):
            s = ("both_none" if not aB[i] and not aS[i] else "added" if not aB[i] else "lost" if not aS[i]
                 else "earlier" if fS[i] < fB[i] else "same" if fS[i] == fB[i] else "later")
            cnt[s] += 1
        D = [i for i in range(21) if aB[i]]
        real[b] = {**cnt, "B_detected": len(D), "lost_ids": [i for i in D if not aS[i]],
                   "later_ids": [i for i in D if aS[i] and fS[i] > fB[i]]}
    crit["4"] = "PASS" if all(not real[b]["lost_ids"] and not real[b]["later_ids"] for b in BUD) else "FAIL"
    det["4"] = real
    rps = rd(run / "real_pairs_summary.csv")
    for b in BUD:
        r = rps[(rps.budget == b) & (rps.arm == "B-SEQ")].iloc[0]
        need(all(int(r[k]) == real[b][k] for k in ("both_none", "added", "lost", "earlier", "same", "later")),
             f"real pair counts differ at {b}")

    # ---------------- synthetic cases
    SC = rd(run / "single_shot_cases.csv")
    key = ["arm", "direction", "budget", "parent_burst", "card_id", "severity", "sign", "onset"]
    need(not SC.duplicated(key).any(), "single-shot duplicate case ids")
    gen = {d: json.loads((ROOT / f"outputs/sec2_covariance_shrinkage/generator_params_{d}.json").read_text()) for d in DIRS}
    exp_par = {d: sorted(int(p[1:]) for p in gen[d]["source_parent_ids"]) for d in DIRS}
    smism = 0
    stats = {}
    for (arm, d, b), g in SC.groupby(["arm", "direction", "budget"]):
        sc = {n: g[f"score_n{n}"].to_numpy(float) for n in NS}
        ev = {n: np.ones(len(g), bool) for n in NS}
        a, f = policy(sc, ev, thr[(d, arm, b)])
        det_ = np.where(g.card_id.eq("SC-P04").to_numpy(), np.isin(f, [3, 4]), a)
        cum3 = np.isin(f, [2, 3])
        smism += int((a != g.alarm.to_numpy(bool)).sum()) + int((det_ != g.detected.to_numpy(bool)).sum())
        h = g.assign(a=a, det=det_, cum3=cum3)
        if arm not in ("B", "B-SEQ"):
            continue
        for card, on in DECISION:
            for s in SEVS:
                c = h[(h.card_id == card) & (h.onset == on) & (h.severity == s)]
                ok = need(sorted(set(c.parent_burst)) == exp_par[d] and len(c) == 2 * len(exp_par[d])
                          and (c.groupby("parent_burst").sign.apply(lambda x: sorted(x) == [-1, 1])).all(),
                          f"cell incomplete {arm} {d} {b} {card} o{on} s{s}")
                stats[(arm, d, b, card, s)] = (int(c.det.sum()), int(c.cum3.sum()), len(c)) if ok else None
        c = h[h.card_id == "SC-P03"]
        need(sorted(c.parent_burst) == exp_par[d] and (c.sign == 0).all(), f"P03 incomplete {arm} {d} {b}")
        stats[(arm, d, b, "SC-P03")] = int(c.a.sum())
    out["single_shot_mismatches_vs_stored"] = smism
    need(smism == 0, "single-shot alarms differ from stored")
    crit["2"] = "PASS" if all(stats[("B-SEQ", d, b, "SC-P03")] <= stats[("B", d, b, "SC-P03")] for d in DIRS for b in BUD) else "FAIL"
    c3 = []
    for card, on in DECISION:
        for s in SEVS:
            for d in DIRS:
                for b in BUD:
                    x, y = stats.get(("B", d, b, card, s)), stats.get(("B-SEQ", d, b, card, s))
                    c3.append(None if x is None or y is None else 100 * (x[0] - y[0]) <= 2 * x[2])
    need(len(c3) == 48, "criterion 3 must have 48 cells")
    crit["3"] = "NOT VERIFIABLE" if any(v is None for v in c3) else ("PASS" if all(c3) else "FAIL")

    A = any(all(100 * (stats[("B-SEQ", d, b, card, s)][1] - stats[("B", d, b, card, s)][1]) >= 5 * stats[("B", d, b, card, s)][2]
                for d in DIRS for b in BUD) for card in ("SC-P01", "SC-P02") for s in (1.0, 2.0))
    Bp = any(all(100 * (stats[("B-SEQ", d, b, card, s)][0] - stats[("B", d, b, card, s)][0]) >= 5 * stats[("B", d, b, card, s)][2]
                 for d in DIRS for b in BUD) for card, _ in DECISION for s in (1.0, 2.0))
    C = all(4 * FA[("forward", "B-SEQ", b)] <= 3 * FA[("forward", "B", b)] for b in BUD)
    crit["5"] = "PASS" if (A or Bp or C) else "FAIL"
    nonloss = [crit[k] for k in ("1", "2", "3", "4")]
    outcome = ("NOT VERIFIABLE" if "NOT VERIFIABLE" in nonloss else
               "KEEP" if all(v == "PASS" for v in nonloss) and crit["5"] == "PASS" else "KILL")
    if problems:
        outcome = "NOT VERIFIABLE (completeness problems)"

    V = json.loads((run / "verdict.json").read_text())
    cmp = {"criteria_equal": {k: crit[k] == V["criteria"][k] for k in ("1", "2", "3", "4", "5")},
           "gain_paths_equal": {"A": A == V["gain_paths"]["A"], "B": Bp == V["gain_paths"]["B"], "C": C == V["gain_paths"]["C"]},
           "outcome_equal": outcome == V["outcome"]}
    need(all(cmp["criteria_equal"].values()) and all(cmp["gain_paths_equal"].values()) and cmp["outcome_equal"],
         "criteria / gain paths / outcome differ from run")
    res = {"run": str(run.relative_to(ROOT)), "criteria": {k: crit[k] for k in sorted(crit)}, "gain_paths": {"A": A, "B": Bp, "C": C},
           "outcome": outcome, "detail": det, "checks": out, "comparison_with_run": cmp, "problems": problems,
           "agreement": not problems,
           "scope": "aggregation/decision recomputation from stored scores and thresholds; not a detector reproduction"}
    (run.parent / f"recompute_{run.name}.json").write_text(json.dumps(res, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({"criteria": res["criteria"], "gain_paths": res["gain_paths"], "outcome": outcome,
                      "agreement": not problems, "problems": problems}, indent=1))
    return 0 if not problems else 6


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))
