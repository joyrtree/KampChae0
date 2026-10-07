"""G4 failure-map discriminating checks for backbone B (development evidence only).

1. Validation leave-one-out threshold fragility: drop one of the 120 validation bursts,
   refit fit_policy_amended at budget 1 on the remaining 119, re-read the 21 abnormal
   bursts (selection-block reads) -> which first-alarm prefixes change.
2. Within-day control, both directions (EXP-010 driver unchanged): alarm ids by the
   train-derived current x vibration cell, and the cell composition of fit vs report.
3. Score trace and channel decomposition of the missed ids 3, 8, 18 at n = 5..10
   (ModelB fitted on normal train at each n, as in the EXP-003b sweep). IN-SAMPLE reads:
   these ids were read at G2.
4. Whole-burst current mean (manifest mean_AI2; reporting statistic, never a model input)
   by block.

Run:  PYTHONPATH=src python research/experiments/EXP-003b/analysis/b_failure_map_checks.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import SIGNALS
from kamp.exp003_r2_table import prefix_rms
from kamp.exp003b_r2_table_revised import fit_policy_amended
from kamp.exp004_failure_readout import POLICY_NS, TRAIN, VAL, ModelB, policy_alarm, score_all
from kamp.exp010_robustness import WITHIN_DAY, _score_region
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

OUT = Path(__file__).resolve().parent / "out"
CURRENT_EDGES = (89.210055, 131.1248)
VIB_EDGES = (0.076301, 0.137429)


def cell(v, n):
    R = prefix_rms(v, n)
    cur, vib = R[:, 2], np.fmax(R[:, 0], R[:, 1])
    lab = lambda x, e: np.where(np.isnan(x), "uneval", np.where(x <= e[0], "LOW", np.where(x <= e[1], "MID", "HIGH")))
    return pd.Series(lab(cur, CURRENT_EDGES), index=v.index) + " x " + pd.Series(lab(vib, VIB_EDGES), index=v.index)


def main() -> None:
    scored, _ = score_all()
    samples = load_all_canonical_bursts()
    man = load_manifest()
    val = scored[(scored.recording == "normal") & scored.burst.between(*VAL)]
    abn = scored[scored.recording == "abnormal"]

    # 1. LOO fragility
    base = fit_policy_amended(val, 1, POLICY_NS)["thresholds"]
    ref = policy_alarm(abn, base, POLICY_NS).set_index("burst")["first_alarm_n"]
    rows = []
    for bid in val.burst:
        p = fit_policy_amended(val[val.burst != bid], 1, POLICY_NS)
        fa = policy_alarm(abn, p["thresholds"], POLICY_NS).set_index("burst")["first_alarm_n"]
        ch = [(int(b), ref[b], fa[b]) for b in ref.index
              if not ((np.isnan(ref[b]) and np.isnan(fa[b])) or ref[b] == fa[b])]
        rows.append({"dropped_val_burst": int(bid), **{f"thr_k{k}": round(p["thresholds"][k], 4) for k in POLICY_NS},
                     "n_abnormal_changed": len(ch), "changes": str(ch),
                     "TP_of_21": int((~fa.isna()).sum()),
                     "first_k2": int((fa == 2).sum()), "first_k3": int((fa == 3).sum()), "first_k4": int((fa == 4).sum())})
    loo = pd.DataFrame(rows)
    loo.to_csv(OUT / "b_val_loo_threshold_fragility.csv", index=False)
    print(loo[loo.n_abnormal_changed > 0].to_string())
    print("LOO distinct threshold vectors:", loo[["thr_k2", "thr_k3", "thr_k4"]].drop_duplicates().shape[0])

    # 2. within-day both directions, by cell
    vs = {k: build_v_n(k, samples, man) for k in POLICY_NS}
    cells = pd.Series(cell(vs[4], 4).to_numpy(), index=vs[4].burst_id)
    out = []
    for direction, spec in WITHIN_DAY.items():
        wd = _score_region("B", 0, vs, spec["fit"], POLICY_NS)
        thr_f = wd[(wd.recording == "normal") & wd.burst.between(*spec["thr"])]
        rep_f = wd[(wd.recording == "normal") & wd.burst.between(*spec["report"])]
        fit_f = wd[(wd.recording == "normal") & wd.burst.between(*spec["fit"])]
        for bud in (1, 6):
            b = int(np.floor(bud / 120 * len(thr_f)))
            a = policy_alarm(rep_f, fit_policy_amended(thr_f, b, POLICY_NS)["thresholds"], POLICY_NS)
            a["cell"] = cells.loc[a.burst_id].to_numpy()
            for c, g in a.groupby("cell"):
                out.append({"direction": direction, "nominal_budget": f"{bud}/120", "cell": c,
                            "alarms": int(g.alarm.sum()), "report_exposure": len(g),
                            "fit_exposure": int((cells.loc[fit_f.burst_id] == c).sum()),
                            "thr_slice_exposure": int((cells.loc[thr_f.burst_id] == c).sum())})
    wdc = pd.DataFrame(out)
    wdc.to_csv(OUT / "b_within_day_both_by_cell.csv", index=False)
    print(wdc.to_string())

    # 3. missed ids 3, 8, 18 at n = 2..10 (per-n single-check score vs val max, channel shares)
    tr_rows = []
    for n in range(2, 11):
        v = build_v_n(n, samples, man).set_index("burst_id")
        tr = v[(v.recording == "normal") & v.burst.between(*TRAIN) & v.evaluable]
        mb = ModelB(tr[FEATURE_COLS].to_numpy(float))
        vv = v[(v.recording == "normal") & v.burst.between(*VAL) & v.evaluable]
        sval = mb.score(vv[FEATURE_COLS].to_numpy(float))
        for bid in ("A003", "A008", "A018"):
            if not v.loc[bid, "evaluable"]:
                continue
            z = ((v.loc[bid, FEATURE_COLS].to_numpy(float) - mb.mu_) / mb.sd_) - mb.center_
            c = z * (mb.prec_ @ z)
            s = c.sum()
            r = {"burst_id": bid, "n": n, "score": round(s, 3), "val_max": round(sval.max(), 3),
                 "val_ge": int((sval >= s).sum()), "val_evaluable": len(sval),
                 "top_abs_z_feature": FEATURE_COLS[int(np.argmax(np.abs(z)))], "top_abs_z": round(float(np.abs(z).max()), 2)}
            for i, ch in enumerate(SIGNALS):
                r[f"share_{ch}"] = round(c[i * 5:(i + 1) * 5].sum() / s, 2)
            tr_rows.append(r)
    trace = pd.DataFrame(tr_rows)
    trace.to_csv(OUT / "b_missed_trace_n2_10.csv", index=False)
    print(trace.to_string())

    # 4. whole-burst current mean by block (reporting statistic only)
    m = pd.read_csv(Path(__file__).resolve().parents[4] / "data/processed/split_manifest_v1.csv")
    blocks = [("normal train 0-351", (m.recording == "normal") & m.burst.between(*TRAIN)),
              ("normal val 352-471", (m.recording == "normal") & m.burst.between(*VAL)),
              ("abnormal A 0-6", (m.recording == "abnormal") & m.burst.between(0, 6)),
              ("abnormal B 7-13", (m.recording == "abnormal") & m.burst.between(7, 13)),
              ("abnormal C 14-20", (m.recording == "abnormal") & m.burst.between(14, 20))]
    wb = pd.DataFrame([{"block": nm, "bursts": int(msk.sum()),
                        "mean_AI2_p05": round(m.loc[msk, "mean_AI2"].quantile(.05), 1),
                        "mean_AI2_median": round(m.loc[msk, "mean_AI2"].median(), 1),
                        "mean_AI2_p95": round(m.loc[msk, "mean_AI2"].quantile(.95), 1),
                        "mean_AI2_max_abs": round(m.loc[msk, "mean_AI2"].abs().max(), 1),
                        "rms_AI2_median": round(m.loc[msk, "rms_AI2"].median(), 1)} for nm, msk in blocks])
    wb.to_csv(OUT / "b_whole_burst_current_mean_by_block.csv", index=False)
    print(wb.to_string())


if __name__ == "__main__":
    main()
