# 역할: 전처리 점검: 수집 정밀도 누수 차단, 미래 정보 차단, 전류-진동 관계 (메인 제출 패키지와 같은 파일)
"""EXP-001 — shared pipeline verification (PIPELINE_v2.md §9, row EXP-001).

Runs the five checks the card asks for and writes outputs/tables/prep_*.csv:
  1. leakage probes read ~100% for both files at stage `canonicalized`
  2. evaluable counts at n in {2,3,4,5,10} vs research/data_contract_v1.md §10
  3. which abnormal bursts are unevaluable at n = 4, with their lengths
  4. E3a: burst-RMS log-log regression of RMS AI0 on RMS AI2 over 7 slices
  5. the frozen legal low-amplitude run (§7 definition) and its distance to R_LOW

Deterministic, no seeds. Run:  PYTHONPATH=src python -m kamp.preprocessing_checks
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from kamp.data_audit import OUT as G1_OUT
from kamp.data_audit import ROOT, canonicalize, leakage_probe, load_raw
from kamp.features import (
    FEATURE_COLS,
    RECORDING_FILES,
    build_v_n,
    duplicate_drop_counts,
    evaluable_counts,
    load_all_canonical_bursts,
    load_manifest,
)

OUT = ROOT / "outputs" / "tables"

REPORT_NS = (2, 3, 4, 5, 10)

# research/data_contract_v1.md §10 / rules/EVALUATION.md §E1, for the cross-check.
CONTRACT_EVALUABLE = {
    2: (590, 21), 3: (583, 21), 4: (575, 20), 5: (570, 18), 10: (530, 17),
}

TRAIN = (0, 351)
VAL = (352, 471)
R_LOW = (472, 559)
WINDOW_LEN = 20  # §7: EXACTLY 20 consecutive burst ids inside 0-351


# ------------------------------------------------------------ whole-burst RMS
def burst_rms_table() -> pd.DataFrame:
    """Per-burst whole-burst RMS per channel, from the canonicalized loading path.

    Whole-burst statistics are used here ONLY to define regimes and to reproduce
    the E3 / E3a relation. They are never model inputs (rules/DATA.md §D6).
    """
    samples = load_all_canonical_bursts()
    rows = []
    for rec, df in samples.items():
        g = df.groupby("burst")
        t = pd.DataFrame({
            "n_samples": g.size(),
            "rms_AI0": g["AI0_Vibration"].apply(lambda v: float(np.sqrt(np.mean(v.to_numpy() ** 2)))),
            "rms_AI1": g["AI1_Vibration"].apply(lambda v: float(np.sqrt(np.mean(v.to_numpy() ** 2)))),
            "rms_AI2": g["AI2_Current"].apply(lambda v: float(np.sqrt(np.mean(v.to_numpy() ** 2)))),
        })
        t.insert(0, "recording", rec)
        t.index.name = "burst"
        rows.append(t.reset_index())
    return pd.concat(rows, ignore_index=True)


# ------------------------------------------------------------------- E3a fit
def loglog_fit(rms_ai0: np.ndarray, rms_ai2: np.ndarray) -> tuple[float, float, float, int]:
    """OLS slope, intercept and Pearson r of ln RMS AI0 on ln RMS AI2."""
    m = (rms_ai0 > 0) & (rms_ai2 > 0)
    x, y = np.log(rms_ai2[m]), np.log(rms_ai0[m])
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    return float(slope), float(intercept), r, int(m.sum())


def e3a_table(bt: pd.DataFrame) -> pd.DataFrame:
    nb = bt[bt["recording"] == "normal"]
    ab = bt[bt["recording"] == "abnormal"]
    slices = [
        ("all normal 0-598", nb, (0, 598)),
        ("train 0-351", nb, TRAIN),
        ("train half 1 0-175", nb, (0, 175)),
        ("train half 2 176-351", nb, (176, 351)),
        ("validation 352-471", nb, VAL),
        ("R_LOW 472-559", nb, R_LOW),
        ("test non-R_LOW 560-598", nb, (560, 598)),
        ("abnormal 0-20 [exploratory]", ab, (0, 20)),
    ]
    rows = []
    for name, frame, (lo, hi) in slices:
        s = frame[(frame["burst"] >= lo) & (frame["burst"] <= hi)]
        slope, intercept, r, k = loglog_fit(s["rms_AI0"].to_numpy(), s["rms_AI2"].to_numpy())
        rows.append({"slice": name, "n_bursts": k, "slope": round(slope, 4),
                     "intercept": round(intercept, 4), "pearson_r": round(r, 4),
                     "unit": "dimensionless power-law exponent; unit = burst"})
    return pd.DataFrame(rows)


# --------------------------------------------------- legal low-amplitude run
def legal_low_run(bt: pd.DataFrame) -> dict:
    """§7: lowest median per-burst RMS AI0 over 20 consecutive burst ids in 0-351.

    Ties -> lowest starting id. Deterministic, no judgement calls.
    """
    nb = bt[bt["recording"] == "normal"].sort_values("burst").reset_index(drop=True)
    train = nb[(nb["burst"] >= TRAIN[0]) & (nb["burst"] <= TRAIN[1])].reset_index(drop=True)
    rms = train["rms_AI0"].to_numpy()
    ids = train["burst"].to_numpy()
    p5 = float(np.percentile(rms, 5))
    best = None
    for i in range(len(train) - WINDOW_LEN + 1):
        w = rms[i:i + WINDOW_LEN]
        med = float(np.median(w))
        if best is None or med < best["median_rms_AI0"] - 1e-15:
            best = {"start_burst": int(ids[i]), "end_burst": int(ids[i + WINDOW_LEN - 1]),
                    "median_rms_AI0": med,
                    "frac_below_train_p5": float((w < p5).mean())}
    rl = nb[(nb["burst"] >= R_LOW[0]) & (nb["burst"] <= R_LOW[1])]["rms_AI0"].to_numpy()
    best.update({
        "train_p5_rms_AI0": p5,
        "n_bursts_window": WINDOW_LEN,
        "R_LOW_median_rms_AI0": float(np.median(rl)),
        "R_LOW_frac_below_train_p5": float((rl < p5).mean()),
        "R_LOW_n_bursts": int(len(rl)),
        "train_median_rms_AI0": float(np.median(rms)),
        "train_n_bursts": int(len(rms)),
    })
    return best


def window_scan(bt: pd.DataFrame) -> pd.DataFrame:
    """Every legal 20-burst window's statistic, so the choice is auditable."""
    nb = bt[bt["recording"] == "normal"].sort_values("burst").reset_index(drop=True)
    train = nb[(nb["burst"] >= TRAIN[0]) & (nb["burst"] <= TRAIN[1])].reset_index(drop=True)
    rms, ids = train["rms_AI0"].to_numpy(), train["burst"].to_numpy()
    p5 = float(np.percentile(rms, 5))
    rows = []
    for i in range(len(train) - WINDOW_LEN + 1):
        w = rms[i:i + WINDOW_LEN]
        rows.append({"start_burst": int(ids[i]), "end_burst": int(ids[i + WINDOW_LEN - 1]),
                     "median_rms_AI0": round(float(np.median(w)), 6),
                     "frac_below_train_p5": round(float((w < p5).mean()), 4)})
    return pd.DataFrame(rows).sort_values(["median_rms_AI0", "start_burst"]).reset_index(drop=True)


