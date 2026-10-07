# 역할: 2.8절 운영점 전수 확인(임계값 조합 약 150만 개), 표 4-2 같은 날 경보, 3.6절 임계값 대비 점수, 6.3절 독립 재계산
"""EXP-018 — P4 audit of B's §E3 threshold procedure and observed within-day false alarms.

Card: preregistration/operating_point_audit_card.md (frozen; SHA-256 in card.sha256, checked at start
and end of every run). Audit only: no candidate, no model / threshold-procedure / budget /
submission-path change, no synthetic data, no probability layer (§E5 untouched).

INPUT RESTRICTION. Normal bursts 0-471 only. The normal raw CSV is read with an unbuffered
byte reader that stops after the header + RAW_ROWS data rows; the unchanged
`canonicalize` -> `drop_exact_duplicate_rows` -> `assign_bursts` -> `build_v_n` chain is then
applied with an explicitly restricted manifest. The full-file loaders
(`load_all_canonical_bursts`, `candidate_common_read.load_vs`, `score_all`, default `build_v_n`) are
never called. The abnormal recording is read in full (existing loader), for A10 only.

Reused unchanged: `ModelB` via `candidate_common_read.b_score_region`, `candidate_common_read.readout`,
`fit_policy_amended`, `policy_alarm`, `WITHIN_DAY`, `threshold_order_check._orders /
val_grid / grid_rank`, `kamp.features.build_v_n / load_manifest / load_canonical_bursts`.

Run:   PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m kamp.operating_point_audit --out outputs/sec2_operating_point_audit/run1
Check: PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m kamp.operating_point_audit --compare outputs/sec2_operating_point_audit/run1 outputs/sec2_operating_point_audit/run2
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import platform
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import PROC, RAW, ROOT, assign_bursts, canonicalize, drop_exact_duplicate_rows
from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import FOLDS, POLICY_NS, TRAIN, VAL, policy_alarm
from kamp.robustness import WITHIN_DAY
from kamp.features import build_v_n, load_canonical_bursts, load_manifest
from kamp.threshold_order_check import _orders, grid_rank, val_grid

_spec = importlib.util.spec_from_file_location("candidate_common_read", ROOT / "src/kamp/candidate_common_read.py")
G4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G4)

CARD = ROOT / "preregistration/operating_point_audit_card.md"
CARD_SHA = ROOT / "preregistration/operating_point_audit_card.sha256"
G3 = ROOT / "inputs/main_package_tables"
NORMAL_MAX_ID = 471
RAW_ROWS = 15_630  # manifest 0-471 n_samples sum 15,629 + 1 documented duplicate row
BUDGETS = (1, 6)
PNS = POLICY_NS  # (2, 3, 4)
IN_SAMPLE = (3, 8, 18)
DIRS = {"forward": "forward_fit_early_report_late", "backward": "backward_fit_late_report_early"}
KST = timezone(timedelta(hours=9))
PASS, MISMATCH, NV = "PASS", "MISMATCH", "NOT VERIFIABLE"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def card_hash_ok() -> tuple[bool, str, str]:
    want = CARD_SHA.read_text().split()[0]
    got = sha256_file(CARD)
    return got == want, want, got


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, float_format="%.17g", lineterminator="\n")


def no_test(df: pd.DataFrame, what: str) -> None:
    bad = df[(df.recording == "normal") & (df.burst > NORMAL_MAX_ID)]
    if not bad.empty:
        raise AssertionError(f"{what}: normal burst > {NORMAL_MAX_ID} present")


# ------------------------------------------------------------- restricted input
def read_normal_rows(n_rows: int) -> tuple[pd.DataFrame, dict]:
    """Header + first `n_rows` data rows of the normal CSV; nothing after them is read.

    Unbuffered (buffering=0) one-byte reads, so the process never requests a byte past the
    last newline it needs. Parsing then mirrors `kamp.data_audit.load_raw` (rename the
    first column to `row_index`, parse `ts`), which cannot be called because it reads the
    whole file.
    """
    path = RAW / "press_data_normal.csv"
    buf, newlines = bytearray(), 0
    with open(path, "rb", buffering=0) as f:
        while newlines < n_rows + 1:
            b = f.read(1)
            if not b:
                raise AssertionError("normal CSV ended before the required rows")
            buf += b
            newlines += b == b"\n"
        consumed = f.tell()
    if consumed != len(buf):
        raise AssertionError("byte reader position disagrees with bytes kept")
    df = pd.read_csv(io.BytesIO(bytes(buf)))
    df = df.rename(columns={df.columns[0]: "row_index"})
    df["ts"] = pd.to_datetime(df["TimeStamp"])
    ev = {"file": "data/raw/press_data_normal.csv", "file_size_bytes": path.stat().st_size,
          "bytes_consumed": consumed, "data_rows_read": len(df),
          "first_row_index": int(df.row_index.iloc[0]), "last_row_index": int(df.row_index.iloc[-1]),
          "first_ts": str(df.TimeStamp.iloc[0]), "last_ts": str(df.TimeStamp.iloc[-1]),
          "reader": "open(buffering=0), 1-byte reads, stop after header + n_rows newlines"}
    return df, ev


def restricted_manifest(out: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Manifest rows for abnormal 0-20 and normal 0-471 only, via the unchanged `load_manifest`.

    Pass 1 reads bookkeeping columns only; pass 2 reads all columns with the excluded rows
    skipped, writes them to the run folder and hands that file to `load_manifest(path)`.
    """
    p = PROC / "burst_split_manifest.csv"
    book = pd.read_csv(p, usecols=["burst_id", "recording", "burst", "start_ts", "end_ts",
                                   "n_samples", "split"])
    allowed = ((book.recording == "abnormal")
               | ((book.recording == "normal") & (book.burst <= NORMAL_MAX_ID))).to_numpy()
    skip = [int(i) + 1 for i in np.flatnonzero(~allowed)]  # +1: header line
    rows = pd.read_csv(p, skiprows=skip)
    if not rows.burst_id.equals(book.burst_id[allowed].reset_index(drop=True)):
        raise AssertionError("restricted manifest rows disagree with bookkeeping pass")
    tmp = out / "input_manifest_restricted.csv"
    rows.to_csv(tmp, index=False, lineterminator="\n")
    man = load_manifest(tmp)
    ev = {"manifest_rows_total": len(book), "manifest_rows_kept": int(allowed.sum()),
          "manifest_rows_skipped": len(skip),
          "skipped_ids": f"normal {int(book[~allowed].burst.min())}-{int(book[~allowed].burst.max())}",
          "pass1_columns": "burst_id,recording,burst,start_ts,end_ts,n_samples,split"}
    return man, book[allowed & (book.recording == "normal").to_numpy()], ev


