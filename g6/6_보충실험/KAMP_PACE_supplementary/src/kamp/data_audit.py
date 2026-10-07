# 역할: 원자료 읽기, 정밀도 통일, 중복 제거, 사이클(버스트) 분할, 데이터 진단, 학습/검증/테스트 분할표 (메인 제출 패키지와 같은 파일)
"""G1 data audit and split manifest for KAMP 2026.

Reproduces every number in research/data_contract_v1.md and writes:
  outputs/data_diagnosis/*.csv            audit tables
  data/processed/burst_split_manifest.csv

Run:  python -m kamp.data_audit          (from src/)
  or: python src/kamp/data_audit.py      (from repo root)

Reads data/raw/ read-only. Never writes into data/raw/.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs" / "data_diagnosis"
PROC = ROOT / "data" / "processed"

# ---------------------------------------------------------------- constants
# Recorded in data/raw/README.md (harness v1).
EXPECTED_SHA256 = {
    "press_data_normal.csv": "f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7",
    "outlier_data.csv": "9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e",
}

SIGNALS = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"]

# Current-channel ADC grid found in outlier_data.csv: 1e7 / 2**23.
CURRENT_QUANTUM = 1e7 / 2**23  # 1.1920928955078125
# Canonical grids applied to BOTH files (see contract §7, leakage L1/L2).
VIB_DECIMALS = 4

GAP_RULE_S = 0.2  # chosen; see contract §4

# Normal-recording split boundaries (burst ids, inclusive), decided at G1.
NORMAL_TRAIN = (0, 351)
NORMAL_VAL = (352, 471)
NORMAL_TEST = (472, 598)

# Low-amplitude operating regime (burst ids, inclusive), found in §9.
REGIME_LOW = (472, 559)

# Per-burst load proxy: cut at the trough of the bimodal burst-RMS-current
# histogram (dense mode 81-94, broad shoulder 100-190). Proxy, not observed load.
LOAD_CUT_RMS_AI2 = 96.0

# Sensitivity split B ("regime seen in validation"), pre-registered at G1.
SENS_B_TRAIN = (0, 399)
SENS_B_VAL = (400, 519)
SENS_B_TEST = (520, 598)

# Abnormal rotation blocks (burst ids, inclusive).
ABN_BLOCKS = {"A": (0, 6), "B": (7, 13), "C": (14, 20)}


# ---------------------------------------------------------------- integrity
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_integrity() -> pd.DataFrame:
    rows = []
    for name, expected in EXPECTED_SHA256.items():
        p = RAW / name
        if not p.exists():
            raise SystemExit(f"STOP: {p} missing.")
        size = p.stat().st_size
        if size == 0:
            raise SystemExit(f"STOP: {p} is a 0-byte placeholder; place the real file.")
        got = sha256(p)
        if got != expected:
            raise SystemExit(f"STOP: sha256 mismatch for {name}\n  expected {expected}\n  got      {got}")
        rows.append({"file": name, "size_bytes": size, "sha256": got, "matches_readme": True})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- loading
def load_raw(name: str) -> pd.DataFrame:
    """Raw load, no value changes. Adds parsed timestamp only."""
    df = pd.read_csv(RAW / name)
    df = df.rename(columns={df.columns[0]: "row_index"})
    df["ts"] = pd.to_datetime(df["TimeStamp"])
    return df


def canonicalize(df: pd.DataFrame) -> pd.DataFrame:
    """Remove the per-file numeric-precision fingerprint (leakage L1/L2).

    Both files are snapped to the SAME grids: vibration to 1e-4, current to the
    coarser of the two ADC grids (CURRENT_QUANTUM, taken from outlier_data.csv).
    Cost is < 0.5% of one channel standard deviation in both files.
    Must be applied to every file identically, before any feature is computed.
    """
    out = df.copy()
    out["AI0_Vibration"] = np.round(df["AI0_Vibration"].to_numpy(), VIB_DECIMALS)
    out["AI1_Vibration"] = np.round(df["AI1_Vibration"].to_numpy(), VIB_DECIMALS)
    out["AI2_Current"] = np.round(df["AI2_Current"].to_numpy() / CURRENT_QUANTUM) * CURRENT_QUANTUM
    return out


def drop_exact_duplicate_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop rows that repeat the previous row's timestamp AND all three signals."""
    dup = df.duplicated(subset=["TimeStamp"] + SIGNALS, keep="first")
    return df.loc[~dup].reset_index(drop=True), df.loc[dup]


