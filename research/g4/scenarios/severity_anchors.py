"""G4 scenario PLAN support: train-normal severity anchors for SC-A01, SC-B01..B03.

Read-only. Computes descriptive statistics on normal TRAIN bursts 0-351 only, plus
validation parent-eligibility counts (bookkeeping, no fitting). Generates no data,
transforms no burst, reads no test burst and no abnormal burst.

Run: PYTHONPATH=src python research/g4/scenarios/severity_anchors.py
Out: research/g4/scenarios/out/severity_anchors.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import SIGNALS
from kamp.features import build_v_n, load_canonical_bursts

OUT = Path(__file__).parent / "out"
CUR_EDGES = (89.210055, 131.1248)   # results/g3/exp011_grid_boundaries.csv (train-derived)
VIB_EDGES = (0.076301, 0.137429)


def rms4(x):
    return float(np.sqrt(np.mean(x[:4] ** 2)))


def cell(v, edges):
    return "LOW" if v <= edges[0] else ("MID" if v <= edges[1] else "HIGH")


def main():
    s = load_canonical_bursts("normal")
    assert s.burst.max() <= 619
    tr = s[s.burst.between(0, 351)]
    rows = []
    # SC-B01/B02 unit: train between-burst sd of the prefix-k mean, per channel and k
    for k in (2, 3, 4):
        v = build_v_n(k)
        t = v[(v.recording == "normal") & v.burst.between(0, 351) & v.evaluable]
        for ch in SIGNALS:
            rows.append(("sd_between_prefix_mean", ch, k, len(t), t[f"{ch}__mean"].std(ddof=1)))
    # SC-A01 unit: train q99 of within-burst |first difference|, per channel
    for ch in SIGNALS:
        d = np.concatenate([np.abs(np.diff(g[ch].to_numpy())) for _, g in tr.groupby("burst")])
        rows.append(("q99_abs_first_diff", ch, 0, len(d), float(np.quantile(d, 0.99))))
    # SC-B03 targets: train RMS4(AI2) quantiles inside the HIGH-current cell
    r = pd.Series({b: rms4(g["AI2_Current"].to_numpy()) for b, g in tr.groupby("burst") if len(g) >= 4})
    h = r[r > CUR_EDGES[1]]
    for q in (0.25, 0.50, 0.75):
        rows.append((f"train_HIGH_rms4_AI2_q{int(q*100)}", "AI2_Current", 4, len(h), float(h.quantile(q))))
    # joint support (train) and parent eligibility (validation, bookkeeping only)
    for name, lo, hi in (("train", 0, 351), ("val", 352, 471)):
        cells = {}
        for b, g in s[s.burst.between(lo, hi)].groupby("burst"):
            if len(g) < 4:
                continue
            c = cell(rms4(g["AI2_Current"].to_numpy()), CUR_EDGES)
            vb = cell(max(rms4(g["AI0_Vibration"].to_numpy()), rms4(g["AI1_Vibration"].to_numpy())), VIB_EDGES)
            cells[(c, vb)] = cells.get((c, vb), 0) + 1
        for (c, vb), n in sorted(cells.items()):
            rows.append((f"{name}_count_cur{c}_vib{vb}", "cell", 4, n, float(n)))
    out = pd.DataFrame(rows, columns=["statistic", "channel", "k", "n_used", "value"])
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / "severity_anchors.csv", index=False, float_format="%.6f")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
