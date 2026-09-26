"""Data loading and feature engineering for the press-machine sensor data."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SENSORS = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"]
TARGET = "Equipment_state"

# Samples arrive every 100 ms in bursts; a jump larger than this starts a new segment.
SEGMENT_GAP_S = 0.15
WINDOW = 10  # rows = 1 second of signal


def load_data() -> pd.DataFrame:
    """Load normal + outlier CSVs, tagging each row with a globally unique segment id."""
    frames = []
    offset = 0
    for name in ["press_data_normal.csv", "outlier_data.csv"]:
        df = pd.read_csv(DATA_DIR / name, index_col=0, parse_dates=["TimeStamp"])
        df = df.sort_values("TimeStamp").reset_index(drop=True)
        gap = df["TimeStamp"].diff().dt.total_seconds() > SEGMENT_GAP_S
        df["segment"] = gap.cumsum() + offset
        offset = df["segment"].max() + 1
        df["source"] = name.split(".")[0]
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def add_window_features(df: pd.DataFrame, window: int = WINDOW) -> pd.DataFrame:
    """Causal rolling statistics per segment (only past/current rows are used)."""
    out = df.copy()
    grouped = out.groupby("segment", sort=False)
    for col in SENSORS:
        roll = grouped[col].rolling(window, min_periods=1)
        out[f"{col}_rmean"] = roll.mean().reset_index(level=0, drop=True)
        out[f"{col}_rstd"] = roll.std().reset_index(level=0, drop=True).fillna(0.0)
        out[f"{col}_rabsmax"] = (
            grouped[col].apply(lambda s: s.abs().rolling(window, min_periods=1).max())
            .reset_index(level=0, drop=True)
        )
        # Row-to-row change: normal current is a smooth sine, faulty current is jagged.
        diff = grouped[col].diff().fillna(0.0)
        out[f"{col}_rdiffstd"] = (
            diff.groupby(out["segment"]).rolling(window, min_periods=1).std()
            .reset_index(level=0, drop=True).fillna(0.0)
        )
    out["vib_mag"] = np.hypot(out["AI0_Vibration"], out["AI1_Vibration"])
    return out


def feature_columns(df: pd.DataFrame, raw_only: bool = False) -> list[str]:
    if raw_only:
        return SENSORS
    return [c for c in df.columns if c.startswith(tuple(SENSORS)) or c == "vib_mag"]
