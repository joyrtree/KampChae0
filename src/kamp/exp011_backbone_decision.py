"""EXP-011 — selection-safe backbone decision audit (B vs B_MCD vs B2_IF).

WHY THIS EXPERIMENT EXISTS
--------------------------
`research/reviews/G2_holdout_consumption_audit.md` established that normal test block
472-598 AND all three abnormal rotation blocks were read at G2 and that those reads
changed design. **No block in this dataset is `untouched`.** The backbone therefore
cannot be decided on "it won on the report/test numbers". EXP-011 rebuilds the
backbone decision on **train / validation / selection evidence only** and labels every
number it prints with an evidence status:

    selection/development  — abnormal decisions on the fold's SELECTION (calib) block;
                             normal decisions on validation 352-471 or on train-only
                             within-day regions. Legal selection evidence.
    retrospective/report   — abnormal decisions on the fold's REPORT block; normal
                             decisions on test 472-598. Reported for completeness only;
                             these blocks are already consumed, so they may not carry
                             the backbone decision.

The rotation makes the development view possible at no protocol cost: FOLDS assign
calib = B, C, A for folds 1, 2, 3, so pooling the three SELECTION blocks covers all 21
abnormal bursts exactly once, each scored by a detector that never trained on it
(normal-only arms never train on any abnormal burst at all; supervised arms take
positives from the fold's pos_train block, which is disjoint from its calib block).

NOTHING FROZEN IS CHANGED. n = 4 stays the primary prefix, the n = 2..10 sweep stays a
sensitivity, the normal split, the 3-block rotation, both budgets (1/120, 6/120), the
causal-input rules, canonicalization and the §E5 model-specific probability paths are
all inherited unmodified from `kamp.exp003_r2_table` / `kamp.exp004_failure_readout` /
`kamp.exp003b_r2_table_revised`. The threshold rule is `fit_policy_amended`
(the current working rule authorized by the G3 REVISE gate). EXP-003/EXP-003b files
are NOT touched; EXP-011 writes only `exp011_*` plus the two named deliverables
`early_detection_frontier.csv` and `exp011_interaction_2d.csv`.

WHAT IT PRODUCES
----------------
D1  the backbone decision, four separate axes (no composite score) + a Pareto view
D2  results/g3/early_detection_frontier.csv (6 arms, both budgets, both evidence
    statuses) + the n = 2..10 earliness decomposition
D3  results/g3/exp011_interaction_2d.csv — the §E11 two-variable interaction view for
    B and B_MCD on ONE predeclared grid (+ one labelled sensitivity grid) — RA-01

Run:  PYTHONPATH=src python -m kamp.exp011_backbone_decision
"""

from __future__ import annotations

import time
import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from kamp.data_audit import ROOT
from kamp.exp003_r2_table import (
    ARM_FORMULA,
    ARM_NOTE,
    ARMS,
    N_ABN,
    N_TEST,
    N_VAL,
    PRIMARY_N,
    build_all_v,
    policy_ns,
    prefix_rms,
    probabilities,
    score_arm,
)
from kamp.exp003b_r2_table_revised import (
    RULE_AMENDED,
    RULE_TEXT,
    fit_policy_amended,
    frozen_calib_prevalence,
)
from kamp.exp004_failure_readout import (
    FOLDS,
    RELIABILITY_BINS,
    TRAIN,
    policy_alarm,
)
#: the within-day control regions are EXP-010's constant, imported (not copied) so the
#: two experiments cannot drift apart (CLAUDE.md §6: one rule/constant, one place).
from kamp.exp010_robustness import WITHIN_DAY

OUT = ROOT / "results" / "g3"
REC = ROOT / "research" / "experiments" / "EXP-011"

# ----------------------------------------------------------------- constants
#: the three candidate backbones. B and B_MCD tie at the primary report point, so
#: B_MCD cannot be dropped from the decision.
BACKBONES = ("B", "B_MCD", "B2_IF")
#: the early-detection frontier covers the backbones plus the baseline, the two-sided
#: rival and the supervised arm (D2). GB is out of scope for this card.
FRONTIER_ARMS = ("B", "B_MCD", "B2_IF", "A", "TS", "LR")
BUDGETS = (1, 6)

# --------------------- FA-11: the earliness / false-alarm frontier, PRE-REGISTERED
#: PRE-REGISTERED validation-budget ladder for the earliness-vs-within-day-false-alarm
#: frontier (final re-audit FA-11). Declared in `research/experiments/EXP-011/README.md`
#: §11 BEFORE any frontier number was read, and not adjusted afterwards. It contains
#: both FROZEN operating points (1/120 primary, 6/120 secondary) plus seven diagnostic
#: rungs, chosen to be roughly geometric so the SHAPE of each arm's curve is visible.
#:
#: IT CHANGES NO FROZEN VALUE. n = 4 stays the primary decision prefix and 1/120 and
#: 6/120 stay the only operating points; the other rungs are a §E1-style sensitivity
#: sweep and may not be adopted as an operating point without a gate decision.
FRONTIER_BUDGETS = (1, 2, 3, 4, 6, 9, 12, 18, 24)
#: only the two LIVE candidates. B2_IF is dominated by both on every Pareto criterion
#: (exp011_pareto_verdict.csv) and is therefore not on this frontier.
FRONTIER_PAIR = ("B", "B_MCD")
#: the within-day direction the frontier reads (fit early, report late). Both
#: directions stay in axis 3b; the frontier uses the forward one because that is the
#: number the gate package quotes.
WD_FORWARD = "forward_fit_early_report_late"
#: the stochastic-dominance earliness counters, in prefix order. Lower is earlier.
EARLINESS_COUNTERS = ("not_alarmed_by_n2", "not_alarmed_by_n3", "not_alarmed_by_n4")
SEEDS = (0, 1, 2)
RULE = RULE_AMENDED
SWEEP_NS = tuple(range(2, 11))
#: within-burst sampling interval, exact (§E1 burst gap rule)
DT_S = 0.1

EV_DEV = "selection/development"
EV_REP = "retrospective/report"

EVIDENCE = {
    EV_DEV: {
        "abn_role": "calib",
        "norm_split": "val",
        "n_norm_distinct": N_VAL,
        "text": "abnormal = the fold's SELECTION (calib) block, pooled over the "
                "rotation = all 21 abnormal bursts, each scored once by a detector "
                "that never trained on it; normal = the 120 validation bursts "
                "352-471. Legal selection evidence: this is the evidence a model "
                "choice MAY rest on.",
        "caveat": "the normal side is the SAME 120 bursts the threshold is fitted on, "
                  "so its alarm count is the budget constraint by construction "
                  "(<= 1/120 or <= 6/120) and is NOT an independent false-alarm "
                  "estimate. The independent development false-alarm evidence is the "
                  "train-only within-day control (axis 3b).",
    },
    EV_REP: {
        "abn_role": "report",
        "norm_split": "test",
        "n_norm_distinct": N_TEST,
        "text": "abnormal = the fold's REPORT block; normal = the 127 test bursts "
                "472-598. Both were already read at G2 (G2_holdout_consumption_audit), "
                "so these rows are reported for completeness and MAY NOT carry the "
                "backbone decision.",
        "caveat": "consumed blocks; retrospective only.",
    },
}

# ------------------------------------------------- D3: PREDECLARED GRID (§E11)
# Declared BEFORE any EXP-011 result was read. Both axes are causal prefix proxies
# computed from samples 1..4 of the burst itself (the primary decision prefix), so a
# cell is knowable at decision time. Bin edges are the 1/3 and 2/3 empirical quantiles
# of the NORMAL TRAIN block 0-351 (evaluable at n = 4) and of nothing else.
GRID_PRIMARY = {
    "name": "current_level_x_vibration_level",
    "axis_x": "current_level = RMS_4(AI2_Current)  [proxy for load/current level]",
    "axis_y": "vibration_level = max(RMS_4(AI0_Vibration), RMS_4(AI1_Vibration))  "
              "[proxy for vibration amplitude]",
    "edges_from": "normal TRAIN bursts 0-351, evaluable at n = 4",
    "quantiles": (1 / 3, 2 / 3),
    "labels": ("LOW", "MID", "HIGH"),
}
#: one clearly-labelled sensitivity grid, also predeclared. Burst length is a REPORTING
#: slice named by §E11, never a model input (features.py forbids it).
GRID_SENSITIVITY = {
    "name": "burst_length_x_current_level",
    "axis_x": "current_level = RMS_4(AI2_Current)",
    "axis_y": "burst_length = n_samples of the burst (REPORTING slice only, §E11; "
              "never a model input)",
    "edges_from": "normal TRAIN bursts 0-351, evaluable at n = 4",
    "quantiles": (1 / 3, 2 / 3),
    "labels": ("LOW", "MID", "HIGH"),
}
LOW_EXPOSURE = 10          # cells with fewer bursts than this are flagged
UNEVAL_CELL = "unevaluable_at_n4"


# ------------------------------------------------------------------- helpers
def arm_seeds(arm: str) -> tuple[int, ...]:
    return SEEDS if ARMS[arm]["stochastic"] else (0,)


