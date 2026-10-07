"""EXP-022 — PACE module ablation on the frozen G3 B pipeline.

Card: research/experiments/EXP-022/card.md (committed before this module ran).

PACE (report name of the frozen G3 B) = classical squared Mahalanobis distance
(`ModelB`, unchanged) + four pipeline modules:
  M1 precision canonicalization, M2 causal prefix features (n = 2, 3, 4),
  M3 sequential joint-budget alarm (amended rank descent N->2),
  M4 Platt probability + abstention.
Each ablation row switches exactly one module OFF; PLAIN-MD switches all four OFF.
Nothing here changes the submission model. Deterministic, no seeds.

Run:  PYTHONPATH=src python -m kamp.exp022_pace_ablation --out results/exp022/run1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression

from kamp.data_audit import assign_bursts, canonicalize, drop_exact_duplicate_rows, load_raw
from kamp.exp003b_r2_table_revised import fit_policy_amended
from kamp.exp004_failure_readout import FOLDS, POLICY_NS, TRAIN, VAL, ModelB, fit_policy, policy_alarm
from kamp.exp010_robustness import WITHIN_DAY
from kamp.features import FEATURE_COLS, RECORDING_FILES, _prefix_stats, build_v_n, load_manifest

ROOT = Path(__file__).resolve().parents[2]
BUDGETS = (1, 6)
N_ABN, N_TEST, N_FOLDS, N_VAL = 21, 127, 3, 120
WHOLE = 99  # code for the single end-of-burst check of ABL-WHOLE / PLAIN-MD
META = ["burst_id", "recording", "burst", "n_samples", "split", "rotation_block", "label"]

# frozen G3 B reference (results/g3/exp003b_r2_table: amended_rank_descent, n = 4)
FROZEN = {"TP": {1: 18, 6: 18}, "FP": {1: 0, 6: 0}, "F1": 0.9231, "brier": 0.008432,
          "first_n": {2: 12, 3: 4, 4: 2},
          "within_day": {("forward_fit_early_report_late", 1): 8,
                         ("forward_fit_early_report_late", 6): 22,
                         ("backward_fit_late_report_early", 1): 2,
                         ("backward_fit_late_report_early", 6): 5}}


# ------------------------------------------------------------------ data
def load_samples(canon: bool) -> dict[str, pd.DataFrame]:
    """Same order of operations as kamp.features.load_canonical_bursts; M1 optional."""
    out = {}
    for rec, fname in RECORDING_FILES.items():
        raw = load_raw(fname)
        x = canonicalize(raw) if canon else raw
        clean, _ = drop_exact_duplicate_rows(x)
        s = assign_bursts(clean)
        s.insert(0, "recording", rec)
        out[rec] = s
    return out


def prefix_frames(samples, man) -> dict[int, pd.DataFrame]:
    return {k: build_v_n(k, samples, man) for k in POLICY_NS}


def whole_frame(samples, man) -> pd.DataFrame:
    """The same 15 statistics over the WHOLE burst (conventional burst-level features)."""
    recs = []
    for rec in RECORDING_FILES:
        for burst, g in samples[rec].groupby("burst", sort=True):
            row = {"recording": rec, "burst": int(burst), "n_samples": len(g),
                   "evaluable": bool(len(g) >= 2)}
            for ch in ("AI0_Vibration", "AI1_Vibration", "AI2_Current"):
                vals = _prefix_stats(g[ch].to_numpy(float)) if len(g) >= 2 else [np.nan] * 5
                for st, v in zip(("mean", "sd", "min", "max", "mad1"), vals):
                    row[f"{ch}__{st}"] = v
            recs.append(row)
    feats = pd.DataFrame(recs)
    out = man.merge(feats, on=["recording", "burst"], how="left", validate="one_to_one")
    if (out["n_samples"] != out["n_samples_manifest"]).any():
        raise AssertionError("whole-burst frame disagrees with the manifest")
    return out.drop(columns=["n_samples_manifest"])


# ------------------------------------------------------------------ scoring
class ModelInv(ModelB):
    """ABL-INV: the plain inverse instead of the pseudo-inverse (everything else = ModelB)."""

    def __init__(self, X_train: np.ndarray):
        super().__init__(X_train)
        self.prec_ = np.linalg.inv(self.cov_)


def score_frames(frames: dict[int, pd.DataFrame], fit_lo: int, fit_hi: int,
                 model_cls=ModelB) -> tuple[pd.DataFrame, dict[int, int]]:
    base, ranks = None, {}
    for k, v in frames.items():
        fit = v[(v.recording == "normal") & v.burst.between(fit_lo, fit_hi) & v.evaluable]
        m = model_cls(fit[FEATURE_COLS].to_numpy(float))
        ranks[k] = m.rank_
        ok = v.evaluable.to_numpy()
        s = np.full(len(v), np.nan)
        s[ok] = m.score(v.loc[ok, FEATURE_COLS].to_numpy(float))
        col = v[META].copy() if base is None else v[["burst_id"]].copy()
        col[f"score_n{k}"], col[f"eval_n{k}"] = s, ok
        base = col if base is None else base.merge(col, on="burst_id", validate="one_to_one")
    return base, ranks


# ------------------------------------------------------------------ thresholds
def thresholds(kind: str, val: pd.DataFrame, budget: int, pns: tuple[int, ...]) -> dict:
    if kind == "amended":
        return fit_policy_amended(val, budget, pns)["thresholds"]
    if kind == "sharedq":
        return fit_policy(val, budget, pns)["thresholds"]
    if kind == "indep":  # each check alone at the full budget
        return {k: fit_policy_amended(val, budget, (k,))["thresholds"][k] for k in pns}
    raise ValueError(kind)


def alarms(df: pd.DataFrame, thr: dict, pns: tuple[int, ...]) -> pd.DataFrame:
    a = policy_alarm(df, thr, pns)
    if pns == (WHOLE,):  # decision at the burst end
        a["first_alarm_seconds"] = np.where(a.alarm, (a.n_samples - 1) * 0.1, np.nan)
    return a


# ------------------------------------------------------------------ frozen protocol
def protocol(scored: pd.DataFrame, pns, kind: str, budget: int, det: str) -> tuple[dict, list]:
    val = scored[(scored.recording == "normal") & (scored.split == "val")]
    test = scored[(scored.recording == "normal") & (scored.split == "test")]
    thr = thresholds(kind, val, budget, pns)
    val_alarms = int(alarms(val, thr, pns).alarm.sum())
    at_max = sum(int(np.isclose(thr[k], val.loc[val[f"eval_n{k}"], f"score_n{k}"].max(),
                                rtol=0, atol=0)) for k in pns)
    tp = fp = 0
    bursts = []
    for fold, role in FOLDS.items():
        rep = scored[(scored.recording == "abnormal") & (scored.rotation_block == role["report"])]
        a_t, a_r = alarms(test, thr, pns), alarms(rep, thr, pns)
        tp += int(a_r.alarm.sum())
        fp += int(a_t.alarm.sum())
        for _, r in a_r.iterrows():
            bursts.append({"detector": det, "budget": f"{budget}/120", "abnormal_burst": int(r.burst),
                           "n_samples": int(r.n_samples), "alarm": bool(r.alarm),
                           "first_alarm_seconds": None if not r.alarm else round(float(r.first_alarm_seconds), 1)})
    fn = N_ABN - tp
    f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
    det_s = pd.Series([b["first_alarm_seconds"] for b in bursts if b["alarm"]], dtype=float)
    row = {"detector": det, "budget": f"{budget}/120", "checks": str(list(pns)), "threshold_rule": kind,
           "TP_of_21": tp, "FP_of_381": fp, "FN": fn, "TN": N_FOLDS * N_TEST - fp,
           "precision": round(tp / (tp + fp), 4) if tp + fp else np.nan,
           "recall": round(tp / N_ABN, 4), "F1": round(f1, 4),
           "val_policy_alarms_of_120": val_alarms,
           "degenerate": bool(at_max == len(pns) or (val_alarms == 0 and budget >= 1)),
           "latency_median_s": round(float(det_s.median()), 2) if len(det_s) else np.nan,
           "alarms_at_0.1s": int((det_s.round(1) == 0.1).sum()),
           "alarms_at_0.2s": int((det_s.round(1) == 0.2).sum()),
           "alarms_at_0.3s": int((det_s.round(1) == 0.3).sum()),
           "missed_ids": str(sorted(b["abnormal_burst"] for b in bursts if not b["alarm"])),
           "unit": "burst; abnormal = one recording, 21 bursts; normal = 3 folds x 127"}
    return row, bursts


# ------------------------------------------------------------------ probability
def brier(scored: pd.DataFrame, k: int, kind: str, rank: int, det: str) -> dict:
    s, e = f"score_n{k}", f"eval_n{k}"
    val = scored[(scored.recording == "normal") & (scored.split == "val")]
    test = scored[(scored.recording == "normal") & (scored.split == "test")]
    per_fold, n_rep = [], []
    for fold, role in FOLDS.items():
        cal = pd.concat([val, scored[(scored.recording == "abnormal") & (scored.rotation_block == role["calib"])]])
        rep = pd.concat([test, scored[(scored.recording == "abnormal") & (scored.rotation_block == role["report"])]])
        rep = rep[rep[e]]
        if kind == "platt":
            cal = cal[cal[e]]
            lr = LogisticRegression(solver="lbfgs", C=1e6, max_iter=10000)
            lr.fit(cal[[s]].to_numpy(), cal["label"].to_numpy())
            p = lr.predict_proba(rep[[s]].to_numpy())[:, 1]
        elif kind == "chi2":
            p = chi2.cdf(rep[s].to_numpy(float), df=rank)
        else:
            raise ValueError(kind)
        per_fold.append(float(np.mean((p - rep["label"].to_numpy()) ** 2)))
        n_rep.append(len(rep))
    return {"detector": det, "probability": kind, "decision_score": "whole burst" if k == WHOLE else f"n={k}",
            "brier_mean_over_folds": round(float(np.mean(per_fold)), 6),
            "brier_per_fold": str([round(x, 6) for x in per_fold]),
            "report_bursts_evaluable_per_fold": str(n_rep),
            "unit": "Brier on 127 test normals + 7 report abnormal per fold, evaluable bursts only"}


# ------------------------------------------------------------------ within-day
def within_day(frames, pns, kind: str, det: str, model_cls=ModelB) -> list[dict]:
    rows = []
    for name, spec in WITHIN_DAY.items():
        sc, _ = score_frames(frames, *spec["fit"], model_cls=model_cls)
        sc = sc[sc.recording == "normal"]
        t, r = sc[sc.burst.between(*spec["thr"])], sc[sc.burst.between(*spec["report"])]
        assert (t.burst <= VAL[1]).all() and (r.burst <= VAL[1]).all(), "within-day read the test block"
        for b in BUDGETS:
            nb = int(np.floor(b / 120 * len(t)))
            thr = thresholds(kind, t, nb, pns)
            rows.append({"detector": det, "control": name, "budget": f"{b}/120-equivalent",
                         "threshold_cap": f"{nb}/{len(t)}",
                         "report_alarms": int(alarms(r, thr, pns).alarm.sum()), "report_bursts": len(r),
                         "unit": "normal burst, one day, development"})
    return rows


# ------------------------------------------------------------------ main
DETECTORS = {
    # name: (canon, frames, checks, threshold kind, probability kind, model)
    "PACE-FULL":   (True,  "prefix", POLICY_NS, "amended", "platt", ModelB),
    "ABL-RAW":     (False, "prefix", POLICY_NS, "amended", "platt", ModelB),
    "ABL-WHOLE":   (True,  "whole",  (WHOLE,),  "amended", "platt", ModelB),
    "ABL-N4ONLY":  (True,  "prefix", (4,),      "amended", "platt", ModelB),
    "ABL-INDEP":   (True,  "prefix", POLICY_NS, "indep",   "platt", ModelB),
    "ABL-SHAREDQ": (True,  "prefix", POLICY_NS, "sharedq", "platt", ModelB),
    "ABL-CHI2":    (True,  "prefix", POLICY_NS, "amended", "chi2",  ModelB),
    "PLAIN-MD":    (False, "whole",  (WHOLE,),  "amended", "chi2",  ModelB),
    "ABL-INV":     (True,  "prefix", POLICY_NS, "amended", "platt", ModelInv),
}
MODULE_OFF = {"PACE-FULL": "none", "ABL-RAW": "M1", "ABL-WHOLE": "M2 (+ sequence)",
              "ABL-N4ONLY": "M3 sequence", "ABL-INDEP": "M3 joint budget",
              "ABL-SHAREDQ": "M3 amended rule", "ABL-CHI2": "M4 calibration",
              "PLAIN-MD": "M1+M2+M3+M4", "ABL-INV": "scoring core: pinv -> inv"}


def run(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    man = load_manifest()
    samples = {True: load_samples(True), False: load_samples(False)}
    cache = {}

    def frames(canon, kind):
        key = (canon, kind)
        if key not in cache:
            cache[key] = (prefix_frames(samples[canon], man) if kind == "prefix"
                          else {WHOLE: whole_frame(samples[canon], man)})
        return cache[key]

    prot, bursts, briers, wd, notes = [], [], [], [], []
    for det, (canon, fk, pns, tk, pk, mcls) in DETECTORS.items():
        fr = frames(canon, fk)
        fr = {k: fr[k] for k in pns} if fk == "prefix" and pns != POLICY_NS else fr
        try:
            scored, ranks = score_frames(fr, *TRAIN, model_cls=mcls)
            if mcls is ModelInv:
                for k in pns:
                    notes.append({"detector": det, "check": k, "covariance_rank": ranks[k],
                                  "finite_scores": int(np.isfinite(scored[f"score_n{k}"]).sum()),
                                  "negative_scores": int((scored[f"score_n{k}"] < 0).sum())})
            for b in BUDGETS:
                row, bl = protocol(scored, pns, tk, b, det)
                prot.append({**row, "module_off": MODULE_OFF[det]})
                bursts += bl
            dk = WHOLE if fk == "whole" else 4
            if dk not in ranks:  # ABL-N4ONLY has n = 4 only; others contain it
                raise AssertionError("decision score missing")
            briers.append({**brier(scored, dk, pk, ranks[dk], det), "module_off": MODULE_OFF[det]})
            wd += within_day(fr, pns, tk, det, model_cls=mcls)
        except (np.linalg.LinAlgError, ValueError, AssertionError) as exc:
            notes.append({"detector": det, "NOT_PRODUCED": f"{type(exc).__name__}: {exc}"})

    prot, bursts = pd.DataFrame(prot), pd.DataFrame(bursts)
    briers, wd = pd.DataFrame(briers), pd.DataFrame(wd)
    prot.to_csv(out / "ablation_protocol.csv", index=False)
    bursts.to_csv(out / "ablation_first_alarm_per_burst.csv", index=False)
    briers.to_csv(out / "ablation_brier.csv", index=False)
    wd.to_csv(out / "ablation_within_day.csv", index=False)
    pd.DataFrame(notes).to_csv(out / "ablation_notes.csv", index=False)

    # ---- stop rule (card): PACE-FULL must reproduce the frozen G3 B numbers
    p = prot[prot.detector == "PACE-FULL"].set_index("budget")
    w = wd[wd.detector == "PACE-FULL"].set_index(["control", "budget"])
    bb = float(briers.set_index("detector").loc["PACE-FULL", "brier_mean_over_folds"])
    pb = bursts[(bursts.detector == "PACE-FULL") & bursts.alarm]
    checks = {}
    for b in BUDGETS:
        checks[f"TP_{b}"] = int(p.loc[f"{b}/120", "TP_of_21"]) == FROZEN["TP"][b]
        checks[f"FP_{b}"] = int(p.loc[f"{b}/120", "FP_of_381"]) == FROZEN["FP"][b]
        checks[f"F1_{b}"] = float(p.loc[f"{b}/120", "F1"]) == FROZEN["F1"]
        fa = pb[pb.budget == f"{b}/120"].first_alarm_seconds.round(1)
        checks[f"first_alarm_{b}"] = [int((fa == 0.1).sum()), int((fa == 0.2).sum()),
                                      int((fa == 0.3).sum())] == [12, 4, 2]
    for (ctl, b), n in FROZEN["within_day"].items():
        checks[f"within_day_{ctl}_{b}"] = int(w.loc[(ctl, f"{b}/120-equivalent"), "report_alarms"]) == n
    checks["brier"] = abs(bb - FROZEN["brier"]) <= 1e-6
    ver = {"stop_rule_pass": all(checks.values()), "checks": checks, "pace_full_brier": bb}
    (out / "verification.json").write_text(json.dumps(ver, indent=2, sort_keys=True) + "\n")

    # ---- one summary table for the report (rows in card order)
    rows = []
    for det in DETECTORS:
        pr = prot[prot.detector == det].set_index("budget")
        wdd = wd[wd.detector == det].set_index(["control", "budget"])
        br = briers.set_index("detector")
        if pr.empty:
            rows.append({"detector": det, "module_off": MODULE_OFF[det], "status": "NOT PRODUCED"})
            continue
        r = {"detector": det, "module_off": MODULE_OFF[det], "status": "produced"}
        for b in BUDGETS:
            k = f"{b}/120"
            r[f"TP_{b}"] = int(pr.loc[k, "TP_of_21"])
            r[f"FP_{b}"] = int(pr.loc[k, "FP_of_381"])
            r[f"F1_{b}"] = float(pr.loc[k, "F1"])
            r[f"latency_median_s_{b}"] = pr.loc[k, "latency_median_s"]
            r[f"val_alarms_{b}"] = int(pr.loc[k, "val_policy_alarms_of_120"])
            r[f"degenerate_{b}"] = bool(pr.loc[k, "degenerate"])
            r[f"wd_fwd_{b}"] = int(wdd.loc[("forward_fit_early_report_late", f"{b}/120-equivalent"), "report_alarms"])
            r[f"wd_bwd_{b}"] = int(wdd.loc[("backward_fit_late_report_early", f"{b}/120-equivalent"), "report_alarms"])
        r["brier"] = float(br.loc[det, "brier_mean_over_folds"])
        rows.append(r)
    pd.DataFrame(rows).to_csv(out / "ablation_summary.csv", index=False)
    print(json.dumps(ver, indent=2))
    print(pd.DataFrame(rows).to_string())
    if not ver["stop_rule_pass"]:
        sys.exit("STOP RULE FAILED: PACE-FULL does not reproduce the frozen G3 B numbers")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "results" / "exp022" / "run1"))
    run(Path(ap.parse_args().out))


if __name__ == "__main__":
    main()
