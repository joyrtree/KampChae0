# 역할: 사이클 처음 n개 샘플(0.1-0.3초)만 쓰는 인과 특징 15개 (메인 제출 패키지와 같은 파일)
"""Shared feature pipeline for KAMP 2026 (EXP-001).

One loading path for every arm:
    raw CSV -> data_audit.canonicalize() -> documented duplicate-row drop
            -> data_audit.assign_bursts() (dt > 0.2 s) -> causal prefix features v_n
            -> join to data/processed/burst_split_manifest.csv

`v_n` (rules/EVALUATION.md §E1, PIPELINE_v2.md §5): per channel in
{AI0_Vibration, AI1_Vibration, AI2_Current}, the 5 scalars
{mean, sd (ddof=1), min, max, mean |first difference|} over samples 1..n of that
burst -> 15 features. Defined for n >= 2.

STRICTLY CAUSAL. A feature at prefix n reads only samples 1..n of its own burst.
No whole-burst statistic, no final length, no gap, no timestamp, no row index,
no Equipment_state, no raw (pre-canonicalization) value, no grid residual
(rules/DATA.md §D2, §D2.1, §D6).

Import has no side effects. Deterministic: no randomness anywhere in this module.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import (
    PROC,
    SIGNALS,
    assign_bursts,
    canonicalize,
    drop_exact_duplicate_rows,
    load_raw,
)

RECORDING_FILES = {
    "normal": "press_data_normal.csv",
    "abnormal": "outlier_data.csv",
}

STAT_NAMES = ["mean", "sd", "min", "max", "mad1"]
MIN_N = 2  # sd and mad1 need at least 2 samples

#: 15 column names of v_n, in a fixed order (never reordered; models rely on it).
FEATURE_COLS = [f"{ch}__{st}" for ch in SIGNALS for st in STAT_NAMES]


# ------------------------------------------------------------------ loading
def load_canonical_bursts(recording: str) -> pd.DataFrame:
    """Sample-level frame for one recording, canonicalized, de-duplicated, bursted.

    Order of operations is identical to src/kamp/data_audit.py::main so that burst
    ids match data/processed/burst_split_manifest.csv exactly.
    """
    if recording not in RECORDING_FILES:
        raise ValueError(f"unknown recording {recording!r}")
    raw = load_raw(RECORDING_FILES[recording])
    can = canonicalize(raw)
    clean, _dropped = drop_exact_duplicate_rows(can)
    out = assign_bursts(clean)
    out.insert(0, "recording", recording)
    return out


def load_all_canonical_bursts() -> dict[str, pd.DataFrame]:
    return {r: load_canonical_bursts(r) for r in RECORDING_FILES}


def duplicate_drop_counts() -> pd.DataFrame:
    """How many rows the documented duplicate-row drop removes, per recording."""
    rows = []
    for rec, fname in RECORDING_FILES.items():
        can = canonicalize(load_raw(fname))
        _clean, dropped = drop_exact_duplicate_rows(can)
        rows.append({"recording": rec, "file": fname,
                     "n_rows_canonical": len(can), "n_rows_dropped": len(dropped),
                     "n_rows_kept": len(can) - len(dropped)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ features
def _prefix_stats(x: np.ndarray) -> list[float]:
    """The 5 scalars of one channel over one prefix. len(x) >= 2 guaranteed."""
    return [
        float(x.mean()),
        float(x.std(ddof=1)),
        float(x.min()),
        float(x.max()),
        float(np.abs(np.diff(x)).mean()),
    ]


def v_n_for_recording(samples: pd.DataFrame, n: int) -> pd.DataFrame:
    """v_n for every burst of one recording.

    Returns one row per burst with the 15 feature columns, `n_samples`
    (burst length, reported only -- never a model input) and `evaluable`.
    Bursts shorter than n get NaN features and evaluable=False; they stay in the
    frame so they stay in every denominator (rules/EVALUATION.md §E4).
    """
    if n < MIN_N:
        raise ValueError(f"v_n is defined for n >= {MIN_N}, got n={n}")
    recs = []
    for burst, g in samples.groupby("burst", sort=True):
        length = len(g)
        row = {"recording": g["recording"].iloc[0], "burst": int(burst),
               "n_samples": int(length), "evaluable": bool(length >= n)}
        if length >= n:
            pref = g.iloc[:n]  # samples 1..n only -- the causal boundary
            for ch in SIGNALS:
                vals = _prefix_stats(pref[ch].to_numpy(dtype=float))
                for st, v in zip(STAT_NAMES, vals):
                    row[f"{ch}__{st}"] = v
        else:
            for c in FEATURE_COLS:
                row[c] = np.nan
        recs.append(row)
    cols = ["recording", "burst", "n_samples", "evaluable"] + FEATURE_COLS
    return pd.DataFrame(recs)[cols]


def load_manifest(path: Path | None = None) -> pd.DataFrame:
    p = PROC / "burst_split_manifest.csv" if path is None else Path(path)
    m = pd.read_csv(p)
    keep = ["burst_id", "recording", "burst", "n_samples", "split", "rotation_block",
            "regime", "load_proxy", "label", "split_sensitivity_B",
            "rms_AI0", "rms_AI1", "rms_AI2", "t_start_min", "t_end_min"]
    return m[keep].rename(columns={"n_samples": "n_samples_manifest"})


def build_v_n(n: int,
              samples: dict[str, pd.DataFrame] | None = None,
              manifest: pd.DataFrame | None = None) -> pd.DataFrame:
    """v_n for both recordings, joined to the split manifest.

    The manifest columns (`split`, `rotation_block`, `regime`, `label`,
    whole-burst rms_*, times) are bookkeeping and slicing only. Only
    FEATURE_COLS may be fed to a model.
    """
    samples = load_all_canonical_bursts() if samples is None else samples
    man = load_manifest() if manifest is None else manifest
    feats = pd.concat([v_n_for_recording(samples[r], n) for r in RECORDING_FILES],
                      ignore_index=True)
    out = man.merge(feats, on=["recording", "burst"], how="left", validate="one_to_one")
    bad = out["n_samples"] != out["n_samples_manifest"]
    if bad.any():
        raise AssertionError(
            f"burst length disagrees with the manifest for {int(bad.sum())} bursts; "
            "the loading path diverged from src/kamp/data_audit.py")
    out = out.drop(columns=["n_samples_manifest"])
    out["prefix_n"] = n
    return out


def evaluable_counts(ns=(2, 3, 4, 5, 10),
                     samples: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Evaluable bursts per recording per n, from the same loading path as v_n."""
    samples = load_all_canonical_bursts() if samples is None else samples
    lengths = {r: samples[r].groupby("burst").size().to_numpy() for r in samples}
    rows = []
    for n in ns:
        row = {"prefix_n": n, "prefix_seconds": round((n - 1) * 0.1, 1)}
        for r, L in lengths.items():
            row[f"{r}_evaluable"] = int((L >= n).sum())
            row[f"{r}_total"] = int(len(L))
            row[f"{r}_pct"] = round(float((L >= n).mean()) * 100, 1)
        rows.append(row)
    return pd.DataFrame(rows)


__all__ = [
    "FEATURE_COLS", "STAT_NAMES", "MIN_N", "RECORDING_FILES",
    "load_canonical_bursts", "load_all_canonical_bursts", "duplicate_drop_counts",
    "v_n_for_recording", "load_manifest", "build_v_n", "evaluable_counts",
]
