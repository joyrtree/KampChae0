# 역할: 1.1·1.5절: 채널 관계 진단(0.6 Hz 주기 성분, 전류-진동 관계, 진동 채널 상관)
"""G1 channel-relationship evidence (variable meaning, §5 of the contract).

Re-verifies the [TRANSMITTED] claims: current 0.6 Hz fingerprint, AI0~current
power law, and the low-amplitude regime. Writes outputs/sec1_channel_relations/channel_relations.csv.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numpy.fft import rfft, rfftfreq

from kamp.data_audit import (ROOT, PROC, SIGNALS, assign_bursts, canonicalize,
                             drop_exact_duplicate_rows, load_raw)


def prep(name: str) -> pd.DataFrame:
    df, _ = drop_exact_duplicate_rows(canonicalize(load_raw(name)))
    return assign_bursts(df)


def mean_spectrum(df: pd.DataFrame, col: str, length: int = 50):
    segs = [g[col].to_numpy() for _, g in df.groupby("burst") if len(g) == length]
    if not segs:
        return None, None, 0
    w = np.hanning(length)
    P = np.zeros(length // 2 + 1)
    for s in segs:
        P += np.abs(rfft((s - s.mean()) * w)) ** 2
    return rfftfreq(length, 0.1), P / len(segs), len(segs)


def mean_autocorr(df: pd.DataFrame, col: str, max_lag: int = 12, min_len: int = 20):
    acs = []
    for _, g in df.groupby("burst"):
        s = g[col].to_numpy()
        if len(s) < max(min_len, max_lag + 1):
            continue
        s = s - s.mean()
        denom = float(np.dot(s, s))
        if denom <= 0:
            continue
        ac = np.correlate(s, s, "full")[len(s) - 1:] / denom
        acs.append(ac[:max_lag])
    return np.mean(acs, axis=0), len(acs)


def main() -> None:
    n, a = prep("press_data_normal.csv"), prep("outlier_data.csv")
    rows = []

    for name, df in [("normal", n), ("abnormal", a)]:
        f, P, k = mean_spectrum(df, "AI2_Current")
        if P is not None:
            top = np.argsort(-P)[:3]
            rows.append({"claim": "AI2_Current mean spectrum, 50-sample bursts", "recording": name,
                         "value": "; ".join(f"{f[i]:.1f} Hz={P[i]/P.sum()*100:.1f}%" for i in top),
                         "denominator": f"{k} bursts of length 50", "unit": "fraction of band power"})
        ac, k = mean_autocorr(df, "AI2_Current")
        rows.append({"claim": "AI2_Current mean autocorrelation r1/r4/r8", "recording": name,
                     "value": f"r1={ac[1]:.3f} r4={ac[4]:.3f} r8={ac[8]:.3f}",
                     "denominator": f"{k} bursts with >=20 samples", "unit": "correlation"})

    man = pd.read_csv(PROC / "burst_split_manifest.csv")
    for name in ["normal", "abnormal"]:
        t = man[man.recording == name]
        x, y = np.log(t.rms_AI2.to_numpy()), np.log(t.rms_AI0.to_numpy())
        s, _ = np.polyfit(x, y, 1)
        rows.append({"claim": "log(RMS AI0) vs log(RMS AI2) burst-level slope", "recording": name,
                     "value": f"slope={s:.3f}, pearson r={np.corrcoef(x, y)[0, 1]:.3f}",
                     "denominator": f"{len(t)} bursts", "unit": "dimensionless power-law exponent"})

    for name, df in [("normal", n), ("abnormal", a)]:
        c = df[SIGNALS].corr()
        rows.append({"claim": "sample-level channel correlation", "recording": name,
                     "value": f"AI0-AI1={c.iloc[0,1]:.3f} AI0-AI2={c.iloc[0,2]:.3f} AI1-AI2={c.iloc[1,2]:.3f}",
                     "denominator": f"{len(df)} rows", "unit": "Pearson r"})

    nm = man[man.recording == "normal"]
    lo, hi = nm[nm.regime == "R_LOW"], nm[nm.regime == "R_HIGH"]
    rows.append({"claim": "R_LOW vs R_HIGH median burst RMS AI0", "recording": "normal",
                 "value": f"R_LOW={lo.rms_AI0.median():.4f} R_HIGH={hi.rms_AI0.median():.4f} "
                          f"ratio={hi.rms_AI0.median()/lo.rms_AI0.median():.2f}x",
                 "denominator": f"{len(lo)} vs {len(hi)} bursts", "unit": "RMS, channel units"})
    trA = nm[(nm.split == "train") & (nm.load_proxy == "LOAD_A")]
    rows.append({"claim": "R_LOW is not only a load-composition effect", "recording": "normal",
                 "value": f"train LOAD_A median RMS AI0={trA.rms_AI0.median():.4f} vs "
                          f"R_LOW (all LOAD_A) median={lo.rms_AI0.median():.4f}",
                 "denominator": f"{len(trA)} vs {len(lo)} bursts", "unit": "RMS, channel units"})
    p95 = nm.rms_AI0.quantile(0.95)
    ab = man[man.recording == "abnormal"]
    rows.append({"claim": "abnormal bursts inside the normal RMS AI0 range", "recording": "abnormal",
                 "value": f"{int((ab.rms_AI0 < p95).sum())} bursts below normal p95 ({p95:.4f}): "
                          f"ids {list(ab.burst[ab.rms_AI0 < p95])}",
                 "denominator": "21 bursts", "unit": "count"})

    out = pd.DataFrame(rows)
    (ROOT / "outputs" / "sec1_channel_relations").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "outputs" / "sec1_channel_relations" / "channel_relations.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