def get_scored(cache: dict, arm: str, decision_n: int, fold: int, seed: int,
               vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    key = (arm, decision_n, fold, seed)
    if key not in cache:
        cache[key] = score_arm(arm, decision_n, fold, seed, vs)[0]
    return cache[key]


def _ms(x) -> str:
    """mean ± sd over a list of numbers, printed with the sd even when it is 0."""
    a = np.asarray(list(x), dtype=float)
    if a.size == 1:
        return f"{a[0]:.4f} (deterministic, 1 run)"
    return f"{a.mean():.4f} ± {a.std(ddof=1):.4f}"


def _ms_int(x) -> str:
    a = np.asarray(list(x), dtype=float)
    if a.size == 1:
        return f"{int(a[0])}"
    return f"{a.mean():.2f} ± {a.std(ddof=1):.2f}"


# ------------------------------------------------------- core evaluation loop
def evaluate(arm: str, decision_n: int, budget: int, seed: int, evidence: str,
             vs: dict[int, pd.DataFrame], cache: dict) -> dict:
    """One arm x prefix x budget x seed x evidence status, over the 3 rotation folds.

    Thresholds always come from the 120 normal VALIDATION bursts (§E3), whichever
    evidence status is being reported: the evidence status selects which blocks are
    EVALUATED, never which blocks fit a threshold.
    """
    spec = EVIDENCE[evidence]
    pns = policy_ns(decision_n)
    per_fold, lat_rows, slice_rows = [], [], []
    tp = fp = 0
    alarm_sets: list[frozenset] = []
    norm_exposure = 0
    abst_norm = abst_abn = 0
    thr_at_n = []
    for fold, role in FOLDS.items():
        scored = get_scored(cache, arm, decision_n, fold, seed, vs)
        val = scored[(scored.recording == "normal") & (scored.split == "val")]
        pol = fit_policy_amended(val, budget, pns)
        thr = pol["thresholds"]
        thr_at_n.append(float(thr[decision_n]))
        nrm = scored[(scored.recording == "normal")
                     & (scored.split == spec["norm_split"])]
        abn = scored[(scored.recording == "abnormal")
                     & (scored.rotation_block == role[spec["abn_role"]])]
        a_n = policy_alarm(nrm, thr, pns)
        a_a = policy_alarm(abn, thr, pns)
        ids = sorted(a_n.loc[a_n.alarm, "burst"].astype(int).tolist())
        alarm_sets.append(frozenset(ids))
        tp += int(a_a["alarm"].sum())
        fp += len(ids)
        norm_exposure += len(a_n)
        abst_norm += int(a_n["abstained"].sum())
        abst_abn += int(a_a["abstained"].sum())
        per_fold.append({
            "arm": arm, "decision_n": decision_n, "budget": f"{budget}/120",
            "seed": seed, "evidence_status": evidence, "fold": fold,
            "abnormal_block_evaluated": role[spec["abn_role"]],
            "abnormal_block_role": spec["abn_role"],
            "pos_train_block": role["pos_train"],
            "normal_block_evaluated": spec["norm_split"],
            "val_policy_alarms": f"{pol['val_alarms']}/120",
            "TP": int(a_a["alarm"].sum()), "FN": int((~a_a["alarm"]).sum()),
            "abnormal_exposure_bursts": len(a_a),
            "FP": len(ids), "normal_exposure_bursts": len(a_n),
            "fp_burst_ids": str(ids),
            "missed_abnormal_ids": str(sorted(
                a_a.loc[~a_a.alarm, "burst"].astype(int).tolist())),
            "abstained_abnormal": int(a_a["abstained"].sum()),
            "abstained_normal": int(a_n["abstained"].sum()),
            "thr_at_decision_n": round(float(thr[decision_n]), 6),
            "unit": "burst"})
        for _, r in a_a.iterrows():
            lat_rows.append({
                "arm": arm, "decision_n": decision_n, "budget": f"{budget}/120",
                "seed": seed, "evidence_status": evidence, "fold": fold,
                "abnormal_burst": int(r["burst"]), "n_samples": int(r["n_samples"]),
                "alarm": bool(r["alarm"]), "first_alarm_n": r["first_alarm_n"],
                "first_alarm_seconds": r["first_alarm_seconds"]})
        for key in ("load_proxy", "regime"):
            for name, sl in a_n.groupby(key):
                slice_rows.append({
                    "arm": arm, "decision_n": decision_n, "budget": f"{budget}/120",
                    "seed": seed, "evidence_status": evidence, "fold": fold,
                    "slice_variable": key, "slice": str(name),
                    "exposure_bursts": len(sl), "alarms": int(sl["alarm"].sum()),
                    "alarm_rate_pct": round(float(sl["alarm"].mean()) * 100, 2),
                    "abstained": int(sl["abstained"].sum()), "unit": "burst"})
    distinct = sorted(set().union(*alarm_sets)) if alarm_sets else []
    lat = pd.DataFrame(lat_rows)
    firsts = {k: int((lat.first_alarm_n == k).sum()) for k in pns}
    no_alarm = int((~lat.alarm).sum())
    alarmed = lat[lat.alarm]
    pooled = {
        "arm": arm, "decision_n": decision_n, "threshold_rule": RULE,
        "budget": f"{budget}/120 = {budget / N_VAL * 100:.2f}%", "seed": seed,
        "evidence_status": evidence, "evidence_text": spec["text"],
        "TP": tp, "FN": N_ABN - tp, "recall": round(tp / N_ABN, 4),
        "recall_k_over_21": f"{tp}/21 = {tp / N_ABN * 100:.1f}%",
        "abnormal_decisions": N_ABN,
        "missed_abnormal_ids": str(sorted(
            lat.loc[~lat.alarm, "abnormal_burst"].astype(int).tolist())),
        "FP_pooled_decisions": fp, "normal_pooled_decisions": norm_exposure,
        "distinct_normal_bursts_alarmed": len(distinct),
        "distinct_normal_exposure": spec["n_norm_distinct"],
        "distinct_normal_alarm_ids": str(distinct),
        "fp_sets_identical_across_folds": bool(len(set(alarm_sets)) == 1),
        "abstained_abnormal_decisions": abst_abn,
        "abstained_normal_decisions": abst_norm,
        "thresholds_at_decision_n": str([round(t, 6) for t in thr_at_n]),
        **{f"first_alarm_at_n{k}": firsts[k] for k in pns},
        "no_alarm_through_n": no_alarm,
        "first_alarm_median_n": (float(alarmed.first_alarm_n.median())
                                 if len(alarmed) else np.nan),
        "first_alarm_min_n": (float(alarmed.first_alarm_n.min())
                              if len(alarmed) else np.nan),
        "first_alarm_max_n": (float(alarmed.first_alarm_n.max())
                              if len(alarmed) else np.nan),
        "unit": "burst",
    }
    # stochastic-dominance earliness counters: how many of the 21 have NOT alarmed yet
    run = 0
    for k in pns:
        run += firsts[k]
        pooled[f"not_alarmed_by_n{k}"] = N_ABN - run
    return {"pooled": pooled, "per_fold": per_fold, "latency": lat_rows,
            "slices": slice_rows}


def run_grid(arms, decision_n, budgets, evidences, vs, cache) -> dict:
    pooled, folds, lat, sl = [], [], [], []
    for arm in arms:
        for seed in arm_seeds(arm):
            for budget in budgets:
                for ev in evidences:
                    r = evaluate(arm, decision_n, budget, seed, ev, vs, cache)
                    pooled.append(r["pooled"])
                    folds += r["per_fold"]
                    lat += r["latency"]
                    sl += r["slices"]
    return {"pooled": pd.DataFrame(pooled), "per_fold": pd.DataFrame(folds),
            "latency": pd.DataFrame(lat), "slices": pd.DataFrame(sl)}


def _agg(pooled: pd.DataFrame, cols: list[str], keys=("arm", "budget",
                                                      "evidence_status")) -> pd.DataFrame:
    """Aggregate per-seed pooled rows to mean ± sd strings, keeping the seed list."""
    rows = []
    for k, g in pooled.groupby(list(keys), sort=False):
        row = dict(zip(keys, k if isinstance(k, tuple) else (k,)))
        row["n_seeds"] = g.seed.nunique()
        row["seeds"] = str(sorted(g.seed.unique().tolist()))
        row["stochastic"] = bool(ARMS[row["arm"]]["stochastic"])
        for c in cols:
            row[c] = _ms_int(g[c].tolist())
            row[f"{c}_values_per_seed"] = str(g.sort_values("seed")[c].tolist())
        rows.append(row)
    return pd.DataFrame(rows)


# ----------------------------------------------------- axis 3b: within-day FP
def within_day_backbones(vs: dict[int, pd.DataFrame], arms=BACKBONES,
                         budgets=BUDGETS, directions=None) -> pd.DataFrame:
    """Train-only within-day false-alarm control for the three backbones.

    Logic identical to `kamp.exp010_robustness.within_day_control` (the scoring driver
    `_score_region` is imported from there, not re-implemented); EXP-010 ran it for
    A, TS, B and B2_IF but NOT for B_MCD, so the backbone comparison was missing its
    only independent development-side false-alarm number. Validation (352-471) and
    test (472-598) are never read.

    `arms`, `budgets` and `directions` exist so the SAME control can be swept over the
    pre-registered budget ladder for the FA-11 frontier without a second implementation
    (CLAUDE.md §6). Their defaults reproduce axis 3b exactly.
    """
    from kamp.exp010_robustness import _score_region, assert_no_test_read

    pns = policy_ns(PRIMARY_N)
    specs = (WITHIN_DAY if directions is None
             else {d: WITHIN_DAY[d] for d in directions})
    rows = []
    for direction, spec in specs.items():
        for arm in arms:
            for seed in arm_seeds(arm):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    scored = _score_region(arm, seed, vs, spec["fit"], pns)
                thr_f = scored[(scored.recording == "normal")
                               & (scored.burst >= spec["thr"][0])
                               & (scored.burst <= spec["thr"][1])]
                rep_f = scored[(scored.recording == "normal")
                               & (scored.burst >= spec["report"][0])
                               & (scored.burst <= spec["report"][1])]
                assert_no_test_read(thr_f, f"exp011_within_day/{direction}/{arm}")
                assert_no_test_read(rep_f, f"exp011_within_day_report/{direction}/{arm}")
                for budget in budgets:
                    n_thr = len(thr_f)
                    b = int(np.floor(budget / 120 * n_thr))
                    pol = fit_policy_amended(thr_f, b, pns)
                    a = policy_alarm(rep_f, pol["thresholds"], pns)
                    rows.append({
                        "control": "within_day_train_only", "direction": direction,
                        "split_scheme": spec["text"], "arm": arm,
                        "evidence_status": EV_DEV,
                        "stochastic": ARMS[arm]["stochastic"], "seed": seed,
                        "decision_n": PRIMARY_N, "threshold_rule": RULE,
                        "nominal_budget": f"{budget}/120 = {budget / 120 * 100:.2f}%",
                        "budget_applied": f"{b}/{n_thr} = {b / n_thr * 100:.2f}%",
                        "thr_slice_bursts": n_thr,
                        "thr_slice_alarms": f"{pol['val_alarms']}/{n_thr}",
                        "report_bursts": len(rep_f),
                        "report_alarms": int(a["alarm"].sum()),
                        "report_alarm_rate_pct": round(float(a["alarm"].mean()) * 100, 2),
                        "report_alarms_over_exposure":
                            f"{int(a['alarm'].sum())}/{len(rep_f)}",
                        "report_abstained": int(a["abstained"].sum()),
                        "thr_at_decision_n": round(pol["thresholds"][PRIMARY_N], 6),
                        "unit": "burst", "reads_validation_or_test": False})
    return pd.DataFrame(rows)


# ------------------------------- FA-11: earliness vs within-day false-alarm frontier
def earliness_fp_frontier(vs: dict[int, pd.DataFrame], cache: dict) -> pd.DataFrame:
    """The measurement the backbone decision needs: ONE curve per arm, not two points.

    The final re-audit (FA-01 / FA-11) objected that B and B_MCD had only ever been
    compared at the two frozen budget LABELS, and that B's earliness is identical at
    1/120 and 6/120 while its within-day false-alarm rate nearly triples — so a
    same-label comparison cannot settle the trade-off. This function sweeps the
    PRE-REGISTERED ladder `FRONTIER_BUDGETS` and reports, per arm and per rung:

      x  the train-only within-day FORWARD false-alarm rate, denominator **176 normal
         bursts** (fit 0-131, threshold on held-out 132-175, report on 176-351) —
         computed by `within_day_backbones`, i.e. by EXP-010's own control logic;
      y  the earliness counters "abnormal bursts not yet alarmed at prefix k", k = 2,
         3, 4, denominator **21 abnormal bursts** (one recording), from the fold's
         SELECTION blocks, plus TP/FN (the k = 4 counter IS FN).

    Evidence: `selection/development` only. Thresholds come from the 120 normal
    VALIDATION bursts (earliness axis) and from the held-out train slice 132-175
    (within-day axis). Normal bursts 472-598 are never read by either axis.

    Nothing frozen moves: `PRIMARY_N` stays 4, and 1/120 and 6/120 stay the operating
    points. The extra rungs exist only to expose the SHAPE of each curve.
    """
    wd = within_day_backbones(vs, arms=FRONTIER_PAIR, budgets=FRONTIER_BUDGETS,
                              directions=(WD_FORWARD,))
    rows = []
    for arm in FRONTIER_PAIR:
        seeds = arm_seeds(arm)
        for rank, budget in enumerate(FRONTIER_BUDGETS, start=1):
            bstr = f"{budget}/120 = {budget / N_VAL * 100:.2f}%"
            g = pd.DataFrame([evaluate(arm, PRIMARY_N, budget, s, EV_DEV, vs, cache)
                              ["pooled"] for s in seeds])
            w = wd[(wd.arm == arm) & (wd.nominal_budget == bstr)].sort_values("seed")
            rate = w.report_alarm_rate_pct.to_numpy(float)
            alarms = w.report_alarms.to_numpy(float)
            row = {
                "detector": arm,
                "detector_formula": ARM_FORMULA[arm],
                "stochastic": bool(ARMS[arm]["stochastic"]),
                "seeds": str(list(seeds)), "n_seeds": len(seeds),
                "decision_prefix_n": PRIMARY_N,
                "decision_prefix_seconds": round((PRIMARY_N - 1) * DT_S, 2),
                "threshold_rule": RULE,
                "ladder_budget": bstr, "ladder_rank": rank,
                "ladder_is_pre_registered": True,
                "frozen_operating_point": (
                    "PRIMARY (frozen §E1)" if budget == 1 else
                    "SECONDARY (frozen §E1)" if budget == 6 else
                    "diagnostic rung — NOT an operating point"),
                "evidence_status": EV_DEV,
                "evidence_text": EVIDENCE[EV_DEV]["text"],
                # ---- x axis: the independent development false-alarm number
                "within_day_direction": WD_FORWARD,
                "within_day_split_scheme": w.split_scheme.iloc[0],
                "within_day_budget_applied": " | ".join(
                    sorted(set(w.budget_applied.tolist()))),
                "within_day_exposure_bursts": int(w.report_bursts.iloc[0]),
                "within_day_thr_at_decision_n": str(
                    [round(float(x), 6) for x in w.thr_at_decision_n.tolist()]),
                "within_day_forward_alarms_of_176": _ms_int(alarms.tolist()),
                "within_day_forward_fp_rate_pct": _ms(rate.tolist()),
                "within_day_forward_fp_rate_pct_mean": round(float(rate.mean()), 4),
                "within_day_forward_fp_rate_pct_sd": (
                    round(float(rate.std(ddof=1)), 4) if len(rate) > 1 else ""),
                "within_day_fp_rate_per_seed": str([round(float(x), 2) for x in rate]),
                # ---- y axis: earliness, full counters
                "first_alarm_at_n2": _ms_int(g.first_alarm_at_n2.tolist()),
                "first_alarm_at_n3": _ms_int(g.first_alarm_at_n3.tolist()),
                "first_alarm_at_n4": _ms_int(g.first_alarm_at_n4.tolist()),
                "TP_of_21": _ms_int(g.TP.tolist()),
                "FN_of_21": _ms_int(g.FN.tolist()),
                "recall_pct": round(float(g.recall.mean()) * 100, 2),
                "abnormal_exposure_bursts": N_ABN,
                # ---- validation side, for completeness (budget-constrained)
                "distinct_validation_bursts_alarmed_of_120": _ms_int(
                    g.distinct_normal_bursts_alarmed.tolist()),
                "abstained_abnormal_decisions": int(
                    g.abstained_abnormal_decisions.iloc[0]),
                "abstention_rule": "an abstaining burst counts as NO ALARM and stays "
                                   "in the denominator (§E4)",
                "unit": "burst",
            }
            for c in EARLINESS_COUNTERS:
                row[c] = _ms_int(g[c].tolist())
                row[f"{c}_mean"] = round(float(g[c].mean()), 4)
            rows.append(row)
    fr = pd.DataFrame(rows)

    # ---- the matched-rate reading, computed rather than asserted --------------
    # For each point, look at the OTHER arm's rungs whose within-day forward rate is
    # <= this point's rate (i.e. AT LEAST AS FEW false alarms) and ask whether any of
    # them is weakly earlier on all three counters and strictly earlier on one. If so,
    # this point is dominated AT A MATCHED-OR-BETTER FALSE-ALARM RATE.
    cmean = [f"{c}_mean" for c in EARLINESS_COUNTERS]
    dom, by, reading = [], [], []
    for r in fr.itertuples():
        other = fr[fr.detector != r.detector]
        cand = other[other.within_day_forward_fp_rate_pct_mean
                     <= r.within_day_forward_fp_rate_pct_mean + 1e-9]
        mine = np.array([getattr(r, c) for c in cmean], dtype=float)
        hits = []
        for o in cand.itertuples():
            theirs = np.array([getattr(o, c) for c in cmean], dtype=float)
            if (theirs <= mine + 1e-9).all() and (theirs < mine - 1e-9).any():
                hits.append((o.detector, o.ladder_budget,
                             o.within_day_forward_fp_rate_pct_mean, theirs))
        if hits:
            h = min(hits, key=lambda x: (tuple(x[3]), x[2]))
            dom.append(True)
            by.append(f"{h[0]} @ {h[1]}")
            reading.append(
                f"DOMINATED at a matched-or-better false-alarm rate: {h[0]} at "
                f"{h[1]} raises {h[2]:.2f}% within-day forward false alarms "
                f"(<= this row's {r.within_day_forward_fp_rate_pct_mean:.2f}%) and is "
                f"earlier on the counters "
                f"{[int(x) if float(x).is_integer() else x for x in h[3]]} vs "
                f"{[int(x) if float(x).is_integer() else x for x in mine]}")
        else:
            dom.append(False)
            by.append("")
            reading.append(
                "not dominated: no rung of the other arm attains a within-day forward "
                "rate <= this row's while being weakly earlier on all three counters")
    fr["dominated_at_matched_or_better_fp_rate"] = dom
    fr["dominating_point"] = by
    fr["matched_rate_reading"] = reading
    fr["counter_note"] = (
        "earliness counters are 'abnormal bursts NOT yet alarmed at prefix k' out of "
        "21 (one recording); lower = earlier. not_alarmed_by_n4 IS FN, so detection is "
        "contained in the counters. Dominance is computed on the mean over the declared "
        "seeds; with 3 seeds it is a ranking aid, not a guarantee.")
    fr["frozen_values_note"] = (
        "diagnostic sweep only. n = 4 remains the primary prefix; 1/120 and 6/120 "
        "remain the only operating points; no threshold, scaler or calibrator in this "
        "table reads normal bursts 472-598 or any abnormal report block.")
    fr["within_day_caveat"] = (
        "the within-day rate is fitted on 132 normal bursts (a third of the train "
        "block), so it is NOT a field false-alarm rate; a 176-burst half-recording is "
        "one acquisition, not independent trials (§E8). Label it within-day "
        "NON-STATIONARITY, not a time trend.")
    return fr


def _rate_plateaus(fr: pd.DataFrame) -> str:
    """§E9 identical-value trip: same within-day rate, different applied budget.

    Two rungs that floor to the same integer within-day budget share a threshold and
    must agree; that is construction. Two rungs with DIFFERENT applied budgets that
    still report the same rate are a plateau in the report half's score distribution,
    and the differing thresholds are printed so a reader can check it is not a stuck
    search.
    """
    out = []
    for (arm, rate), g in fr.groupby(["detector",
                                      "within_day_forward_fp_rate_pct_mean"]):
        if g.within_day_budget_applied.nunique() > 1:
            out.append(f"{arm} {rate:.2f}% at {sorted(g.ladder_budget)} "
                       f"(applied {sorted(set(g.within_day_budget_applied))}, "
                       f"thresholds at n = {PRIMARY_N} "
                       f"{sorted(set(g.within_day_thr_at_decision_n))})")
    return "; ".join(out)


def frontier_figure(fr: pd.DataFrame, path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=False)
    colors = {"B": "tab:blue", "B_MCD": "tab:orange"}
    for j, c in enumerate(EARLINESS_COUNTERS):
        ax = axes[j]
        for arm in FRONTIER_PAIR:
            g = fr[fr.detector == arm].sort_values(
                "within_day_forward_fp_rate_pct_mean")
            ax.plot(g.within_day_forward_fp_rate_pct_mean, g[f"{c}_mean"],
                    marker="o", color=colors[arm], label=arm)
            fz = g[g.frozen_operating_point.str.contains("frozen")]
            ax.scatter(fz.within_day_forward_fp_rate_pct_mean, fz[f"{c}_mean"],
                       s=150, facecolors="none", edgecolors=colors[arm], linewidths=2)
            for r in fz.itertuples():
                ax.annotate(r.ladder_budget.split(" ")[0],
                            (r.within_day_forward_fp_rate_pct_mean,
                             getattr(r, f"{c}_mean")),
                            textcoords="offset points", xytext=(6, 6), fontsize=8,
                            color=colors[arm])
        ax.set_xlabel("within-day FORWARD false-alarm rate (% of 176 normal bursts)")
        ax.set_ylabel(f"{c} (of 21 abnormal bursts) — lower = earlier")
        ax.set_title(f"({'abc'[j]}) {c}", fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle(
        "EXP-011 FA-11 — earliness vs within-day false alarms, pre-registered budget "
        f"ladder {[f'{b}/120' for b in FRONTIER_BUDGETS]}\n"
        "development evidence only · n = 4 · circled points are the two FROZEN "
        "operating points · B_MCD mean over seeds (0,1,2)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --------------------------------------------------- axis 4: probability layer
def _platt(fit_scores: np.ndarray, fit_labels: np.ndarray,
           eval_scores: np.ndarray) -> np.ndarray:
    lr = LogisticRegression(solver="lbfgs", C=1e6, max_iter=10000)
    lr.fit(fit_scores.reshape(-1, 1), fit_labels)
    return lr.predict_proba(eval_scores.reshape(-1, 1))[:, 1]


def dev_probability(arm: str, decision_n: int, seed: int,
                    vs: dict[int, pd.DataFrame], cache: dict) -> list[dict]:
    """A development-only MIRROR of the frozen §E5 probability path.

    The §E5 split itself is preserved exactly: supervised arms use their native
    `predict_proba`, normal-only arms use Platt on the score. What moves is only WHICH
    blocks play which role, one step back in the rotation, so that the evaluation set
    is disjoint from the calibration set AND contains no consumed block:

        Platt fit set (normal-only arms):  normal TRAIN 0-351 + the fold's abnormal
                                           POS_TRAIN block
        evaluation set (all arms):         normal VALIDATION 352-471 + the fold's
                                           abnormal SELECTION (calib) block

    Known bias, stated rather than hidden: a normal-only detector's scores on normal
    TRAIN are in-sample (it was fitted there), so the dev Platt layer is fitted on a
    slightly optimistic negative distribution. This number is a development ranking
    aid, not a calibration certificate. §E5 is untouched: this mirror is reported in
    its own column and is never substituted for the frozen path.
    """
    ecol, scol = f"eval_n{decision_n}", f"score_n{decision_n}"
    #: the FROZEN §E5 calibration set's prevalence, MEASURED per fold (RA-07 / FA-13).
    #: Imported from kamp.exp003b_r2_table_revised so that the headline R2 table and
    #: this audit quote ONE measurement of the same fact (CLAUDE.md §6); it is
    #: arm- and seed-independent because evaluability is a property of the burst.
    frozen_prev = frozen_calib_prevalence(vs, decision_n)
    rows = []
    for fold, role in FOLDS.items():
        scored = get_scored(cache, arm, decision_n, fold, seed, vs)
        nrm_fit = scored[(scored.recording == "normal") & (scored.split == "train")
                         & scored[ecol]]
        abn_fit = scored[(scored.recording == "abnormal")
                         & (scored.rotation_block == role["pos_train"]) & scored[ecol]]
        nrm_ev = scored[(scored.recording == "normal") & (scored.split == "val")
                        & scored[ecol]]
        abn_ev = scored[(scored.recording == "abnormal")
                        & (scored.rotation_block == role["calib"]) & scored[ecol]]
        fit = pd.concat([nrm_fit, abn_fit])
        ev = pd.concat([nrm_ev, abn_ev])
        if ARMS[arm]["supervised"]:
            p = ev[scol].to_numpy(float)       # the score IS predict_proba (§E5)
            src = "native predict_proba (§E5 supervised path), evaluated on the dev set"
            fit_text = ("none — a supervised arm's §E5 probability needs no calibration "
                        "set; its positives come from the fold's pos_train block")
            fit_prev = (f"training positives {len(abn_fit)}/"
                        f"{len(abn_fit) + len(nrm_fit)} = "
                        f"{len(abn_fit) / (len(abn_fit) + len(nrm_fit)) * 100:.1f}% "
                        "(measured, evaluable at n = %d)" % decision_n)
        else:
            p = _platt(fit[scol].to_numpy(float), fit["label"].to_numpy(int),
                       ev[scol].to_numpy(float))
            src = "Platt on the score (§E5 normal-only path), dev mirror"
            fit_text = (f"normal train 0-351 ({len(nrm_fit)} evaluable) + abnormal "
                        f"pos_train block {role['pos_train']} ({len(abn_fit)} evaluable)")
            fit_prev = (f"{len(abn_fit)}/{len(fit)} = "
                        f"{len(abn_fit) / len(fit) * 100:.2f}%")
        y = ev["label"].to_numpy(int)
        brier = float(np.mean((p - y) ** 2))
        idx = np.digitize(p, RELIABILITY_BINS[1:-1], right=True)
        occupied = int(len(np.unique(idx)))
        thin = int(sum(1 for b in range(len(RELIABILITY_BINS) - 1)
                       if 0 < int((idx == b).sum()) < 5))
        rows.append({
            "arm": arm, "decision_n": decision_n, "seed": seed, "fold": fold,
            "evidence_status": EV_DEV,
            "dev_probability_source": src,
            "dev_platt_fit_set": fit_text,
            "dev_platt_fit_prevalence_measured": fit_prev,
            "dev_eval_set": (f"normal validation 352-471 ({len(nrm_ev)} evaluable) + "
                             f"abnormal selection block {role['calib']} "
                             f"({len(abn_ev)} evaluable)"),
            "dev_eval_prevalence_measured": f"{len(abn_ev)}/{len(ev)} = "
                                            f"{len(abn_ev) / len(ev) * 100:.2f}%",
            "dev_eval_bursts": len(ev), "dev_eval_positives": len(abn_ev),
            "brier_dev_heldout": round(brier, 6),
            "dev_occupied_bins": f"{occupied}/{len(RELIABILITY_BINS) - 1}",
            "dev_bins_with_1_to_4_bursts": thin,
            "frozen_E5_calib_prevalence_measured": frozen_prev[fold],
            "unit": "probability",
        })
    return rows


def report_brier(arm: str, decision_n: int, seed: int,
                 vs: dict[int, pd.DataFrame]) -> list[dict]:
    """The FROZEN §E5 path's Brier on the report set, per fold. Retrospective."""
    preds = probabilities(arm, decision_n, seed, vs)
    rows = []
    for fold, g in preds.groupby("fold"):
        pr = g[np.isfinite(g["prob"])]
        rows.append({
            "arm": arm, "decision_n": decision_n, "seed": seed, "fold": int(fold),
            "evidence_status": EV_REP,
            "probability_source": pr["prob_source"].iloc[0],
            "brier_report_frozen": round(
                float(np.mean((pr["prob"].to_numpy() - pr["label"].to_numpy()) ** 2)), 6),
            "report_bursts_with_probability": len(pr),
            "report_bursts_without_probability": int(len(g) - len(pr)),
            "unit": "probability"})
    return rows


# ---------------------------------------------------- D3: interaction grid
def grid_coords(vs: dict[int, pd.DataFrame], decision_n: int,
                spec: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Predeclared 2-D proxy coordinates + the bin edges, train-derived only."""
    v = vs[decision_n].copy()
    R = prefix_rms(v, decision_n)
    v["current_level"] = R[:, 2]
    v["vibration_level"] = np.nanmax(R[:, :2], axis=1)
    v["burst_length"] = v["n_samples"].astype(float)
    tr = v[(v.recording == "normal") & (v.burst >= TRAIN[0]) & (v.burst <= TRAIN[1])
           & v.evaluable]
    axes = {"current_level_x_vibration_level": ("current_level", "vibration_level"),
            "burst_length_x_current_level": ("current_level", "burst_length")}[spec["name"]]
    edge_rows = []
    for ax in axes:
        e = [float(np.quantile(tr[ax].to_numpy(float), q)) for q in spec["quantiles"]]
        v[f"{ax}_bin"] = np.where(
            ~v["evaluable"], UNEVAL_CELL,
            np.where(v[ax] <= e[0], spec["labels"][0],
                     np.where(v[ax] <= e[1], spec["labels"][1], spec["labels"][2])))
        edge_rows.append({
            "grid": spec["name"], "axis": ax,
            "edges_derived_from": spec["edges_from"],
            "n_train_bursts_used": len(tr),
            "q_lo": spec["quantiles"][0], "q_hi": spec["quantiles"][1],
            "edge_lo": round(e[0], 6), "edge_hi": round(e[1], 6),
            "bin_rule": f"<= {e[0]:.6g} -> {spec['labels'][0]}; <= {e[1]:.6g} -> "
                        f"{spec['labels'][1]}; else {spec['labels'][2]}; "
                        f"bursts not evaluable at n = {decision_n} -> {UNEVAL_CELL}",
            "reads_validation_or_test": False})
    v["cell"] = np.where(
        (v[f"{axes[0]}_bin"] == UNEVAL_CELL) | (v[f"{axes[1]}_bin"] == UNEVAL_CELL),
        UNEVAL_CELL, v[f"{axes[0]}_bin"] + " x " + v[f"{axes[1]}_bin"])
    keep = ["burst_id", "recording", "burst", "evaluable", "current_level",
            "vibration_level", "burst_length", f"{axes[0]}_bin", f"{axes[1]}_bin", "cell"]
    out = v[keep].rename(columns={f"{axes[0]}_bin": "bin_x", f"{axes[1]}_bin": "bin_y"})
    return out, pd.DataFrame(edge_rows)


def interaction_2d(arms, spec, vs, cache, decision_n=PRIMARY_N) -> tuple[pd.DataFrame,
                                                                        pd.DataFrame]:
    """FP and FN counts + rates with exposure in the predeclared 2-D proxy grid.

    One row per arm x budget x evidence status x side x cell. Exposure is in DISTINCT
    bursts: the alarm decision for a given burst is taken from the one fold in which
    that burst is evaluated (abnormal side: the fold whose calib/report block holds it;
    normal side: the fold's own threshold — fold-invariance is measured and recorded).
    """
    coords, edges = grid_coords(vs, decision_n, spec)
    pns = policy_ns(decision_n)
    rows = []
    for arm in arms:
        for seed in arm_seeds(arm):
            for budget in BUDGETS:
                for ev, esp in EVIDENCE.items():
                    parts = []
                    for fold, role in FOLDS.items():
                        scored = get_scored(cache, arm, decision_n, fold, seed, vs)
                        val = scored[(scored.recording == "normal")
                                     & (scored.split == "val")]
                        thr = fit_policy_amended(val, budget, pns)["thresholds"]
                        nrm = scored[(scored.recording == "normal")
                                     & (scored.split == esp["norm_split"])]
                        abn = scored[(scored.recording == "abnormal")
                                     & (scored.rotation_block == role[esp["abn_role"]])]
                        a_n = policy_alarm(nrm, thr, pns).assign(side="normal_FP",
                                                                 fold=fold)
                        a_a = policy_alarm(abn, thr, pns).assign(side="abnormal_FN",
                                                                 fold=fold)
                        parts += [a_n, a_a]
                    dec = pd.concat(parts, ignore_index=True)
                    # normal bursts are decided 3x (once per fold); keep the union so
                    # the grid counts DISTINCT bursts, and record whether folds agreed
                    agree = (dec[dec.side == "normal_FP"]
                             .groupby("burst_id")["alarm"].nunique().max())
                    dec = (dec.sort_values("alarm", ascending=False)
                           .drop_duplicates(["side", "burst_id"], keep="first"))
                    dec = dec.merge(coords[["burst_id", "cell", "bin_x", "bin_y"]],
                                    on="burst_id", validate="one_to_one")
                    for (side, cell), g in dec.groupby(["side", "cell"], sort=True):
                        n = len(g)
                        k = int(g["alarm"].sum()) if side == "normal_FP" \
                            else int((~g["alarm"]).sum())
                        rows.append({
                            "grid": spec["name"], "grid_role": spec.get("role", "primary"),
                            "arm": arm, "seed": seed, "decision_n": decision_n,
                            "threshold_rule": RULE,
                            "budget": f"{budget}/120 = {budget / N_VAL * 100:.2f}%",
                            "evidence_status": ev, "side": side, "cell": cell,
                            "bin_x": g["bin_x"].iloc[0], "bin_y": g["bin_y"].iloc[0],
                            "metric": "FP" if side == "normal_FP" else "FN",
                            "count": k, "exposure_bursts": n,
                            "rate_pct": round(k / n * 100, 2),
                            "count_over_exposure": f"{k}/{n}",
                            "burst_ids": str(sorted(g["burst"].astype(int).tolist())),
                            "cell_flag": ("empty" if n == 0 else
                                          "low_exposure" if n < LOW_EXPOSURE else "ok"),
                            "fold_decisions_agree_on_normal_side": bool(agree == 1),
                            "unit": "burst"})
    # declare the cells the grid never sees at all
    seen = {(r["side"], r["cell"]) for r in rows}
    labs = list(spec["labels"])
    allc = [f"{a} x {b}" for a in labs for b in labs] + [UNEVAL_CELL]
    for side in ("normal_FP", "abnormal_FN"):
        for c in allc:
            if (side, c) not in seen:
                rows.append({"grid": spec["name"],
                             "grid_role": spec.get("role", "primary"),
                             "arm": "ALL", "seed": -1, "decision_n": decision_n,
                             "threshold_rule": RULE, "budget": "any",
                             "evidence_status": "n/a", "side": side, "cell": c,
                             "bin_x": c.split(" x ")[0],
                             "bin_y": c.split(" x ")[-1],
                             "metric": "FP" if side == "normal_FP" else "FN",
                             "count": 0, "exposure_bursts": 0, "rate_pct": np.nan,
                             "count_over_exposure": "0/0", "burst_ids": "[]",
                             "cell_flag": "empty", "unit": "burst"})
    return pd.DataFrame(rows), edges


def interaction_concentration(grid: pd.DataFrame) -> pd.DataFrame:
    """§E7 concentration rows read off the predeclared grid.

    The GRID is predeclared; the focus CELL is the worst-rate cell with exposure
    >= LOW_EXPOSURE, which is chosen after seeing the alarms, so every row is marked
    `exploratory` per §E7. Inside and outside alarms and exposure are both printed,
    with the rate ratio.
    """
    rows = []
    g = grid[grid.arm != "ALL"]
    for k, sub in g.groupby(["grid", "arm", "seed", "budget", "evidence_status",
                             "side"], sort=False):
        grid_name, arm, seed, budget, ev, side = k
        sub = sub[sub.cell != UNEVAL_CELL]
        elig = sub[sub.exposure_bursts >= LOW_EXPOSURE]
        if not len(elig) or sub["count"].sum() == 0:
            focus, ins_k, ins_n = "none (no event in any eligible cell)", 0, 0
        else:
            r = elig.sort_values(["rate_pct", "exposure_bursts"],
                                 ascending=[False, False]).iloc[0]
            focus, ins_k, ins_n = r.cell, int(r["count"]), int(r.exposure_bursts)
        tot_k, tot_n = int(sub["count"].sum()), int(sub.exposure_bursts.sum())
        out_k, out_n = tot_k - ins_k, tot_n - ins_n
        ri = ins_k / ins_n if ins_n else float("nan")
        ro = out_k / out_n if out_n else float("nan")
        rows.append({
            "grid": grid_name, "detector": arm, "seed": seed,
            "threshold_rule": RULE, "prefix_n": PRIMARY_N, "budget": budget,
            "evidence_status": ev, "side": side,
            "metric": "FP" if side == "normal_FP" else "FN",
            "focus_cell": focus,
            "inside_over_exposure": f"{ins_k}/{ins_n}",
            "inside_rate_pct": round(ri * 100, 2) if ins_n else np.nan,
            "outside_over_exposure": f"{out_k}/{out_n}",
            "outside_rate_pct": round(ro * 100, 2) if out_n else np.nan,
            "rate_ratio_inside_over_outside": (
                "undefined (outside rate is 0)" if out_n and ro == 0 and ins_k
                else "n/a (no events)" if tot_k == 0
                else round(ri / ro, 2) if out_n and ro else "n/a"),
            "slice_selection": "the GRID is predeclared; the FOCUS CELL is the worst "
                               "eligible cell chosen after seeing the alarms, so this "
                               "row is EXPLORATORY (§E7)",
            "eligible_cell_rule": f"exposure >= {LOW_EXPOSURE} bursts",
            "unit": "burst"})
    return pd.DataFrame(rows)


def interaction_figure(grid: pd.DataFrame, spec: dict, path, budget_str: str,
                       evidence: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labs = list(spec["labels"])
    arms = ["B", "B_MCD"]
    sides = [("normal_FP", "normal false alarms (FP rate %)"),
             ("abnormal_FN", "abnormal misses (FN rate %)")]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.6))
    for i, arm in enumerate(arms):
        for j, (side, title) in enumerate(sides):
            ax = axes[i, j]
            M = np.full((3, 3), np.nan)
            T = np.empty((3, 3), dtype=object)
            for yi, yl in enumerate(labs):
                for xi, xl in enumerate(labs):
                    g = grid[(grid.arm == arm) & (grid.side == side)
                             & (grid.budget == budget_str)
                             & (grid.evidence_status == evidence)
                             & (grid.cell == f"{xl} x {yl}")]
                    if len(g):
                        M[yi, xi] = float(g["rate_pct"].mean())
                        T[yi, xi] = (f"{g['count'].mean():.0f}/"
                                     f"{g['exposure_bursts'].iloc[0]}"
                                     + ("\n(low n)" if g.cell_flag.iloc[0] == "low_exposure"
                                        else ""))
                    else:
                        T[yi, xi] = "empty\n0/0"
            im = ax.imshow(M, cmap="Reds", vmin=0, vmax=100, origin="lower")
            for yi in range(3):
                for xi in range(3):
                    ax.text(xi, yi, T[yi, xi], ha="center", va="center", fontsize=9,
                            color="black")
            ax.set_xticks(range(3), labs)
            ax.set_yticks(range(3), labs)
            ax.set_xlabel("current level  RMS_4(AI2)  [proxy]")
            ax.set_ylabel("vibration level  max RMS_4(AI0,AI1)  [proxy]")
            ax.set_title(f"{arm} — {title}", fontsize=10)
            fig.colorbar(im, ax=ax, fraction=0.046, label="rate %")
    fig.suptitle(f"EXP-011 §E11 interaction view — predeclared proxy grid, n = 4, "
                 f"{budget_str}\nevidence status: {evidence} · cell text = count/exposure "
                 f"(bursts) · proxies only, no causal claim", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ------------------------------------------------------------------- Pareto
#: the five decision axes, all "lower is better", all from development evidence
PARETO_CRITERIA = [
    ("not_alarmed_by_n2", "abnormal bursts not yet alarmed at prefix n = 2 (of 21)"),
    ("not_alarmed_by_n3", "abnormal bursts not yet alarmed at prefix n = 3 (of 21)"),
    ("not_alarmed_by_n4", "abnormal bursts not alarmed by the decision prefix = FN (of 21)"),
    ("within_day_fp_rate", "train-only within-day forward false-alarm rate (% of 176)"),
    ("brier_dev_heldout", "development held-out Brier (lower = better probability)"),
    ("complexity_rank", "complexity/determinism rank (1 = closed form + deterministic)"),
]
COMPLEXITY_RANK = {"B": 1, "B_MCD": 2, "B2_IF": 3}
COMPLEXITY_TEXT = {
    "B": "closed-form Mahalanobis with pinv; deterministic (declared + rerun-verified); "
         "no warnings at n >= 3",
    "B_MCD": "MinCovDet robust covariance; stochastic by API (3 seeds); raises "
             "rank-deficiency/determinant warnings at short prefixes",
    "B2_IF": "100-tree IsolationForest ensemble; stochastic (3 seeds); seed-dependent "
             "detection set",
}


def pareto_view(pooled: pd.DataFrame, wday: pd.DataFrame,
                prob: pd.DataFrame, budget: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pareto-style decision view over the development axes. No composite score."""
    bstr = f"{budget}/120 = {budget / N_VAL * 100:.2f}%"
    vals, detail = {}, []
    for arm in BACKBONES:
        g = pooled[(pooled.arm == arm) & (pooled.budget == bstr)
                   & (pooled.evidence_status == EV_DEV)]
        w = wday[(wday.arm == arm)
                 & (wday.direction == "forward_fit_early_report_late")
                 & (wday.nominal_budget == f"{budget}/120 = {budget / 120 * 100:.2f}%")]
        p = prob[prob.arm == arm]
        v = {
            "not_alarmed_by_n2": float(g.not_alarmed_by_n2.mean()),
            "not_alarmed_by_n3": float(g.not_alarmed_by_n3.mean()),
            "not_alarmed_by_n4": float(g.not_alarmed_by_n4.mean()),
            "within_day_fp_rate": float(w.report_alarm_rate_pct.mean()),
            "brier_dev_heldout": float(p.brier_dev_heldout.mean()),
            "complexity_rank": float(COMPLEXITY_RANK[arm]),
        }
        sd = {
            "not_alarmed_by_n2": g.groupby("seed").not_alarmed_by_n2.first().std(ddof=1),
            "not_alarmed_by_n3": g.groupby("seed").not_alarmed_by_n3.first().std(ddof=1),
            "not_alarmed_by_n4": g.groupby("seed").not_alarmed_by_n4.first().std(ddof=1),
            "within_day_fp_rate": w.groupby("seed").report_alarm_rate_pct.first().std(ddof=1),
            "brier_dev_heldout": p.groupby("seed").brier_dev_heldout.mean().std(ddof=1),
            "complexity_rank": 0.0,
        }
        vals[arm] = v
        for c, text in PARETO_CRITERIA:
            detail.append({
                "budget": bstr, "evidence_status": EV_DEV, "criterion": c,
                "criterion_text": text, "arm": arm,
                "value_mean_over_seeds": round(v[c], 6),
                "sd_over_seeds": (0.0 if not np.isfinite(sd[c]) else round(float(sd[c]), 6)),
                "n_seeds": len(arm_seeds(arm)),
                "direction": "lower is better",
                "unit": ("burst of 21" if c.startswith("not_alarmed")
                         else "% of 176 bursts" if c == "within_day_fp_rate"
                         else "Brier" if c.startswith("brier") else "rank"),
            })
    keys = [c for c, _ in PARETO_CRITERIA]
    verdict = []
    for a in BACKBONES:
        for b in BACKBONES:
            if a >= b:
                continue
            le = [vals[a][k] <= vals[b][k] for k in keys]
            ge = [vals[a][k] >= vals[b][k] for k in keys]
            better = [k for k in keys if vals[a][k] < vals[b][k]]
            worse = [k for k in keys if vals[a][k] > vals[b][k]]
            tied = [k for k in keys if vals[a][k] == vals[b][k]]
            if all(le) and better:
                v = f"{a} DOMINATES {b}"
            elif all(ge) and worse:
                v = f"{b} DOMINATES {a}"
            elif not better and not worse:
                v = f"{a} and {b} TIE on every criterion"
            else:
                v = f"{a} vs {b} TRADE OFF"
            verdict.append({
                "budget": bstr, "evidence_status": EV_DEV, "pair": f"{a} vs {b}",
                "verdict": v,
                "criteria_where_first_is_better": str(better),
                "criteria_where_second_is_better": str(worse),
                "criteria_tied": str(tied),
                "note": "dominance computed on the mean over the declared seeds; with "
                        "3 seeds this is a ranking aid, not a guarantee",
            })
    return pd.DataFrame(detail), pd.DataFrame(verdict)


# ---------------------------------------------------------------- D2: sweep
def sweep_earliness(arms, vs, cache) -> pd.DataFrame:
    """The frozen n = 2..10 sensitivity sweep, decomposed into TWO different things.

    `detected_within_frozen_policy` counts abnormal bursts whose FIRST alarm falls at a
    prefix <= the frozen primary prefix n = 4 — that is early detection.
    `detected_only_after_n4` counts bursts that alarm only because the policy was
    allowed to keep checking past n = 4 — that is waiting longer, not detecting earlier.
    n = 4 stays the frozen primary prefix; this table changes nothing.
    """
    rows = []
    for arm in arms:
        for seed in arm_seeds(arm):
            for n in SWEEP_NS:
                for budget in BUDGETS:
                    for ev in (EV_DEV, EV_REP):
                        r = evaluate(arm, n, budget, seed, ev, vs, cache)
                        lat = pd.DataFrame(r["latency"])
                        al = lat[lat.alarm]
                        rows.append({
                            "arm": arm, "seed": seed, "decision_n": n,
                            "checked_prefixes": str(list(policy_ns(n))),
                            "budget": f"{budget}/120", "evidence_status": ev,
                            "TP_of_21": r["pooled"]["TP"],
                            "FN_of_21": r["pooled"]["FN"],
                            "detected_within_frozen_policy_first_alarm_le_4":
                                int((al.first_alarm_n <= PRIMARY_N).sum()),
                            "detected_only_after_n4_first_alarm_gt_4":
                                int((al.first_alarm_n > PRIMARY_N).sum()),
                            "first_alarm_median_n": (float(al.first_alarm_n.median())
                                                     if len(al) else np.nan),
                            "FP_pooled": r["pooled"]["FP_pooled_decisions"],
                            "normal_pooled": r["pooled"]["normal_pooled_decisions"],
                            "distinct_normal_bursts_alarmed":
                                r["pooled"]["distinct_normal_bursts_alarmed"],
                            "distinct_normal_exposure":
                                r["pooled"]["distinct_normal_exposure"],
                            "reading": "an F1 gain at n > 4 that comes from "
                                       "`detected_only_after_n4` is LATER detection, "
                                       "not better early detection",
                            "unit": "burst"})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- main
def main() -> None:
    t0 = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    REC.mkdir(parents=True, exist_ok=True)
    print("EXP-011 — selection-safe backbone decision audit")
    print(f"threshold rule: {RULE}\n{RULE_TEXT[RULE]}\n")

    ns = tuple(sorted(set(SWEEP_NS) | {PRIMARY_N}))
    vs, _samples = build_all_v(ns)
    cache: dict = {}

    # ---------------------------------------------- D1, axes 1-3 at n = 4
    print("[1] scoring the frontier arms at n = 4, both budgets, both evidence "
          "statuses ...")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = run_grid(FRONTIER_ARMS, PRIMARY_N, BUDGETS, (EV_DEV, EV_REP), vs, cache)
    pooled, per_fold = res["pooled"], res["per_fold"]
    pooled.to_csv(OUT / "exp011_pooled_per_seed.csv", index=False)
    per_fold.to_csv(OUT / "exp011_per_fold.csv", index=False)
    res["latency"].to_csv(OUT / "exp011_latency_per_burst.csv", index=False)

    back = pooled[pooled.arm.isin(BACKBONES)]

    # axis 1 — detection / miss
    a1 = _agg(back, ["TP", "FN", "first_alarm_at_n2", "first_alarm_at_n3",
                     "first_alarm_at_n4", "no_alarm_through_n"])
    a1["abnormal_decisions"] = N_ABN
    a1["recall_pct_mean_over_seeds"] = [
        round(float(back[(back.arm == r.arm) & (back.budget == r.budget)
                         & (back.evidence_status == r.evidence_status)].recall.mean())
              * 100, 2) for r in a1.itertuples()]
    a1["recall_text"] = a1["TP"].astype(str) + "/21 abnormal bursts (one recording)"
    a1["missed_abnormal_ids_per_seed"] = [
        str(back[(back.arm == r.arm) & (back.budget == r.budget)
                 & (back.evidence_status == r.evidence_status)]
            .sort_values("seed").missed_abnormal_ids.tolist())
        for r in a1.itertuples()]
    a1["evidence_caveat"] = a1.evidence_status.map(lambda e: EVIDENCE[e]["caveat"])
    a1["unit"] = "burst"
    a1.to_csv(OUT / "exp011_axis1_detection.csv", index=False)
    print("\n[axis 1] detection / miss — development evidence, 1/120:")
    print(a1[(a1.evidence_status == EV_DEV) & (a1.budget == "1/120 = 0.83%")][
        ["arm", "TP", "FN", "first_alarm_at_n2", "first_alarm_at_n3",
         "first_alarm_at_n4", "no_alarm_through_n",
         "missed_abnormal_ids_per_seed"]].to_string(index=False))

    # axis 2 — earliness distribution (full, not just the median)
    a2_rows = []
    for k, g in back.groupby(["arm", "budget", "evidence_status", "seed"], sort=False):
        arm, budget, ev, seed = k
        tot = N_ABN
        for n in policy_ns(PRIMARY_N):
            c = int(g[f"first_alarm_at_n{n}"].iloc[0])
            a2_rows.append({"arm": arm, "budget": budget, "evidence_status": ev,
                            "seed": seed, "first_alarm_prefix_n": n,
                            "seconds_after_first_sample": round((n - 1) * DT_S, 2),
                            "count": c, "of_abnormal_bursts": tot,
                            "pct": round(c / tot * 100, 2),
                            "cumulative_detected": int(
                                sum(g[f"first_alarm_at_n{j}"].iloc[0]
                                    for j in policy_ns(PRIMARY_N) if j <= n)),
                            "unit": "burst"})
        a2_rows.append({"arm": arm, "budget": budget, "evidence_status": ev,
                        "seed": seed, "first_alarm_prefix_n": "no alarm through n = 4",
                        "seconds_after_first_sample": np.nan,
                        "count": int(g["no_alarm_through_n"].iloc[0]),
                        "of_abnormal_bursts": tot,
                        "pct": round(int(g["no_alarm_through_n"].iloc[0]) / tot * 100, 2),
                        "cumulative_detected": int(g["TP"].iloc[0]), "unit": "burst"})
    a2 = pd.DataFrame(a2_rows)
    a2["dt_convention"] = ("within-burst dt = 0.100 s exactly (§E1); seconds = "
                           "(n - 1) x 0.1 s measured from the burst's first sample")
    a2["wording_rule"] = ("this is DECISION LATENCY inside a burst, not a pre-failure "
                          "warning and not a failure lead time")
    a2.to_csv(OUT / "exp011_axis2_earliness.csv", index=False)
    print("\n[axis 2] earliness distribution — development evidence, 1/120, seed 0:")
    print(a2[(a2.evidence_status == EV_DEV) & (a2.budget == "1/120 = 0.83%")
             & (a2.seed == 0)][["arm", "first_alarm_prefix_n",
                                "seconds_after_first_sample", "count", "pct"]]
          .to_string(index=False))

    # axis 3 — normal false alarms
    a3 = _agg(back, ["FP_pooled_decisions", "distinct_normal_bursts_alarmed"])
    a3["normal_pooled_decisions"] = [
        int(back[(back.arm == r.arm) & (back.budget == r.budget)
                 & (back.evidence_status == r.evidence_status)]
            .normal_pooled_decisions.iloc[0]) for r in a3.itertuples()]
    a3["distinct_normal_exposure"] = [
        int(back[(back.arm == r.arm) & (back.budget == r.budget)
                 & (back.evidence_status == r.evidence_status)]
            .distinct_normal_exposure.iloc[0]) for r in a3.itertuples()]
    a3["distinct_alarm_ids_per_seed"] = [
        str(back[(back.arm == r.arm) & (back.budget == r.budget)
                 & (back.evidence_status == r.evidence_status)]
            .sort_values("seed").distinct_normal_alarm_ids.tolist())
        for r in a3.itertuples()]
    a3["counting_note"] = (
        "FP_pooled_decisions counts one decision per (fold, burst): the same normal "
        "burst is decided 3x, once per rotation fold. distinct_normal_bursts_alarmed "
        "counts BURSTS. The two are not interchangeable (RA-10).")
    a3["evidence_caveat"] = a3.evidence_status.map(lambda e: EVIDENCE[e]["caveat"])
    a3["unit"] = "burst"
    a3.to_csv(OUT / "exp011_axis3_normal_false_alarms.csv", index=False)
    sl = res["slices"]
    sl_ag = (sl[sl.arm.isin(BACKBONES)]
             .groupby(["arm", "budget", "evidence_status", "slice_variable", "slice",
                       "seed"], as_index=False)
             .agg(exposure_bursts=("exposure_bursts", "sum"),
                  alarms=("alarms", "sum"), abstained=("abstained", "sum")))
    sl_ag["alarm_rate_pct"] = (sl_ag.alarms / sl_ag.exposure_bursts * 100).round(2)
    sl_ag["exposure_note"] = ("pooled over the 3 rotation folds: exposure counts "
                              "DECISIONS, = 3 x the distinct burst count")
    sl_ag["unit"] = "burst decision"
    sl_ag.to_csv(OUT / "exp011_axis3_slice_exposure.csv", index=False)
    print("\n[axis 3] normal false alarms — development evidence (validation):")
    print(a3[a3.evidence_status == EV_DEV][
        ["arm", "budget", "FP_pooled_decisions", "normal_pooled_decisions",
         "distinct_normal_bursts_alarmed", "distinct_normal_exposure",
         "distinct_alarm_ids_per_seed"]].to_string(index=False))

    # axis 3b — the independent development false-alarm evidence
    print("\n[axis 3b] train-only within-day control (adds B_MCD, which EXP-010 "
          "never ran) ...")
    wday = within_day_backbones(vs)
    wday.to_csv(OUT / "exp011_axis3b_within_day_backbones.csv", index=False)
    print(wday[wday.direction == "forward_fit_early_report_late"][
        ["arm", "seed", "nominal_budget", "report_alarms_over_exposure",
         "report_alarm_rate_pct"]].to_string(index=False))

    # axis 4 — probability / model quality
    print("\n[axis 4] probability layer ...")
    prob_rows, rep_rows = [], []
    for arm in BACKBONES:
        for seed in arm_seeds(arm):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                prob_rows += dev_probability(arm, PRIMARY_N, seed, vs, cache)
                rep_rows += report_brier(arm, PRIMARY_N, seed, vs)
    prob = pd.DataFrame(prob_rows)
    rep = pd.DataFrame(rep_rows)
    prob.to_csv(OUT / "exp011_axis4_probability_per_fold.csv", index=False)
    a4 = []
    for arm in BACKBONES:
        p = prob[prob.arm == arm]
        r = rep[rep.arm == arm]
        per_seed_dev = p.groupby("seed").brier_dev_heldout.mean()
        per_seed_rep = r.groupby("seed").brier_report_frozen.mean()
        a4.append({
            "arm": arm, "decision_n": PRIMARY_N,
            "detector_formula": ARM_FORMULA[arm],
            "stochastic": ARMS[arm]["stochastic"],
            "seeds": str(list(arm_seeds(arm))), "n_seeds": len(arm_seeds(arm)),
            "probability_source_frozen_E5": r.probability_source.iloc[0],
            "probability_source_dev_mirror": p.dev_probability_source.iloc[0],
            "brier_dev_heldout_mean_sd": _ms(per_seed_dev.tolist()),
            "brier_dev_heldout_evidence": EV_DEV,
            "brier_report_frozen_mean_sd": _ms(per_seed_rep.tolist()),
            "brier_report_frozen_evidence": EV_REP,
            "dev_platt_fit_set": p.dev_platt_fit_set.iloc[0],
            "dev_platt_fit_prevalence_measured": " | ".join(
                p[p.seed == 0].sort_values("fold").dev_platt_fit_prevalence_measured),
            "dev_eval_prevalence_measured": " | ".join(
                p[p.seed == 0].sort_values("fold").dev_eval_prevalence_measured),
            "frozen_E5_calib_prevalence_measured": " | ".join(
                p[p.seed == 0].sort_values("fold").frozen_E5_calib_prevalence_measured),
            "dev_bins_with_1_to_4_bursts": int(
                p[p.seed == 0].dev_bins_with_1_to_4_bursts.sum()),
            "E5_label": "uncalibrated estimated probability",
            "E5_label_reason": (
                "~6-7 positives per fold: the reliability bins above 0.05 hold single "
                "digits, so calibration cannot be checked meaningfully (§E5)"),
            "complexity_note": COMPLEXITY_TEXT[arm],
            "complexity_rank_lower_is_simpler": COMPLEXITY_RANK[arm],
            "unit": "probability",
        })
    a4 = pd.DataFrame(a4)
    a4.to_csv(OUT / "exp011_axis4_probability.csv", index=False)
    print(a4[["arm", "brier_dev_heldout_mean_sd", "brier_report_frozen_mean_sd",
              "frozen_E5_calib_prevalence_measured"]].to_string(index=False))

    # runtime / determinism
    rt_rows = []
    for arm in BACKBONES:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            t = time.perf_counter()
            s1, d1 = score_arm(arm, PRIMARY_N, 1, 0, vs)
            wall = time.perf_counter() - t
            s2, _ = score_arm(arm, PRIMARY_N, 1, 0, vs)
        same = bool(np.allclose(s1[f"score_n{PRIMARY_N}"].to_numpy(float),
                                s2[f"score_n{PRIMARY_N}"].to_numpy(float),
                                equal_nan=True))
        rt_rows.append({
            "arm": arm, "decision_n": PRIMARY_N,
            "fit_seconds_per_fold": round(d1["fit_seconds"], 4),
            "score_seconds_per_fold": round(d1["score_seconds"], 4),
            "wall_seconds_fit_plus_score_one_fold": round(wall, 4),
            "cpu_ms_per_burst_decision": round(
                d1["score_seconds"] / max(d1["n_scored"], 1) * 1e3, 5),
            "declared_stochastic": ARMS[arm]["stochastic"],
            "rerun_reproduces_scores_exactly": same,
            "determinism_note": ("declared stochastic: identical seed reproduces, "
                                 "different seeds do not — 3 seeds reported"
                                 if ARMS[arm]["stochastic"] else
                                 "declared deterministic and verified by rerun"),
            "unit": "second"})
    rt = pd.DataFrame(rt_rows)
    rt.to_csv(OUT / "exp011_runtime_determinism.csv", index=False)

    # ----------------------------------------------------------- Pareto view
    par_rows, ver_rows = [], []
    for budget in BUDGETS:
        d, v = pareto_view(back, wday, prob, budget)
        par_rows.append(d)
        ver_rows.append(v)
    par = pd.concat(par_rows, ignore_index=True)
    ver = pd.concat(ver_rows, ignore_index=True)
    par.to_csv(OUT / "exp011_pareto_criteria.csv", index=False)
    ver.to_csv(OUT / "exp011_pareto_verdict.csv", index=False)
    print("\n[Pareto] development evidence only:")
    print(par.pivot_table(index=["budget", "criterion"], columns="arm",
                          values="value_mean_over_seeds").to_string())
    print()
    print(ver[["budget", "pair", "verdict", "criteria_where_first_is_better",
               "criteria_where_second_is_better"]].to_string(index=False))

    # ----------------- FA-11: earliness vs within-day false-alarm frontier
    print("\n[FA-11] earliness / within-day false-alarm frontier, PRE-REGISTERED "
          f"ladder {[f'{b}/120' for b in FRONTIER_BUDGETS]} ...")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        front = earliness_fp_frontier(vs, cache)
    front.to_csv(OUT / "exp011_earliness_fp_frontier.csv", index=False)
    frontier_figure(front, OUT / "fig_exp011_earliness_fp_frontier.png")
    print(front[["detector", "ladder_budget", "frozen_operating_point",
                 "within_day_forward_alarms_of_176", "within_day_forward_fp_rate_pct",
                 "not_alarmed_by_n2", "not_alarmed_by_n3", "not_alarmed_by_n4",
                 "TP_of_21", "dominated_at_matched_or_better_fp_rate",
                 "dominating_point"]].to_string(index=False))

    # ------------------------------------------------ D2: frontier + sweep
    print("\n[D2] early-detection frontier ...")
    fr = []
    for arm in FRONTIER_ARMS:
        for budget in BUDGETS:
            for ev in (EV_DEV, EV_REP):
                g = pooled[(pooled.arm == arm)
                           & (pooled.budget == f"{budget}/120 = {budget / N_VAL * 100:.2f}%")
                           & (pooled.evidence_status == ev)]
                dev_b = prob[prob.arm == arm].groupby("seed").brier_dev_heldout.mean() \
                    if arm in BACKBONES else None
                rep_b = rep[rep.arm == arm].groupby("seed").brier_report_frozen.mean() \
                    if arm in BACKBONES else None
                fr.append({
                    "detector": arm,
                    "detector_family": ("supervised" if ARMS[arm]["supervised"]
                                        else "normal-only"),
                    "detector_formula": ARM_FORMULA[arm],
                    "decision_prefix_n": PRIMARY_N,
                    "decision_prefix_seconds": round((PRIMARY_N - 1) * DT_S, 2),
                    "threshold_rule": RULE,
                    "budget": f"{budget}/120 = {budget / N_VAL * 100:.2f}%",
                    "evidence_status": ev,
                    "evidence_text": EVIDENCE[ev]["text"],
                    "seeds": str(list(arm_seeds(arm))), "n_seeds": len(arm_seeds(arm)),
                    "TP_of_21": _ms_int(g.TP.tolist()),
                    "FN_of_21": _ms_int(g.FN.tolist()),
                    "recall_pct": round(float(g.recall.mean()) * 100, 2),
                    "distinct_normal_bursts_alarmed": _ms_int(
                        g.distinct_normal_bursts_alarmed.tolist()),
                    "distinct_normal_exposure_bursts": int(
                        g.distinct_normal_exposure.iloc[0]),
                    "FP_pooled_decisions": _ms_int(g.FP_pooled_decisions.tolist()),
                    "normal_pooled_decisions": int(g.normal_pooled_decisions.iloc[0]),
                    "first_alarm_at_n2": _ms_int(g.first_alarm_at_n2.tolist()),
                    "first_alarm_at_n3": _ms_int(g.first_alarm_at_n3.tolist()),
                    "first_alarm_at_n4": _ms_int(g.first_alarm_at_n4.tolist()),
                    "no_alarm_through_n4": _ms_int(g.no_alarm_through_n.tolist()),
                    "first_alarm_seconds_at_n2_n3_n4": "0.1 / 0.2 / 0.3 s after the "
                                                       "burst's first sample",
                    "latency_distribution_summary": (
                        f"median {g.first_alarm_median_n.mean():.1f} · min "
                        f"{g.first_alarm_min_n.mean():.1f} · max "
                        f"{g.first_alarm_max_n.mean():.1f} prefix samples over the "
                        f"alarming bursts; the FULL distribution is in "
                        f"exp011_axis2_earliness.csv"),
                    "probability_quality_reference": (
                        f"dev held-out Brier {_ms(dev_b.tolist())} | frozen §E5 report "
                        f"Brier {_ms(rep_b.tolist())}" if dev_b is not None else
                        "not computed in EXP-011 (backbone axis only); frozen §E5 Brier "
                        "for this arm is in results/g3/exp003b_calibration_labels.csv"),
                    "abstained_abnormal_decisions": int(
                        g.abstained_abnormal_decisions.iloc[0]),
                    "abstained_normal_decisions": int(
                        g.abstained_normal_decisions.iloc[0]),
                    "abstention_rule": "an abstaining burst counts as NO ALARM and "
                                       "stays in the denominator (§E4)",
                    "missed_abnormal_ids_seed0": g.sort_values("seed")
                                                  .missed_abnormal_ids.iloc[0],
                    "unit": "burst",
                })
    frdf = pd.DataFrame(fr)
    frdf.to_csv(OUT / "early_detection_frontier.csv", index=False)
    print(frdf[frdf.evidence_status == EV_DEV][
        ["detector", "budget", "TP_of_21", "FN_of_21",
         "distinct_normal_bursts_alarmed", "first_alarm_at_n2", "first_alarm_at_n3",
         "first_alarm_at_n4", "no_alarm_through_n4"]].to_string(index=False))

    print("\n[D2b] n = 2..10 earliness decomposition ...")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sw = sweep_earliness(BACKBONES, vs, cache)
    sw.to_csv(OUT / "exp011_sweep_earliness_decomposition.csv", index=False)
    print(sw[(sw.arm == "B") & (sw.seed == 0) & (sw.budget == "6/120")][
        ["decision_n", "evidence_status", "TP_of_21",
         "detected_within_frozen_policy_first_alarm_le_4",
         "detected_only_after_n4_first_alarm_gt_4"]].to_string(index=False))

    # -------------------------------------------------- D3: interaction grid
    print("\n[D3] §E11 two-variable interaction view (RA-01) ...")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        grid, edges = interaction_2d(("B", "B_MCD"), GRID_PRIMARY, vs, cache)
        sgrid, sedges = interaction_2d(
            ("B",), {**GRID_SENSITIVITY, "role": "sensitivity"}, vs, cache)
    edges["grid_role"] = "primary"
    sedges["grid_role"] = "sensitivity"
    pd.concat([edges, sedges], ignore_index=True).to_csv(
        OUT / "exp011_grid_boundaries.csv", index=False)
    grid.to_csv(OUT / "exp011_interaction_2d.csv", index=False)
    sgrid.to_csv(OUT / "exp011_interaction_2d_sensitivity.csv", index=False)
    conc = pd.concat([interaction_concentration(grid),
                      interaction_concentration(sgrid)], ignore_index=True)
    conc.to_csv(OUT / "exp011_interaction_concentration.csv", index=False)
    print(conc[(conc.seed == 0) & (conc.budget == "6/120 = 5.00%")][
        ["grid", "detector", "evidence_status", "metric", "focus_cell",
         "inside_over_exposure", "outside_over_exposure",
         "rate_ratio_inside_over_outside"]].to_string(index=False))
    interaction_figure(grid, GRID_PRIMARY,
                       OUT / "fig_exp011_interaction_2d_development.png",
                       "6/120 = 5.00%", EV_DEV)
    interaction_figure(grid, GRID_PRIMARY,
                       OUT / "fig_exp011_interaction_2d_report.png",
                       "6/120 = 5.00%", EV_REP)
    print(grid[(grid.arm == "B") & (grid.budget == "6/120 = 5.00%")
               & (grid.seed == 0)][
        ["evidence_status", "side", "cell", "count_over_exposure", "rate_pct",
         "cell_flag"]].to_string(index=False))

    # ------------------------------------------------------- §E9 checks
    print("\n[E9] sanity checks ...")
    checks = []
    # (a) my report-evidence numbers must reproduce EXP-003b's amended rows exactly
    old = pd.read_csv(OUT / "exp003b_pooled_contingency.csv")
    old = old[(old.decision_n == PRIMARY_N) & (old.threshold_rule == RULE)]
    nid = ndiff = 0
    for _, o in old.iterrows():
        m = pooled[(pooled.arm == o.arm) & (pooled.seed == o.seed)
                   & (pooled.budget == o.budget)
                   & (pooled.evidence_status == EV_REP)]
        if not len(m):
            continue
        m = m.iloc[0]
        nid += 1
        ndiff += int(not (o.TP == m.TP and o.FP == m.FP_pooled_decisions
                          and o.FN == m.FN))
    checks.append({"check": "EXP-011's retrospective/report rows reproduce EXP-003b's "
                            "amended n = 4 rows exactly on TP/FP/FN",
                   "result": f"{nid - ndiff}/{nid} rows identical",
                   "unit": "table row"})
    assert ndiff == 0, "EXP-011 does not reproduce EXP-003b on the report evidence"
    # (b) the rotation covers all 21 abnormal bursts exactly once in each evidence view
    for ev in (EV_DEV, EV_REP):
        lat = res["latency"]
        g = lat[(lat.arm == "B") & (lat.evidence_status == ev)
                & (lat.budget == "1/120") & (lat.seed == 0)]
        checks.append({
            "check": f"[{ev}] every abnormal burst is evaluated exactly once in the "
                     "pooled 21",
            "result": f"{g.abnormal_burst.nunique()} distinct bursts over "
                      f"{len(g)} decisions; ids "
                      f"{sorted(g.abnormal_burst.unique().tolist()) == list(range(21))}",
            "unit": "burst"})
    # (b2) for a fold-invariant normal-only arm the SELECTION-block view and the
    #      REPORT-block view of the abnormal side are the same 21 per-burst decisions
    lat = res["latency"]
    for arm in FRONTIER_ARMS:
        same = miss = 0
        for budget in BUDGETS:
            for seed in arm_seeds(arm):
                g = lat[(lat.arm == arm) & (lat.seed == seed)
                        & (lat.budget == f"{budget}/120")]
                d = g[g.evidence_status == EV_DEV].set_index("abnormal_burst")
                r = g[g.evidence_status == EV_REP].set_index("abnormal_burst")
                eq = (d["alarm"] == r.loc[d.index, "alarm"])
                fe = (d["first_alarm_n"].fillna(-1)
                      == r.loc[d.index, "first_alarm_n"].fillna(-1))
                same += int((eq & fe).sum())
                miss += int((~(eq & fe)).sum())
        checks.append({
            "check": f"{arm}: does the SELECTION-block view of the abnormal side give "
                     "the same per-burst decision as the REPORT-block view?",
            "result": f"{same}/{same + miss} burst-decisions identical on both alarm "
                      "and first-alarm prefix"
                      + (" — the arm is fold-invariant (normal-only fit + "
                         "validation-only thresholds), so the report block adds no "
                         "information the selection block did not already carry"
                         if miss == 0 else
                         " — the arm is fold-dependent (its positives come from the "
                         "fold's train block), so the two views genuinely differ"),
            "unit": "burst decision"})

    # (c) zero-alarm / 100% trips
    zero = pooled[(pooled.FP_pooled_decisions == 0)]
    checks.append({
        "check": "§E9 zero-alarm trip: how many arm x budget x evidence rows report "
                 "0 normal false alarms, and why",
        "result": f"{len(zero)}/{len(pooled)} rows. On {EV_DEV} the validation alarm "
                  "count is the THRESHOLD CONSTRAINT itself (<= budget by "
                  "construction), so a low number there is not discrimination; on "
                  f"{EV_REP} the amended threshold still sits above the whole test "
                  "block for the Mahalanobis arms (recorded in "
                  "exp003b_sanity_checks.csv rows 80-81, RA-02)",
        "unit": "table row"})
    full = pooled[pooled.recall >= 1.0]
    checks.append({"check": "§E9 100% trip: rows with recall = 1.0000 at n = 4",
                   "result": f"{len(full)}/{len(pooled)} rows"
                             + (f"; arms {sorted(full.arm.unique())}" if len(full) else ""),
                   "unit": "table row"})
    # (d) identical values across arms
    key = ["budget", "evidence_status"]
    for k, g in back[back.seed == 0].groupby(key):
        checks.append({
            "check": f"§E9 identical-value trip [{k}]: do the three backbones return "
                     "identical TP and identical miss sets?",
            "result": f"TP {dict(zip(g.arm, g.TP))}; miss sets "
                      f"{dict(zip(g.arm, g.missed_abnormal_ids))}",
            "unit": "burst"})
    # (e) seeds
    for arm in BACKBONES:
        checks.append({
            "check": f"{arm}: seed rule (§E9 rule 10)",
            "result": ("3 seeds (0,1,2), mean ± sd reported"
                       if ARMS[arm]["stochastic"] else
                       "declared deterministic; rerun-verified, not printed as 3 "
                       "identical seeds"),
            "unit": "seed"})
    # (f) the within-day control reproduces EXP-010 for the arms EXP-010 ran
    w10 = pd.read_csv(OUT / "exp010_within_day_control.csv")
    nsame = ntot = 0
    for _, r in wday.iterrows():
        m = w10[(w10.arm == r.arm) & (w10.seed == r.seed)
                & (w10.direction == r.direction)
                & (w10.nominal_budget == r.nominal_budget)]
        if len(m):
            ntot += 1
            nsame += int(int(m.iloc[0].report_alarms) == int(r.report_alarms))
    checks.append({
        "check": "the EXP-011 within-day control reproduces EXP-010's rows for the "
                 "arms EXP-010 ran (B, B2_IF); B_MCD is new",
        "result": f"{nsame}/{ntot} overlapping rows identical on report_alarms; "
                  f"{len(wday) - ntot} new rows (B_MCD)",
        "unit": "table row"})
    assert nsame == ntot, "within-day control diverged from EXP-010"
    # (f2) the FA-11 frontier's two frozen rungs must reproduce axis 3b exactly — the
    #      ladder is the same control, swept, not a second implementation
    nsame = ntot = 0
    for _, r in front.iterrows():
        if "frozen" not in r.frozen_operating_point:
            continue
        m = wday[(wday.arm == r.detector) & (wday.direction == WD_FORWARD)
                 & (wday.nominal_budget == r.ladder_budget)]
        ntot += 1
        nsame += int(_ms_int(m.sort_values("seed").report_alarms.tolist())
                     == r.within_day_forward_alarms_of_176)
    checks.append({
        "check": "FA-11 frontier: at the two FROZEN rungs (1/120, 6/120) the ladder "
                 "reproduces exp011_axis3b_within_day_backbones.csv exactly",
        "result": f"{nsame}/{ntot} arm x frozen-rung rows identical on "
                  "within-day forward alarms out of 176 bursts",
        "unit": "table row"})
    assert nsame == ntot, "the frontier ladder diverged from axis 3b at a frozen rung"
    # (f3) §E9 identical-value trip on the frontier's x axis
    ties = (front.groupby(["detector", "within_day_budget_applied"])
            .ladder_budget.apply(lambda s: sorted(set(s))))
    checks.append({
        "check": "§E9 identical-value trip on the FA-11 frontier: several ladder rungs "
                 "return the SAME within-day rate. Bug or construction?",
        "result": "construction, not a bug: the within-day threshold slice holds "
                  f"{int(wday[wday.direction == WD_FORWARD].thr_slice_bursts.iloc[0])} "
                  "bursts, and the applied budget is floor(budget/120 x that), an "
                  "INTEGER, so rungs that floor to the same integer share a threshold. "
                  "Rungs sharing an applied budget: "
                  + "; ".join(f"{d} {b} <- {v}" for (d, b), v in ties.items())
                  + ". Rungs with the SAME rate but DIFFERENT applied budgets (so the "
                    "thresholds really differ and the equality is a plateau in the "
                    "report half, not a stuck search): "
                  + ("none" if not _rate_plateaus(front) else _rate_plateaus(front)),
        "unit": "ladder rung"})
    # (f4) monotonicity of both frontier axes in the budget
    bad = []
    for arm in FRONTIER_PAIR:
        g = front[front.detector == arm].sort_values("ladder_rank")
        if (g.within_day_forward_fp_rate_pct_mean.diff().dropna() < -1e-9).any():
            bad.append(f"{arm}: within-day rate decreases as the budget loosens")
        for c in EARLINESS_COUNTERS:
            if (g[f"{c}_mean"].diff().dropna() > 1e-9).any():
                bad.append(f"{arm}: {c} increases as the budget loosens")
    checks.append({
        "check": "FA-11 frontier monotonicity: loosening the budget may not make an arm "
                 "both later AND quieter (that would indicate a threshold-search bug)",
        "result": "monotone on every rung and both axes" if not bad
                  else "VIOLATIONS: " + "; ".join(bad),
        "unit": "ladder rung"})
    # (f5) the frontier's answer, as a measured statement
    for arm in FRONTIER_PAIR:
        g = front[front.detector == arm]
        checks.append({
            "check": f"FA-11 frontier: is {arm} dominated at a matched-or-better "
                     "within-day false-alarm rate by the other arm at any rung?",
            "result": f"{int(g.dominated_at_matched_or_better_fp_rate.sum())}/{len(g)} "
                      "rungs dominated"
                      + ("" if not g.dominated_at_matched_or_better_fp_rate.any()
                         else "; dominating points " + str(sorted(
                             set(g.loc[g.dominated_at_matched_or_better_fp_rate,
                                       "dominating_point"])))),
            "unit": "ladder rung"})
    # (g) the dt convention
    man = pd.read_csv(ROOT / "data" / "processed" / "split_manifest_v1.csv")
    bad = int((np.abs(man.duration_s - (man.n_samples - 1) * DT_S) > 1e-9).sum())
    checks.append({
        "check": "seconds convention: duration_s == (n_samples - 1) x 0.1 s for every "
                 "burst, so first_alarm_seconds = (n - 1) x 0.1 s is the real timestamp "
                 "elapsed time, not an assumption",
        "result": f"{len(man) - bad}/{len(man)} bursts satisfy it exactly",
        "unit": "burst"})
    # (h) grid exposure completeness
    for side in ("normal_FP", "abnormal_FN"):
        g = grid[(grid.arm == "B") & (grid.seed == 0) & (grid.side == side)
                 & (grid.budget == "6/120 = 5.00%") & (grid.evidence_status == EV_REP)]
        checks.append({
            "check": f"§E11 grid [{side}, {EV_REP}]: cell exposures sum to the full "
                     "block, so no burst is dropped",
            "result": f"{int(g.exposure_bursts.sum())} bursts over "
                      f"{len(g)} non-empty cells; "
                      f"{int((g.cell_flag == 'low_exposure').sum())} low-exposure cells "
                      f"(< {LOW_EXPOSURE} bursts)",
            "unit": "burst"})
    # (i) thresholds read validation only
    checks.append({
        "check": "every threshold in EXP-011 is fitted on the 120 normal VALIDATION "
                 "bursts (§E3), including for the retrospective rows",
        "result": "verified by construction: fit_policy_amended is always called with "
                  "scored[(recording=='normal') & (split=='val')], and the within-day "
                  "control asserts assert_no_test_read on its own slices",
        "unit": "bool"})
    chk = pd.DataFrame(checks)
    chk.to_csv(OUT / "exp011_sanity_checks.csv", index=False)
    print(chk.to_string(index=False))

    # ------------------------------------------------------- results.csv
    rows = []
    for arm in BACKBONES:
        for budget in BUDGETS:
            for ev in (EV_DEV, EV_REP):
                bstr = f"{budget}/120 = {budget / N_VAL * 100:.2f}%"
                g = pooled[(pooled.arm == arm) & (pooled.budget == bstr)
                           & (pooled.evidence_status == ev)]
                p4 = a4[a4.arm == arm].iloc[0]
                w = wday[(wday.arm == arm)
                         & (wday.direction == "forward_fit_early_report_late")
                         & (wday.nominal_budget
                            == f"{budget}/120 = {budget / 120 * 100:.2f}%")]
                rows.append({
                    "detector": arm, "detector_formula": ARM_FORMULA[arm],
                    "detector_note": ARM_NOTE[arm],
                    "detector_family": "normal-only",
                    "split": "normal 352/120/127 + abnormal 3-block rotation (frozen)",
                    "threshold_rule": RULE, "prefix_n": PRIMARY_N,
                    "prefix_seconds": round((PRIMARY_N - 1) * DT_S, 2),
                    "budget": bstr, "evidence_status": ev,
                    "seeds": str(list(arm_seeds(arm))),
                    "TP_of_21": _ms_int(g.TP.tolist()),
                    "FN_of_21": _ms_int(g.FN.tolist()),
                    "recall_pct": round(float(g.recall.mean()) * 100, 2),
                    "first_alarm_at_n2_n3_n4": " / ".join(
                        _ms_int(g[f"first_alarm_at_n{k}"].tolist())
                        for k in policy_ns(PRIMARY_N)),
                    "no_alarm_through_n4": _ms_int(g.no_alarm_through_n.tolist()),
                    "distinct_normal_bursts_alarmed": _ms_int(
                        g.distinct_normal_bursts_alarmed.tolist()),
                    "distinct_normal_exposure": int(g.distinct_normal_exposure.iloc[0]),
                    "FP_pooled_decisions": _ms_int(g.FP_pooled_decisions.tolist()),
                    "normal_pooled_decisions": int(g.normal_pooled_decisions.iloc[0]),
                    "within_day_forward_fp_rate_pct": (
                        f"{w.report_alarm_rate_pct.mean():.2f}"
                        if len(w) else "n/a"),
                    "within_day_forward_fp_over_exposure": (
                        str(sorted(w.report_alarms_over_exposure.tolist()))
                        if len(w) else "n/a"),
                    "brier_dev_heldout": p4.brier_dev_heldout_mean_sd,
                    "brier_report_frozen": p4.brier_report_frozen_mean_sd,
                    "probability_status": p4.E5_label,
                    "frozen_E5_calib_prevalence_measured":
                        p4.frozen_E5_calib_prevalence_measured,
                    "complexity": COMPLEXITY_TEXT[arm],
                    # wall-clock cost is deliberately NOT a value in this table:
                    # it is not byte-reproducible and would make results.csv fail the
                    # Run-All determinism check (same fix as EXP-003's runtime split).
                    "cpu_ms_per_burst_decision_source":
                        "results/g3/exp011_runtime_determinism.csv "
                        "(wall clock, declared non-deterministic)",
                    "missed_abnormal_ids_seed0": g.sort_values("seed")
                                                  .missed_abnormal_ids.iloc[0],
                    "unit": "burst",
                })
    resdf = pd.DataFrame(rows)
    resdf.to_csv(REC / "results.csv", index=False)

    print(f"\ntotal runtime {time.perf_counter() - t0:.1f} s (CPU only)")
    print(f"wrote exp011_*.csv + early_detection_frontier.csv to {OUT}")
    print(f"wrote {REC}/results.csv")
    return {"pooled": pooled, "per_fold": per_fold, "a1": a1, "a2": a2, "a3": a3,
            "a4": a4, "wday": wday, "prob": prob, "rep": rep, "par": par, "ver": ver,
            "frontier": frdf, "sweep": sw, "grid": grid, "edges": edges,
            "sgrid": sgrid, "conc": conc, "checks": chk, "runtime": rt,
            "results": resdf, "earliness_fp_frontier": front}


if __name__ == "__main__":
    main()
