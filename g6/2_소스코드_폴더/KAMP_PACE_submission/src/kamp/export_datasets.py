# 역할: 전처리 데이터(학습/검증/테스트 특징, 정제 샘플) CSV 저장
"""Write the preprocessed data that every model uses to data/processed/ as plain CSV files.

Nothing here changes the pipeline: the files are written from the same loading path
(`kamp.features`) that the models read, so a reader can open exactly what was learned
from and what was tested on.

Files (one row per burst unless stated):
  samples_preprocessed.csv  one row per sample after precision canonicalization and the
                            duplicate-row drop, with its burst number and split
  train_features.csv        normal bursts 0-351   (model fitting)
  valid_features.csv        normal bursts 352-471 (threshold setting, calibration)
  test_features.csv         normal bursts 472-598 + the 21 abnormal bursts
                            (final evaluation; abnormal bursts carry rotation block A/B/C)

Feature columns: for each channel the 5 statistics (mean, sd, min, max, mean absolute
first difference) over the first n samples of the burst, for n = 2, 3, 4, i.e. the first
0.1 s, 0.2 s and 0.3 s. A burst shorter than n has empty values for that n.
`label` (0 normal / 1 abnormal) is for evaluation only and is never a model input.
"""

from __future__ import annotations

import pandas as pd

from kamp.data_audit import PROC
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

PREFIX_SECONDS = {2: "0.1s", 3: "0.2s", 4: "0.3s"}
SPLIT_FILES = {
    "train_features.csv": ["train"],
    "valid_features.csv": ["val"],
    "test_features.csv": ["test", "rotation"],
}
ID_COLS = ["burst_id", "recording", "burst", "split", "rotation_block", "label", "n_samples"]


def _feature_name(col: str, n: int) -> str:
    ch, st = col.split("__")
    return f"{ch}_{st}_first{PREFIX_SECONDS[n]}"


def burst_features(samples=None, manifest=None) -> pd.DataFrame:
    """One row per burst: id columns + 15 features at each of 0.1 / 0.2 / 0.3 s."""
    samples = load_all_canonical_bursts() if samples is None else samples
    manifest = load_manifest() if manifest is None else manifest
    wide = None
    for n in PREFIX_SECONDS:
        v = build_v_n(n, samples=samples, manifest=manifest)
        v = v.rename(columns={c: _feature_name(c, n) for c in FEATURE_COLS})
        keep = [_feature_name(c, n) for c in FEATURE_COLS]
        if wide is None:
            wide = v[ID_COLS + keep].copy()
        else:
            wide = wide.merge(v[["burst_id"] + keep], on="burst_id", how="left",
                              validate="one_to_one")
    return wide


def sample_table(samples=None) -> pd.DataFrame:
    samples = load_all_canonical_bursts() if samples is None else samples
    man = pd.read_csv(PROC / "burst_split_manifest.csv")[["recording", "burst", "burst_id", "split"]]
    cols = ["recording", "burst", "TimeStamp", "AI0_Vibration", "AI1_Vibration",
            "AI2_Current", "Equipment_state"]
    out = pd.concat([samples[r][cols] for r in ("normal", "abnormal")], ignore_index=True)
    out = out.merge(man, on=["recording", "burst"], how="left", validate="many_to_one")
    return out[["burst_id", "recording", "burst", "split", "TimeStamp",
                "AI0_Vibration", "AI1_Vibration", "AI2_Current", "Equipment_state"]]


def main() -> pd.DataFrame:
    PROC.mkdir(parents=True, exist_ok=True)
    samples = load_all_canonical_bursts()
    manifest = load_manifest()
    sample_table(samples).to_csv(PROC / "samples_preprocessed.csv", index=False)
    feats = burst_features(samples, manifest)
    samples_all = pd.read_csv(PROC / "samples_preprocessed.csv", usecols=["recording"])
    rows = [{"파일": "data/processed/samples_preprocessed.csv", "단위": "샘플",
             "행 수": len(samples_all), "정상": int((samples_all.recording == "normal").sum()),
             "이상": int((samples_all.recording == "abnormal").sum())}]
    for fname, splits in SPLIT_FILES.items():
        part = feats[feats.split.isin(splits)].sort_values(["recording", "burst"],
                                                           ascending=[False, True])
        part.to_csv(PROC / fname, index=False)
        rows.append({"파일": f"data/processed/{fname}", "단위": "사이클", "행 수": len(part),
                     "정상": int((part.label == 0).sum()), "이상": int((part.label == 1).sum())})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(main().to_string(index=False))
