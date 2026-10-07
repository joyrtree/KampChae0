# 역할: 2.7절 합성 이상 학습 신경망: 공통 설정·특징·모델 형식
"""Shared pieces of the independent G4 re-implementation (G4R).

G4R re-codes the registered G4/G5 logic (EXP-013, SC-P v1 generator, EXP-015
primary and chronological controls, EXP-016 fixed final read) on top of the
approved G3 base: G3 canonicalization, causal v_n features, ModelB and the
sequential threshold policy are reused unchanged. Every protocol number is read
from the registered configs, never redefined here.

Outputs go to outputs/sec2_synthetic_nn_train/ only; original G3/G4/G5 artifacts are never written.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

from kamp.data_audit import ROOT
from kamp.model_comparison import fit_policy_amended
from kamp.pace_model import ModelB, policy_alarm
from kamp.features import FEATURE_COLS, load_canonical_bursts, load_manifest, v_n_for_recording

OUT = ROOT / "outputs" / "sec2_synthetic_nn_train"
PROTOCOL_FILE = ROOT / "configs" / "synthetic_nn_protocol.json"
PROTOCOL = json.loads(PROTOCOL_FILE.read_text())
PROTOCOL_HASH = hashlib.sha256(PROTOCOL_FILE.read_bytes()).hexdigest()
NS = tuple(PROTOCOL["prefixes"])
SEEDS = tuple(PROTOCOL["seeds"])
FIT = tuple(PROTOCOL["training"])
REFERENCE = tuple(PROTOCOL["reference_normal"])
DEV_EVAL = tuple(PROTOCOL["development_evaluation"])
DEV_THRESHOLD = tuple(PROTOCOL["threshold_normal"])
LOCKED = (412, 471)
RETRO_THRESHOLD = (352, 471)
RETRO_REPORT = (472, 598)
SOURCE_MODES = ("SYN-OCE", "SYN-OVCE", "SYN-OLFF")
HEAD_MODES = ("SYN-HOFF", "SYN-HCAP", "SYN-HFAIL", "SYN-HINF", "SYN-HSEQ", "SYN-HSHUFF", "SYN-HMORE")
ALL_MODES = SOURCE_MODES + HEAD_MODES


# ------------------------------------------------------------------ features
def prefix_features(values: np.ndarray, n: int) -> np.ndarray:
    """Causal v_n of (N, >=n, 3) arrays in FEATURE_COLS order (channel-major)."""
    x = values[:, :n, :]
    blocks = []
    for j in range(3):
        c = x[:, :, j]
        blocks.append(np.column_stack([c.mean(1), c.std(1, ddof=1), c.min(1), c.max(1),
                                       np.abs(np.diff(c, axis=1)).mean(1)]))
    return np.concatenate(blocks, axis=1)


def raw_frames(recording: str = "normal") -> dict[int, pd.DataFrame]:
    """G3 v_n per policy prefix, joined to the frozen split manifest."""
    samples = load_canonical_bursts(recording)
    manifest = load_manifest()
    manifest = manifest[manifest.recording == recording]
    return {n: manifest.merge(v_n_for_recording(samples, n), on=["recording", "burst"], validate="one_to_one")
            for n in NS}


def normal_matrix(frame: pd.DataFrame, bounds: tuple[int, int]) -> np.ndarray:
    keep = frame.burst.between(*bounds) & frame.evaluable
    return frame.loc[keep, FEATURE_COLS].to_numpy(float)


def subset_frames(frames: dict, bounds: tuple[int, int]) -> dict:
    return {n: f[f.burst.between(*bounds)].copy() for n, f in frames.items()}


# -------------------------------------------------------------------- models
class PrefixNet:
    """Inference form of a 15-16-1 tanh network: p = sigmoid(tanh(zW+b) w + c)."""

    def __init__(self, W, b, w, c, mu, sd):
        self.W, self.b = np.asarray(W, float), np.asarray(b, float)
        self.w, self.c = np.asarray(w, float), float(c)
        self.mu, self.sd = np.asarray(mu, float), np.asarray(sd, float)

    def hidden(self, X: np.ndarray) -> np.ndarray:
        return np.tanh(((X - self.mu) / self.sd) @ self.W + self.b)

    def logit(self, X: np.ndarray) -> np.ndarray:
        return self.hidden(X) @ self.w + self.c

    def score(self, X: np.ndarray) -> np.ndarray:
        return expit(self.logit(X))

    def with_head(self, theta: np.ndarray) -> "PrefixNet":
        return PrefixNet(self.W, self.b, theta[:-1], theta[-1], self.mu, self.sd)

    def to_json(self) -> dict:
        return {"W": self.W.tolist(), "b": self.b.tolist(), "w": self.w.tolist(), "c": self.c,
                "mu": self.mu.tolist(), "sd": self.sd.tolist()}

    @classmethod
    def from_json(cls, d: dict) -> "PrefixNet":
        return cls(d["W"], d["b"], d["w"], d["c"], d["mu"], d["sd"])


def matched_b(frames: dict, fit=FIT) -> dict:
    """B-MATCHED: original ModelB refit on exactly the network fit parents."""
    return {n: ModelB(normal_matrix(f, fit)) for n, f in frames.items()}


def save_models(models: dict, path: Path) -> None:
    data = {f"{mode}.s{seed}": {str(n): net.to_json() for n, net in fits.items()}
            for (mode, seed), fits in models.items() if mode != "B-MATCHED"}
    path.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")


def load_models(path: Path, frames: dict, fit=FIT) -> dict:
    models = {}
    for key, fits in json.loads(Path(path).read_text()).items():
        mode, seed = key.rsplit(".s", 1)
        models[(mode, int(seed))] = {int(n): PrefixNet.from_json(d) for n, d in fits.items()}
    models[("B-MATCHED", 0)] = matched_b(frames, fit)
    return models


# ------------------------------------------------------------------- scoring
def score_raw(fits: dict, frames: dict) -> pd.DataFrame:
    f4 = frames[4]
    wide = pd.DataFrame({"parent_id": f4.burst_id, "case_id": f4.burst_id, "burst": f4.burst,
                         "evidence": "supplied_real",
                         "family": "normal" if (f4.label == 0).all() else "abnormal",
                         "severity": 0., "role": "development", "label": f4.label.to_numpy(),
                         "onset": 1, "recording": f4.recording})
    for n in NS:
        f = frames[n]
        ok = f.evaluable.to_numpy(bool)
        scores = np.full(len(f), np.nan)
        scores[ok] = fits[n].score(f.loc[ok, FEATURE_COLS].to_numpy(float))
        wide[f"score_n{n}"], wide[f"eval_n{n}"] = scores, ok
    return wide


def score_generated(fits: dict, meta: pd.DataFrame, values: np.ndarray) -> pd.DataFrame:
    wide = meta.copy()
    for n in NS:
        wide[f"score_n{n}"] = fits[n].score(prefix_features(values, n))
        wide[f"eval_n{n}"] = True
    return wide


def sequential_predictions(wide, thresholds, detector, seed, budget, source) -> pd.DataFrame:
    """Per-case full sequential policy using checks 2..n, for each decision prefix n."""
    synthetic = detector.startswith("SYN")
    rows = []
    for n in NS:
        p = policy_alarm(wide, thresholds, tuple(k for k in NS if k <= n))
        r = p[["parent_id", "case_id", "evidence", "family", "severity", "role", "label"]].copy()
        r["detector"], r["seed"], r["prefix"] = f"{detector}.s{seed}", seed, n
        r["budget"], r["policy"], r["alarm"] = budget, "sequential", p.alarm.astype(int)
        r["score"], r["threshold"] = p[f"score_n{n}"], thresholds[n]
        r["first_alarm_prefix"], r["abstain"] = p.first_alarm_n, p.abstained.astype(int)
        r["probability"] = p[f"score_n{n}"] if synthetic else np.nan
        r["probability_target"] = ("detector_specific_training_objective" if synthetic
                                   else "undefined_diagnostic_B_score")
        r["threshold_source"], r["config_hash"] = source, PROTOCOL_HASH
        r["onset"] = p.onset
        r["prefix_visible"] = p[f"visible_n{n}"] if f"visible_n{n}" in p else True
        rows.append(r)
    return pd.concat(rows, ignore_index=True)


def threshold_row(fit: dict) -> dict:
    return dict(descent_order=fit["descent_order"], shared_q=fit["shared_q"],
                shared_q_val_alarms=fit["shared_q_val_alarms"],
                shared_q_thresholds=json.dumps(fit["shared_q_thresholds"], sort_keys=True),
                ranks_lowered=json.dumps(fit["ranks_lowered"], sort_keys=True),
                **{f"thr_n{n}": fit["thresholds"][n] for n in NS})


def fit_thresholds(normal_wide: pd.DataFrame, cap: int) -> dict:
    return fit_policy_amended(normal_wide, cap, NS)


def group_results(pred: pd.DataFrame) -> pd.DataFrame:
    """Parent-then-child rates per detector/seed/scenario cell; never child pooling."""
    keys = ["detector", "seed", "evidence", "family", "severity", "role", "prefix", "budget", "label", "onset"]
    rows = []
    for key, g in pred.groupby(keys, dropna=False, sort=True):
        parents = g.groupby("parent_id").alarm.mean()
        r = dict(zip(keys, key))
        r.update(children=len(g), unique_parents=len(parents), alarms=int(g.alarm.sum()),
                 parent_mean_alarm=float(parents.mean()), abstentions=int(g.abstain.sum()))
        p = g.probability.dropna()
        lab = g.loc[p.index, "label"]
        r["probability_defined"] = len(p)
        r["brier_common_scenario_label"] = float(((lab - p) ** 2).mean()) if len(p) else np.nan
        visible_target = lab * g.loc[p.index, "prefix_visible"]
        r["brier_visible_target"] = float(((visible_target - p) ** 2).mean()) if len(p) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- writing
def save_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, float_format="%.12g")


def save_csv_gz(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as h, gzip.GzipFile(filename="", mode="wb", fileobj=h, mtime=0) as z:
        z.write(frame.to_csv(index=False, float_format="%.12g").encode())


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True, default=float) + "\n")


def mode_of(detector: pd.Series) -> pd.Series:
    return detector.str.replace(r"\.s[0-9]+$", "", regex=True)
