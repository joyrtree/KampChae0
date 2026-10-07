# 역할: 1.2절·표 1-3: 시간축 점검(샘플 간격, 사이클 누락·끊김, 1버스트=1사이클 비율, 불규칙 버스트의 점수·경보)
"""Report section 1.2 / table 1-3: time-axis check of the burst (cycle) structure.

Recomputes, from the raw files and the frozen split manifest, every number the report gives
for the time axis: sample spacing inside bursts, the gap-rule range that leaves the burst count
unchanged, the start-to-start period, the 50-sample cap, the share of wall-clock time without
data, cycles that were not recorded (start gap of about two periods), recordings that stopped
after a few samples and restarted about 2 s later (one cycle split over two bursts), and whether
those irregular bursts carry different PACE scores or alarms.

Reads only: data/raw, data/processed/burst_split_manifest.csv, and the PACE scores / within-day
alarms written by kamp.operating_point_audit (outputs/sec2_operating_point_audit/run1). Fits nothing; deterministic.

    PYTHONPATH=src python -m kamp.time_axis_check
"""
from __future__ import annotations

import ast
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import (PROC, assign_bursts, canonicalize, drop_exact_duplicate_rows, load_raw)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "sec1_time_axis_check"
AUDIT = ROOT / "outputs" / "sec2_operating_point_audit" / "run1"
FILES = {"normal": "press_data_normal.csv", "abnormal": "outlier_data.csv"}
SAMPLE_S = 0.1
GAP_GRID = np.round(np.arange(0.11, 1.545, 0.01), 2)  # candidate burst-split rules, s
MISSING_CYCLE_S = 12.0     # start gap above 1.5 periods -> one cycle not recorded
RESTART_S = 6.0            # start gap below 0.75 period -> recording restarted inside a cycle
FRONT_MAX_SAMPLES = 22     # stopped recordings observed in this data: 1-22 samples
FRAGMENT_MAX_SAMPLES = 3


def _samples(recording: str) -> pd.DataFrame:
    df, _ = drop_exact_duplicate_rows(canonicalize(load_raw(FILES[recording])))
    return df


def spacing_table() -> pd.DataFrame:
    rows = []
    for rec in FILES:
        df = _samples(rec)
        dt = df["ts"].diff().dt.total_seconds().dropna().to_numpy()
        inside = dt[dt <= 0.2]
        counts = {g: int(assign_bursts(df, g)["burst"].nunique()) for g in GAP_GRID}
        same = sorted(g for g, c in counts.items() if c == counts[0.2])
        rows.append(dict(
            recording=rec, rows_after_dedup=len(df), intervals_inside_bursts=len(inside),
            intervals_exactly_0_1s=int(np.isclose(inside, SAMPLE_S, atol=1e-6).sum()),
            intervals_between_0_1_and_1_5s=int(((dt > SAMPLE_S + 1e-6) & (dt < 1.5)).sum()),
            smallest_gap_between_bursts_s=round(float(dt[dt > 0.2].min()), 3),
            bursts_at_0_2s_rule=counts[0.2],
            gap_rules_tested=f"{GAP_GRID[0]:.2f}-{GAP_GRID[-1]:.2f} s step 0.01",
            gap_rules_with_same_burst_count=f"{same[0]:.2f}-{same[-1]:.2f} s ({len(same)}/{len(GAP_GRID)})"))
    return pd.DataFrame(rows)


def burst_table(manifest: pd.DataFrame) -> pd.DataFrame:
    """One row per burst with its start-gap context and irregularity kind (normal only can be irregular)."""
    out = []
    for rec, d in manifest.groupby("recording", sort=False):
        d = d.sort_values("burst").reset_index(drop=True)
        s = (pd.to_datetime(d.start_ts) - pd.to_datetime(d.start_ts).iloc[0]).dt.total_seconds().to_numpy()
        n = d.n_samples.to_numpy()
        prev_gap = np.r_[np.nan, np.diff(s)]
        next_gap = np.r_[np.diff(s), np.nan]
        period = float(np.median(np.diff(s)))
        kind = np.array(["regular"] * len(d), dtype=object)
        span = np.full(len(d), np.nan)
        for i in range(len(d) - 1):
            if n[i] <= FRONT_MAX_SAMPLES and next_gap[i] < RESTART_S:
                kind[i], kind[i + 1] = "split_front", "split_back"
                if 0 < i and i + 2 < len(d):
                    span[i] = (s[i + 2] - s[i - 1]) / period
        kind[(prev_gap > MISSING_CYCLE_S) & (kind == "regular")] = "after_missing_cycle"
        out.append(pd.DataFrame(dict(
            recording=rec, burst=d.burst, burst_id=d.burst_id, split=d.split, n_samples=n,
            start_gap_prev_s=np.round(prev_gap, 3), start_gap_next_s=np.round(next_gap, 3), kind=kind,
            front_fragment_1_3_samples=(kind == "split_front") & (n <= FRAGMENT_MAX_SAMPLES),
            span_prev_start_to_after_restart_in_periods=np.round(span, 3))))
    return pd.concat(out, ignore_index=True)