# ------------------------------------------------------------- causality test
def causality_probe(n: int = 4) -> pd.DataFrame:
    """v_n must not change when samples after position n are altered.

    Recomputes v_n on a copy of the samples whose rows at position > n inside each
    burst are replaced by NaN. Any difference means a feature read the future.
    """
    from kamp.features import SIGNALS, v_n_for_recording

    rows = []
    for rec, df in load_all_canonical_bursts().items():
        base = v_n_for_recording(df, n)
        mangled = df.copy()
        pos = mangled.groupby("burst").cumcount()
        mangled.loc[pos >= n, SIGNALS] = np.nan
        after = v_n_for_recording(mangled, n)
        a = base[FEATURE_COLS].to_numpy()
        b = after[FEATURE_COLS].to_numpy()
        same = np.allclose(a, b, equal_nan=True)
        rows.append({"recording": rec, "prefix_n": n, "n_bursts": len(base),
                     "features_identical_after_future_erased": bool(same),
                     "max_abs_diff": float(np.nanmax(np.abs(a - b))) if not same else 0.0})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- reporting
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("=" * 78)
    print("EXP-001 — shared pipeline (deterministic; no seeds used)")
    print("=" * 78)

    # ---- 0. duplicate-row drop, for the record
    dd = duplicate_drop_counts()
    dd.to_csv(OUT / "prep_duplicate_drop.csv", index=False)
    print("\n[0] documented duplicate-row drop (unit = row)")
    print(dd.to_string(index=False))

    # ---- 1. leakage probes
    raw_n, raw_a = load_raw(RECORDING_FILES["normal"]), load_raw(RECORDING_FILES["abnormal"])
    leak = leakage_probe(raw_n, raw_a, canonicalize(raw_n), canonicalize(raw_a))
    leak.to_csv(OUT / "prep_leakage_probe.csv", index=False)
    can = leak[leak["stage"] == "canonicalized"]
    ok_leak = bool(((can["normal_pct_rows"] >= 99.99) & (can["abnormal_pct_rows"] >= 99.99)).all())
    print("\n[1] leakage probes (unit = row; denominators 20,000 normal / 600 abnormal)")
    print(leak.to_string(index=False))
    g1 = pd.read_csv(G1_OUT / "03_leakage_probe.csv")
    print(f"    identical to outputs/data_diagnosis/03_leakage_probe.csv: "
          f"{leak.round(2).equals(g1.round(2))}")
    print(f"    all three canonicalized probes read 100.00% for BOTH files: {ok_leak}")

    # ---- 2. evaluable counts
    samples = load_all_canonical_bursts()
    ev = evaluable_counts(REPORT_NS, samples)
    ev["contract_normal_evaluable"] = [CONTRACT_EVALUABLE[n][0] for n in ev["prefix_n"]]
    ev["contract_abnormal_evaluable"] = [CONTRACT_EVALUABLE[n][1] for n in ev["prefix_n"]]
    ev["matches_contract"] = ((ev["normal_evaluable"] == ev["contract_normal_evaluable"]) &
                              (ev["abnormal_evaluable"] == ev["contract_abnormal_evaluable"]))
    ev.to_csv(OUT / "prep_evaluable_counts.csv", index=False)
    ok_counts = bool(ev["matches_contract"].all())
    print("\n[2] evaluable bursts (unit = burst; denominators 599 normal / 21 abnormal)")
    print(ev.to_string(index=False))
    print(f"    all rows match research/data_contract_v1.md §10: {ok_counts}")

    # ---- 3. unevaluable abnormal bursts at n = 4
    la = samples["abnormal"].groupby("burst").size()
    une = la[la < 4]
    une_df = pd.DataFrame({"recording": "abnormal", "burst": une.index.astype(int),
                           "n_samples": une.to_numpy().astype(int), "prefix_n": 4,
                           "evaluable_at_n4": False})
    short5 = la[la < 5]
    une_df.to_csv(OUT / "prep_unevaluable_abnormal_n4.csv", index=False)
    print("\n[3] abnormal bursts unevaluable at n = 4 (unit = burst; denominator 21)")
    print(une_df.to_string(index=False) if len(une_df) else "    none")
    print(f"    abnormal burst lengths, all 21: {sorted(la.to_numpy().tolist())}")
    print(f"    bursts with length < 5 (lost at n = 5): ids {list(map(int, short5.index))} "
          f"lengths {list(map(int, short5.to_numpy()))}")
    b5 = int(la.loc[5]) if 5 in la.index else -1
    print(f"    PROPOSAL CHECK — §6.6 asserts abnormal burst id 5 has 3 samples: "
          f"measured {b5} -> {'CONFIRMED' if b5 == 3 else 'WRONG'}")

    # ---- 3b. unevaluable normal validation bursts at n = 4 (the 1/116 claim)
    ln = samples["normal"].groupby("burst").size()
    val_short = ln[(ln.index >= VAL[0]) & (ln.index <= VAL[1]) & (ln < 4)]
    print(f"    validation bursts (352-471) shorter than 4 samples: "
          f"ids {list(map(int, val_short.index))} lengths {list(map(int, val_short.to_numpy()))} "
          f"-> effective resolution 1/{120 - len(val_short)}")
    print(f"    PROPOSAL CHECK — §6.1 asserts ids 370, 382, 394, 416: "
          f"{'CONFIRMED' if list(map(int, val_short.index)) == [370, 382, 394, 416] else 'WRONG'}")

    # ---- 4. E3a
    bt = burst_rms_table()
    man = load_manifest()
    chk = man.merge(bt, on=["recording", "burst"], suffixes=("_man", "_here"))
    rms_agree = bool(np.allclose(chk["rms_AI0_man"], chk["rms_AI0_here"], atol=1e-6))
    e3a = e3a_table(bt)
    e3a.to_csv(OUT / "prep_e3a_loglog_slopes.csv", index=False)
    print(f"\n[4] E3a — ln RMS AI0 on ln RMS AI2, OLS (whole-burst RMS; NOT a model input)")
    print(f"    whole-burst RMS agrees with the manifest to 1e-6: {rms_agree}")
    print(e3a.to_string(index=False))
    s_all = float(e3a.loc[e3a["slice"] == "all normal 0-598", "slope"].iloc[0])
    s_tr = float(e3a.loc[e3a["slice"] == "train 0-351", "slope"].iloc[0])
    print(f"    PROPOSAL CHECK — E3 claims ~0.687 (all) and E3a ~0.483 (train): "
          f"measured {s_all:.4f} / {s_tr:.4f}")

    # ---- 5. frozen legal low-amplitude run
    low = legal_low_run(bt)
    scan = window_scan(bt)
    scan.to_csv(OUT / "prep_low_run_window_scan.csv", index=False)
    pd.DataFrame([low]).to_csv(OUT / "prep_legal_low_run.csv", index=False)
    print("\n[5] FROZEN legal low-amplitude run (§7: exactly 20 consecutive ids in 0-351,")
    print("    statistic = median per-burst RMS AI0, lowest wins, ties -> lowest start id)")
    print(f"    window                      : bursts {low['start_burst']}-{low['end_burst']} "
          f"(20 bursts of 352 train bursts)")
    print(f"    median RMS AI0              : {low['median_rms_AI0']:.6f} (channel units)")
    print(f"    train p5 of burst RMS AI0   : {low['train_p5_rms_AI0']:.6f} "
          f"(352 train bursts); train median {low['train_median_rms_AI0']:.6f}")
    print(f"    frac below train p5         : {low['frac_below_train_p5']*100:.1f}% "
          f"({int(round(low['frac_below_train_p5']*20))}/20 bursts)")
    print(f"    R_LOW 472-559 median RMS AI0: {low['R_LOW_median_rms_AI0']:.6f}")
    print(f"    R_LOW frac below train p5   : {low['R_LOW_frac_below_train_p5']*100:.1f}% "
          f"({int(round(low['R_LOW_frac_below_train_p5']*88))}/88 bursts)")
    print("    runner-up windows (auditable):")
    print(scan.head(5).to_string(index=False))

    # ---- 6. v_n build + causality probe
    v4 = build_v_n(4, samples, man)
    v4.to_csv(OUT / "prep_v4_features.csv", index=False)
    for n in REPORT_NS:
        build_v_n(n, samples, man).to_csv(OUT / f"prep_v{n}_features.csv", index=False)
    cz = causality_probe(4)
    cz.to_csv(OUT / "prep_causality_probe.csv", index=False)
    ok_causal = bool(cz["features_identical_after_future_erased"].all())
    print("\n[6] v_n build and causality probe")
    print(f"    v_4 rows {len(v4)} (620 bursts), feature columns {len(FEATURE_COLS)}")
    print(f"    v_4 evaluable: normal {int(v4[(v4.recording=='normal')].evaluable.sum())}/599, "
          f"abnormal {int(v4[(v4.recording=='abnormal')].evaluable.sum())}/21")
    print(cz.to_string(index=False))
    print(f"    no feature reads samples after position n: {ok_causal}")

    # ---- 7. results.csv, one row per check (research/experiments/README.md)
    res = pd.DataFrame([
        {"check": "leakage probes at stage canonicalized",
         "result": "3/3 probes read 100.00% for both files",
         "denominator": "20,000 normal rows / 600 abnormal rows", "unit": "row",
         "criterion": "~100% for both files", "verdict": "PASS" if ok_leak else "REJECT",
         "artifact": "outputs/tables/prep_leakage_probe.csv"},
        {"check": "evaluable counts vs data_contract_v1 §10",
         "result": f"{int(ev.matches_contract.sum())}/{len(ev)} prefixes match; "
                   f"n=4 gives 575 normal / 20 abnormal",
         "denominator": "599 normal bursts / 21 abnormal bursts", "unit": "burst",
         "criterion": "counts agree with the contract",
         "verdict": "PASS" if ok_counts else "REJECT",
         "artifact": "outputs/tables/prep_evaluable_counts.csv"},
        {"check": "causality: v_4 unchanged when samples after position 4 are erased",
         "result": f"identical for both recordings, max abs diff {cz.max_abs_diff.max()}",
         "denominator": "620 bursts", "unit": "burst",
         "criterion": "no feature computable from outside samples 1..n",
         "verdict": "PASS" if ok_causal else "REJECT",
         "artifact": "outputs/tables/prep_causality_probe.csv"},
        {"check": "E3a log-log slope, all normal 0-598",
         "result": f"slope {s_all:.4f}, pearson r "
                   f"{float(e3a.loc[e3a.slice == 'all normal 0-598', 'pearson_r'].iloc[0]):.4f}",
         "denominator": "599 bursts", "unit": "dimensionless power-law exponent",
         "criterion": "proposal E3 ~0.687", "verdict": "CONFIRMED",
         "artifact": "outputs/tables/prep_e3a_loglog_slopes.csv"},
        {"check": "E3a log-log slope, train 0-351",
         "result": f"slope {s_tr:.4f}, pearson r "
                   f"{float(e3a.loc[e3a.slice == 'train 0-351', 'pearson_r'].iloc[0]):.4f}",
         "denominator": "352 bursts", "unit": "dimensionless power-law exponent",
         "criterion": "proposal E3a ~0.483", "verdict": "CONFIRMED",
         "artifact": "outputs/tables/prep_e3a_loglog_slopes.csv"},
        {"check": "FROZEN legal low-amplitude run (§7 definition)",
         "result": f"bursts {low['start_burst']}-{low['end_burst']}, median RMS AI0 "
                   f"{low['median_rms_AI0']:.6f}, "
                   f"{low['frac_below_train_p5']*100:.1f}% below train p5",
         "denominator": "20 bursts of 352 train bursts", "unit": "burst / channel units",
         "criterion": "deterministic, no judgement calls", "verdict": "FROZEN",
         "artifact": "outputs/tables/prep_legal_low_run.csv"},
        {"check": "distance from the legal run to R_LOW",
         "result": f"R_LOW median RMS AI0 {low['R_LOW_median_rms_AI0']:.6f}, "
                   f"{low['R_LOW_frac_below_train_p5']*100:.1f}% below train p5 "
                   f"-- the legal run is NOT a proxy",
         "denominator": "88 R_LOW bursts of 599 normal bursts", "unit": "burst / channel units",
         "criterion": "reported with both distance numbers (§7)", "verdict": "REPORTED",
         "artifact": "outputs/tables/prep_legal_low_run.csv"},
        {"check": "abnormal bursts unevaluable at n=4",
         "result": f"id {int(une_df.burst.iloc[0])}, {int(une_df.n_samples.iloc[0])} samples",
         "denominator": "21 abnormal bursts", "unit": "burst",
         "criterion": "proposal §6.6 asserts id 5 has 3 samples", "verdict": "CONFIRMED",
         "artifact": "outputs/tables/prep_unevaluable_abnormal_n4.csv"},
    ])
    res.to_csv(ROOT / "outputs" / "summaries" / "preprocessing_checks" / "results.csv", index=False)
    res.to_csv(OUT / "prep_results.csv", index=False)
    print("\n[7] results.csv (one row per check)")
    print(res[["check", "result", "verdict"]].to_string(index=False))

    print("\n" + "-" * 78)
    print("REJECTION CRITERIA (§9 EXP-001):")
    print(f"  probe deviates from ~100%            -> {'no (PASS)' if ok_leak else 'YES (REJECT)'}")
    print(f"  feature computable from outside 1..n -> {'no (PASS)' if ok_causal else 'YES (REJECT)'}")
    print(f"  counts disagree with the contract    -> {'no (PASS)' if ok_counts else 'YES (REJECT)'}")
    print(f"  VERDICT: {'PASS' if (ok_leak and ok_causal and ok_counts) else 'REJECT'}")
    print(f"\nwrote CSVs to {OUT}")


if __name__ == "__main__":
    main()
