"""Train and evaluate anomaly/fault models on the press data.

Two approaches:
  1. Unsupervised: IsolationForest fitted on normal data only.
  2. Supervised: RandomForest / HistGradientBoosting on normal vs. outlier labels.

All evaluation uses segment-grouped splits so rows from the same burst never
appear in both train and test (rows within a burst are highly correlated).
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (HistGradientBoostingClassifier, IsolationForest,
                              RandomForestClassifier)
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold

from features import TARGET, add_window_features, feature_columns, load_data

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports"
MODELS = ROOT / "models"
SEED = 42


def metrics(y, score, pred) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "roc_auc": roc_auc_score(y, score),
        "pr_auc": average_precision_score(y, score),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred),
        "f1": f1_score(y, pred),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def segment_metrics(df, score, pred) -> dict:
    """Aggregate row predictions to segment level: a segment is anomalous if max score is."""
    seg = pd.DataFrame({"segment": df["segment"], "y": df[TARGET], "score": score, "pred": pred})
    agg = seg.groupby("segment").agg(y=("y", "max"), score=("score", "max"), pred=("pred", "max"))
    return metrics(agg["y"], agg["score"], agg["pred"])


def cv_supervised(df, feats, make_model, n_splits=5):
    X, y, groups = df[feats].to_numpy(), df[TARGET].to_numpy(), df["segment"].to_numpy()
    score = np.zeros(len(df))
    cv = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    for tr, te in cv.split(X, y, groups):
        model = make_model()
        model.fit(X[tr], y[tr])
        score[te] = model.predict_proba(X[te])[:, 1]
    return score


def cv_isolation_forest(df, feats, n_splits=5):
    """Fit on normal rows of the training folds only; outliers are never seen in training."""
    X, y, groups = df[feats].to_numpy(), df[TARGET].to_numpy(), df["segment"].to_numpy()
    score = np.zeros(len(df))
    cv = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    thresholds = []
    for tr, te in cv.split(X, y, groups):
        normal_tr = tr[y[tr] == 0]
        model = IsolationForest(n_estimators=300, random_state=SEED).fit(X[normal_tr])
        s_tr = -model.score_samples(X[normal_tr])
        thresholds.append(np.quantile(s_tr, 0.995))  # ~0.5% false-alarm budget on normal data
        score[te] = -model.score_samples(X[te])
        score[te] = score[te] - thresholds[-1]  # centre so that 0 is the decision threshold
    return score, 0.0


def main():
    OUT.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    df = add_window_features(load_data())
    y = df[TARGET].to_numpy()

    rf = lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                        class_weight="balanced", n_jobs=-1, random_state=SEED)
    hgb = lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05,
                                                 class_weight="balanced", random_state=SEED)

    results, oof = {}, {}
    for feat_set in ["raw", "window"]:
        feats = feature_columns(df, raw_only=feat_set == "raw")
        for name, make in [("RandomForest", rf), ("HistGB", hgb)]:
            s = cv_supervised(df, feats, make)
            key = f"{name} ({feat_set})"
            results[key] = {"row": metrics(y, s, s >= 0.5),
                            "segment": segment_metrics(df, s, s >= 0.5)}
            oof[key] = s
        s, thr = cv_isolation_forest(df, feats)
        key = f"IsolationForest ({feat_set})"
        results[key] = {"row": metrics(y, s, s > thr), "segment": segment_metrics(df, s, s > thr)}
        oof[key] = s

    table = pd.DataFrame({k: {**{f"row_{m}": v for m, v in r["row"].items()},
                              **{f"seg_{m}": v for m, v in r["segment"].items()}}
                          for k, r in results.items()}).T
    cols = ["row_roc_auc", "row_pr_auc", "row_precision", "row_recall", "row_f1",
            "seg_recall", "seg_precision", "seg_f1"]
    print(table[cols].round(3).to_string())
    table.to_csv(OUT / "model_comparison.csv")
    (OUT / "model_comparison.json").write_text(json.dumps(results, indent=2))

    oof_df = df[["segment", "source", TARGET]].copy()
    for k, s in oof.items():
        oof_df[k] = s
    oof_df.to_csv(OUT / "oof_scores.csv", index=False)

    # Final model: supervised RF on window features, fit on all data.
    feats = feature_columns(df)
    final = rf().fit(df[feats], y)
    imp = pd.Series(final.feature_importances_, index=feats).sort_values(ascending=False)
    imp.to_csv(OUT / "feature_importance.csv", header=["importance"])
    print("\nTop features:\n", imp.head(8).round(3).to_string())
    joblib.dump({"model": final, "features": feats}, MODELS / "rf_window.joblib")


if __name__ == "__main__":
    main()
