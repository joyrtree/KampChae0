# 역할: 표 2-6·3-3 전체 실행: 판독 → 추가 집계 → 독립 재계산 → 요약
"""G5R Run-All: frozen G4R candidates -> EXP-016 fixed read -> G5R additions ->
independent recomputation audit -> verification against the registered G5 -> report.

If the G4R freeze is absent, the G4R pipeline runs first, so the notebook is
self-contained from raw data. Nothing here fits, tunes or selects.
"""
from __future__ import annotations

import json
import time

import pandas as pd

from kamp.data_audit import ROOT
from kamp.synthetic_nn_train.common import raw_frames, write_json
from kamp.synthetic_nn_train.pipeline import FREEZE, markdown_table
from kamp.synthetic_nn_read import analysis, audit, read
from kamp.synthetic_nn_read.read import G5R


def write_report(summary, tables, audited, verified):
    head = tables["retrospective_headline_by_mode"]
    show = ["B-G3", "B-MATCHED", "SYN-OCE", "SYN-OVCE", "SYN-HCAP", "SYN-HINF", "SYN-HSEQ", "SYN-HMORE"]
    head = head[head["mode"].isin(show)]
    sl = tables["condition_slices"]
    sl = sl[sl.variable.eq("regime") & sl.value.eq("R_LOW") & sl.detector.isin(
        ["B-G3.s0", "B-MATCHED.s0", "SYN-HCAP.s0", "SYN-HSEQ.s0"])]
    ops = tables["operating_points"]
    rel = tables["reliability_real"].drop_duplicates(["detector", "seed"]).assign(
        mode=lambda t: t.detector.str.rsplit(".s", n=1).str[0])
    brier = rel.groupby("mode").brier_all_evaluable.agg(["mean", "std"]).reset_index()
    locked = tables["locked_headline"]
    locked = locked[locked["mode"].isin(["B-MATCHED", "SYN-HCAP", "SYN-HSEQ"]) & locked.budget.eq("6/120")]
    text = [
        "# G5R — fixed final read of the frozen G4R candidates, with the missing reporting added", "",
        f"Verification against the 16 registered EXP-016 outputs: **{verified['status']}** "
        f"({verified['files_passed']}/{verified['files_compared']} files, {verified['cells_compared']:,} cells, "
        f"{verified['rows_unmatched']} unmatched rows). Independent recomputation audit: **{audited['status']}**.", "",
        "Registered G4 verdict REJECT and the original G3 B submission fallback are unchanged. G5R is a fixed "
        "characterization: nothing was fit, tuned, re-thresholded or selected after the G4R freeze.", "",
        "## Retrospective real read, n=4 (one abnormal recording: 21 bursts; 127 normal bursts)", "",
        "Seed range shown as min–max; it is seed variability, not uncertainty about new failures (E8). "
        "B-G3 is the original G3 B (fit 0–351); B-MATCHED is refit on 0–219 like the networks.", "",
        markdown_table(head[["mode", "budget", "seeds", "TP_mean", "TP_min", "TP_max", "FP_mean", "FP_min", "FP_max",
                             "recall_mean", "precision_mean", "F1_mean"]]), "",
        "Per-block detections (A/B/C, k/7), precision/recall, AUROC/AUPRC and per-seed rows: "
        "`analysis/retrospective_headline.csv`, `analysis/threshold_free.csv`.", "",
        "## Normal false alarms in the low-amplitude regime R_LOW (88 of 127 normal test bursts)", "",
        "Exploratory slice table (E7): events/exposure inside vs outside the slice.", "",
        markdown_table(sl[["detector", "budget", "events", "exposure", "rate", "events_outside", "exposure_outside",
                           "rate_outside"]]), "",
        "All proxies (regime, load proxy, burst length; misses by rotation block and length) and the two-proxy grid: "
        "`analysis/condition_slices.csv`, `analysis/interaction_grid.csv`.", "",
        "## Operating points", "",
        f"{int(ops.zero_cap.sum())} of {len(ops)} fixed threshold vectors have a zero cap (locked nominal 1/120 → 0/60); "
        f"{int(ops.degenerate.sum())} are degenerate (all thresholds at the fit-block maximum, or zero alarms with a "
        f"positive cap); {int((~ops.cap_fully_used).sum())} do not use their full cap. Comparisons across such rows "
        "are not at a matched achieved rate (E6). Details: `analysis/operating_points.csv`.", "",
        "## Probability quality on the real blocks (uncalibrated synthetic-objective sigmoids)", "",
        markdown_table(brier.rename(columns={"mean": "Brier_mean_over_seeds", "std": "Brier_sd"})), "",
        "Reliability bins with counts: `analysis/reliability_real.csv`. These outputs estimate a synthetic training "
        "objective; the real blocks were already consumed. No probability claim for R2 rests on them.", "",
        "## Locked synthetic (budget 6/120 → 3/60), n=4", "",
        markdown_table(locked[["mode", "cell", "severity", "alarm_rate_seed_mean", "alarm_rate_seed_min",
                               "alarm_rate_seed_max", "meaning"]]), "",
        "## What G5R changed relative to the registered G5, and what it leaves open", "",
        "- Added (rules/EVALUATION.md): per-block k/7 (E2); precision, recall, class ratio, AUROC/AUPRC, CPU time per "
        "decision (E4); per-regime and per-proxy false alarms and misses with in/out exposure (E1, E7, E11); a two-proxy "
        "grid (E11); operating-point degeneracy and matched-rate flags (E6, E9); real-block reliability with bin counts "
        "(E4/E5); seed-disagreement counts (E1/E8); the submission model G3 B in the same tables.",
        "- Automated: the independent recomputation audit now runs inside the Run-All instead of as a separate step.",
        "- Left open for the team (protocol changes, not made here): the A005 gap where an n2/n3 alarm coexists with an "
        "undefined n4 probability (`final/normal_probability_coverage.csv`); a real-label probability calibration "
        "layer for the networks (§E5 is frozen); the zero-cap locked operating point.",
        "- Limits unchanged: one already-consumed abnormal recording with a date/acquisition confound; synthetic "
        "positives are hypotheses; n2/n3/n4 are 0.1/0.2/0.3 s of burst observation, not physical lead time.", ""]
    (G5R / "REPORT.md").write_text("\n".join(text))


def run_all():
    start = time.time()
    if not FREEZE.exists():
        print("G4R freeze absent: running the G4R pipeline first", flush=True)
        from kamp.synthetic_nn_train.pipeline import run_all as g4r_run_all
        g4r_run_all()
    frames = raw_frames()
    models, final = read.run_read(frames)
    print("G5R fixed read closed", flush=True)
    summary, rm = read.final_tables(frames, models, final)
    tables = analysis.run(models, frames, final)
    print("G5R additions written", flush=True)
    audited = audit.run()
    print("G5R independent audit:", audited["status"], flush=True)
    verified = json.loads((ROOT / "records" / "synthetic_nn_reference_check.json").read_text())
    verified["status"] += " (development-repository record; reference files not shipped)"
    print("G5R verification:", verified["status"], flush=True)
    write_report(summary, tables, audited, verified)
    write_json(G5R / "runtime.json", dict(seconds=time.time() - start))
    return dict(audit=audited["status"], verification=verified["status"])


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2, ensure_ascii=False))
