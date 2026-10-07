# 역할: 표 2-7a 적응형 기준(정상 중심 실시간 추적) vs PACE, 3.3절 평균 이동 비중
"""EXP-020 — B-TRACK: gated slow center tracking on frozen B.

Card: preregistration/adaptive_center_tracking_card.md, approved SHA-256
6d8c1871d244ab2ebbda694abc216406446fc47e62eb065615b08bb6ab4b519e (checked at start and end).

B is not modified: every arm uses the fitted `ModelB` parameters (mu_, sd_, center_, prec_);
only B-TRACK / B-TRACK-NOGUARD move a per-n center c_n in standardized space.

Data: normal bursts 0-471 only, through the EXP-018 restricted reader `read_normal_rows`
(first 15,630 data rows) + the unchanged canonicalize -> drop_exact_duplicate_rows ->
assign_bursts chain. The abnormal recording is read with the existing loader. The generator
functions `generate_for_parents` / `_normal_parents` are NOT called (they read the full normal
file); `_transform`, `frozen_config()["scenarios"]`, `SEVERITIES` and `case_features` are used.

Modes
  --preverify --out DIR : V1, V2 (+V2-F), V3, V5, V6a, V6b, V7 only; no criterion metric.
  --out DIR             : verification first (abort without metrics on any failure), then the
                          full card Sections 7-9 and the verdict.
  --compare D1 D2       : V4 byte comparison of the science files listed in SCIENCE_FILES.
Run-varying metadata goes to outputs/sec2_adaptive_center_tracking/logs/, never into a science file.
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

from kamp.data_audit import PROC, SIGNALS, assign_bursts, canonicalize, drop_exact_duplicate_rows
from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import ModelB, policy_alarm
from kamp.robustness import WITHIN_DAY
from kamp.operating_point_audit import RAW_ROWS, read_normal_rows
from kamp.features import _prefix_stats, load_canonical_bursts
from kamp.scenarios.prefix_scenarios import SEVERITIES, _transform, case_features, frozen_config

ROOT = Path(__file__).resolve().parents[2]
CARD = ROOT / "preregistration/adaptive_center_tracking_card.md"
CARD_SHA_FILE = ROOT / "preregistration/adaptive_center_tracking_card.sha256"
APPROVED_CARD_SHA = "6d8c1871d244ab2ebbda694abc216406446fc47e62eb065615b08bb6ab4b519e"
EXP017 = ROOT / "outputs/sec2_covariance_shrinkage"
LOGS = ROOT / "outputs/sec2_adaptive_center_tracking/logs"
KST = timezone(timedelta(hours=9))

PNS = (2, 3, 4)
BUDGETS = (1, 6)
LAM = 0.02
NORMAL_MAX_ID = 471
FROZEN_FIT, FROZEN_VAL = (0, 351), (352, 471)
DIRS = {"forward": "forward_fit_early_report_late", "backward": "backward_fit_late_report_early"}
ARMS = ("B", "B-TRACK", "B-TRACK-NOGUARD")
TRACKING = ("B-TRACK", "B-TRACK-NOGUARD")
SEQ_CARDS = ("SC-P01", "SC-P02")
SIGNS = (-1, 1)
PERSIST_STARTS, PERSIST_LEN, PERSIST_SEVS = (20, 45, 70, 95, 120, 145), 20, (1.0, 2.0)
RAMP_STARTS, RAMP_LEN = (20, 45, 70, 95, 120), 50
POST_MAX = 20
TOL = 1e-12
SINGLE_SHOT_ONSET = {"SC-P01": 1, "SC-P02": 1, "SC-P03": 1, "SC-P04": 3}
PASS, FAIL, NV = "PASS", "FAIL", "NOT VERIFIABLE"

VERIFY_FILES = ["V1.csv", "V2.csv", "V2F.csv", "V3.csv", "V5.csv", "V6a.json", "V6b_cases.csv",
                "V6b_rates.csv", "V7.csv", "verification_status.json", "input_evidence.json"]
SCIENCE_FILES = VERIFY_FILES + [
    "thresholds.csv", "base_bursts.csv", "single_shot_cases.csv", "single_shot_rates.csv",
    "seq_bursts.csv", "seq_readouts_k.csv", "seq_readouts_scenario.csv", "real_pairs.csv",
    "real_pairs_summary.csv", "normal_false_alarms.csv", "crit6a_cells.csv", "crit8_cells.csv",
    "post_window_all.csv", "gate_diag_base.csv", "gate_diag_replay.csv", "mean_shift_EOF.csv",
    "criteria.csv", "verdict.json"]


# ------------------------------------------------------------------ utilities
def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def card_ok() -> tuple[bool, str]:
    got = sha256_file(CARD)
    rec = CARD_SHA_FILE.read_text().split()[0]
    return (got == APPROVED_CARD_SHA == rec), got


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, float_format="%.17g", lineterminator="\n")


def write_json(obj, path: Path) -> None:
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=_json_default)
        f.write("\n")


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def pid(b: int) -> str:
    return f"N{b:03d}"


def frac_ok(num_diff: int, den: int, pp: int) -> bool:
    """100 * num_diff / den <= pp, in exact integer arithmetic."""
    return 100 * num_diff <= pp * den


# ------------------------------------------------------------------ data
def load_samples() -> tuple[dict, dict, dict]:
    raw, ev = read_normal_rows(RAW_ROWS)
    can = canonicalize(raw)
    clean, dropped = drop_exact_duplicate_rows(can)
    nb = assign_bursts(clean)
    book = pd.read_csv(PROC / "burst_split_manifest.csv",
                       usecols=["recording", "burst", "start_ts", "end_ts", "n_samples"])
    book = book[(book.recording == "normal") & (book.burst <= NORMAL_MAX_ID)].sort_values("burst")
    g = nb.groupby("burst", sort=True)
    checks = {
        "burst_ids_0_to_471": [int(b) for b in g.size().index] == list(range(NORMAL_MAX_ID + 1)),
        "lengths_equal_manifest": bool((g.size().to_numpy() == book.n_samples.to_numpy()).all()),
        "start_ts_equal_manifest": bool((g.ts.first().to_numpy() == pd.to_datetime(book.start_ts).to_numpy()).all()),
        "end_ts_equal_manifest": bool((g.ts.last().to_numpy() == pd.to_datetime(book.end_ts).to_numpy()).all()),
        "duplicate_is_documented_row_11565": dropped.row_index.astype(int).tolist() == [11565],
        "bytes_consumed_lt_file_size": ev["bytes_consumed"] < ev["file_size_bytes"],
    }
    ev = {**ev, "burst_structure_checks": checks, "kept_samples": int(len(nb))}
    if not all(checks.values()):
        raise SystemExit(f"restricted loader does not reproduce the manifest: {checks}")
    normal = {int(b): grp[SIGNALS].to_numpy(dtype=np.float64) for b, grp in g}
    ab = load_canonical_bursts("abnormal")
    abnormal = {int(b): grp[SIGNALS].to_numpy(dtype=np.float64) for b, grp in ab.groupby("burst", sort=True)}
    if sorted(abnormal) != list(range(21)):
        raise SystemExit("abnormal recording does not have bursts 0-20")
    ev["abnormal_bursts"] = len(abnormal)
    return normal, abnormal, ev


def burst_features(arr: np.ndarray, n: int):
    """Frozen v_n on samples 1..n with the existing `_prefix_stats` arithmetic (FEATURE_COLS order)."""
    if len(arr) < n:
        return None
    pref = arr[:n]
    out = []
    for j in range(3):
        out += _prefix_stats(np.ascontiguousarray(pref[:, j]))
    return np.array(out, dtype=np.float64)


def feats_of(arrs: list) -> tuple[dict, dict]:
    X = {n: np.full((len(arrs), 15), np.nan) for n in PNS}
    E = {n: np.zeros(len(arrs), dtype=bool) for n in PNS}
    for i, a in enumerate(arrs):
        for n in PNS:
            f = burst_features(a, n)
            if f is not None:
                X[n][i] = f
                E[n][i] = True
    return X, E


# ------------------------------------------------------------------ model
def score_rows(X: np.ndarray, m: ModelB, c: np.ndarray) -> np.ndarray:
    """Same expression as ModelB.score with the center replaced by c."""
    Z = (X - m.mu_) / m.sd_ - c
    return np.einsum("ij,jk,ik->i", Z, m.prec_, Z)


class Fit:
    def __init__(self, normal: dict, lo: int, hi: int):
        self.lo, self.hi = lo, hi
        self.models, self.G, self.m, self.insample = {}, {}, {}, {}
        for n in PNS:
            X = np.array([burst_features(normal[b], n) for b in range(lo, hi + 1) if len(normal[b]) >= n])
            mdl = ModelB(X)
            s = score_rows(X, mdl, mdl.center_)
            m = len(X)
            k = -(-99 * m // 100)  # ceil(0.99 * m) in exact integer arithmetic
            self.models[n], self.m[n], self.insample[n] = mdl, m, s
            self.G[n] = float(np.sort(s)[k - 1])


def run_seq(fit: Fit, X: dict, E: dict, arm: str, lam: float = LAM) -> dict:
    """Sequential processing from c_0 in time order. Per n: score (before update), gate code
    (1 pass, 0 block, -1 not evaluable / not applicable), update flag, state after, state before,
    center movement d after each burst."""
    out = {}
    for n in PNS:
        mdl = fit.models[n]
        c0 = mdl.center_
        T = len(E[n])
        s = np.full(T, np.nan)
        gate = np.full(T, -1, dtype=np.int8)
        upd = np.zeros(T, dtype=bool)
        after = np.empty((T, 15))
        before = np.empty((T, 15))
        if arm == "B":
            ok = E[n]
            if ok.any():
                s[ok] = score_rows(X[n][ok], mdl, c0)
            after[:] = c0
            before[:] = c0
        else:
            c = c0.copy()
            for t in range(T):
                before[t] = c
                if E[n][t]:
                    st = score_rows(X[n][t:t + 1], mdl, c)[0]
                    s[t] = st
                    passed = bool(st <= fit.G[n])
                    gate[t] = 1 if passed else 0
                    if arm == "B-TRACK-NOGUARD" or passed:
                        z = (X[n][t] - mdl.mu_) / mdl.sd_
                        c = (1 - lam) * c + lam * z
                        upd[t] = True
                after[t] = c
        dc = after - c0
        d = np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", dc, mdl.prec_, dc), 0.0))
        out[n] = {"score": s, "gate": gate, "upd": upd, "after": after, "before": before, "d": d}
    return out


def frame(res: dict, E: dict) -> pd.DataFrame:
    return pd.DataFrame({**{f"score_n{n}": res[n]["score"] for n in PNS},
                         **{f"eval_n{n}": E[n] for n in PNS}})


def thresholds(res: dict, E: dict, budget: int) -> dict:
    return {int(k): float(v) for k, v in fit_policy_amended(frame(res, E), budget, PNS)["thresholds"].items()}


def alarms(res: dict, E: dict, thr: dict) -> tuple[np.ndarray, np.ndarray]:
    a = policy_alarm(frame(res, E), thr, PNS)
    return a["alarm"].to_numpy(bool), a["first_alarm_n"].to_numpy(float)


# ------------------------------------------------------------------ computation
def compute(normal: dict, abnormal: dict) -> dict:
    R: dict = {"fits": {}, "base": {}, "thr": {}, "alarm": {}, "lam0": {}}
    # ---- frozen protocol
    ff = Fit(normal, *FROZEN_FIT)
    R["fits"]["frozen"] = ff
    val_ids = list(range(FROZEN_VAL[0], FROZEN_VAL[1] + 1))
    Xv, Ev = feats_of([normal[b] for b in val_ids])
    Xa, Ea = feats_of([abnormal[b] for b in range(21)])
    R["blocks"] = {("frozen", "validation"): (val_ids, Xv, Ev), ("frozen", "abnormal"): (list(range(21)), Xa, Ea)}
    for d, spec in DIRS.items():
        wd = WITHIN_DAY[spec]
        R["fits"][d] = Fit(normal, *wd["fit"])
        t_ids = list(range(wd["thr"][0], wd["thr"][1] + 1))
        e_ids = list(range(wd["report"][0], wd["report"][1] + 1))
        R["blocks"][(d, "threshold")] = (t_ids, *feats_of([normal[b] for b in t_ids]))
        R["blocks"][(d, "evaluation")] = (e_ids, *feats_of([normal[b] for b in e_ids]))
    # ---- base sequential runs (every block from c_0) + thresholds + alarms
    for (ctx, blk), (ids, X, E) in R["blocks"].items():
        fit = R["fits"][ctx]
        for arm in ARMS:
            R["base"][(ctx, blk, arm)] = run_seq(fit, X, E, arm)
        R["lam0"][(ctx, blk)] = run_seq(fit, X, E, "B-TRACK", lam=0.0)
    for ctx, thr_blk in (("frozen", "validation"), ("forward", "threshold"), ("backward", "threshold")):
        ids, X, E = R["blocks"][(ctx, thr_blk)]
        for b in BUDGETS:
            cap = b if ctx == "frozen" else int(np.floor(b / 120 * len(ids)))
            R.setdefault("cap", {})[(ctx, b)] = cap
            for arm in ARMS:
                R["thr"][(ctx, arm, b)] = thresholds(R["base"][(ctx, thr_blk, arm)], E, cap)
            R["thr"][(ctx, "lam0", b)] = thresholds(R["lam0"][(ctx, thr_blk)], E, cap)
    for (ctx, blk), (ids, X, E) in R["blocks"].items():
        for arm in ARMS:
            for b in BUDGETS:
                R["alarm"][(ctx, blk, arm, b)] = alarms(R["base"][(ctx, blk, arm)], E, R["thr"][(ctx, arm, b)])
        for b in BUDGETS:
            R["alarm"][(ctx, blk, "lam0", b)] = alarms(R["lam0"][(ctx, blk)], E, R["thr"][(ctx, "lam0", b)])
    # ---- generator inputs (resolution A) and single-shot children
    cfg = frozen_config()["scenarios"]
    R["scales"], R["gen"], R["children"] = {}, {}, {}
    for d, spec in DIRS.items():
        wd = WITHIN_DAY[spec]
        fit_ids = list(range(wd["fit"][0], wd["fit"][1] + 1))
        src_ids = list(range(wd["report"][0], wd["report"][1] + 1))
        elig_fit = [b for b in fit_ids if len(normal[b]) >= 4]
        elig_src = [b for b in src_ids if len(normal[b]) >= 4]
        scales = np.stack([normal[b][:4].mean(axis=0) for b in elig_fit]).std(axis=0, ddof=1)
        R["scales"][d] = scales
        R["gen"][d] = {"injection_scales": {ch: float(s) for ch, s in zip(SIGNALS, scales)},
                       "parameter_fit_parent_ids": [pid(b) for b in elig_fit],
                       "excluded_fit_parent_ids": [pid(b) for b in fit_ids if b not in elig_fit],
                       "excluded_source_parent_ids": [pid(b) for b in src_ids if b not in elig_src],
                       "source_parent_ids": [pid(b) for b in elig_src]}
        rows, vals = [], []
        pos = {b: i for i, b in enumerate(src_ids)}
        for card in ("SC-P01", "SC-P02", "SC-P03", "SC-P04"):
            sp = cfg[card]
            onset = SINGLE_SHOT_ONSET[card]
            assert onset in sp["onsets"]
            for sev in sp["severities"]:
                for b in elig_src:
                    for sign in sp["signs"]:
                        vals.append(_transform(normal[b][:4], card, sev, sign, onset, scales))
                        rows.append({"parent_burst": b, "card_id": card, "severity": float(sev),
                                     "sign": int(sign), "onset": onset, "pos": pos[b]})
        meta = pd.DataFrame(rows)
        V = np.stack(vals)
        CX = {n: case_features(V, n) for n in PNS}
        R["children"][d] = (meta, CX)
    # ---- child scoring with the state just before the parent (V3 hashes recorded)
    R["child_scores"], R["v3"] = {}, []
    for d in DIRS:
        meta, CX = R["children"][d]
        fit = R["fits"][d]
        p = meta.pos.to_numpy()
        for arm in ARMS + ("lam0",):
            res = R["base"][(d, "evaluation", arm)] if arm != "lam0" else R["lam0"][(d, "evaluation")]
            h0 = hashlib.sha256(b"".join(res[n]["after"].tobytes() + res[n]["before"].tobytes() for n in PNS)).hexdigest()
            sc = {}
            for n in PNS:
                Cb = res[n]["before"][p].copy()
                mdl = fit.models[n]
                Z = (CX[n] - mdl.mu_) / mdl.sd_ - Cb
                sc[n] = np.einsum("ij,jk,ik->i", Z, mdl.prec_, Z)
            h1 = hashlib.sha256(b"".join(res[n]["after"].tobytes() + res[n]["before"].tobytes() for n in PNS)).hexdigest()
            R["v3"].append({"direction": d, "arm": arm, "state_hash_before": h0, "state_hash_after": h1,
                            "unchanged": h0 == h1})
            R["child_scores"][(d, arm)] = sc
    # ---- sequences
    R["seq"] = {}
    tcache: dict = {}
    for d in DIRS:
        ids, X0, E0 = R["blocks"][(d, "evaluation")]
        fit, scales = R["fits"][d], R["scales"][d]

        def tfeat(b, card, sev, sign):
            key = (b, card, sev, sign)
            if key not in tcache:
                a = _transform(normal[b], card, sev, sign, 1, scales)
                tcache[key] = [burst_features(a, n) for n in PNS]
            return tcache[key]

        for sc in scenarios():
            sevs = np.zeros(len(ids))
            sevs[sc["start"]:sc["start"] + sc["L"]] = sc["sev_k"]
            for replay in ("clean", "injected"):
                X = {n: np.full((len(ids), 15), np.nan) for n in PNS}
                E = {n: np.zeros(len(ids), dtype=bool) for n in PNS}
                for i, b in enumerate(ids):
                    sv = float(sevs[i]) if replay == "injected" else 0.0
                    fs = tfeat((b), sc["card"], sv, sc["sign"])
                    for j, n in enumerate(PNS):
                        if fs[j] is not None:
                            X[n][i] = fs[j]
                            E[n][i] = True
                runs = {arm: run_seq(fit, X, E, arm) for arm in ARMS}
                runs["lam0"] = run_seq(fit, X, E, "B-TRACK", lam=0.0)
                al = {(arm, b): alarms(runs[arm], E, R["thr"][(d, arm if arm != "lam0" else "lam0", b)])
                      for arm in runs for b in BUDGETS}
                R["seq"][(d, sc["id"], replay)] = {"X": X, "E": E, "runs": runs, "alarm": al}
        tcache.clear()
    return R


def scenarios() -> list[dict]:
    out = []
    for card in SEQ_CARDS:
        for sev in PERSIST_SEVS:
            for st in PERSIST_STARTS:
                for sg in SIGNS:
                    out.append({"id": f"persistent|{card}|s{sev:g}|st{st}|sg{sg:+d}", "family": "persistent",
                                "card": card, "severity": sev, "start": st, "L": PERSIST_LEN, "sign": sg,
                                "sev_k": np.full(PERSIST_LEN, sev)})
        for st in RAMP_STARTS:
            for sg in SIGNS:
                out.append({"id": f"ramp|{card}|ramp|st{st}|sg{sg:+d}", "family": "ramp", "card": card,
                            "severity": np.nan, "start": st, "L": RAMP_LEN, "sign": sg,
                            "sev_k": np.array([2.0 * (k + 1) / 50 for k in range(RAMP_LEN)])})
    return out


# ------------------------------------------------------------------ verification
def child_alarm_frame(R, d, arm, b):
    meta, _ = R["children"][d]
    sc = R["child_scores"][(d, arm)]
    thr = R["thr"][(d, arm, b)]
    df = pd.DataFrame({**{f"score_n{n}": sc[n] for n in PNS}, **{f"eval_n{n}": np.ones(len(meta), bool) for n in PNS}})
    a = policy_alarm(df, thr, PNS)
    out = meta.drop(columns="pos").copy()
    for n in PNS:
        out[f"score_n{n}"] = sc[n]
    out["alarm"] = a["alarm"].to_numpy(bool)
    out["first_alarm_n"] = a["first_alarm_n"].to_numpy(float)
    p04 = out.card_id.eq("SC-P04").to_numpy()
    out["detected"] = np.where(p04, out.first_alarm_n.isin([3, 4]).to_numpy(), out.alarm.to_numpy())
    out.insert(0, "budget", f"{b}/120")
    out.insert(0, "direction", d)
    out.insert(0, "arm", arm)
    return out


def verify(R: dict, ev: dict) -> tuple[dict, dict]:
    files, st = {}, {}
    # ---- V1: lambda = 0 reproduces B
    v1 = []
    for (ctx, blk), (ids, X, E) in R["blocks"].items():
        rb, r0 = R["base"][(ctx, blk, "B")], R["lam0"][(ctx, blk)]
        mx = max(float(np.nanmax(np.abs(rb[n]["score"] - r0[n]["score"]))) if E[n].any() else 0.0 for n in PNS)
        nan_eq = all(np.array_equal(np.isnan(rb[n]["score"]), np.isnan(r0[n]["score"])) for n in PNS)
        row = {"context": f"{ctx}/{blk}", "max_abs_score_diff": mx, "nan_pattern_equal": nan_eq}
        for b in BUDGETS:
            aB, fB = R["alarm"][(ctx, blk, "B", b)]
            a0, f0 = R["alarm"][(ctx, blk, "lam0", b)]
            row[f"alarms_equal_{b}"] = bool(np.array_equal(aB, a0))
            row[f"first_equal_{b}"] = bool(np.array_equal(fB, f0, equal_nan=True))
        v1.append(row)
    for ctx in ("frozen", "forward", "backward"):
        for b in BUDGETS:
            v1.append({"context": f"thresholds/{ctx}/{b}",
                       "thresholds_equal": R["thr"][(ctx, "B", b)] == R["thr"][(ctx, "lam0", b)]})
    for d in DIRS:
        mx = max(float(np.max(np.abs(R["child_scores"][(d, "B")][n] - R["child_scores"][(d, "lam0")][n]))) for n in PNS)
        row = {"context": f"single_shot/{d}", "max_abs_score_diff": mx, "nan_pattern_equal": True}
        for b in BUDGETS:
            cb = child_alarm_frame(R, d, "B", b)
            meta, _ = R["children"][d]
            df = pd.DataFrame({**{f"score_n{n}": R["child_scores"][(d, "lam0")][n] for n in PNS},
                               **{f"eval_n{n}": np.ones(len(meta), bool) for n in PNS}})
            a0 = policy_alarm(df, R["thr"][(d, "lam0", b)], PNS)
            row[f"alarms_equal_{b}"] = bool(np.array_equal(cb.alarm.to_numpy(), a0.alarm.to_numpy(bool)))
            row[f"first_equal_{b}"] = bool(np.array_equal(cb.first_alarm_n.to_numpy(), a0.first_alarm_n.to_numpy(float), equal_nan=True))
        v1.append(row)
    seq_rows = {"max_abs_score_diff": 0.0, "nan_pattern_equal": True, "alarms_equal_1": True,
                "first_equal_1": True, "alarms_equal_6": True, "first_equal_6": True, "n_replays": 0}
    for (d, sid, rep), S in R["seq"].items():
        rb, r0 = S["runs"]["B"], S["runs"]["lam0"]
        seq_rows["n_replays"] += 1
        for n in PNS:
            if S["E"][n].any():
                seq_rows["max_abs_score_diff"] = max(seq_rows["max_abs_score_diff"],
                                                     float(np.nanmax(np.abs(rb[n]["score"] - r0[n]["score"]))))
            seq_rows["nan_pattern_equal"] &= np.array_equal(np.isnan(rb[n]["score"]), np.isnan(r0[n]["score"]))
        for b in BUDGETS:
            seq_rows[f"alarms_equal_{b}"] &= bool(np.array_equal(S["alarm"][("B", b)][0], S["alarm"][("lam0", b)][0]))
            seq_rows[f"first_equal_{b}"] &= bool(np.array_equal(S["alarm"][("B", b)][1], S["alarm"][("lam0", b)][1], equal_nan=True))
    v1.append({"context": "sequences(all replays)", **seq_rows})
    v1df = pd.DataFrame(v1)
    ok1 = True
    for _, r in v1df.iterrows():
        for c in v1df.columns:
            if c.startswith(("alarms_equal", "first_equal", "nan_pattern", "thresholds_equal")) and pd.notna(r[c]):
                ok1 &= bool(r[c])
        if pd.notna(r.get("max_abs_score_diff")):
            ok1 &= float(r["max_abs_score_diff"]) <= TOL
    files["V1.csv"], st["V1"] = v1df, ok1
    # ---- V2: B reference numbers
    v2 = []
    exp_fa = {("forward", 1): 8, ("forward", 6): 22, ("backward", 1): 2, ("backward", 6): 5}
    for (d, b), e in exp_fa.items():
        a = int(R["alarm"][(d, "evaluation", "B", b)][0].sum())
        n = len(R["blocks"][(d, "evaluation")][0])
        v2.append({"item": f"within_day_FP_{d}_{b}/120", "expected": f"{e}/176", "actual": f"{a}/{n}", "ok": a == e and n == 176})
    exp_thr = {1: (22.176443, 85.121091, 82.968981), 6: (20.838233, 74.357844, 71.130379)}
    for b in BUDGETS:
        aA, fA = R["alarm"][("frozen", "abnormal", "B", b)]
        det = int(aA.sum())
        miss = [i for i in range(21) if not aA[i]]
        fk = {k: int((fA == k).sum()) for k in PNS}
        va = int(R["alarm"][("frozen", "validation", "B", b)][0].sum())
        thr = tuple(round(R["thr"][("frozen", "B", b)][k], 6) for k in PNS)
        v2 += [{"item": f"real_detected_{b}/120", "expected": "18/21", "actual": f"{det}/21", "ok": det == 18},
               {"item": f"real_misses_{b}/120", "expected": "[3, 8, 18]", "actual": str(miss), "ok": miss == [3, 8, 18]},
               {"item": f"real_first_n2_n3_n4_{b}/120", "expected": "12/4/2", "actual": f"{fk[2]}/{fk[3]}/{fk[4]}",
                "ok": (fk[2], fk[3], fk[4]) == (12, 4, 2)},
               {"item": f"validation_alarms_{b}/120", "expected": f"{b}/120", "actual": f"{va}/120", "ok": va == b},
               {"item": f"frozen_thresholds_round6_{b}/120", "expected": str(exp_thr[b]), "actual": str(thr),
                "ok": thr == exp_thr[b]}]
    files["V2.csv"] = pd.DataFrame(v2)
    st["V2"] = all(r["ok"] for r in v2)
    # ---- V2-F
    v2f = []
    for d in DIRS:
        fit = R["fits"][d]
        for n in PNS:
            mdl = fit.models[n]
            ev_ = np.abs(np.linalg.eigvalsh(mdl.cov_))
            r = int((ev_ > 1e-10 * ev_.max()).sum())
            m = fit.m[n]
            F = float(fit.insample[n].mean())
            Fref = r * (m - 1) / m
            err = abs(F - Fref)
            v2f.append({"direction": d, "fit_block": f"{fit.lo}-{fit.hi}", "n": n, "m_n": m, "r_n": r,
                        "ModelB_rank_": int(mdl.rank_), "F": F, "F_ref": Fref, "abs_error": err,
                        "bound": 1e-8 * max(1.0, abs(Fref)), "ok": err <= 1e-8 * max(1.0, abs(Fref))})
    files["V2F.csv"] = pd.DataFrame(v2f)
    st["V2-F"] = all(r["ok"] for r in v2f)
    # ---- V3
    files["V3.csv"] = pd.DataFrame(R["v3"])
    st["V3"] = all(r["unchanged"] for r in R["v3"])
    # ---- V5 clean replay == base sequential run (every arm, every scenario)
    v5 = []
    for d in DIRS:
        ids, X0, E0 = R["blocks"][(d, "evaluation")]
        for sc in scenarios():
            S = R["seq"][(d, sc["id"], "clean")]
            for arm in ARMS:
                rb, rc = R["base"][(d, "evaluation", arm)], S["runs"][arm]
                e_eq = all(np.array_equal(E0[n], S["E"][n]) for n in PNS)
                fx = max((float(np.max(np.abs(X0[n][E0[n]] - S["X"][n][E0[n]]))) if E0[n].any() else 0.0) for n in PNS) if e_eq else np.inf
                fs = max((float(np.max(np.abs(rb[n]["score"][E0[n]] - rc[n]["score"][E0[n]]))) if E0[n].any() else 0.0) for n in PNS) if e_eq else np.inf
                fst = max(float(np.max(np.abs(rb[n]["after"] - rc[n]["after"]))) for n in PNS)
                nan_eq = all(np.array_equal(np.isnan(rb[n]["score"]), np.isnan(rc[n]["score"])) for n in PNS)
                g_eq = all(np.array_equal(rb[n]["gate"], rc[n]["gate"]) and np.array_equal(rb[n]["upd"], rc[n]["upd"]) for n in PNS)
                row = {"direction": d, "scenario": sc["id"], "arm": arm, "eval_flags_equal": e_eq,
                       "bursts_compared": len(ids), "max_abs_feature_diff": fx, "max_abs_score_diff": fs,
                       "max_abs_state_diff": fst, "undefined_pattern_equal": nan_eq, "gate_decisions_equal": g_eq}
                ok = e_eq and nan_eq and g_eq and fx <= TOL and fs <= TOL and fst <= TOL
                for b in BUDGETS:
                    aB, fB = R["alarm"][(d, "evaluation", arm, b)]
                    aC, fC = S["alarm"][(arm, b)]
                    row[f"alarms_equal_{b}"] = bool(np.array_equal(aB, aC))
                    row[f"first_equal_{b}"] = bool(np.array_equal(fB, fC, equal_nan=True))
                    ok &= row[f"alarms_equal_{b}"] and row[f"first_equal_{b}"]
                row["ok"] = bool(ok)
                v5.append(row)
    files["V5.csv"] = pd.DataFrame(v5)
    st["V5"] = len(v5) == 2 * len(scenarios()) * len(ARMS) and all(r["ok"] for r in v5)
    # ---- V6a
    v6a, ok6a = {}, True
    for d in DIRS:
        ref = json.loads((EXP017 / f"generator_params_{d}.json").read_text())
        mine = R["gen"][d]
        cmp = {}
        for k in ("parameter_fit_parent_ids", "excluded_fit_parent_ids", "excluded_source_parent_ids", "source_parent_ids"):
            cmp[k] = {"equal": mine[k] == ref[k], "n_mine": len(mine[k]), "n_ref": len(ref[k])}
        cmp["injection_scales"] = {ch: {"mine": mine["injection_scales"][ch], "ref": ref["injection_scales"][ch],
                                        "bit_exact": mine["injection_scales"][ch] == ref["injection_scales"][ch]}
                                   for ch in SIGNALS}
        cmp["M"] = len(mine["source_parent_ids"])
        ok = all(v["equal"] for k, v in cmp.items() if isinstance(v, dict) and "equal" in v) and \
            all(v["bit_exact"] for v in cmp["injection_scales"].values()) and cmp["M"] == 167
        cmp["ok"] = ok
        v6a[d] = cmp
        ok6a &= ok
    files["V6a.json"], st["V6a"] = v6a, ok6a
    # ---- V6b
    # round_trip: pandas' default float parser is not exact for every stored repr (found in preverify attempt 1)
    ref = pd.read_csv(EXP017 / "synthetic_case_alarms.csv.gz", float_precision="round_trip")
    ref = ref[ref.arm == "B"]
    used = (((ref.card_id.isin(["SC-P01", "SC-P02"])) & (ref.onset == 1)) | ((ref.card_id == "SC-P04") & (ref.onset == 3))
            | ((ref.card_id == "SC-P03") & (ref.onset == 1)))
    ref = ref[used]
    mine = pd.concat([child_alarm_frame(R, d, "B", b) for d in DIRS for b in BUDGETS], ignore_index=True)
    key = ["direction", "budget", "parent_burst", "card_id", "severity", "sign", "onset"]
    mg = mine.merge(ref[key + ["alarm", "first_alarm_n", "detected"]], on=key, how="outer",
                    suffixes=("_mine", "_ref"), indicator=True, validate="one_to_one")
    both = mg["_merge"] == "both"
    eq = (both & (mg.alarm_mine == mg.alarm_ref) & (mg.detected_mine == mg.detected_ref)
          & ((mg.first_alarm_n_mine == mg.first_alarm_n_ref) | (mg.first_alarm_n_mine.isna() & mg.first_alarm_n_ref.isna())))
    cases = []
    for (c, o), g in mg.groupby(["card_id", "onset"]):
        cases.append({"card_id": c, "onset": int(o), "rows_mine": int((g._merge != "right_only").sum()),
                      "rows_ref": int((g._merge != "left_only").sum()), "matched": int((g._merge == "both").sum()),
                      "equal": int(eq[g.index].sum())})
    cases.append({"card_id": "ALL", "onset": -1, "rows_mine": len(mine), "rows_ref": len(ref),
                  "matched": int(both.sum()), "equal": int(eq.sum())})
    files["V6b_cases.csv"] = pd.DataFrame(cases)
    ok_cases = len(mine) == len(ref) == 16700 and int(both.sum()) == 16700 and int(eq.sum()) == 16700
    rr = pd.read_csv(EXP017 / "synthetic_detection_rates.csv", float_precision="round_trip")
    rr = rr[rr.arm == "B"]
    rr = rr[((rr.card_id.isin(["SC-P01", "SC-P02", "SC-P03"])) & (rr.onset == 1)) | ((rr.card_id == "SC-P04") & (rr.onset == 3))]
    agg = []
    for (d, b, c, s, o), g in mine.groupby(["direction", "budget", "card_id", "severity", "onset"]):
        pp = g.groupby("parent_burst").detected.mean()
        agg.append({"direction": d, "budget": b, "card_id": c, "severity": s, "onset": o,
                    "M_parents": int(pp.size), "injections": len(g), "R": float(pp.mean())})
    agg = pd.DataFrame(agg)
    k2 = ["direction", "budget", "card_id", "severity", "onset"]
    m2 = agg.merge(rr[k2 + ["M_parents", "injections", "R"]], on=k2, how="outer", suffixes=("_mine", "_ref"),
                   indicator=True, validate="one_to_one")
    m2["equal"] = ((m2._merge == "both") & (m2.M_parents_mine == m2.M_parents_ref)
                   & (m2.injections_mine == m2.injections_ref) & (m2.R_mine == m2.R_ref))
    m2["_merge"] = m2["_merge"].astype(str)
    files["V6b_rates.csv"] = m2
    ok_rates = len(agg) == len(rr) == 52 and bool(m2.equal.all()) and len(m2) == 52
    st["V6b"] = bool(ok_cases and ok_rates)
    # ---- V7: B injected vs clean outside the window
    v7 = []
    for d in DIRS:
        for sc in scenarios():
            out = np.ones(len(R["blocks"][(d, "evaluation")][0]), dtype=bool)
            out[sc["start"]:sc["start"] + sc["L"]] = False
            for b in BUDGETS:
                aI, fI = R["seq"][(d, sc["id"], "injected")]["alarm"][("B", b)]
                aC, fC = R["seq"][(d, sc["id"], "clean")]["alarm"][("B", b)]
                v7.append({"direction": d, "scenario": sc["id"], "budget": f"{b}/120", "bursts_outside": int(out.sum()),
                           "alarms_equal": bool(np.array_equal(aI[out], aC[out])),
                           "first_equal": bool(np.array_equal(fI[out], fC[out], equal_nan=True))})
    files["V7.csv"] = pd.DataFrame(v7)
    st["V7"] = len(v7) == 2 * len(scenarios()) * 2 and all(r["alarms_equal"] and r["first_equal"] for r in v7)
    files["input_evidence.json"] = ev
    status = {"V1": st["V1"], "V2": st["V2"], "V2-F": st["V2-F"], "V3": st["V3"], "V5": st["V5"],
              "V6a": st["V6a"], "V6b": st["V6b"], "V7": st["V7"]}
    files["verification_status.json"] = {"status": {k: (PASS if v else FAIL) for k, v in status.items()},
                                         "all_pass": all(status.values()),
                                         "V4": "checked separately by --compare (run1 vs run2)"}
    return files, status


# ------------------------------------------------------------------ metrics (only after verification passes)
def metrics(R: dict) -> dict:
    files = {}
    # thresholds
    files["thresholds.csv"] = pd.DataFrame([{"context": ctx, "arm": arm, "budget": f"{b}/120", "cap": R["cap"][(ctx, b)],
                                             **{f"thr_n{k}": R["thr"][(ctx, arm, b)][k] for k in PNS}}
                                            for ctx in ("frozen", "forward", "backward") for arm in ARMS for b in BUDGETS])
    # base bursts
    rows = []
    for (ctx, blk), (ids, X, E) in R["blocks"].items():
        for arm in ARMS:
            res = R["base"][(ctx, blk, arm)]
            for i, bid in enumerate(ids):
                r = {"context": ctx, "block": blk, "arm": arm, "pos": i, "burst": bid}
                for n in PNS:
                    r[f"eval_n{n}"] = bool(E[n][i])
                    r[f"score_n{n}"] = res[n]["score"][i]
                    r[f"gate_n{n}"] = int(res[n]["gate"][i])
                    r[f"upd_n{n}"] = bool(res[n]["upd"][i])
                    r[f"d_n{n}"] = res[n]["d"][i]
                for b in BUDGETS:
                    a, f = R["alarm"][(ctx, blk, arm, b)]
                    r[f"alarm_b{b}"], r[f"first_b{b}"] = bool(a[i]), f[i]
                rows.append(r)
    files["base_bursts.csv"] = pd.DataFrame(rows)
    # 8.1 normal false alarms
    fa = []
    for arm in ARMS:
        for d in DIRS:
            for b in BUDGETS:
                ids_t = R["blocks"][(d, "threshold")][0]
                fa.append({"arm": arm, "context": d, "budget": f"{b}/120",
                           "evaluation_alarms": int(R["alarm"][(d, "evaluation", arm, b)][0].sum()), "evaluation_bursts": 176,
                           "threshold_block_alarms": int(R["alarm"][(d, "threshold", arm, b)][0].sum()),
                           "threshold_block_bursts": len(ids_t), "threshold_cap": R["cap"][(d, b)]})
        for b in BUDGETS:
            fa.append({"arm": arm, "context": "frozen_validation", "budget": f"{b}/120",
                       "evaluation_alarms": int(R["alarm"][("frozen", "validation", arm, b)][0].sum()), "evaluation_bursts": 120,
                       "threshold_block_alarms": np.nan, "threshold_block_bursts": np.nan, "threshold_cap": b})
    files["normal_false_alarms.csv"] = pd.DataFrame(fa)
    FA = {(r["arm"], r["context"], r["budget"]): r["evaluation_alarms"] for r in fa}
    # 8.2 real pairs
    rp, rps = [], []
    for b in BUDGETS:
        aB, fB = R["alarm"][("frozen", "abnormal", "B", b)]
        for arm in TRACKING:
            aT, fT = R["alarm"][("frozen", "abnormal", arm, b)]
            cnt = {"both_none": 0, "added": 0, "lost": 0, "earlier": 0, "same": 0, "later": 0}
            for i in range(21):
                if not aB[i] and not aT[i]:
                    s = "both_none"
                elif not aB[i]:
                    s = "added"
                elif not aT[i]:
                    s = "lost"
                elif fT[i] < fB[i]:
                    s = "earlier"
                elif fT[i] == fB[i]:
                    s = "same"
                else:
                    s = "later"
                cnt[s] += 1
                rp.append({"budget": f"{b}/120", "arm": arm, "abnormal_burst": i, "dev_target_3_8_18": i in (3, 8, 18),
                           "B_alarm": bool(aB[i]), "B_first": fB[i], "arm_alarm": bool(aT[i]), "arm_first": fT[i], "pair": s})
            rps.append({"budget": f"{b}/120", "arm": arm, "B_detected": int(aB.sum()), "arm_detected": int(aT.sum()),
                        "of": 21, **cnt, **{f"B_first_n{k}": int((fB == k).sum()) for k in PNS},
                        **{f"arm_first_n{k}": int((fT == k).sum()) for k in PNS}})
    files["real_pairs.csv"], files["real_pairs_summary.csv"] = pd.DataFrame(rp), pd.DataFrame(rps)
    # single-shot
    cases = pd.concat([child_alarm_frame(R, d, arm, b) for arm in ARMS for d in DIRS for b in BUDGETS], ignore_index=True)
    files["single_shot_cases.csv"] = cases
    ss = []
    for (arm, d, b, c, s), g in cases.groupby(["arm", "direction", "budget", "card_id", "severity"], sort=True):
        M = g.parent_burst.nunique()
        ss.append({"arm": arm, "direction": d, "budget": b, "card_id": c, "severity": s, "M": M, "injections": len(g),
                   "TP": int(g.detected.sum()), "R": float(g.groupby("parent_burst").detected.mean().mean()),
                   "alarms": int(g.alarm.sum()), **{f"first_n{k}": int((g.first_alarm_n == k).sum()) for k in PNS}})
    ss = pd.DataFrame(ss)
    files["single_shot_rates.csv"] = ss
    SS = {(r.arm, r.direction, r.budget, r.card_id, r.severity): r for r in ss.itertuples()}
    # sequences: per-burst rows (window + post-window only)
    srows = []
    scs = scenarios()
    for d in DIRS:
        nblk = len(R["blocks"][(d, "evaluation")][0])
        ids = R["blocks"][(d, "evaluation")][0]
        for sc in scs:
            w0, w1 = sc["start"], sc["start"] + sc["L"]
            p1 = min(w1 + POST_MAX, nblk)
            for rep in ("clean", "injected"):
                S = R["seq"][(d, sc["id"], rep)]
                for arm in ARMS:
                    res = S["runs"][arm]
                    for p in range(w0, p1):
                        r = {"direction": d, "scenario": sc["id"], "family": sc["family"], "card_id": sc["card"],
                             "severity": sc["severity"], "start": sc["start"], "sign": sc["sign"], "replay": rep,
                             "arm": arm, "pos": p, "burst": ids[p], "in_window": p < w1,
                             "k": p - w0 if p < w1 else -1, "post_index": p - w1 if p >= w1 else -1,
                             "sev_applied": float(sc["sev_k"][p - w0]) if (rep == "injected" and p < w1) else 0.0}
                        for n in PNS:
                            r[f"eval_n{n}"] = bool(S["E"][n][p])
                            r[f"score_n{n}"] = res[n]["score"][p]
                            r[f"gate_n{n}"] = int(res[n]["gate"][p])
                            r[f"d_n{n}"] = res[n]["d"][p]
                        for b in BUDGETS:
                            a, f = S["alarm"][(arm, b)]
                            r[f"alarm_b{b}"], r[f"first_b{b}"] = bool(a[p]), f[p]
                        srows.append(r)
    sb = pd.DataFrame(srows)
    files["seq_bursts.csv"] = sb
    # 8.4 readouts per k
    W = sb[sb.in_window]
    rk = []
    Wf = W.assign(sev_key=W.severity.fillna(-1.0))
    key = ["arm", "direction", "family", "card_id", "sev_key", "start", "sign", "k"]
    for b in BUDGETS:
        cols = [f"alarm_b{b}", f"first_b{b}"]
        piv = Wf[Wf.replay == "injected"][key + cols].merge(Wf[Wf.replay == "clean"][key + cols], on=key,
                                                             suffixes=("_injected", "_clean"), validate="one_to_one")
        assert len(piv) == len(Wf) // 2
        ai = piv[f"alarm_b{b}_injected"].astype(bool)
        ac = piv[f"alarm_b{b}_clean"].astype(bool)
        fi, fc = piv[f"first_b{b}_injected"], piv[f"first_b{b}_clean"]
        piv["inj"], piv["cln"] = ai, ac
        piv["additional"] = ai & ~ac
        piv["earlier"] = ai & ac & (fi < fc)
        for k_ in PNS:
            piv[f"inj_first_n{k_}"] = fi == k_
        piv["severity"] = piv["sev_key"]
        for keys, g in piv.groupby(["arm", "direction", "family", "card_id", "severity", "k"], sort=True):
            rk.append({"budget": f"{b}/120", "arm": keys[0], "direction": keys[1], "family": keys[2], "card_id": keys[3],
                       "severity": keys[4] if keys[4] >= 0 else np.nan, "k": int(keys[5]), "cases": len(g),
                       "injected_alarms": int(g.inj.sum()), "clean_alarms": int(g.cln.sum()),
                       "additional_relative_to_injection": int(g.additional.sum()),
                       "earlier_relative_to_injection": int(g.earlier.sum()),
                       **{f"injected_first_n{k_}": int(g[f"inj_first_n{k_}"].sum()) for k_ in PNS}})
    rk = pd.DataFrame(rk)
    files["seq_readouts_k.csv"] = rk
    # per start x sign summary (8.4 / 8.5 unrestricted first alarm)
    rs = []
    for (arm, d, sid), g in W.groupby(["arm", "direction", "scenario"], sort=True):
        for b in BUDGETS:
            gi = g[g.replay == "injected"].sort_values("k")
            gc = g[g.replay == "clean"].sort_values("k")
            hit = gi[gi[f"alarm_b{b}"]]
            rs.append({"budget": f"{b}/120", "arm": arm, "direction": d, "scenario": sid,
                       "family": gi.family.iloc[0], "card_id": gi.card_id.iloc[0], "severity": gi.severity.iloc[0],
                       "start": int(gi.start.iloc[0]), "sign": int(gi.sign.iloc[0]), "window_bursts": len(gi),
                       "injected_alarms_in_window": int(gi[f"alarm_b{b}"].sum()),
                       "clean_alarms_in_window": int(gc[f"alarm_b{b}"].sum()),
                       "additional_relative_to_injection": int((gi[f"alarm_b{b}"].to_numpy() & ~gc[f"alarm_b{b}"].to_numpy()).sum()),
                       "first_alarm_k": int(hit.k.iloc[0]) if len(hit) else -1,
                       "first_alarm_n": float(hit[f"first_b{b}"].iloc[0]) if len(hit) else np.nan})
    files["seq_readouts_scenario.csv"] = pd.DataFrame(rs)
    # criterion 6a cells (ramp, B vs B-TRACK)
    c6 = []
    thr = R["thr"]
    for d in DIRS:
        for sc in [s for s in scs if s["family"] == "ramp"]:
            Sc, Si = R["seq"][(d, sc["id"], "clean")], R["seq"][(d, sc["id"], "injected")]
            for b in BUDGETS:
                tB, tT = thr[(d, "B", b)], thr[(d, "B-TRACK", b)]
                C = []
                for k in range(sc["L"]):
                    p = sc["start"] + k
                    for n in PNS:
                        if not Sc["E"][n][p]:
                            continue
                        quiet = all(not (Sc["runs"]["B"][m]["score"][p] > tB[m]) and not (Sc["runs"]["B-TRACK"][m]["score"][p] > tT[m])
                                    for m in PNS if m <= n)
                        if quiet:
                            C.append((k, n))
                fB = next(((k, n) for k, n in C if Si["runs"]["B"][n]["score"][sc["start"] + k] > tB[n]), None)
                fT = next(((k, n) for k, n in C if Si["runs"]["B-TRACK"][n]["score"][sc["start"] + k] > tT[n]), None)
                if not C:
                    res = NV
                elif fB is None or (fT is not None and fT <= fB):
                    res = "MET"
                else:
                    res = "NOT MET"
                c6.append({"direction": d, "budget": f"{b}/120", "card_id": sc["card"], "start": sc["start"], "sign": sc["sign"],
                           "C_size": len(C), "f_B": str(fB) if fB else "", "f_T": str(fT) if fT else "",
                           "B_detects_within_C": fB is not None, "result": res})
    c6 = pd.DataFrame(c6)
    files["crit6a_cells.csv"] = c6
    # 8.6 / criterion 8 post-window
    pw, c8 = [], []
    for d in DIRS:
        nblk = len(R["blocks"][(d, "evaluation")][0])
        for sc in scs:
            w1 = sc["start"] + sc["L"]
            post = list(range(w1, min(w1 + POST_MAX, nblk)))
            for b in BUDGETS:
                for arm in ARMS:
                    ai = R["seq"][(d, sc["id"], "injected")]["alarm"][(arm, b)][0][post]
                    ac = R["seq"][(d, sc["id"], "clean")]["alarm"][(arm, b)][0][post]
                    row = {"direction": d, "budget": f"{b}/120", "arm": arm, "scenario": sc["id"], "family": sc["family"],
                           "card_id": sc["card"], "severity": sc["severity"], "start": sc["start"], "sign": sc["sign"],
                           "post_bursts": len(post), "injected_total": int(ai.sum()), "clean_total": int(ac.sum()),
                           "new_alarms": int((ai & ~ac).sum()), "disappeared_alarms": int((ac & ~ai).sum())}
                    pw.append(row)
                    if arm == "B-TRACK":
                        res = NV if len(post) == 0 else (PASS if row["injected_total"] <= row["clean_total"] else FAIL)
                        c8.append({**{k: v for k, v in row.items() if k != "arm"}, "result": res})
    files["post_window_all.csv"], files["crit8_cells.csv"] = pd.DataFrame(pw), pd.DataFrame(c8)
    c8 = pd.DataFrame(c8)
    # 8.7 gate diagnostics
    gd = []

    def run_stats(res_n, E_n, mask=None):
        T = len(E_n)
        mask = np.ones(T, bool) if mask is None else mask
        ev = E_n & mask
        gate = res_n["gate"]
        longest = cur = 0
        for t in range(T):
            if not E_n[t]:
                continue
            if gate[t] == 0:
                cur += 1
                longest = max(longest, cur)
            else:
                cur = 0
        return {"evaluable": int(ev.sum()), "gate_pass": int(((gate == 1) & ev).sum()),
                "gate_block": int(((gate == 0) & ev).sum()), "updates": int((res_n["upd"] & ev).sum()),
                "longest_block_run": longest, "d_end": float(res_n["d"][-1]) if T else np.nan,
                "d_max": float(res_n["d"].max()) if T else np.nan}

    for ctx in ("frozen", "forward", "backward"):
        fit = R["fits"][ctx]
        for n in PNS:
            s = fit.insample[n]
            gd.append({"context": ctx, "block": f"fit_in_sample_{fit.lo}_{fit.hi}", "arm": "B (in-sample, c_0)", "n": n,
                       "G_n": fit.G[n], "evaluable": len(s), "gate_pass": int((s <= fit.G[n]).sum()),
                       "gate_block": int((s > fit.G[n]).sum()), "updates": 0, "longest_block_run": np.nan,
                       "d_end": 0.0, "d_max": 0.0})
    for (ctx, blk), (ids, X, E) in R["blocks"].items():
        for arm in TRACKING:
            res = R["base"][(ctx, blk, arm)]
            for n in PNS:
                gd.append({"context": ctx, "block": blk, "arm": arm, "n": n, "G_n": R["fits"][ctx].G[n],
                           **run_stats(res[n], E[n])})
    files["gate_diag_base.csv"] = pd.DataFrame(gd)
    gr = []
    for d in DIRS:
        nblk = len(R["blocks"][(d, "evaluation")][0])
        for sc in scs:
            win = np.zeros(nblk, bool)
            win[sc["start"]:sc["start"] + sc["L"]] = True
            for rep in ("clean", "injected"):
                S = R["seq"][(d, sc["id"], rep)]
                for arm in TRACKING:
                    for n in PNS:
                        a = run_stats(S["runs"][arm][n], S["E"][n], win)
                        o = run_stats(S["runs"][arm][n], S["E"][n], ~win)
                        gr.append({"direction": d, "scenario": sc["id"], "replay": rep, "arm": arm, "n": n,
                                   "window_evaluable": a["evaluable"], "window_pass": a["gate_pass"], "window_block": a["gate_block"],
                                   "other_evaluable": o["evaluable"], "other_pass": o["gate_pass"], "other_block": o["gate_block"],
                                   "longest_block_run": a["longest_block_run"], "d_end": a["d_end"], "d_max": a["d_max"]})
    files["gate_diag_replay.csv"] = pd.DataFrame(gr)
    # 8.8 mean-shift contribution diagnostic
    eo = []
    for d in DIRS:
        fit = R["fits"][d]
        ids, X, E = R["blocks"][(d, "evaluation")]
        for n in PNS:
            mdl = fit.models[n]
            Ze = (X[n][E[n]] - mdl.mu_) / mdl.sd_
            zbar = Ze.mean(axis=0)
            Eval = float(score_rows(X[n][E[n]], mdl, mdl.center_).mean())
            O = float(score_rows(X[n][E[n]], mdl, zbar).mean())
            F = float(fit.insample[n].mean())
            num, den = Eval - O, Eval - F
            eo.append({"direction": d, "n": n, "E": Eval, "O": O, "F": F, "numerator_E_minus_O": num,
                       "denominator_E_minus_F": den, "ratio": num / den if den > 0 else np.nan,
                       "ratio_defined": den > 0, "eval_evaluable": int(E[n].sum()), "fit_evaluable": fit.m[n]})
    files["mean_shift_EOF.csv"] = pd.DataFrame(eo)
    # ---- criteria
    crit, detail = {}, {}
    # 1
    c1 = []
    for b in BUDGETS:
        aB, fB = R["alarm"][("frozen", "abnormal", "B", b)]
        aT, fT = R["alarm"][("frozen", "abnormal", "B-TRACK", b)]
        det = [i for i in range(21) if aB[i]]
        lost = [i for i in det if not aT[i]]
        later = [i for i in det if aT[i] and fT[i] > fB[i]]
        c1.append({"budget": f"{b}/120", "B_detected": len(det), "lost": lost, "later": later})
    crit[1] = PASS if all(not r["lost"] and not r["later"] for r in c1) else FAIL
    detail[1] = c1
    # 2
    c2 = [{"direction": d, "budget": f"{b}/120", "B": FA[("B", d, f"{b}/120")], "T": FA[("B-TRACK", d, f"{b}/120")], "of": 176}
          for d in DIRS for b in BUDGETS]
    crit[2] = PASS if all(r["T"] <= r["B"] for r in c2) else FAIL
    detail[2] = c2
    # 3
    c3 = [{"direction": d, "budget": f"{b}/120", "B": int(SS[("B", d, f"{b}/120", "SC-P03", 0.02)].alarms),
           "T": int(SS[("B-TRACK", d, f"{b}/120", "SC-P03", 0.02)].alarms), "of": 167} for d in DIRS for b in BUDGETS]
    crit[3] = PASS if all(r["T"] <= r["B"] for r in c3) else FAIL
    detail[3] = c3
    # 4
    c4 = []
    for c in ("SC-P01", "SC-P02", "SC-P04"):
        for s in SEVERITIES:
            for d in DIRS:
                for b in BUDGETS:
                    rB, rT = SS[("B", d, f"{b}/120", c, float(s))], SS[("B-TRACK", d, f"{b}/120", c, float(s))]
                    den = int(rB.injections)
                    c4.append({"card_id": c, "severity": float(s), "direction": d, "budget": f"{b}/120", "TP_B": int(rB.TP),
                               "TP_T": int(rT.TP), "injections": den, "loss_pp": 100 * (rB.TP - rT.TP) / den,
                               "ok": frac_ok(int(rB.TP) - int(rT.TP), den, 2)})
    crit[4] = PASS if all(r["ok"] for r in c4) else FAIL
    detail[4] = c4
    # 5 and 6b (window detection counts from readout (a))
    def wsum(b, arm, d, fam, c, s, ks):
        tot = cases_ = 0
        for k in ks:
            sel = rk[(rk.budget == f"{b}/120") & (rk.arm == arm) & (rk.direction == d) & (rk.family == fam)
                     & (rk.card_id == c) & (rk.k == k) & ((rk.severity == s) if fam == "persistent" else rk.severity.isna())]
            assert len(sel) == 1, (b, arm, d, fam, c, s, k)
            tot += int(sel.injected_alarms.iloc[0])
            cases_ += int(sel.cases.iloc[0])
        return tot, cases_

    c5 = []
    for c in SEQ_CARDS:
        for s in PERSIST_SEVS:
            for d in DIRS:
                for b in BUDGETS:
                    row = {"card_id": c, "severity": s, "direction": d, "budget": f"{b}/120"}
                    ok = True
                    for name, ks in (("k0", [0]), ("k0_19", range(0, 20)), ("k10_19", range(10, 20))):
                        nb_, den = wsum(b, "B", d, "persistent", c, s, ks)
                        nt, den2 = wsum(b, "B-TRACK", d, "persistent", c, s, ks)
                        assert den == den2
                        row[f"{name}_B"], row[f"{name}_T"], row[f"{name}_den"] = nb_, nt, den
                        row[f"{name}_loss_pp"] = 100 * (nb_ - nt) / den
                        row[f"{name}_ok"] = frac_ok(nb_ - nt, den, 2)
                        ok &= row[f"{name}_ok"]
                    row["ok"] = ok
                    c5.append(row)
    crit[5] = PASS if all(r["ok"] for r in c5) else FAIL
    detail[5] = c5
    n_notmet = int((c6.result == "NOT MET").sum())
    n_nv = int((c6.result == NV).sum())
    s6a = FAIL if n_notmet > 0 else (NV if n_nv > 0 else PASS)
    c6b = []
    for c in SEQ_CARDS:
        for d in DIRS:
            for b in BUDGETS:
                nb_, den = wsum(b, "B", d, "ramp", c, None, range(25, 50))
                nt, _ = wsum(b, "B-TRACK", d, "ramp", c, None, range(25, 50))
                c6b.append({"card_id": c, "direction": d, "budget": f"{b}/120", "B": nb_, "T": nt, "den": den,
                            "loss_pp": 100 * (nb_ - nt) / den, "ok": frac_ok(nb_ - nt, den, 2)})
    s6b = PASS if all(r["ok"] for r in c6b) else FAIL
    crit[6] = FAIL if FAIL in (s6a, s6b) else (NV if NV in (s6a, s6b) else PASS)
    c6sum = []
    for (d, b, c), g in c6.groupby(["direction", "budget", "card_id"]):
        c6sum.append({"direction": d, "budget": b, "card_id": c, "cells": len(g),
                      "MET_B_detects_within_C": int(((g.result == "MET") & g.B_detects_within_C).sum()),
                      "MET_B_no_detect_within_C": int(((g.result == "MET") & ~g.B_detects_within_C).sum()),
                      "NOT_MET": int((g.result == "NOT MET").sum()), "NOT_VERIFIABLE": int((g.result == NV).sum()),
                      "sum_C": int(g.C_size.sum())})
    detail[6] = {"6a": s6a, "6a_cells": len(c6), "6a_summary": c6sum, "6b": s6b, "6b_rows": c6b}
    # 7
    fwd = {b: (FA[("B", "forward", f"{b}/120")], FA[("B-TRACK", "forward", f"{b}/120")]) for b in BUDGETS}
    app = [b for b in BUDGETS if fwd[b][0] > 0]
    s7a = bool(app) and all(4 * fwd[b][1] <= 3 * fwd[b][0] for b in app)
    combos = []
    for c in ("SC-P01", "SC-P02", "SC-P04"):
        for s in (1.0, 2.0):
            gains = []
            for d in DIRS:
                for b in BUDGETS:
                    rB, rT = SS[("B", d, f"{b}/120", c, s)], SS[("B-TRACK", d, f"{b}/120", c, s)]
                    gains.append(100 * (int(rT.TP) - int(rB.TP)) >= 10 * int(rB.injections))
            combos.append({"card_id": c, "severity": s, "all_four_gain_ge_10pp": all(gains)})
    s7b = any(r["all_four_gain_ge_10pp"] for r in combos)
    crit[7] = PASS if (s7a or s7b) else FAIL
    detail[7] = {"7a": s7a, "forward_B_T": {f"{b}/120": fwd[b] for b in BUDGETS}, "7b": s7b, "7b_combos": combos}
    # 8
    n8f = int((c8.result == FAIL).sum())
    n8nv = int((c8.result == NV).sum())
    crit[8] = FAIL if n8f > 0 else (NV if n8nv > 0 else PASS)
    detail[8] = {"cells": len(c8), "fail": n8f, "not_verifiable": n8nv,
                 "failed_cells": c8[c8.result == FAIL][["direction", "budget", "scenario", "post_bursts", "injected_total",
                                                       "clean_total", "new_alarms", "disappeared_alarms"]].to_dict("records")}
    outcome = "KEEP" if all(v == PASS for v in crit.values()) else ("KILL" if FAIL in crit.values() else NV)
    files["criteria.csv"] = pd.DataFrame([{"criterion": k, "status": v} for k, v in crit.items()])
    files["verdict.json"] = {"criteria": {str(k): v for k, v in crit.items()}, "outcome": outcome, "detail": detail,
                             "counts": {"crit6a_cells": len(c6), "crit8_cells": len(c8)}}
    return files


# ------------------------------------------------------------------ io
def save(files: dict, out: Path) -> None:
    for name, obj in files.items():
        if name.endswith(".csv"):
            write_csv(obj, out / name)
        else:
            write_json(obj, out / name)


def run(out: Path, preverify: bool) -> int:
    out.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    meta = {"started_kst": datetime.now(KST).isoformat(timespec="seconds"), "out": str(out.relative_to(ROOT)),
            "mode": "preverify" if preverify else "full", "argv": sys.argv,
            "module_sha256": sha256_file(Path(__file__)), "python": sys.version.split()[0],
            "numpy": np.__version__, "pandas": pd.__version__, "platform": platform.platform()}
    ok0, h0 = card_ok()
    meta["card_sha256_before"] = h0
    if not ok0:
        raise SystemExit(f"card hash {h0} != approved {APPROVED_CARD_SHA}")
    normal, abnormal, ev = load_samples()
    R = compute(normal, abnormal)
    vfiles, vstat = verify(R, ev)
    save(vfiles, out)
    meta["verification"] = {k: (PASS if v else FAIL) for k, v in vstat.items()}
    rc = 0
    if not all(vstat.values()):
        meta["stopped"] = "verification failure: no criterion metric computed or saved"
        rc = 3
    elif not preverify:
        save(metrics(R), out)
        meta["verdict"] = json.loads((out / "verdict.json").read_text())["outcome"]
    ok1, h1 = card_ok()
    meta.update({"card_sha256_after": h1, "card_ok_before_after": [ok0, ok1],
                 "finished_kst": datetime.now(KST).isoformat(timespec="seconds"),
                 "wall_seconds": round(time.perf_counter() - t0, 2)})
    write_json(meta, LOGS / f"{out.name}_meta.json")
    print(json.dumps({"verification": meta["verification"], "verdict": meta.get("verdict"), "rc": rc}, indent=1))
    return rc if ok1 else 4


def compare(d1: Path, d2: Path, listfile: Path) -> int:
    names = [l.strip() for l in listfile.read_text().splitlines() if l.strip() and not l.startswith("#")]
    rows = []
    for nm in names:
        p1, p2 = d1 / nm, d2 / nm
        h1 = sha256_file(p1) if p1.exists() else None
        h2 = sha256_file(p2) if p2.exists() else None
        rows.append({"file": nm, "sha256_run1": h1, "sha256_run2": h2, "identical": h1 is not None and h1 == h2})
    extra = sorted(set(p.name for p in d1.iterdir()) ^ set(p.name for p in d2.iterdir()))
    res = {"listed_files": len(names), "identical": sum(r["identical"] for r in rows),
           "files_present_in_only_one_run": extra, "all_identical": all(r["identical"] for r in rows) and not extra,
           "files": rows}
    write_json(res, d1.parent / "v4_determinism.json")
    print(f"V4: {res['identical']}/{res['listed_files']} identical; only-one-run files: {extra}")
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
        sys.exit(compare(*[ROOT / p for p in a.compare], ROOT / a.list))
    sys.exit(run(ROOT / a.out, a.preverify))


if __name__ == "__main__":
    main()
