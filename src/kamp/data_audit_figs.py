"""G1 figures. Run after data_audit.py. Writes results/g1/fig_*.png."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "g1"
m = pd.read_csv(ROOT / "data" / "processed" / "split_manifest_v1.csv")
n = m[m.recording == "normal"].sort_values("burst")
a = m[m.recording == "abnormal"].sort_values("burst")

fig, ax = plt.subplots(4, 1, figsize=(13, 11), sharex=False)
cols = {"train": "#4C78A8", "val": "#F58518", "test": "#54A24B"}
for s, c in cols.items():
    d = n[n.split == s]
    ax[0].scatter(d.t_start_min, d.rms_AI0, s=9, c=c, label=f"{s} (n={len(d)})")
ax[0].axvspan(n[n.regime == "R_LOW"].t_start_min.min(), n[n.regime == "R_LOW"].t_end_min.max(),
              color="grey", alpha=0.18, zorder=0)
ax[0].set_ylabel("burst RMS AI0"); ax[0].legend(fontsize=8, ncol=4)
ax[0].set_title("Normal recording (2022-07-12): burst RMS AI0 vs time; grey = R_LOW regime (bursts 472-559)")
ax[1].scatter(n.t_start_min, n.rms_AI2, s=9, c="#B279A2")
ax[1].axvspan(n[n.regime == "R_LOW"].t_start_min.min(), n[n.regime == "R_LOW"].t_end_min.max(),
              color="grey", alpha=0.18, zorder=0)
ax[1].set_ylabel("burst RMS AI2"); ax[1].set_xlabel("minutes from first sample")

ax[2].hist(n.n_samples, bins=np.arange(0, 52) + 0.5, color="#4C78A8", alpha=0.8, label="normal (599)")
ax[2].hist(a.n_samples, bins=np.arange(0, 52) + 0.5, color="#E45756", alpha=0.8, label="abnormal (21)")
ax[2].axvline(5, ls="--", c="k"); ax[2].text(5.3, ax[2].get_ylim()[1]*0.8, "decision prefix n=5", fontsize=8)
ax[2].set_yscale("log"); ax[2].set_xlabel("burst length (samples)"); ax[2].set_ylabel("bursts")
ax[2].legend(fontsize=8); ax[2].set_title("Burst-length distribution (cap = 50 samples in both recordings)")

bl = {"A": "#4C78A8", "B": "#F58518", "C": "#54A24B"}
for b, c in bl.items():
    d = a[a.rotation_block == b]
    ax[3].bar(d.burst, d.rms_AI0, color=c, label=f"block {b}")
ax[3].axhline(np.percentile(n.rms_AI0, 95), ls="--", c="k")
ax[3].text(0.2, np.percentile(n.rms_AI0, 95)*1.1, "normal p95 RMS AI0", fontsize=8)
ax[3].set_xticks(range(21)); ax[3].set_xlabel("abnormal burst id"); ax[3].set_ylabel("burst RMS AI0")
ax[3].legend(fontsize=8); ax[3].set_title("Abnormal recording (2022-07-17): one recording, 21 bursts, 3 rotation blocks")
fig.tight_layout(); fig.savefig(OUT / "fig_g1_overview.png", dpi=130)
print("wrote", OUT / "fig_g1_overview.png")
