"""EDA and model-result figures (run after train.py)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import precision_recall_curve

from features import SENSORS, TARGET, load_data

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"
NORMAL, OUTLIER = "#2a78d6", "#eb6834"  # categorical slots 1-2 (validated palette)
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e0"

plt.rcParams.update({
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 10, "axes.titlecolor": INK, "axes.titleweight": "bold",
    "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "lines.linewidth": 1.4,
})


def signal_examples(df):
    fig, axes = plt.subplots(len(SENSORS), 2, figsize=(11, 7), sharey="row")
    normal = df[df[TARGET] == 0].iloc[:300]
    outlier = df[df[TARGET] == 1].iloc[:300]
    for i, col in enumerate(SENSORS):
        for j, (part, color, title) in enumerate([(normal, NORMAL, "Normal"),
                                                   (outlier, OUTLIER, "Outlier")]):
            ax = axes[i, j]
            ax.plot(range(len(part)), part[col].to_numpy(), color=color)
            if i == 0:
                ax.set_title(f"{title} (first 300 samples)")
            if j == 0:
                ax.set_ylabel(col)
    for ax in axes[-1]:
        ax.set_xlabel("Sample (100 ms)")
    fig.tight_layout()
    fig.savefig(FIG / "signal_examples.png", dpi=130)


def distributions(df):
    fig, axes = plt.subplots(1, len(SENSORS), figsize=(12, 3.4))
    for ax, col in zip(axes, SENSORS):
        for label, color, name in [(0, NORMAL, "Normal"), (1, OUTLIER, "Outlier")]:
            ax.hist(df.loc[df[TARGET] == label, col], bins=60, density=True, histtype="step",
                    color=color, linewidth=2, label=name)
        ax.set_title(col)
        ax.set_ylabel("Density")
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "distributions.png", dpi=130)


def model_results():
    comp = pd.read_csv(ROOT / "reports" / "model_comparison.csv", index_col=0)
    comp = comp.sort_values("row_pr_auc")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    colors = [NORMAL if "window" in k else "#9aa7b8" for k in comp.index]
    ax.barh(comp.index, comp["row_pr_auc"], color=colors, height=0.6)
    for y, v in enumerate(comp["row_pr_auc"]):
        ax.text(v + 0.01, y, f"{v:.2f}", va="center", color=INK)
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("PR-AUC (row level, 5-fold segment-grouped CV)")
    ax.set_title("Model comparison: raw vs. 1-s window features")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "model_comparison.png", dpi=130)

    oof = pd.read_csv(ROOT / "reports" / "oof_scores.csv")
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    for key, color in [("RandomForest (window)", NORMAL), ("RandomForest (raw)", "#9aa7b8")]:
        p, r, _ = precision_recall_curve(oof[TARGET], oof[key])
        ax.plot(r, p, color=color, linewidth=2, label=key)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-recall (out-of-fold)")
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "pr_curve.png", dpi=130)

    imp = pd.read_csv(ROOT / "reports" / "feature_importance.csv", index_col=0)["importance"]
    imp = imp.head(10)[::-1]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.barh(imp.index, imp.to_numpy(), color=NORMAL, height=0.6)
    ax.set_title("RandomForest feature importance (top 10)")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "feature_importance.png", dpi=130)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    data = load_data()
    signal_examples(data)
    distributions(data)
    model_results()