def cycle_summary(manifest: pd.DataFrame, bursts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rec, d in manifest.groupby("recording", sort=False):
        st = pd.to_datetime(d.sort_values("burst").start_ts)
        en = pd.to_datetime(d.sort_values("burst").end_ts)
        gaps = st.diff().dt.total_seconds().dropna()
        span = (en.iloc[-1] - st.iloc[0]).total_seconds()
        b = bursts[bursts.recording == rec]
        fronts = b[b.kind == "split_front"]
        backs = b[b.kind == "split_back"]
        miss = b[b.kind == "after_missing_cycle"]
        regular = len(b) - len(fronts) - len(backs)
        rows.append(dict(
            recording=rec, bursts=len(d), record_minutes=round(span / 60, 2),
            start_interval_median_s=round(float(gaps.median()), 3),
            start_interval_min_s=round(float(gaps.min()), 3), start_interval_max_s=round(float(gaps.max()), 3),
            bursts_at_50_sample_cap=int((d.n_samples == 50).sum()),
            share_of_time_without_data=round(1 - d.n_samples.sum() * SAMPLE_S / span, 3),
            missing_cycles=len(miss),
            missing_cycle_start_gap_s=(f"{miss.start_gap_prev_s.min():.1f}-{miss.start_gap_prev_s.max():.1f}"
                                       if len(miss) else ""),
            restarts_inside_a_cycle=len(fronts),
            stopped_after_samples=(f"{fronts.n_samples.min()}-{fronts.n_samples.max()}" if len(fronts) else ""),
            restart_after_s=(f"{fronts.start_gap_next_s.min():.1f}-{fronts.start_gap_next_s.max():.1f}"
                             if len(fronts) else ""),
            front_fragments_1_3_samples=int(fronts.front_fragment_1_3_samples.sum()),
            fragment_span_in_periods=(
                f"{fronts[fronts.front_fragment_1_3_samples].span_prev_start_to_after_restart_in_periods.min():.2f}-"
                f"{fronts[fronts.front_fragment_1_3_samples].span_prev_start_to_after_restart_in_periods.max():.2f}"
                if len(fronts) else ""),
            one_burst_one_cycle=f"{regular}/{len(b)}", one_burst_one_cycle_share=round(regular / len(b), 3)))
    return pd.DataFrame(rows)


def short_bursts(bursts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for k in (1, 2, 3):
        b = bursts[bursts.n_samples == k]
        rows.append(dict(n_samples=k, bursts=len(b), normal=int((b.recording == "normal").sum()),
                         abnormal=int((b.recording == "abnormal").sum()),
                         normal_split_front_fragments=int(((b.recording == "normal") & (b.kind == "split_front")).sum())))
    return pd.DataFrame(rows)


def _ids(text: str) -> set[int]:
    return set(ast.literal_eval(text))


def effect_table(bursts: pd.DataFrame) -> pd.DataFrame:
    """Do the irregular bursts carry different PACE scores or alarms? (PACE = the frozen G3 B)."""
    nb = bursts[bursts.recording == "normal"].set_index("burst")
    back = set(nb.index[nb.kind == "split_back"])
    irregular = set(nb.index[nb.kind != "regular"])
    rows = []
    sc = pd.read_csv(AUDIT / "scores_frozen_protocol.csv")
    sc = sc[sc.recording.eq("normal") & sc.eval_n4].set_index("burst")
    train = [b for b in sc.index if b <= 351]
    for group, ids in (("split_back", [b for b in train if b in back]),
                       ("regular", [b for b in train if b not in irregular])):
        rows.append(dict(view="train 0-351, PACE score at 0.3 s (n=4), in-sample fit", group=group,
                         bursts=len(ids), value=f"{float(sc.loc[ids, 'score_n4'].median()):.2f}",
                         unit="median Mahalanobis score"))
    a9 = pd.read_csv(AUDIT / "A9_within_day_report.csv")
    for _, r in a9[a9.direction.eq("forward")].iterrows():
        alarms = _ids(r.report_alarm_ids)
        block = [b for b in range(176, 352)]
        for group, ids in (("split_back", [b for b in block if b in back]),
                           ("regular", [b for b in block if b not in irregular])):
            rows.append(dict(view=f"same-day forward control (report 176-351), budget {r.nominal_budget}",
                             group=group, bursts=len(ids), value=str(len(alarms & set(ids))), unit="alarmed bursts"))
    a2 = pd.read_csv(AUDIT / "A2_budget_union.csv")
    val_irregular = [b for b in range(352, 472) if b in irregular]
    for budget, r in a2.drop_duplicates("budget").set_index("budget").iterrows():
        rows.append(dict(view=f"validation 352-471, budget {budget}", group="irregular (split or after missing cycle)",
                         bursts=len(val_irregular), value=str(len(_ids(r.union_ids) & set(val_irregular))),
                         unit="alarmed bursts"))
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = pd.read_csv(PROC / "burst_split_manifest.csv")
    bursts = burst_table(manifest)
    spacing_table().to_csv(OUT / "sample_spacing_and_gap_rule.csv", index=False)
    cycle_summary(manifest, bursts).to_csv(OUT / "cycle_structure_summary.csv", index=False)
    bursts.to_csv(OUT / "bursts_with_irregularity.csv", index=False)
    short_bursts(bursts).to_csv(OUT / "short_bursts.csv", index=False)
    effect_table(bursts).to_csv(OUT / "irregular_bursts_scores_and_alarms.csv", index=False)
    for f in sorted(OUT.glob("*.csv")):
        print(f"wrote {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