def assign_bursts(df: pd.DataFrame, gap_s: float = GAP_RULE_S) -> pd.DataFrame:
    out = df.copy()
    dt = out["ts"].diff().dt.total_seconds().fillna(0.0).to_numpy()
    out["burst"] = np.cumsum(dt > gap_s)
    out["t_min"] = (out["ts"] - out["ts"].iloc[0]).dt.total_seconds() / 60.0
    return out


# ---------------------------------------------------------------- tables
def inventory(name: str, raw: pd.DataFrame) -> dict:
    ts = raw["ts"]
    dt = ts.diff().dt.total_seconds().dropna().to_numpy()
    d = {
        "file": name,
        "n_rows": len(raw),
        "n_cols": raw.shape[1] - 1,  # minus the parsed ts helper
        "n_missing_cells": int(raw.isna().sum().sum()),
        "row_index_is_0_to_n": bool((raw["row_index"].to_numpy() == np.arange(len(raw))).all()),
        "ts_min": str(ts.min()),
        "ts_max": str(ts.max()),
        "span_s": float((ts.max() - ts.min()).total_seconds()),
        "ts_monotonic_nondecreasing": bool(ts.is_monotonic_increasing),
        "n_negative_dt": int((dt < 0).sum()),
        "n_zero_dt": int((dt == 0).sum()),
        "n_dup_timestamps": int(ts.duplicated().sum()),
        "n_dup_full_rows_excl_index": int(raw[["TimeStamp"] + SIGNALS + ["Equipment_state"]].duplicated().sum()),
        "equipment_state_values": json.dumps({int(k): int(v) for k, v in raw["Equipment_state"].value_counts().items()}),
        "n_nonfinite_signals": int((~np.isfinite(raw[SIGNALS].to_numpy())).sum()),
    }
    for c in SIGNALS:
        v = raw[c].to_numpy()
        d[f"{c}__min"] = float(v.min())
        d[f"{c}__max"] = float(v.max())
        d[f"{c}__mean"] = float(v.mean())
        d[f"{c}__std"] = float(v.std(ddof=1))
        d[f"{c}__n_unique"] = int(len(np.unique(v)))
    return d