def load_inputs(out: Path) -> tuple[dict, dict]:
    raw, ev = read_normal_rows(RAW_ROWS)
    man, book_n, mev = restricted_manifest(out)
    ev.update(mev)
    can = canonicalize(raw)
    clean, dropped = drop_exact_duplicate_rows(can)
    normal = assign_bursts(clean)
    normal.insert(0, "recording", "normal")
    ev["duplicate_rows_dropped"] = dropped.row_index.astype(int).tolist()
    # burst structure must equal the manifest for 0-471
    g = normal.groupby("burst")
    got = pd.DataFrame({"burst": g.size().index.astype(int), "n": g.size().to_numpy(),
                        "start": g.ts.first().to_numpy(), "end": g.ts.last().to_numpy()})
    exp = book_n.sort_values("burst").reset_index(drop=True)
    checks = {
        "burst_ids_0_to_471": got.burst.tolist() == list(range(NORMAL_MAX_ID + 1)),
        "lengths_equal_manifest": bool((got.n.to_numpy() == exp.n_samples.to_numpy()).all()),
        "start_ts_equal_manifest": bool((got.start.to_numpy() == pd.to_datetime(exp.start_ts).to_numpy()).all()),
        "end_ts_equal_manifest": bool((got.end.to_numpy() == pd.to_datetime(exp.end_ts).to_numpy()).all()),
        "kept_samples_equal_manifest_sum": int(len(normal)) == int(exp.n_samples.sum()),
        "last_raw_ts_is_burst_471_end": ev["last_ts"] == str(exp.end_ts.iloc[-1]),
        "duplicate_is_documented_row_11565": ev["duplicate_rows_dropped"] == [11565],
        "bytes_consumed_lt_file_size": ev["bytes_consumed"] < ev["file_size_bytes"],
    }
    ev["burst_structure_checks"] = checks
    ev["kept_samples"] = int(len(normal))
    ev["burst_472_start_ts_from_manifest_metadata_only"] = "not read from the signal file"
    if not all(checks.values()):
        raise AssertionError(f"restricted loader does not reproduce the manifest: {checks}")
    samples = {"normal": normal, "abnormal": load_canonical_bursts("abnormal")}
    vs = {k: build_v_n(k, samples, man) for k in PNS}
    for k, v in vs.items():
        no_test(v, f"v_{k}")
        if (v.recording == "normal").sum() != NORMAL_MAX_ID + 1 or (v.recording == "abnormal").sum() != 21:
            raise AssertionError(f"v_{k} burst counts")
    ev["v_n_rows_per_k"] = {str(k): {"normal": int((v.recording == "normal").sum()),
                                     "abnormal": int((v.recording == "abnormal").sum())}
                            for k, v in vs.items()}
    return vs, ev


# ------------------------------------------------------------------ helpers
def with_len(sc: pd.DataFrame, vs: dict) -> pd.DataFrame:
    return sc.merge(vs[PNS[0]][["burst_id", "n_samples"]], on="burst_id", validate="one_to_one")


def single_sets(df: pd.DataFrame, thr: dict) -> dict[int, list[int]]:
    return {k: sorted(df.loc[df[f"eval_n{k}"] & (df[f"score_n{k}"] > thr[k]), "burst"].astype(int).tolist())
            for k in PNS}


def rank_matrix(val: pd.DataFrame) -> tuple[list[np.ndarray], np.ndarray]:
    """Per prefix: descending distinct grid; per burst: 1-based grid rank of its score (G+1 if
    undefined). Under strict `>`, threshold at rank r alarms burst i at k iff a_ik < r."""
    grids, cols = [], []
    for k in PNS:
        g = val_grid(val, k)
        s, e = val[f"score_n{k}"].to_numpy(float), val[f"eval_n{k}"].to_numpy(bool)
        a = np.full(len(val), g.size + 1, dtype=int)
        for i in np.flatnonzero(e):
            hit = np.flatnonzero(g == s[i])
            assert hit.size == 1
            a[i] = hit[0] + 1
        grids.append(g)
        cols.append(a)
    return grids, np.column_stack(cols)


def alarm_cube(grids, A) -> np.ndarray:
    """alarms[r2-1, r3-1, r4-1] = full-policy alarm count for thresholds at those grid ranks."""
    sizes = [g.size for g in grids]
    H = np.zeros([s + 2 for s in sizes], dtype=np.int64)
    np.add.at(H, (A[:, 0], A[:, 1], A[:, 2]), 1)
    # non-alarming count for rank vector r = #bursts with a >= r componentwise (suffix sums)
    S = H[::-1, ::-1, ::-1].cumsum(0).cumsum(1).cumsum(2)[::-1, ::-1, ::-1]
    non = S[1:sizes[0] + 1, 1:sizes[1] + 1, 1:sizes[2] + 1]
    return A.shape[0] - non


def status_from(checks: list[bool]) -> str:
    if not checks:
        return NV
    return PASS if all(checks) else MISMATCH


