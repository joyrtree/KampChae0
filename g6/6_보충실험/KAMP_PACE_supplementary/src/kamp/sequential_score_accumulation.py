# 역할: 표 2-7a 시점 결합(시점별 점수 누적) vs PACE, 그림 4-1 오경보 예산 곡선, 4.2절 주입 변화 탐지
"""EXP-021 — B-SEQ: fixed-rule combination of related prefix scores on frozen B.

Card: preregistration/sequential_score_accumulation_card.md, approved SHA-256
9d16fa0228cde768a9f52fa15107f5096125ebc88dd854b9379c56d5944b70ba (checked at start and end).

Arms (per check n in {2,3,4}, burst-wise, no state):
  B       d_n = existing ModelB D^2_n
  B-MONO  t_n = (log(max(d_n, 1e-12)) - a_n) / b_n   (a_n, b_n from in-sample fit-block l_n, ddof=1)
  B-SEQ   S_2 = t_2, S_3 = t_2 + t_3, S_4 = t_2 + t_3 + t_4
Every arm: fit_policy_amended (N->2, strict >, full sequential budget) on its own scores.

Data: normal 0-471 only via the EXP-018 restricted reader, reused through the unchanged EXP-020
helpers (load_samples, burst_features, Fit, score_rows). generate_for_parents / _normal_parents are
not called; _transform, frozen_config()["scenarios"], SEVERITIES and case_features are used.

Modes:  --preverify --out DIR   card §8 verification only (no criterion metric)
        --out DIR               verification first (abort without metrics on failure), then §6, §6A
        --compare D1 D2 --list F   byte comparison of the listed science files
Run-varying metadata goes to outputs/sec2_sequential_score_accumulation/logs/, never into a science file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import SIGNALS
from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import policy_alarm
from kamp.robustness import WITHIN_DAY
from kamp.adaptive_center_tracking import Fit, burst_features, load_samples, score_rows
from kamp.scenarios.prefix_scenarios import SEVERITIES, _transform, case_features, frozen_config

ROOT = Path(__file__).resolve().parents[2]
CARD = ROOT / "preregistration/sequential_score_accumulation_card.md"
CARD_SHA_FILE = ROOT / "preregistration/sequential_score_accumulation_card.sha256"
APPROVED_CARD_SHA = "9d16fa0228cde768a9f52fa15107f5096125ebc88dd854b9379c56d5944b70ba"
EXP017 = ROOT / "outputs/sec2_covariance_shrinkage"
LOGS = ROOT / "outputs/sec2_sequential_score_accumulation/logs"
KST = timezone(timedelta(hours=9))

PNS = (2, 3, 4)
BUDGETS = (1, 6)
FLOOR = 1e-12
ARMS = ("B", "B-MONO", "B-SEQ")
DIRS = {"forward": "forward_fit_early_report_late", "backward": "backward_fit_late_report_early"}
CTX = {"forward": None, "backward": None, "frozen": {"fit": (0, 351), "thr": (352, 471)}}
CURVE_CAPS = tuple(range(7))
DECISION = {("SC-P01", 1), ("SC-P02", 1), ("SC-P04", 3)}
PASS, FAIL, NV = "PASS", "FAIL", "NOT VERIFIABLE"

VERIFY_FILES = ["constants.csv", "V_B_reference.csv", "V_generator.json", "V_synth_cases.csv",
                "V_synth_rates.csv", "V_mono.csv", "V_causality.csv", "V_boundary.csv",
                "verification_status.json", "input_evidence.json"]
SCIENCE_FILES = VERIFY_FILES + [
    "thresholds.csv", "block_bursts.csv", "single_shot_cases.csv", "single_shot_rates.csv",
    "synth_pairs.csv", "real_pairs.csv", "real_pairs_summary.csv", "normal_false_alarms.csv",
    "budget_curve_thresholds.csv", "budget_curve.csv", "overlap_diag.csv", "criteria.csv", "verdict.json"]


# ------------------------------------------------------------------ io helpers
def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def card_ok() -> tuple[bool, str]:
    got = sha256_file(CARD)
    return got == APPROVED_CARD_SHA == CARD_SHA_FILE.read_text().split()[0], got


def _jd(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def save(files: dict, out: Path) -> None:
    for name, obj in files.items():
        if name.endswith(".csv"):
            obj.to_csv(out / name, index=False, float_format="%.17g", lineterminator="\n")
        else:
            with open(out / name, "w") as f:
                json.dump(obj, f, indent=2, sort_keys=True, default=_jd)
                f.write("\n")


def pid(b: int) -> str:
    return f"N{b:03d}"


# ------------------------------------------------------------------ scores
def to_t(d: np.ndarray, a: float, b: float) -> np.ndarray:
    return (np.log(np.maximum(d, FLOOR)) - a) / b


def arm_scores(d: dict, const: dict) -> dict:
    """d: n -> D^2 array (NaN where undefined). Returns arm -> n -> score array."""
    t = {n: to_t(d[n], const[n]["a"], const[n]["b"]) for n in PNS}
    s = {2: t[2], 3: t[2] + t[3], 4: t[2] + t[3] + t[4]}
    return {"B": d, "B-MONO": t, "B-SEQ": s}


def frame(sc: dict, E: dict) -> pd.DataFrame:
    return pd.DataFrame({**{f"score_n{n}": sc[n] for n in PNS}, **{f"eval_n{n}": E[n] for n in PNS}})


def thr_of(sc: dict, E: dict, cap: int) -> dict:
    return {int(k): float(v) for k, v in fit_policy_amended(frame(sc, E), cap, PNS)["thresholds"].items()}


def alarm_of(sc: dict, E: dict, thr: dict) -> tuple[np.ndarray, np.ndarray]:
    a = policy_alarm(frame(sc, E), thr, PNS)
    return a["alarm"].to_numpy(bool), a["first_alarm_n"].to_numpy(float)


def feats(arrs: list) -> tuple[dict, dict]:
    X = {n: np.full((len(arrs), 15), np.nan) for n in PNS}
    E = {n: np.zeros(len(arrs), dtype=bool) for n in PNS}
    for i, a in enumerate(arrs):
        for n in PNS:
            f = burst_features(a, n)
            if f is not None:
                X[n][i], E[n][i] = f, True
    return X, E


def dscore(fit: Fit, X: dict, E: dict) -> dict:
    d = {}
    for n in PNS:
        m = fit.models[n]
        v = np.full(len(E[n]), np.nan)
        if E[n].any():
            v[E[n]] = score_rows(X[n][E[n]], m, m.center_)
        d[n] = v
    return d


# ------------------------------------------------------------------ computation
def compute(normal: dict, abnormal: dict) -> dict:
    R = {"fit": {}, "const": {}, "blocks": {}, "scores": {}, "thr": {}, "alarm": {}, "cap": {}}
    spec = {d: {"fit": WITHIN_DAY[v]["fit"], "thr": WITHIN_DAY[v]["thr"], "eval": WITHIN_DAY[v]["report"]}
            for d, v in DIRS.items()}
    spec["frozen"] = {"fit": (0, 351), "thr": (352, 471), "eval": None}
    R["spec"] = spec
    for ctx, sp in spec.items():
        fit = Fit(normal, *sp["fit"])
        R["fit"][ctx] = fit
        const = {}
        for n in PNS:
            l = np.log(np.maximum(fit.insample[n], FLOOR))
            a, b = float(l.mean()), float(l.std(ddof=1))
            const[n] = {"a": a, "b": b, "m": int(fit.m[n]),
                        "floor_hits_insample": int((fit.insample[n] < FLOOR).sum()),
                        "b_ok": bool(np.isfinite(b) and b > 0 and np.isfinite(a))}
        R["const"][ctx] = const
        t_ids = list(range(sp["thr"][0], sp["thr"][1] + 1))
        blocks = {"threshold": (t_ids, [normal[b] for b in t_ids])}
        if sp["eval"] is not None:
            e_ids = list(range(sp["eval"][0], sp["eval"][1] + 1))
            blocks["evaluation"] = (e_ids, [normal[b] for b in e_ids])
        else:
            blocks["abnormal"] = (list(range(21)), [abnormal[b] for b in range(21)])
        for blk, (ids, arrs) in blocks.items():
            X, E = feats(arrs)
            d = dscore(fit, X, E)
            R["blocks"][(ctx, blk)] = {"ids": ids, "arrs": arrs, "X": X, "E": E, "d": d,
                                       "lens": np.array([len(a) for a in arrs])}
    if not all(c[n]["b_ok"] for c in R["const"].values() for n in PNS):
        return R  # caller stops: NOT VERIFIABLE
    for (ctx, blk), B in R["blocks"].items():
        R["scores"][(ctx, blk)] = arm_scores(B["d"], R["const"][ctx])
    for ctx in spec:
        tb = R["blocks"][(ctx, "threshold")]
        for b in BUDGETS:
            cap = b if ctx == "frozen" else int(np.floor(b / 120 * len(tb["ids"])))
            R["cap"][(ctx, b)] = cap
            for arm in ARMS:
                R["thr"][(ctx, arm, b)] = thr_of(R["scores"][(ctx, "threshold")][arm], tb["E"], cap)
    for (ctx, blk), B in R["blocks"].items():
        for arm in ARMS:
            for b in BUDGETS:
                R["alarm"][(ctx, blk, arm, b)] = alarm_of(R["scores"][(ctx, blk)][arm], B["E"], R["thr"][(ctx, arm, b)])
    # ---- generator inputs and single-shot children (resolution A, as EXP-020)
    cfg = frozen_config()["scenarios"]
    R["gen"], R["cases"] = {}, {}
    for d in DIRS:
        fit_ids = list(range(spec[d]["fit"][0], spec[d]["fit"][1] + 1))
        src_ids = list(range(spec[d]["eval"][0], spec[d]["eval"][1] + 1))
        ef = [b for b in fit_ids if len(normal[b]) >= 4]
        es = [b for b in src_ids if len(normal[b]) >= 4]
        scales = np.stack([normal[b][:4].mean(axis=0) for b in ef]).std(axis=0, ddof=1)
        R["gen"][d] = {"injection_scales": {ch: float(s) for ch, s in zip(SIGNALS, scales)},
                       "parameter_fit_parent_ids": [pid(b) for b in ef],
                       "excluded_fit_parent_ids": [pid(b) for b in fit_ids if b not in ef],
                       "excluded_source_parent_ids": [pid(b) for b in src_ids if b not in es],
                       "source_parent_ids": [pid(b) for b in es]}
        rows, vals = [], []
        for card in ("SC-P01", "SC-P02", "SC-P03", "SC-P04"):
            sp = cfg[card]
            for onset in sp["onsets"]:
                for sev in sp["severities"]:
                    for b in es:
                        for sign in sp["signs"]:
                            vals.append(_transform(normal[b][:4], card, sev, sign, onset, scales))
                            rows.append({"parent_burst": b, "card_id": card, "severity": float(sev),
                                         "sign": int(sign), "onset": int(onset),
                                         "decision_cell": (card, int(onset)) in DECISION or card == "SC-P03"})
        V = np.stack(vals)
        meta = pd.DataFrame(rows)
        fit = R["fit"][d]
        dc = {n: score_rows(case_features(V, n), fit.models[n], fit.models[n].center_) for n in PNS}
        R["cases"][d] = {"meta": meta, "V": V, "d": dc, "scores": arm_scores(dc, R["const"][d])}
    return R


def case_frame(R: dict, d: str, arm: str, b: int, thr: dict | None = None) -> pd.DataFrame:
    C = R["cases"][d]
    sc = C["scores"][arm]
    E = {n: np.ones(len(C["meta"]), bool) for n in PNS}
    a, f = alarm_of(sc, E, R["thr"][(d, arm, b)] if thr is None else thr)
    out = C["meta"].copy()
    for n in PNS:
        out[f"score_n{n}"] = sc[n]
    out["alarm"], out["first_alarm_n"] = a, f
    p04 = out.card_id.eq("SC-P04").to_numpy()
    out["detected"] = np.where(p04, np.isin(f, [3, 4]), a)
    out["cum_n3"] = np.isin(f, [2, 3])
    out.insert(0, "budget", f"{b}/120")
    out.insert(0, "direction", d)
    out.insert(0, "arm", arm)
    return out


# ------------------------------------------------------------------ verification (card §8)
def verify(R: dict, ev: dict) -> tuple[dict, dict]:
    files, st = {}, {}
    crow = [{"context": c, "n": n, **v} for c, cs in R["const"].items() for n, v in cs.items()]
    files["constants.csv"] = pd.DataFrame(crow)
    st["b_n_finite_positive"] = all(r["b_ok"] for r in crow)
    files["input_evidence.json"] = ev
    if not st["b_n_finite_positive"]:
        files["verification_status.json"] = {"status": {"b_n_finite_positive": FAIL}, "all_pass": False,
                                             "note": "b_n zero or non-finite: NOT VERIFIABLE, stopped"}
        return files, st
    # ---- B reference
    rows = []
    exp_fa = {("forward", 1): 8, ("forward", 6): 22, ("backward", 1): 2, ("backward", 6): 5}
    for (d, b), e in exp_fa.items():
        a = int(R["alarm"][(d, "evaluation", "B", b)][0].sum())
        n = len(R["blocks"][(d, "evaluation")]["ids"])
        rows.append({"item": f"within_day_FP_{d}_{b}/120", "expected": f"{e}/176", "actual": f"{a}/{n}", "ok": a == e and n == 176})
    exp_thr = {1: (22.176443, 85.121091, 82.968981), 6: (20.838233, 74.357844, 71.130379)}
    for b in BUDGETS:
        aA, fA = R["alarm"][("frozen", "abnormal", "B", b)]
        miss = [i for i in range(21) if not aA[i]]
        fk = tuple(int((fA == k).sum()) for k in PNS)
        va = int(R["alarm"][("frozen", "threshold", "B", b)][0].sum())
        thr = tuple(round(R["thr"][("frozen", "B", b)][k], 6) for k in PNS)
        rows += [{"item": f"real_detected_{b}/120", "expected": "18/21", "actual": f"{int(aA.sum())}/21", "ok": int(aA.sum()) == 18},
                 {"item": f"real_misses_{b}/120", "expected": "[3, 8, 18]", "actual": str(miss), "ok": miss == [3, 8, 18]},
                 {"item": f"real_first_n2_n3_n4_{b}/120", "expected": "12/4/2", "actual": "/".join(map(str, fk)), "ok": fk == (12, 4, 2)},
                 {"item": f"validation_alarms_{b}/120", "expected": f"{b}/120", "actual": f"{va}/120", "ok": va == b},
                 {"item": f"frozen_thresholds_round6_{b}/120", "expected": str(exp_thr[b]), "actual": str(thr), "ok": thr == exp_thr[b]}]
    files["V_B_reference.csv"] = pd.DataFrame(rows)
    st["B_reference"] = all(r["ok"] for r in rows)
    # ---- generator inputs
    gen, okg = {}, True
    for d in DIRS:
        ref = json.loads((EXP017 / f"generator_params_{d}.json").read_text())
        mine = R["gen"][d]
        c = {k: {"equal": mine[k] == ref[k], "n": len(mine[k])} for k in
             ("parameter_fit_parent_ids", "excluded_fit_parent_ids", "excluded_source_parent_ids", "source_parent_ids")}
        c["scales_bit_exact"] = {ch: mine["injection_scales"][ch] == ref["injection_scales"][ch] for ch in SIGNALS}
        c["M"] = len(mine["source_parent_ids"])
        c["ok"] = all(v["equal"] for k, v in c.items() if isinstance(v, dict) and "equal" in v) and \
            all(c["scales_bit_exact"].values()) and c["M"] == 167
        gen[d] = c
        okg &= c["ok"]
    files["V_generator.json"], st["generator_inputs"] = gen, okg
    # ---- B synthetic cases vs EXP-017 (48 decision cells + SC-P03)
    ref = pd.read_csv(EXP017 / "synthetic_case_alarms.csv.gz", float_precision="round_trip")
    ref = ref[(ref.arm == "B") & ref.apply(lambda r: (r.card_id, int(r.onset)) in DECISION or r.card_id == "SC-P03", axis=1)]
    mine = pd.concat([case_frame(R, d, "B", b) for d in DIRS for b in BUDGETS], ignore_index=True)
    mine = mine[mine.decision_cell]
    key = ["direction", "budget", "parent_burst", "card_id", "severity", "sign", "onset"]
    mg = mine.merge(ref[key + ["alarm", "first_alarm_n", "detected"]], on=key, how="outer", suffixes=("_mine", "_ref"),
                    indicator=True, validate="one_to_one")
    both = mg["_merge"] == "both"
    eq = both & (mg.alarm_mine == mg.alarm_ref) & (mg.detected_mine == mg.detected_ref) & \
        ((mg.first_alarm_n_mine == mg.first_alarm_n_ref) | (mg.first_alarm_n_mine.isna() & mg.first_alarm_n_ref.isna()))
    cs = [{"card_id": c, "onset": int(o), "rows_mine": int((g._merge != "right_only").sum()),
           "rows_ref": int((g._merge != "left_only").sum()), "matched": int((g._merge == "both").sum()),
           "equal": int(eq[g.index].sum())} for (c, o), g in mg.groupby(["card_id", "onset"])]
    cs.append({"card_id": "ALL", "onset": -1, "rows_mine": len(mine), "rows_ref": len(ref),
               "matched": int(both.sum()), "equal": int(eq.sum())})
    files["V_synth_cases.csv"] = pd.DataFrame(cs)
    ok_c = len(mine) == len(ref) == 16700 and int(eq.sum()) == 16700
    rr = pd.read_csv(EXP017 / "synthetic_detection_rates.csv", float_precision="round_trip")
    rr = rr[(rr.arm == "B") & rr.apply(lambda r: (r.card_id, int(r.onset)) in DECISION or r.card_id == "SC-P03", axis=1)]
    agg = []
    for (d, b, c, s, o), g in mine.groupby(["direction", "budget", "card_id", "severity", "onset"]):
        pp = g.groupby("parent_burst").detected.mean()
        agg.append({"direction": d, "budget": b, "card_id": c, "severity": s, "onset": o,
                    "M_parents": int(pp.size), "injections": len(g), "R": float(pp.mean())})
    k2 = ["direction", "budget", "card_id", "severity", "onset"]
    m2 = pd.DataFrame(agg).merge(rr[k2 + ["M_parents", "injections", "R"]], on=k2, how="outer",
                                 suffixes=("_mine", "_ref"), indicator=True, validate="one_to_one")
    m2["equal"] = (m2._merge == "both") & (m2.M_parents_mine == m2.M_parents_ref) & \
        (m2.injections_mine == m2.injections_ref) & (m2.R_mine == m2.R_ref)
    m2["_merge"] = m2["_merge"].astype(str)
    files["V_synth_rates.csv"] = m2
    st["B_synthetic_cases"] = bool(ok_c and len(m2) == 52 and m2.equal.all())
    # ---- B-MONO == B
    vm = []
    for (ctx, blk), B in R["blocks"].items():
        for b in BUDGETS:
            aB, fB = R["alarm"][(ctx, blk, "B", b)]
            aM, fM = R["alarm"][(ctx, blk, "B-MONO", b)]
            vm.append({"context": f"{ctx}/{blk}", "budget": f"{b}/120", "bursts": len(aB),
                       "alarms_equal": bool(np.array_equal(aB, aM)), "first_equal": bool(np.array_equal(fB, fM, equal_nan=True))})
    for d in DIRS:
        for b in BUDGETS:
            cB, cM = case_frame(R, d, "B", b), case_frame(R, d, "B-MONO", b)
            vm.append({"context": f"single_shot/{d}", "budget": f"{b}/120", "bursts": len(cB),
                       "alarms_equal": bool(np.array_equal(cB.alarm.to_numpy(), cM.alarm.to_numpy())),
                       "first_equal": bool(np.array_equal(cB.first_alarm_n.to_numpy(), cM.first_alarm_n.to_numpy(), equal_nan=True))})
    files["V_mono.csv"] = pd.DataFrame(vm)
    st["B_MONO_equals_B"] = all(r["alarms_equal"] and r["first_equal"] for r in vm)
    # ---- causality: truncating to n samples gives identical features / scores
    vc = []
    for (ctx, blk), B in R["blocks"].items():
        fit = R["fit"][ctx]
        trunc_d = {}
        for n in PNS:
            Xt = np.full_like(B["X"][n], np.nan)
            for i, a in enumerate(B["arrs"]):
                if len(a) >= n:
                    Xt[i] = burst_features(a[:n], n)
            same_x = bool(np.array_equal(Xt, B["X"][n], equal_nan=True))
            v = np.full(len(a := B["arrs"]), np.nan)
            ok = B["E"][n]
            if ok.any():
                v[ok] = score_rows(Xt[ok], fit.models[n], fit.models[n].center_)
            trunc_d[n] = v
            vc.append({"context": f"{ctx}/{blk}", "n": n, "features_equal": same_x,
                       "d_equal": bool(np.array_equal(v, B["d"][n], equal_nan=True))})
        st_t = arm_scores(trunc_d, R["const"][ctx])
        for arm in ("B-MONO", "B-SEQ"):
            vc.append({"context": f"{ctx}/{blk}", "n": -1, "arm": arm,
                       "scores_equal": all(np.array_equal(st_t[arm][n], R["scores"][(ctx, blk)][arm][n], equal_nan=True) for n in PNS)})
    for d in DIRS:
        C = R["cases"][d]
        fit = R["fit"][d]
        for n in PNS:
            dt = score_rows(case_features(C["V"][:, :n, :], n), fit.models[n], fit.models[n].center_)
            vc.append({"context": f"single_shot/{d}", "n": n, "d_equal": bool(np.array_equal(dt, C["d"][n]))})
    vcd = pd.DataFrame(vc)
    files["V_causality.csv"] = vcd
    st["prefix_causality"] = bool(all(bool(v) for c in ("features_equal", "d_equal", "scores_equal")
                                      for v in vcd[c].dropna()))
    # ---- boundary handling
    vb = []
    for (ctx, blk), B in R["blocks"].items():
        for n in PNS:
            E = B["E"][n]
            undefined_ok = bool(np.array_equal(E, B["lens"] >= n))
            finite_ok = bool(np.isfinite(B["X"][n][E]).all() and np.isfinite(B["d"][n][E]).all())
            nan_ok = bool(np.isnan(B["d"][n][~E]).all())
            floor_hits = int((B["d"][n][E] < FLOOR).sum())
            seq_def = all(bool(np.array_equal(~np.isnan(R["scores"][(ctx, blk)][arm][n]), E)) for arm in ARMS)
            row = {"context": f"{ctx}/{blk}", "n": n, "bursts": len(E), "evaluable": int(E.sum()),
                   "undefined": int((~E).sum()), "evaluable_iff_len_ge_n": undefined_ok,
                   "finite_where_evaluable": finite_ok, "nan_where_undefined": nan_ok,
                   "log_floor_hits": floor_hits, "scores_defined_iff_evaluable": seq_def}
            for b in BUDGETS:
                for arm in ARMS:
                    a, _ = R["alarm"][(ctx, blk, arm, b)]
                    row[f"{arm}_alarms_on_undefined_all_checks_{b}"] = int((a & ~np.any([B["E"][k] for k in PNS], axis=0)).sum())
            vb.append(row)
    for d in DIRS:
        for n in PNS:
            dc = R["cases"][d]["d"][n]
            vb.append({"context": f"single_shot/{d}", "n": n, "bursts": len(dc), "evaluable": len(dc), "undefined": 0,
                       "evaluable_iff_len_ge_n": True, "finite_where_evaluable": bool(np.isfinite(dc).all()),
                       "nan_where_undefined": True, "log_floor_hits": int((dc < FLOOR).sum()),
                       "scores_defined_iff_evaluable": True})
    vbd = pd.DataFrame(vb)
    files["V_boundary.csv"] = vbd
    alarm_cols = [c for c in vbd.columns if "alarms_on_undefined" in c]
    st["boundary"] = bool(vbd.evaluable_iff_len_ge_n.all() and vbd.finite_where_evaluable.all()
                          and vbd.nan_where_undefined.all() and vbd.scores_defined_iff_evaluable.all()
                          and (vbd[alarm_cols].fillna(0) == 0).all().all())
    files["verification_status.json"] = {"status": {k: (PASS if v else FAIL) for k, v in st.items()},
                                         "all_pass": all(st.values()),
                                         "determinism": "checked separately by --compare (run1 vs run2)",
                                         "independent_recomputation": "outputs/sec2_sequential_score_accumulation/recompute_verdict.py"}
    return files, st


# ------------------------------------------------------------------ metrics (only after verification passes)
def single_checks(sc: dict, E: dict, thr: dict) -> dict:
    return {n: (E[n] & (np.nan_to_num(sc[n], nan=-np.inf) > thr[n])) for n in PNS}


def metrics(R: dict) -> dict:
    files = {}
    files["thresholds.csv"] = pd.DataFrame([{"context": c, "arm": a, "budget": f"{b}/120", "cap": R["cap"][(c, b)],
                                             **{f"thr_n{k}": R["thr"][(c, a, b)][k] for k in PNS}}
                                            for c in R["spec"] for a in ARMS for b in BUDGETS])
    # per-burst table (all arms)
    rows = []
    for (ctx, blk), B in R["blocks"].items():
        for i, bid in enumerate(B["ids"]):
            r = {"context": ctx, "block": blk, "pos": i, "burst": bid, "n_samples": int(B["lens"][i])}
            for n in PNS:
                r[f"eval_n{n}"] = bool(B["E"][n][i])
            for arm in ARMS:
                tag = arm.replace("B-", "")
                for n in PNS:
                    r[f"score_{tag}_n{n}"] = R["scores"][(ctx, blk)][arm][n][i]
                for b in BUDGETS:
                    a, f = R["alarm"][(ctx, blk, arm, b)]
                    r[f"alarm_{tag}_b{b}"], r[f"first_{tag}_b{b}"] = bool(a[i]), f[i]
            rows.append(r)
    files["block_bursts.csv"] = pd.DataFrame(rows)
    # normal false alarms with cumulative policy alarms
    fa, FA = [], {}
    for (ctx, blk), B in R["blocks"].items():
        if blk == "abnormal":
            continue
        for arm in ARMS:
            for b in BUDGETS:
                a, f = R["alarm"][(ctx, blk, arm, b)]
                row = {"context": ctx, "block": blk, "arm": arm, "budget": f"{b}/120", "cap": R["cap"][(ctx, b)],
                       "bursts": len(a), "policy_alarms": int(a.sum()),
                       **{f"cum_alarms_le_n{k}": int((f <= k).sum()) for k in PNS}}
                fa.append(row)
                FA[(ctx, blk, arm, b)] = int(a.sum())
    files["normal_false_alarms.csv"] = pd.DataFrame(fa)
    # real pairs (all 21 bursts)
    rp, rps = [], []
    for b in BUDGETS:
        aB, fB = R["alarm"][("frozen", "abnormal", "B", b)]
        for arm in ("B-MONO", "B-SEQ"):
            aT, fT = R["alarm"][("frozen", "abnormal", arm, b)]
            cnt = dict.fromkeys(["both_none", "added", "lost", "earlier", "same", "later"], 0)
            for i in range(21):
                s = ("both_none" if not aB[i] and not aT[i] else "added" if not aB[i] else "lost" if not aT[i]
                     else "earlier" if fT[i] < fB[i] else "same" if fT[i] == fB[i] else "later")
                cnt[s] += 1
                rp.append({"budget": f"{b}/120", "arm": arm, "abnormal_burst": i, "dev_target_3_8_18": i in (3, 8, 18),
                           "B_alarm": bool(aB[i]), "B_first": fB[i], "arm_alarm": bool(aT[i]), "arm_first": fT[i], "pair": s})
            rps.append({"budget": f"{b}/120", "arm": arm, "of": 21, "B_detected": int(aB.sum()), "arm_detected": int(aT.sum()),
                        **cnt, **{f"B_first_n{k}": int((fB == k).sum()) for k in PNS},
                        **{f"arm_first_n{k}": int((fT == k).sum()) for k in PNS}})
    files["real_pairs.csv"], files["real_pairs_summary.csv"] = pd.DataFrame(rp), pd.DataFrame(rps)
    # single-shot
    cases = pd.concat([case_frame(R, d, a, b) for a in ARMS for d in DIRS for b in BUDGETS], ignore_index=True)
    files["single_shot_cases.csv"] = cases
    ss = []
    for (a, d, b, c, s, o), g in cases.groupby(["arm", "direction", "budget", "card_id", "severity", "onset"], sort=True):
        ss.append({"arm": a, "direction": d, "budget": b, "card_id": c, "severity": s, "onset": o,
                   "decision_cell": bool(g.decision_cell.iloc[0]), "M": g.parent_burst.nunique(), "injections": len(g),
                   "TP": int(g.detected.sum()), "R": float(g.groupby("parent_burst").detected.mean().mean()),
                   "cum_n3": int(g.cum_n3.sum()), "alarms": int(g.alarm.sum()),
                   **{f"first_n{k}": int((g.first_alarm_n == k).sum()) for k in PNS}})
    ss = pd.DataFrame(ss)
    files["single_shot_rates.csv"] = ss
    SS = {(r.arm, r.direction, r.budget, r.card_id, r.severity, r.onset): r for r in ss.itertuples()}
    # paired synthetic comparison per case id (B vs B-SEQ, B vs B-MONO)
    key = ["direction", "budget", "parent_burst", "card_id", "severity", "sign", "onset"]
    sp = []
    base = cases[cases.arm == "B"].set_index(key)
    for arm in ("B-MONO", "B-SEQ"):
        o = cases[cases.arm == arm].set_index(key)
        j = base[["detected", "first_alarm_n"]].join(o[["detected", "first_alarm_n"]], rsuffix="_arm", how="outer", validate="one_to_one")
        assert len(j) == len(base) == len(o)
        j = j.reset_index()
        for (d, b, c, s, on), g in j.groupby(["direction", "budget", "card_id", "severity", "onset"], sort=True):
            dB, dT = g.detected.to_numpy(bool), g.detected_arm.to_numpy(bool)
            fB, fT = g.first_alarm_n.to_numpy(float), g.first_alarm_n_arm.to_numpy(float)
            com = dB & dT
            sp.append({"arm": arm, "direction": d, "budget": b, "card_id": c, "severity": s, "onset": on,
                       "cases": len(g), "added": int((~dB & dT).sum()), "lost": int((dB & ~dT).sum()),
                       "common_earlier": int((com & (fT < fB)).sum()), "common_same": int((com & (fT == fB)).sum()),
                       "common_later": int((com & (fT > fB)).sum()), "both_none": int((~dB & ~dT).sum())})
    files["synth_pairs.csv"] = pd.DataFrame(sp)
    # budget curve (B and B-SEQ, within-day threshold blocks, caps 0..6)
    bct, bc = [], []
    for d in DIRS:
        tb, eb = R["blocks"][(d, "threshold")], R["blocks"][(d, "evaluation")]
        for arm in ("B", "B-SEQ"):
            for c in CURVE_CAPS:
                thr = thr_of(R["scores"][(d, "threshold")][arm], tb["E"], c)
                if c in (0, 2):
                    assert thr == R["thr"][(d, arm, {0: 1, 2: 6}[c])], "curve c=0/2 must equal main operating points"
                bct.append({"direction": d, "arm": arm, "cap": c, **{f"thr_n{k}": thr[k] for k in PNS}})
                at, _ = alarm_of(R["scores"][(d, "threshold")][arm], tb["E"], thr)
                ae, _ = alarm_of(R["scores"][(d, "evaluation")][arm], eb["E"], thr)
                row = {"direction": d, "arm": arm, "cap": c, "threshold_alarms": int(at.sum()), "threshold_bursts": len(at),
                       "evaluation_alarms": int(ae.sum()), "evaluation_bursts": len(ae)}
                cf = case_frame(R, d, arm, 1, thr=thr)
                for card, on in (("SC-P01", 1), ("SC-P02", 1), ("SC-P04", 3)):
                    for s in (1.0, 2.0):
                        g = cf[(cf.card_id == card) & (cf.onset == on) & (cf.severity == s)]
                        tag = f"{card}_s{s:g}"
                        row[f"{tag}_TP"] = int(g.detected.sum())
                        if card != "SC-P04":
                            row[f"{tag}_cum_n3"] = int(g.cum_n3.sum())
                        row[f"{tag}_den"] = len(g)
                bc.append(row)
    files["budget_curve_thresholds.csv"], files["budget_curve.csv"] = pd.DataFrame(bct), pd.DataFrame(bc)
    # overlap diagnostic (c = 0, 2)
    od = []
    for d in DIRS:
        for arm in ("B", "B-SEQ"):
            for b in BUDGETS:
                thr = R["thr"][(d, arm, b)]
                for blk in ("threshold", "evaluation"):
                    B = R["blocks"][(d, blk)]
                    sc = single_checks(R["scores"][(d, blk)][arm], B["E"], thr)
                    union = np.any([sc[n] for n in PNS], axis=0)
                    a, _ = R["alarm"][(d, blk, arm, b)]
                    assert np.array_equal(union, a)
                    tot = sum(int(sc[n].sum()) for n in PNS)
                    od.append({"direction": d, "arm": arm, "cap": R["cap"][(d, b)], "block": blk, "bursts": len(a),
                               **{f"single_n{n}": int(sc[n].sum()) for n in PNS}, "union": int(union.sum()),
                               "sum_minus_union": tot - int(union.sum())})
    files["overlap_diag.csv"] = pd.DataFrame(od)
    # ---- criteria
    crit, det = {}, {}
    c1 = [{"direction": d, "budget": f"{b}/120", "B": FA[(d, "evaluation", "B", b)], "SEQ": FA[(d, "evaluation", "B-SEQ", b)], "of": 176}
          for d in DIRS for b in BUDGETS]
    crit["1"] = PASS if all(r["SEQ"] <= r["B"] for r in c1) else FAIL
    det["1"] = c1
    c2 = [{"direction": d, "budget": f"{b}/120", "B": int(SS[("B", d, f"{b}/120", "SC-P03", 0.02, 1)].alarms),
           "SEQ": int(SS[("B-SEQ", d, f"{b}/120", "SC-P03", 0.02, 1)].alarms), "of": 167} for d in DIRS for b in BUDGETS]
    crit["2"] = PASS if all(r["SEQ"] <= r["B"] for r in c2) else FAIL
    det["2"] = c2
    c3 = []
    for card, on in sorted(DECISION):
        for s in SEVERITIES:
            for d in DIRS:
                for b in BUDGETS:
                    rb, rs = SS[("B", d, f"{b}/120", card, float(s), on)], SS[("B-SEQ", d, f"{b}/120", card, float(s), on)]
                    den = int(rb.injections)
                    c3.append({"card_id": card, "onset": on, "severity": float(s), "direction": d, "budget": f"{b}/120",
                               "TP_B": int(rb.TP), "TP_SEQ": int(rs.TP), "den": den, "loss_pp": 100 * (rb.TP - rs.TP) / den,
                               "ok": 100 * (int(rb.TP) - int(rs.TP)) <= 2 * den})
    crit["3"] = (PASS if all(r["ok"] for r in c3) else FAIL) if len(c3) == 48 else NV
    det["3"] = c3
    c4 = []
    for b in BUDGETS:
        aB, fB = R["alarm"][("frozen", "abnormal", "B", b)]
        aS, fS = R["alarm"][("frozen", "abnormal", "B-SEQ", b)]
        D = [i for i in range(21) if aB[i]]
        c4.append({"budget": f"{b}/120", "B_detected": len(D), "lost": [i for i in D if not aS[i]],
                   "later": [i for i in D if aS[i] and fS[i] > fB[i]]})
    crit["4"] = PASS if all(not r["lost"] and not r["later"] for r in c4) else FAIL
    det["4"] = c4
    pa, pb = [], []
    for card in ("SC-P01", "SC-P02"):
        for s in (1.0, 2.0):
            cells = []
            for d in DIRS:
                for b in BUDGETS:
                    rb, rs = SS[("B", d, f"{b}/120", card, s, 1)], SS[("B-SEQ", d, f"{b}/120", card, s, 1)]
                    cells.append({"direction": d, "budget": f"{b}/120", "B": int(rb.cum_n3), "SEQ": int(rs.cum_n3), "den": int(rb.injections),
                                  "ok": 100 * (int(rs.cum_n3) - int(rb.cum_n3)) >= 5 * int(rb.injections)})
            pa.append({"card_id": card, "severity": s, "cells": cells, "all_four": all(c["ok"] for c in cells)})
    for card, on in (("SC-P01", 1), ("SC-P02", 1), ("SC-P04", 3)):
        for s in (1.0, 2.0):
            cells = []
            for d in DIRS:
                for b in BUDGETS:
                    rb, rs = SS[("B", d, f"{b}/120", card, s, on)], SS[("B-SEQ", d, f"{b}/120", card, s, on)]
                    cells.append({"direction": d, "budget": f"{b}/120", "B": int(rb.TP), "SEQ": int(rs.TP), "den": int(rb.injections),
                                  "ok": 100 * (int(rs.TP) - int(rb.TP)) >= 5 * int(rb.injections)})
            pb.append({"card_id": card, "onset": on, "severity": s, "cells": cells, "all_four": all(c["ok"] for c in cells)})
    cC = [{"budget": f"{b}/120", "B": FA[("forward", "evaluation", "B", b)], "SEQ": FA[("forward", "evaluation", "B-SEQ", b)],
           "ok": 4 * FA[("forward", "evaluation", "B-SEQ", b)] <= 3 * FA[("forward", "evaluation", "B", b)]} for b in BUDGETS]
    A, Bp, C = any(r["all_four"] for r in pa), any(r["all_four"] for r in pb), all(r["ok"] for r in cC)
    crit["5"] = PASS if (A or Bp or C) else FAIL
    det["5"] = {"A": A, "A_combos": pa, "B": Bp, "B_combos": pb, "C": C, "C_cells": cC,
                "paths_met": [p for p, v in (("A", A), ("B", Bp), ("C", C)) if v]}
    nonloss = [crit[k] for k in ("1", "2", "3", "4")]
    if NV in nonloss:
        outcome = NV
    elif all(v == PASS for v in nonloss) and crit["5"] == PASS:
        outcome = "KEEP"
    else:
        outcome = "KILL"
    files["criteria.csv"] = pd.DataFrame([{"criterion": k, "status": v} for k, v in crit.items()] +
                                         [{"criterion": f"5{p}", "status": PASS if v else FAIL} for p, v in (("A", A), ("B", Bp), ("C", C))])
    files["verdict.json"] = {"criteria": crit, "gain_paths": {"A": A, "B": Bp, "C": C}, "outcome": outcome, "detail": det}
    return files


# ------------------------------------------------------------------ run / compare
def run(out: Path, preverify: bool) -> int:
    out.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    meta = {"started_kst": datetime.now(KST).isoformat(timespec="seconds"), "out": str(out.relative_to(ROOT)),
            "mode": "preverify" if preverify else "full", "argv": sys.argv, "module_sha256": sha256_file(Path(__file__)),
            "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "platform": platform.platform()}
    ok0, h0 = card_ok()
    meta["card_sha256_before"] = h0
    if not ok0:
        raise SystemExit(f"card hash {h0} != approved {APPROVED_CARD_SHA}")
    normal, abnormal, ev = load_samples()
    R = compute(normal, abnormal)
    vfiles, vst = verify(R, ev)
    save(vfiles, out)
    meta["verification"] = {k: (PASS if v else FAIL) for k, v in vst.items()}
    rc = 0
    if not all(vst.values()):
        meta["stopped"] = "verification failure: no criterion metric computed or saved"
        rc = 3
    elif not preverify:
        save(metrics(R), out)
        meta["verdict"] = json.loads((out / "verdict.json").read_text())["outcome"]
    ok1, h1 = card_ok()
    meta.update({"card_sha256_after": h1, "card_ok_before_after": [ok0, ok1],
                 "finished_kst": datetime.now(KST).isoformat(timespec="seconds"),
                 "wall_seconds": round(time.perf_counter() - t0, 2)})
    with open(LOGS / f"{out.name}_meta.json", "w") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({"verification": meta["verification"], "verdict": meta.get("verdict"), "rc": rc}, indent=1))
    return rc if ok1 else 4


def compare(d1: Path, d2: Path, listfile: Path) -> int:
    names = [l.strip() for l in listfile.read_text().splitlines() if l.strip() and not l.startswith("#")]
    rows = []
    for nm in names:
        h1 = sha256_file(d1 / nm) if (d1 / nm).exists() else None
        h2 = sha256_file(d2 / nm) if (d2 / nm).exists() else None
        rows.append({"file": nm, "sha256_run1": h1, "sha256_run2": h2, "identical": h1 is not None and h1 == h2})
    extra = sorted({p.name for p in d1.iterdir()} ^ {p.name for p in d2.iterdir()})
    res = {"listed_files": len(names), "identical": sum(r["identical"] for r in rows), "files_present_in_only_one_run": extra,
           "all_identical": all(r["identical"] for r in rows) and not extra, "files": rows}
    with open(d1.parent / "determinism.json", "w") as f:
        json.dump(res, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"determinism: {res['identical']}/{res['listed_files']} identical; only-one-run files: {extra}")
    return 0 if res["all_identical"] else 5


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--preverify", action="store_true")
    ap.add_argument("--compare", nargs=2, type=Path)
    ap.add_argument("--list", type=Path)
    ap.add_argument("--print-science-files", action="store_true")
    a = ap.parse_args()
    if a.print_science_files:
        print("\n".join(SCIENCE_FILES))
        return
    if a.compare:
        sys.exit(compare(ROOT / a.compare[0], ROOT / a.compare[1], ROOT / a.list))
    sys.exit(run(ROOT / a.out, a.preverify))


if __name__ == "__main__":
    main()