def gap_table(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, df in frames.items():
        dt = df["ts"].diff().dt.total_seconds().dropna().to_numpy()
        for g in [0.12, 0.15, 0.2, 0.3, 0.5, 1.0, 1.5, 1.6, 1.7, 2.0]:
            rows.append({"file": name, "gap_threshold_s": g,
                         "n_breaks": int((dt > g).sum()), "n_bursts": int((dt > g).sum()) + 1})
        rows.append({"file": name, "gap_threshold_s": "max_within_burst_dt",
                     "n_breaks": "", "n_bursts": float(dt[dt <= 1.0].max())})
        rows.append({"file": name, "gap_threshold_s": "min_between_burst_dt",
                     "n_breaks": "", "n_bursts": float(dt[dt > 1.0].min())})
    return pd.DataFrame(rows)


def burst_table(df: pd.DataFrame, recording: str) -> pd.DataFrame:
    g = df.groupby("burst")
    t = pd.DataFrame({
        "n_samples": g.size(),
        "t_start_min": g["t_min"].min(),
        "t_end_min": g["t_min"].max(),
        "start_ts": g["ts"].min(),
        "end_ts": g["ts"].max(),
        "rms_AI0": g["AI0_Vibration"].apply(lambda v: float(np.sqrt(np.mean(v.to_numpy() ** 2)))),
        "rms_AI1": g["AI1_Vibration"].apply(lambda v: float(np.sqrt(np.mean(v.to_numpy() ** 2)))),
        "rms_AI2": g["AI2_Current"].apply(lambda v: float(np.sqrt(np.mean(v.to_numpy() ** 2)))),
        "mean_AI2": g["AI2_Current"].mean(),
        "p2p_AI0": g["AI0_Vibration"].apply(lambda v: float(v.max() - v.min())),
    })
    t["duration_s"] = (t["end_ts"] - t["start_ts"]).dt.total_seconds()
    t.insert(0, "recording", recording)
    t.index.name = "burst"
    return t.reset_index()


def prefix_availability(tn: pd.DataFrame, ta: pd.DataFrame) -> pd.DataFrame:
    rows = []
    Ln, La = tn["n_samples"].to_numpy(), ta["n_samples"].to_numpy()
    for k in range(1, 13):
        rows.append({
            "prefix_n": k, "prefix_seconds": round((k - 1) * 0.1, 1),
            "normal_evaluable": int((Ln >= k).sum()), "normal_total": len(Ln),
            "normal_pct": round((Ln >= k).mean() * 100, 1),
            "abnormal_evaluable": int((La >= k).sum()), "abnormal_total": len(La),
            "abnormal_pct": round((La >= k).mean() * 100, 1),
        })
    return pd.DataFrame(rows)


def leakage_probe(raw_n: pd.DataFrame, raw_a: pd.DataFrame,
                  can_n: pd.DataFrame, can_a: pd.DataFrame) -> pd.DataFrame:
    """Two single-sample file discriminators, before and after canonicalization."""
    def on_grid(v, q, tol=1e-3):
        r = np.asarray(v) / q
        return np.abs(r - np.round(r)) < tol

    rows = []
    for stage, dn, da in [("raw", raw_n, raw_a), ("canonicalized", can_n, can_a)]:
        rows.append({"stage": stage, "probe": "L1: AI2_Current on 1e7/2^23 grid",
                     "normal_pct_rows": round(on_grid(dn["AI2_Current"], CURRENT_QUANTUM).mean() * 100, 2),
                     "abnormal_pct_rows": round(on_grid(da["AI2_Current"], CURRENT_QUANTUM).mean() * 100, 2)})
        rows.append({"stage": stage, "probe": "L2: AI0_Vibration on 1e-6 grid",
                     "normal_pct_rows": round(on_grid(dn["AI0_Vibration"], 1e-6).mean() * 100, 2),
                     "abnormal_pct_rows": round(on_grid(da["AI0_Vibration"], 1e-6).mean() * 100, 2)})
        rows.append({"stage": stage, "probe": "L2: AI1_Vibration on 1e-6 grid",
                     "normal_pct_rows": round(on_grid(dn["AI1_Vibration"], 1e-6).mean() * 100, 2),
                     "abnormal_pct_rows": round(on_grid(da["AI1_Vibration"], 1e-6).mean() * 100, 2)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- manifest
def regime_tag(recording: str, burst: int) -> str:
    if recording == "normal":
        return "R_LOW" if REGIME_LOW[0] <= burst <= REGIME_LOW[1] else "R_HIGH"
    return "ABN"


def normal_split(burst: int) -> str:
    if NORMAL_TRAIN[0] <= burst <= NORMAL_TRAIN[1]:
        return "train"
    if NORMAL_VAL[0] <= burst <= NORMAL_VAL[1]:
        return "val"
    return "test"


def normal_split_sens_b(burst: int) -> str:
    if SENS_B_TRAIN[0] <= burst <= SENS_B_TRAIN[1]:
        return "train"
    if SENS_B_VAL[0] <= burst <= SENS_B_VAL[1]:
        return "val"
    return "test"


def build_manifest(tn: pd.DataFrame, ta: pd.DataFrame) -> pd.DataFrame:
    n = tn.copy()
    n["burst_id"] = "N" + n["burst"].astype(str).str.zfill(3)
    n["split"] = n["burst"].apply(normal_split)
    n["role"] = n["split"].map({
        "train": "normal_fit",            # scalers, templates, normal-only model fitting
        "val": "threshold_and_calibration",
        "test": "report_once",
    })
    n["rotation_block"] = ""
    n["regime"] = n["burst"].apply(lambda b: regime_tag("normal", b))
    n["split_sensitivity_B"] = n["burst"].apply(normal_split_sens_b)
    n["label"] = 0

    a = ta.copy()
    a["burst_id"] = "A" + a["burst"].astype(str).str.zfill(3)
    a["rotation_block"] = a["burst"].apply(
        lambda b: next(k for k, (s, e) in ABN_BLOCKS.items() if s <= b <= e))
    a["split"] = "rotation"
    a["role"] = a["rotation_block"].map({
        "A": "fold1:pos_train | fold2:report | fold3:calib",
        "B": "fold1:calib     | fold2:pos_train | fold3:report",
        "C": "fold1:report    | fold2:calib | fold3:pos_train",
    })
    a["regime"] = "ABN"
    a["split_sensitivity_B"] = "rotation"
    a["label"] = 1

    cols = ["burst_id", "recording", "burst", "start_ts", "end_ts", "duration_s", "n_samples",
            "split", "rotation_block", "role", "regime", "load_proxy", "label",
            "split_sensitivity_B",
            "rms_AI0", "rms_AI1", "rms_AI2", "mean_AI2", "p2p_AI0",
            "t_start_min", "t_end_min"]
    for d in (n, a):
        d["load_proxy"] = np.where(d["rms_AI2"] < LOAD_CUT_RMS_AI2, "LOAD_A", "LOAD_B")
    m = pd.concat([n[cols], a[cols]], ignore_index=True)
    for c in ["duration_s", "rms_AI0", "rms_AI1", "rms_AI2", "mean_AI2", "p2p_AI0",
              "t_start_min", "t_end_min"]:
        m[c] = m[c].astype(float).round(6)
    return m


# ---------------------------------------------------------------- main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    integ = check_integrity()
    integ.to_csv(OUT / "01_integrity.csv", index=False)
    print(integ.to_string(index=False))

    raw_n = load_raw("press_data_normal.csv")
    raw_a = load_raw("outlier_data.csv")

    inv = pd.DataFrame([inventory("press_data_normal.csv", raw_n),
                        inventory("outlier_data.csv", raw_a)]).T
    inv.to_csv(OUT / "02_inventory.csv", header=False)

    can_n, can_a = canonicalize(raw_n), canonicalize(raw_a)
    leak = leakage_probe(raw_n, raw_a, can_n, can_a)
    leak.to_csv(OUT / "03_leakage_probe.csv", index=False)
    print("\n", leak.to_string(index=False))

    clean_n, dropped_n = drop_exact_duplicate_rows(can_n)
    clean_a, dropped_a = drop_exact_duplicate_rows(can_a)
    pd.concat([dropped_n, dropped_a]).to_csv(OUT / "04_dropped_duplicate_rows.csv", index=False)
    print(f"\ndropped duplicate rows: normal {len(dropped_n)}/{len(can_n)}, "
          f"abnormal {len(dropped_a)}/{len(can_a)}")

    gt = gap_table({"press_data_normal.csv": clean_n, "outlier_data.csv": clean_a})
    gt.to_csv(OUT / "05_gap_table.csv", index=False)
    print("\n", gt.to_string(index=False))

    bn = assign_bursts(clean_n)
    ba = assign_bursts(clean_a)
    tn = burst_table(bn, "normal")
    ta = burst_table(ba, "abnormal")
    tn.to_csv(OUT / "06_bursts_normal.csv", index=False)
    ta.to_csv(OUT / "07_bursts_abnormal.csv", index=False)

    pa = prefix_availability(tn, ta)
    pa.to_csv(OUT / "08_prefix_availability.csv", index=False)
    print("\n", pa.to_string(index=False))

    man = build_manifest(tn, ta)
    man.to_csv(PROC / "burst_split_manifest.csv", index=False)

    summ = (man.groupby(["recording", "split", "regime", "load_proxy"])
              .agg(n_bursts=("burst_id", "size"), n_samples=("n_samples", "sum"),
                   len_ge_5=("n_samples", lambda s: int((s >= 5).sum())),
                   len_ge_10=("n_samples", lambda s: int((s >= 10).sum())))
              .reset_index())
    summ.to_csv(OUT / "09_split_summary.csv", index=False)
    print("\n", summ.to_string(index=False))

    summ_b = (man.groupby(["recording", "split_sensitivity_B", "regime"])
                .agg(n_bursts=("burst_id", "size")).reset_index())
    summ_b.to_csv(OUT / "10_split_summary_sensitivityB.csv", index=False)
    print("\n sensitivity split B:\n", summ_b.to_string(index=False))
    print(f"\nwrote {PROC / 'burst_split_manifest.csv'} ({len(man)} bursts)")


if __name__ == "__main__":
    main()