# ------------------------------------------------------------------ audit
def run(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    started = datetime.now(KST).isoformat(timespec="seconds")
    ok0, want, got0 = card_hash_ok()
    if not ok0:
        raise SystemExit(f"card hash mismatch before run: want {want}, got {got0}")

    vs, ev = load_inputs(out)
    with open(out / "input_range_evidence.json", "w") as f:
        json.dump(ev, f, indent=2, sort_keys=True, default=str)

    # existing records
    T = pd.read_csv(G3 / "threshold_order_thresholds.csv")
    T = T[(T.arm == "B") & (T.seed == 0)]
    BA = pd.read_csv(G3 / "threshold_order_budget_attribution.csv")
    BA = BA[(BA.arm == "B") & (BA.seed == 0)]
    DA = pd.read_csv(G3 / "threshold_order_desc_vs_asc.csv")
    DA = DA[DA.arm == "B"]
    WD = pd.read_csv(G3 / "robust_within_day_control.csv")
    WD = WD[WD.arm == "B"]
    R2 = pd.read_csv(G3 / "compare_r2_comparison_table.csv")
    R2 = R2[(R2.detector == "B") & (R2.threshold_rule == "amended_rank_descent")]

    # ---------------- frozen protocol scores (fit 0-351), validation 352-471
    sc = with_len(G4.b_score_region(vs, *TRAIN), vs)
    no_test(sc, "frozen scores")
    write_csv(sc.sort_values(["recording", "burst"], ascending=[False, True]), out / "scores_frozen_protocol.csv")
    val = sc[(sc.recording == "normal") & sc.burst.between(*VAL)].reset_index(drop=True)
    abn = sc[sc.recording == "abnormal"].reset_index(drop=True)
    assert len(val) == 120 and len(abn) == 21
    grids, A = rank_matrix(val)
    status, detail = {}, {}

    # ---------------- A1, A2, A3, A4, A5 (default order), per budget x fold
    a1, a2, a3, a4, a5, a1_checks, a2_checks, a3_checks, a4_checks = [], [], [], [], [], [], [], [], []
    pol_default = {}
    for b in BUDGETS:
        for fold in FOLDS:
            pol = fit_policy_amended(val, b, PNS)
            thr = pol["thresholds"]
            pol_default[(b, fold)] = pol
            pa = policy_alarm(val, thr, PNS)
            ss = single_sets(val, thr)
            union = sorted(set().union(*ss.values()))
            first = pa.loc[pa.alarm, "first_alarm_n"].astype(int).value_counts()
            # A1 per prefix
            for k in PNS:
                g = val_grid(val, k)
                r = grid_rank(g, float(thr[k]))
                row_e = T[(T.budget == f"{b}/120") & (T.order == "desc_N_to_2") & (T.fold == fold)
                          & (T.checked_prefix == k)]
                rec = {"budget": f"{b}/120", "fold": fold, "checked_prefix": k,
                       "threshold_raw": float(thr[k]), "threshold_round6": round(float(thr[k]), 6),
                       "rank_on_val_grid": r, "val_grid_distinct_values": int(g.size),
                       "ranks_lowered_from_shared_q": int(pol["ranks_lowered"][k]),
                       "single_check_val_alarms_of_120": len(ss[k]),
                       "shared_q_threshold_round6": round(float(pol["shared_q_thresholds"][k]), 6)}
                if len(row_e) == 1:
                    e = row_e.iloc[0]
                    m = {"match_threshold_round6": rec["threshold_round6"] == float(e.threshold),
                         "match_rank": r == int(e.threshold_rank_on_val_grid),
                         "match_grid_size": g.size == int(e.val_grid_distinct_values),
                         "match_ranks_lowered": rec["ranks_lowered_from_shared_q"] == int(e.ranks_lowered_from_shared_q),
                         "match_single_check": len(ss[k]) == int(e.single_check_val_alarms_of_120)}
                    rec.update({"existing_threshold": float(e.threshold),
                                "existing_rank": int(e.threshold_rank_on_val_grid), **m,
                                "supp_match_shared_q_round6": rec["shared_q_threshold_round6"] == float(e.shared_q_threshold)})
                    a1_checks += list(m.values())
                else:
                    rec["existing_row_found"] = False
                    a1_checks.append(False)
                be = BA[(BA.budget == f"{b}/120") & (BA.order == "desc_N_to_2") & (BA.fold == fold)
                        & (BA.checked_prefix == k)]
                claimed = int(first.get(k, 0))
                rec["first_alarm_attributed_here"] = claimed
                if len(be) == 1:
                    rec["match_claimed_at_prefix"] = claimed == int(be.iloc[0].val_alarms_claimed_at_this_prefix)
                    rec["match_val_alarms_total"] = int(pa.alarm.sum()) == int(be.iloc[0].val_alarms_total)
                    a1_checks += [rec["match_claimed_at_prefix"], rec["match_val_alarms_total"]]
                else:
                    a1_checks.append(False)
                a1.append(rec)
                # A3 ties at this check
                s = val[f"score_n{k}"].to_numpy(float)
                e_ = val[f"eval_n{k}"].to_numpy(bool)
                tied = val.loc[e_ & (s == thr[k]), "burst"].astype(int).tolist()
                fa = pa.set_index("burst")["first_alarm_n"]
                tied_in_single = [i for i in tied if i in ss[k]]
                tied_first_here = [i for i in tied if fa.get(i) == k]
                tied_policy_alarm_elsewhere = [i for i in tied if not np.isnan(fa.get(i)) and fa.get(i) != k]
                a3.append({"budget": f"{b}/120", "fold": fold, "checked_prefix": k,
                           "threshold_raw": float(thr[k]), "tied_bursts_evaluable": len(tied),
                           "tied_ids": str(tied), "tied_in_this_check_alarm_set": str(tied_in_single),
                           "tied_first_alarm_attributed_here": str(tied_first_here),
                           "tied_alarming_at_other_check": str(tied_policy_alarm_elsewhere)})
                a3_checks += [not tied_in_single, not tied_first_here]
                # A4 one step lower at this coordinate
                j = PNS.index(k)
                below = grids[j][grids[j] < thr[k]]
                if below.size == 0:
                    a4.append({"budget": f"{b}/120", "fold": fold, "checked_prefix": k,
                               "current_threshold": float(thr[k]), "trial_threshold": np.nan,
                               "trial_union_alarms": np.nan, "budget_cap": b, "excess_over_budget": np.nan,
                               "lower_grid_value_exists": False, "cannot_lower": True})
                    a4_checks.append(True)
                else:
                    trial = dict(thr)
                    trial[k] = float(below[0])
                    n_tr = int(policy_alarm(val, trial, PNS).alarm.sum())
                    a4.append({"budget": f"{b}/120", "fold": fold, "checked_prefix": k,
                               "current_threshold": float(thr[k]), "trial_threshold": float(below[0]),
                               "trial_union_alarms": n_tr, "budget_cap": b, "excess_over_budget": n_tr - b,
                               "lower_grid_value_exists": True, "cannot_lower": n_tr > b})
                    a4_checks.append(n_tr > b)
            # A2 per budget x fold
            a2.append({"budget": f"{b}/120", "fold": fold, "denominator": 120,
                       **{f"single_check_k{k}_count": len(ss[k]) for k in PNS},
                       **{f"single_check_k{k}_ids": str(ss[k]) for k in PNS},
                       "union_unique_bursts": len(union), "union_ids": str(union),
                       "policy_alarm_count": int(pa.alarm.sum()),
                       **{f"first_alarm_at_k{k}": int(first.get(k, 0)) for k in PNS},
                       "budget_cap": b, "union_le_cap": len(union) <= b,
                       "union_equals_policy": len(union) == int(pa.alarm.sum()),
                       "attribution_sums_to_union": int(first.sum()) == len(union)})
            a2_checks += [len(union) <= b, len(union) == int(pa.alarm.sum()), int(first.sum()) == len(union)]
        # desc_vs_asc max check (A1)
        dr = DA[DA.budget.str.startswith(f"{b}/120")]
        mx = max(int(policy_alarm(val, pol_default[(b, f)]["thresholds"], PNS).alarm.sum()) for f in FOLDS)
        if len(dr) == 1:
            ok = mx == int(dr.iloc[0].val_policy_alarms_max__desc_N_to_2)
            a1_checks.append(ok)
            detail[f"A1_desc_vs_asc_max_{b}"] = {"recomputed_max": mx,
                                                 "existing": int(dr.iloc[0].val_policy_alarms_max__desc_N_to_2),
                                                 "match": ok}
        else:
            a1_checks.append(False)

    # A5 — dominance (argument + exhaustive), local maxima count (supplementary)
    cube = alarm_cube(grids, A)
    sizes = [g.size for g in grids]
    a5_checks = []
    a4_df = pd.DataFrame(a4)
    for b in BUDGETS:
        for fold in FOLDS:
            thr = pol_default[(b, fold)]["thresholds"]
            r = [grid_rank(grids[j], float(thr[k])) for j, k in enumerate(PNS)]
            cur_alarm = int(cube[r[0] - 1, r[1] - 1, r[2] - 1])
            pol_count = int(policy_alarm(val, thr, PNS).alarm.sum())
            sub = cube[r[0] - 1:, r[1] - 1:, r[2] - 1:]
            n_dom = int(sub.size - 1)
            dom_adm = int((sub <= b).sum() - (1 if cur_alarm <= b else 0))
            a4_all = bool(a4_df[(a4_df.budget == f"{b}/120") & (a4_df.fold == fold)].cannot_lower.all())
            # A4 trials re-derived from the cube must agree with policy_alarm
            cube_trials_agree = True
            for j in range(3):
                if r[j] < sizes[j]:
                    rr = list(r)
                    rr[j] += 1
                    t_row = a4_df[(a4_df.budget == f"{b}/120") & (a4_df.fold == fold)
                                  & (a4_df.checked_prefix == PNS[j])].iloc[0]
                    cube_trials_agree &= int(cube[rr[0] - 1, rr[1] - 1, rr[2] - 1]) == int(t_row.trial_union_alarms)
            adm = cube <= b
            lm = adm.copy()
            for j in range(3):
                nxt = np.ones_like(adm)  # True where lowering is impossible or inadmissible
                sl_from = [slice(None)] * 3
                sl_to = [slice(None)] * 3
                sl_from[j] = slice(1, None)
                sl_to[j] = slice(None, -1)
                nxt[tuple(sl_to)] = ~adm[tuple(sl_from)]
                lm &= nxt
            a5.append({"budget": f"{b}/120", "fold": fold, "current_ranks_k2_k3_k4": str(tuple(r)),
                       "grid_sizes": str(tuple(sizes)), "cube_alarm_at_current": cur_alarm,
                       "policy_alarm_at_current": pol_count,
                       "dominated_vectors_searched": n_dom,
                       "dominated_admissible_found": dom_adm,
                       "argument_premise_A4_all_coordinates": a4_all,
                       "cube_one_step_trials_agree_with_A4": bool(cube_trials_agree),
                       "full_grid_vectors": int(cube.size),
                       "supp_full_grid_admissible": int(adm.sum()),
                       "supp_coordinatewise_maximal_admissible_vectors": int(lm.sum()),
                       "supp_current_is_coordinatewise_maximal": bool(lm[r[0] - 1, r[1] - 1, r[2] - 1]),
                       "supp_note": "normal validation only; no abnormal/synthetic/test performance computed"})
            a5_checks += [cur_alarm == pol_count, cube_trials_agree, a4_all, dom_adm == 0]

    # ---------------- A6 six orders, thresholds only
    a6, a6v, a6_checks = [], [], []
    orders = _orders(PNS)
    for b in BUDGETS:
        for fold in FOLDS:
            vecs = {}
            for label, order in orders.items():
                pol = fit_policy_amended(val, b, PNS, order=order)
                thr = pol["thresholds"]
                vecs[label] = tuple(float(thr[k]) for k in PNS)
                pa = policy_alarm(val, thr, PNS)
                first = pa.loc[pa.alarm, "first_alarm_n"].astype(int).value_counts()
                ss = single_sets(val, thr)
                for k in PNS:
                    g = val_grid(val, k)
                    r = grid_rank(g, float(thr[k]))
                    e = T[(T.budget == f"{b}/120") & (T.order == label) & (T.fold == fold) & (T.checked_prefix == k)]
                    be = BA[(BA.budget == f"{b}/120") & (BA.order == label) & (BA.fold == fold) & (BA.checked_prefix == k)]
                    rec = {"budget": f"{b}/120", "fold": fold, "order": label, "order_prefixes": str(order),
                           "checked_prefix": k, "threshold_raw": float(thr[k]),
                           "threshold_round6": round(float(thr[k]), 6), "rank_on_val_grid": r,
                           "ranks_lowered_from_shared_q": int(pol["ranks_lowered"][k]),
                           "single_check_val_alarms_of_120": len(ss[k]),
                           "val_alarms_total": int(pa.alarm.sum()), "claimed_here": int(first.get(k, 0))}
                    if len(e) == 1 and len(be) == 1 and str(e.iloc[0].order_prefixes) == str(order):
                        e, be = e.iloc[0], be.iloc[0]
                        m = {"match_threshold_round6": rec["threshold_round6"] == float(e.threshold),
                             "match_rank": r == int(e.threshold_rank_on_val_grid),
                             "match_grid_size": g.size == int(e.val_grid_distinct_values),
                             "match_ranks_lowered": rec["ranks_lowered_from_shared_q"] == int(e.ranks_lowered_from_shared_q),
                             "match_single_check": len(ss[k]) == int(e.single_check_val_alarms_of_120),
                             "match_val_alarms_total": rec["val_alarms_total"] == int(be.val_alarms_total),
                             "match_claimed_here": rec["claimed_here"] == int(be.val_alarms_claimed_at_this_prefix)}
                        rec.update(m)
                        a6_checks += list(m.values())
                    else:
                        rec["existing_row_found"] = False
                        a6_checks.append(False)
                    a6.append(rec)
            n_distinct = len(set(vecs.values()))
            existing = T[(T.budget == f"{b}/120") & (T.fold == fold)]
            ex_vecs = existing.sort_values("checked_prefix").groupby("order").threshold.apply(tuple)
            expected = {1: 3, 6: 1}[b]
            a6v.append({"budget": f"{b}/120", "fold": fold, "distinct_vectors_recomputed": n_distinct,
                        "distinct_vectors_existing_csv": int(ex_vecs.nunique()),
                        "distinct_vectors_card_expected": expected,
                        "vectors_round6": str(sorted({tuple(round(x, 6) for x in v) for v in vecs.values()}))})
            a6_checks += [n_distinct == expected, int(ex_vecs.nunique()) == expected]
    quoted = DA[["budget", "TP_of_21__desc_N_to_2", "first_alarm_n2__desc_N_to_2", "first_alarm_n3__desc_N_to_2",
                 "first_alarm_n4__desc_N_to_2", "first_alarm_none__desc_N_to_2"]].to_dict("records")
    detail["A6_quoted_abnormal_identity_across_orders"] = {
        "source": "inputs/main_package_tables/threshold_order_desc_vs_asc.csv (B rows) + research/reviews/threshold_order_check.md",
        "rows_desc": quoted, "status": "quoted, not recomputed"}

    # ---------------- within-day: A7 (part), A8, A9
    a8, a9, a7, a7_checks, a8_checks, a9_checks = [], [], [], [], [], []
    wd_scores = {}
    blocks = {"validation_352_471": (val, pol_default)}

    def a7_block(name, df, thr_by_budget):
        nonlocal a7_checks
        rec = {"block": name, "bursts": len(df)}
        for k in PNS:
            e_ = df[f"eval_n{k}"].to_numpy(bool)
            rec[f"evaluable_n{k}"] = int(e_.sum())
            rec[f"undefined_n{k}"] = int((~e_).sum())
            a7_checks.append(bool((e_ == (df.n_samples.to_numpy() >= k)).all()))  # (a)
        ab = ~df[[f"eval_n{k}" for k in PNS]].any(axis=1).to_numpy()
        rec["undefined_at_every_check"] = int(ab.sum())
        rec["undefined_at_n4_but_evaluable_earlier"] = int((~df.eval_n4.to_numpy() & ~ab).sum())
        for b, thr in thr_by_budget.items():
            pa = policy_alarm(df, thr, PNS)
            ors = np.zeros(len(df), dtype=bool)
            firstk = np.full(len(df), np.nan)
            for k in PNS:
                hit = df[f"eval_n{k}"].to_numpy(bool) & (df[f"score_n{k}"].to_numpy(float) > thr[k])
                a7_checks.append(not bool((hit & ~df[f"eval_n{k}"].to_numpy(bool)).any()))  # (b)
                firstk[np.isnan(firstk) & hit] = k
                ors |= hit
            same_alarm = bool((pa.alarm.to_numpy() == ors).all())
            same_first = bool(np.array_equal(pa.first_alarm_n.to_numpy(), firstk, equal_nan=True))
            abst_ok = bool((pa.abstained.to_numpy() == ab).all()) and not bool((pa.alarm.to_numpy() & ab).any())
            a7_checks += [same_alarm, same_first, abst_ok]  # (d), (c)
            rec[f"{b}_policy_alarms"] = int(pa.alarm.sum())
            rec[f"{b}_abstained"] = int(pa.abstained.sum())
            rec[f"{b}_alarm_equals_or_of_checks"] = same_alarm
            rec[f"{b}_first_alarm_is_smallest_k"] = same_first
            rec[f"{b}_abstained_iff_all_undefined_and_no_alarm"] = abst_ok
            rec[f"{b}_undefined_n4_alarming_earlier"] = int((pa.alarm.to_numpy() & ~df.eval_n4.to_numpy()).sum())
        a7.append(rec)
        return rec

    a7_block("validation_352_471", val, {f"{b}/120": pol_default[(b, 1)]["thresholds"] for b in BUDGETS})
    for short, name in DIRS.items():
        spec = WITHIN_DAY[name]
        s = with_len(G4.b_score_region(vs, *spec["fit"]), vs)
        s = s[s.recording == "normal"]
        no_test(s, name)
        wd_scores[short] = s
        write_csv(s.sort_values("burst"), out / f"scores_within_day_{short}.csv")
        t = s[s.burst.between(*spec["thr"])].reset_index(drop=True)
        r = s[s.burst.between(*spec["report"])].reset_index(drop=True)
        n_fit = int(s.burst.between(*spec["fit"]).sum())
        thr_by_b = {}
        for b in BUDGETS:
            cap = int(np.floor(b / 120 * len(t)))
            pol = fit_policy_amended(t, cap, PNS)
            thr = pol["thresholds"]
            thr_by_b[b] = thr
            ta = int(policy_alarm(t, thr, PNS).alarm.sum())
            pr = policy_alarm(r, thr, PNS)
            ra = int(pr.alarm.sum())
            e = WD[(WD.direction == name) & WD.nominal_budget.str.startswith(f"{b}/120")]
            rec8 = {"direction": short, "nominal_budget": f"{b}/120", "threshold_block_bursts": len(t),
                    "cap_floor_44b_over_120": cap, "cap_formula": f"floor({len(t)}*{b}/120)",
                    "achieved_threshold_block_alarms": ta, "achieved_le_cap": ta <= cap,
                    "resolution_1_of_120_pct": round(100 / 120, 4), "resolution_1_of_44_pct": round(100 / 44, 4),
                    "resolution_1_of_176_pct": round(100 / 176, 4)}
            rec9 = {"direction": short, "nominal_budget": f"{b}/120",
                    "fit_bursts": n_fit, "threshold_bursts": len(t), "report_bursts": len(r),
                    "report_alarms": ra, "report_alarms_over_exposure": f"{ra}/{len(r)}",
                    "report_rate_pct": round(100 * ra / len(r), 2), "report_abstained": int(pr.abstained.sum()),
                    "report_alarm_ids": str(sorted(pr.loc[pr.alarm, "burst"].astype(int).tolist())),
                    "first_alarm_k_counts": str({int(k): int((pr.first_alarm_n == k).sum()) for k in PNS}),
                    **{f"threshold_k{k}_raw": float(thr[k]) for k in PNS}}
            if len(e) == 1:
                e = e.iloc[0]
                m8 = {"match_budget_applied": str(e.budget_applied).startswith(f"{cap}/{len(t)} "),
                      "match_thr_slice_alarms": str(e.thr_slice_alarms) == f"{ta}/{len(t)}",
                      "match_thr_slice_bursts": int(e.thr_slice_bursts) == len(t)}
                m9 = {"match_report_over_exposure": str(e.report_alarms_over_exposure) == f"{ra}/{len(r)}",
                      "match_fit_bursts": int(e.fit_bursts) == n_fit,
                      "match_threshold_bursts": int(e.thr_slice_bursts) == len(t),
                      "match_report_bursts": int(e.report_bursts) == len(r),
                      "match_report_abstained": int(e.report_abstained) == int(pr.abstained.sum())}
                rec8.update({"existing_budget_applied": e.budget_applied, "existing_thr_slice_alarms": e.thr_slice_alarms, **m8})
                rec9.update({"existing_report": e.report_alarms_over_exposure,
                             "supp_threshold_n4_round6": round(float(thr[4]), 6),
                             "supp_existing_thr_at_decision_n": float(e.thr_at_decision_n),
                             "supp_match_thr_n4_round6": round(float(thr[4]), 6) == float(e.thr_at_decision_n), **m9})
                a8_checks += [len(t) == 44, ta <= cap, cap == {1: 0, 6: 2}[b], *m8.values()]
                a9_checks += list(m9.values())
                a7_checks.append(m9["match_report_abstained"])  # A7 (e)
            else:
                a8_checks.append(False)
                a9_checks.append(False)
            a8.append(rec8)
            a9.append(rec9)
        a7_block(f"within_day_{short}_threshold_{spec['thr'][0]}_{spec['thr'][1]}", t,
                 {f"{b}/120eq": thr_by_b[b] for b in BUDGETS})
        a7_block(f"within_day_{short}_report_{spec['report'][0]}_{spec['report'][1]}", r,
                 {f"{b}/120eq": thr_by_b[b] for b in BUDGETS})
    expected9 = {("forward", 1): 8, ("forward", 6): 22, ("backward", 1): 2, ("backward", 6): 5}
    for rec in a9:
        a9_checks.append(rec["report_alarms"] == expected9[(rec["direction"], int(rec["nominal_budget"][0]))]
                         and rec["report_bursts"] == 176)

    # readout cross-check (existing reader on the same restricted inputs)
    ro = G4.readout(G4.b_score_region, vs)
    ro_cross = {}
    for rec in a9:
        b = int(rec["nominal_budget"][0])
        ro_cross[f"{rec['direction']}_{b}"] = {"readout": int(ro[(DIRS[rec['direction']], b)]),
                                               "this_audit": rec["report_alarms"],
                                               "match": int(ro[(DIRS[rec['direction']], b)]) == rec["report_alarms"]}
    detail["A9_readout_crosscheck"] = ro_cross
    a9_checks += [v["match"] for v in ro_cross.values()]

    # ---------------- A10 report only
    a10v, a10d, a10m, a10_impl = [], [], [], {}
    for b in BUDGETS:
        thr = pol_default[(b, 1)]["thresholds"]
        for k in PNS:
            e_ = val[f"eval_n{k}"].to_numpy(bool)
            mxs = float(val.loc[e_, f"score_n{k}"].max())
            a10v.append({"budget": f"{b}/120", "checked_prefix": k, "val_max_score": mxs,
                         "threshold": float(thr[k]), "ratio_max_over_threshold": mxs / float(thr[k]),
                         "evaluable": int(e_.sum()), "total": 120})
        pa = policy_alarm(abn, thr, PNS).set_index("burst")
        same = bool(np.array_equal(pa.first_alarm_n.sort_index().to_numpy(),
                                   ro[("first_k", b)].sort_index().to_numpy(), equal_nan=True))
        a10_impl[f"{b}/120"] = {"first_alarm_equals_readout": same,
                                "detected": int(pa.alarm.sum()), "of": 21,
                                "first_alarm_counts": {int(k): int((pa.first_alarm_n == k).sum()) for k in PNS},
                                "missed_ids": sorted(pa.index[~pa.alarm].astype(int).tolist()),
                                "val_alarms_readout": int(ro[("val_alarms", b)])}
        for bid, row in pa.iterrows():
            if row.alarm:
                k = int(row.first_alarm_n)
                a10d.append({"budget": f"{b}/120", "abnormal_burst": int(bid), "in_sample_3_8_18": bid in IN_SAMPLE,
                             "first_alarm_prefix": k, "score": float(row[f"score_n{k}"]),
                             "threshold": float(thr[k]), "ratio": float(row[f"score_n{k}"]) / float(thr[k])})
            else:
                rec = {"budget": f"{b}/120", "abnormal_burst": int(bid), "in_sample_3_8_18": bid in IN_SAMPLE,
                       "n_samples": int(row.n_samples)}
                ratios = []
                for k in PNS:
                    if bool(row[f"eval_n{k}"]):
                        sc_k = float(row[f"score_n{k}"])
                        rec[f"score_n{k}"], rec[f"threshold_n{k}"] = sc_k, float(thr[k])
                        rec[f"ratio_n{k}"] = sc_k / float(thr[k])
                        rec[f"na_reason_n{k}"] = ""
                        ratios.append(rec[f"ratio_n{k}"])
                    else:
                        rec[f"score_n{k}"] = rec[f"ratio_n{k}"] = np.nan
                        rec[f"threshold_n{k}"] = float(thr[k])
                        rec[f"na_reason_n{k}"] = f"undefined: burst has {int(row.n_samples)} < {k} samples"
                rec["max_ratio_over_evaluable_n"] = max(ratios) if ratios else np.nan
                rec["all_evaluable_ratios_le_1"] = all(x <= 1 for x in ratios)
                a10m.append(rec)
    detail["A10_implementation_check"] = a10_impl

    # ---------------- statuses
    status = {"A1": status_from(a1_checks), "A2": status_from(a2_checks), "A3": status_from(a3_checks),
              "A4": status_from(a4_checks), "A5": status_from(a5_checks), "A6": status_from(a6_checks),
              "A7": status_from(a7_checks), "A8": status_from(a8_checks), "A9": status_from(a9_checks),
              "A10": "REPORT ONLY"}
    counts = {s: sum(v == s for k, v in status.items() if k != "A10") for s in (PASS, MISMATCH, NV)}
    n_checks = {"A1": len(a1_checks), "A2": len(a2_checks), "A3": len(a3_checks), "A4": len(a4_checks),
                "A5": len(a5_checks), "A6": len(a6_checks), "A7": len(a7_checks), "A8": len(a8_checks),
                "A9": len(a9_checks)}
    fails = {k: int(sum(not x for x in v)) for k, v in
             zip(n_checks, [a1_checks, a2_checks, a3_checks, a4_checks, a5_checks, a6_checks, a7_checks,
                            a8_checks, a9_checks])}
    qt = R2[["policy_budget", "policy_val_alarms_achieved", "TP_of_21", "FP_of_381", "TN_of_381",
             "distinct_FP_bursts_of_127", "distinct_FP_burst_ids", "fp_sets_identical_across_folds",
             "fp_counting_note"]]

    for name, df in [("A1_threshold_reproduction", a1), ("A2_budget_union", a2), ("A3_ties", a3),
                     ("A4_one_step_lower", a4), ("A5_dominance", a5), ("A6_six_orders", a6),
                     ("A6_distinct_vectors", a6v), ("A7_undefined_abstention", a7),
                     ("A8_integer_budget", a8), ("A9_within_day_report", a9),
                     ("A10_validation_margin", a10v), ("A10_abnormal_detected", a10d),
                     ("A10_abnormal_missed", a10m)]:
        write_csv(pd.DataFrame(df), out / f"{name}.csv")
    write_csv(qt, out / "quoted_test_fp.csv")
    with open(out / "audit_status.json", "w") as f:
        json.dump({"card_sha256": want, "status": status, "counts_A1_A9": counts,
                   "checks_per_item": n_checks, "failed_checks_per_item": fails, "detail": detail},
                  f, indent=2, sort_keys=True, default=str)

    ok1, _, got1 = card_hash_ok()
    meta = {"started_kst": started, "finished_kst": datetime.now(KST).isoformat(timespec="seconds"),
            "wall_seconds": round(time.perf_counter() - t0, 2),
            "card_sha256_expected": want, "card_sha256_before": got0, "card_sha256_after": got1,
            "card_hash_ok_before_after": [ok0, ok1],
            "module_sha256": sha256_file(Path(__file__)), "python": sys.version.split()[0],
            "numpy": np.__version__, "pandas": pd.__version__, "platform": platform.platform(),
            "argv": sys.argv}
    with open(out / "run_meta.json", "w") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
    print(json.dumps({"status": status, "counts": counts, "failed_checks": fails}, indent=1))
    if not ok1:
        raise SystemExit("card hash changed during run")


def compare(d1: Path, d2: Path) -> None:
    excluded = {"run_meta.json"}
    f1 = sorted(p.name for p in d1.iterdir() if p.name not in excluded)
    f2 = sorted(p.name for p in d2.iterdir() if p.name not in excluded)
    rows = []
    for name in sorted(set(f1) | set(f2)):
        h1 = sha256_file(d1 / name) if name in f1 else None
        h2 = sha256_file(d2 / name) if name in f2 else None
        rows.append({"file": name, "sha256_run1": h1, "sha256_run2": h2, "identical": h1 == h2 and h1 is not None})
    res = {"compared_files": len(rows), "identical": sum(r["identical"] for r in rows),
           "excluded_from_comparison": sorted(excluded) + ["(run_meta.json: timestamps, wall-clock, argv)"],
           "files": rows}
    out = d1.parent / "determinism.json"
    with open(out, "w") as f:
        json.dump(res, f, indent=2, sort_keys=True)
    print(f"{res['identical']}/{res['compared_files']} files byte-identical -> {out}")


def independent(run_dir: Path) -> None:
    """Implementation verification added after run1 (not a card criterion).

    Recomputes the key numbers WITHOUT the kamp pipeline: own canonicalization, duplicate
    drop, burst split, prefix features, Mahalanobis (pinv), shared-q start + N->2 descent,
    sequential policy. Same restricted normal reader (rows 0-15,629 only). Compares with the
    audit outputs in `run_dir`: integer counts / id sets exactly, scores and thresholds with
    rtol 1e-9 (different summation order may move the last bits).
    """
    q_cur = 1e7 / 2 ** 23
    sig = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"]

    def bursts(df: pd.DataFrame) -> list[np.ndarray]:
        x = df[["TimeStamp"] + sig].copy()
        x[sig[0]] = np.round(x[sig[0]].to_numpy(), 4)
        x[sig[1]] = np.round(x[sig[1]].to_numpy(), 4)
        x[sig[2]] = np.round(x[sig[2]].to_numpy() / q_cur) * q_cur
        x = x[~x.duplicated(keep="first")].reset_index(drop=True)
        t = pd.to_datetime(x.TimeStamp)
        sec = (t - t.iloc[0]).dt.total_seconds().to_numpy()
        bid = np.cumsum(np.r_[0.0, np.diff(sec)] > 0.2)
        arr = x[sig].to_numpy(float)
        return [arr[bid == i] for i in range(bid.max() + 1)]

    def feat(b: np.ndarray, n: int):
        if len(b) < n:
            return None
        p = b[:n]
        return np.concatenate([[c.mean(), c.std(ddof=1), c.min(), c.max(), np.abs(np.diff(c)).mean()]
                               for c in p.T])

    raw, _ = read_normal_rows(RAW_ROWS)
    nb = bursts(raw)
    ab = bursts(pd.read_csv(RAW / "outlier_data.csv"))
    assert len(nb) == NORMAL_MAX_ID + 1 and len(ab) == 21

    def score(fit_ids, ids, which):
        src = nb if which == "n" else ab
        out = {}
        for n in PNS:
            X = np.array([feat(nb[i], n) for i in fit_ids if feat(nb[i], n) is not None])
            mu, sd = X.mean(0), X.std(0, ddof=1)
            Z = (X - mu) / sd
            c = Z.mean(0)
            Zc = Z - c
            P = np.linalg.pinv(Zc.T @ Zc / (len(Z) - 1), rcond=1e-10, hermitian=True)
            s = np.full(len(ids), np.nan)
            for j, i in enumerate(ids):
                f = feat(src[i], n)
                if f is not None:
                    z = (f - mu) / sd - c
                    s[j] = z @ P @ z
            out[n] = s
        return out

    def alarms(S, thr):
        hit = np.zeros(len(S[PNS[0]]), dtype=bool)
        first = np.full(len(hit), np.nan)
        for n in PNS:
            h = ~np.isnan(S[n]) & (np.nan_to_num(S[n], nan=-np.inf) > thr[n])
            first[h & ~hit] = n
            hit |= h
        return hit, first

    def fit_thr(S, budget):
        qs = {1.0}
        for n in PNS:
            m = int((~np.isnan(S[n])).sum())
            qs.update(k / m for k in range(m + 1))
        best = None
        for q in sorted(qs, reverse=True):
            thr = {n: float(np.quantile(S[n][~np.isnan(S[n])], q, method="higher")) for n in PNS}
            if alarms(S, thr)[0].sum() <= budget:
                best = thr
            else:
                break
        thr = dict(best)
        for n in reversed(PNS):
            grid = np.sort(np.unique(S[n][~np.isnan(S[n])]))[::-1]
            while True:
                below = grid[grid < thr[n]]
                if below.size == 0:
                    break
                trial = {**thr, n: float(below[0])}
                if alarms(S, trial)[0].sum() <= budget:
                    thr = trial
                else:
                    break
        return thr

    res, checks = {}, []
    a1 = pd.read_csv(run_dir / "A1_threshold_reproduction.csv")
    a9 = pd.read_csv(run_dir / "A9_within_day_report.csv")
    det = pd.read_csv(run_dir / "A10_abnormal_detected.csv")
    sc = pd.read_csv(run_dir / "scores_frozen_protocol.csv")
    fit = list(range(TRAIN[0], TRAIN[1] + 1))
    val_ids = list(range(VAL[0], VAL[1] + 1))
    Sv = score(fit, val_ids, "n")
    Sa = score(fit, list(range(21)), "a")
    # scores vs audit
    for which, S, ids in (("normal", Sv, val_ids), ("abnormal", Sa, list(range(21)))):
        ref = sc[sc.recording == which].set_index("burst").loc[ids]
        for n in PNS:
            r = ref[f"score_n{n}"].to_numpy(float)
            same_nan = bool((np.isnan(r) == np.isnan(S[n])).all())
            ok = same_nan and bool(np.allclose(S[n][~np.isnan(r)], r[~np.isnan(r)], rtol=1e-9, atol=0))
            res[f"scores_{which}_n{n}_rtol1e-9"] = ok
            checks.append(ok)
    for b in BUDGETS:
        thr = fit_thr(Sv, b)
        ref = a1[(a1.budget == f"{b}/120") & (a1.fold == 1)].set_index("checked_prefix")
        ok_t = all(np.isclose(thr[n], ref.loc[n, "threshold_raw"], rtol=1e-9, atol=0) for n in PNS)
        hv, _ = alarms(Sv, thr)
        ha, fa = alarms(Sa, thr)
        fk = {n: int((fa == n).sum()) for n in PNS}
        missed = [i for i in range(21) if not ha[i]]
        ref_det = det[det.budget == f"{b}/120"]
        ok_first = sorted(zip(ref_det.abnormal_burst, ref_det.first_alarm_prefix)) == \
            sorted((i, int(fa[i])) for i in range(21) if ha[i])
        res[f"{b}/120"] = {"thresholds": {str(n): thr[n] for n in PNS}, "thresholds_match_rtol1e-9": bool(ok_t),
                           "val_alarms": int(hv.sum()), "abnormal_detected": int(ha.sum()),
                           "first_alarm_counts": fk, "missed": missed, "first_alarm_by_burst_match": ok_first}
        checks += [bool(ok_t), int(hv.sum()) == b, int(ha.sum()) == 18, fk == {2: 12, 3: 4, 4: 2},
                   missed == [3, 8, 18], ok_first]
    for short, name in DIRS.items():
        spec = WITHIN_DAY[name]
        tids = list(range(spec["thr"][0], spec["thr"][1] + 1))
        rids = list(range(spec["report"][0], spec["report"][1] + 1))
        St = score(list(range(spec["fit"][0], spec["fit"][1] + 1)), tids, "n")
        Sr = score(list(range(spec["fit"][0], spec["fit"][1] + 1)), rids, "n")
        for b in BUDGETS:
            cap = int(np.floor(b / 120 * len(tids)))
            thr = fit_thr(St, cap)
            hr, _ = alarms(Sr, thr)
            ref = a9[(a9.direction == short) & (a9.nominal_budget == f"{b}/120")].iloc[0]
            ids_alarm = [rids[i] for i in np.flatnonzero(hr)]
            ok = (int(hr.sum()) == int(ref.report_alarms) and str(ids_alarm) == ref.report_alarm_ids
                  and int(alarms(St, thr)[0].sum()) <= cap)
            res[f"within_day_{short}_{b}/120"] = {"report_alarms": f"{int(hr.sum())}/{len(rids)}",
                                                  "threshold_block_alarms": f"{int(alarms(St, thr)[0].sum())}/{len(tids)}",
                                                  "cap": cap, "match_audit": ok}
            checks.append(ok)
    res["all_checks_pass"] = bool(all(checks))
    res["n_checks"] = len(checks)
    res["method"] = ("own canonicalization/dedup/burst split/features/Mahalanobis(pinv)/shared-q+N->2 "
                     "descent/policy; no kamp pipeline function used except the restricted byte reader")
    out = run_dir.parent / "independent_recomputation.json"
    with open(out, "w") as f:
        json.dump(res, f, indent=2, sort_keys=True, default=str)
    print(f"independent recomputation: {sum(checks)}/{len(checks)} checks pass -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--compare", nargs=2, type=Path)
    ap.add_argument("--independent", type=Path)
    a = ap.parse_args()
    if a.independent:
        independent(ROOT / a.independent if not a.independent.is_absolute() else a.independent)
    elif a.compare:
        compare(*[ROOT / p if not p.is_absolute() else p for p in a.compare])
    elif a.out:
        run(ROOT / a.out if not a.out.is_absolute() else a.out)
    else:
        ap.error("--out or --compare required")


if __name__ == "__main__":
    main()
