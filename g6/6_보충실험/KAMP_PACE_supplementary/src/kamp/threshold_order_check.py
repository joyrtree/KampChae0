# 역할: 세 시점 임계값을 정하는 순서에 대한 민감도 점검 (메인 제출 패키지와 같은 파일)
"""Threshold-order dependence audit — DIAGNOSTIC ONLY, changes no headline number.

WHY THIS EXISTS
---------------
`research/reviews/G3_reaudit.md` RA-09 found that the amended rank descent
(`kamp.model_comparison.fit_policy_amended`, authorized by the G3 REVISE gate)
is **greedy in a declared but arbitrary prefix order** (k = N, N-1, ..., 2), and that at
least one reported number depends on it (TS at 6/120: 6 FP descending vs 3 FP
ascending). The repository currently reads as if those numbers were an intrinsic
consequence of "the amendment". This module measures how much of the effect is the
**descent order** instead.

WHAT IT IS NOT
--------------
It does NOT switch the headline procedure. `fit_policy_amended`'s default is unchanged
(`DESCENT_ORDER_DEFAULT = "desc_N_to_2"`), every headline table still calls it without
the new `order` argument, and this module writes only `threshold_order_*` files. It
does not start G4 and does not design an intervention.

WHAT IT MEASURES
----------------
At the frozen primary prefix n = 4 the policy checks k in {2, 3, 4}, so there are
exactly **6** descent orders. All 6 are run for all 7 R2 arms at both frozen budgets
(1/120 and 6/120), 3 seeds for the stochastic arms, 3 rotation folds, giving for each
(arm, budget, order, seed):

  * the full-policy VALIDATION alarm count against the budget (the §E3 constraint);
  * the selected threshold VALUE and its RANK on the empirical validation grid at each
    checked prefix (rank 1 = the validation maximum), plus the number of distinct ranks
    the descent lowered;
  * which checked prefix CONSUMED each validation alarm (budget attribution);
  * selection-side TP/FN over the 21 abnormal bursts (each burst scored once, by the
    fold whose SELECTION/calib block contains it, by a detector that never trained on
    it) and the selection FIRST-ALARM distribution over n = 2 / 3 / 4 / none;
  * the single-check selection sensitivity at each prefix, which is what makes
    "earlier-prefix sensitivity sacrificed to later-prefix sensitivity" a measured
    quantity rather than an impression.

EVIDENCE DISCIPLINE (`research/reviews/G2_holdout_consumption_audit.md`)
------------------------------------------------------------------------
Every emitted row carries `evidence_status`:

  selection/development  — validation normals 352-471 and the fold's abnormal
                           SELECTION (calib) block. This is the ONLY evidence a
                           procedural choice between orders may rest on.
  retrospective/report   — the fold's abnormal REPORT block and normal test 472-598.
                           Printed for completeness; these blocks are consumed and may
                           NOT rank an order.

Nothing here fits a threshold on anything but validation normals.

FROZEN VALUES: untouched. n = 4, checked prefixes {2,3,4}, the normal split, the
3-block abnormal rotation, both budgets, canonicalization, causal inputs and the §E5
probability paths are all inherited unmodified. `v_2`'s rank-6 covariance still goes
through `np.linalg.pinv(rcond=1e-10, hermitian=True)` inside the unmodified `ArmB`.

Run:  PYTHONPATH=src python -m kamp.threshold_order_check
"""

from __future__ import annotations

import itertools
import time
import warnings

import numpy as np
import pandas as pd

from kamp.data_audit import ROOT
from kamp.baseline_models import (
    ARMS,
    N_ABN,
    N_TEST,
    N_VAL,
    PRIMARY_N,
    build_all_v,
    policy_ns,
    score_arm,
)
from kamp.model_comparison import (
    DESCENT_ORDER_DEFAULT,
    RULE_AMENDED,
    fit_policy_amended,
)
from kamp.pace_model import FOLDS, policy_alarm

OUT = ROOT / "outputs" / "tables"

BUDGETS = (1, 6)
SEEDS = (0, 1, 2)

EV_DEV = "selection/development"
EV_REP = "retrospective/report"

#: the two named orders of the audit question, plus every remaining permutation of the
#: three checked prefixes at n = 4. `ORDER_LABEL` maps a prefix tuple to its label.
def _orders(pns: tuple[int, ...]) -> dict[str, tuple[int, ...]]:
    out: dict[str, tuple[int, ...]] = {}
    for perm in itertools.permutations(pns):
        if perm == tuple(reversed(pns)):
            label = "desc_N_to_2"
        elif perm == tuple(pns):
            label = "asc_2_to_N"
        else:
            label = "perm_" + "".join(str(k) for k in perm)
        out[label] = perm
    return out


ORDER_ROLE = {
    "desc_N_to_2": "CURRENT HEADLINE ORDER (fit_policy_amended default)",
    "asc_2_to_N": "early-priority order: the earliest checked prefix descends first",
}


def arm_seeds(arm: str) -> tuple[int, ...]:
    return SEEDS if ARMS[arm]["stochastic"] else (0,)


# --------------------------------------------------------------- grid bookkeeping
def val_grid(val: pd.DataFrame, k: int) -> np.ndarray:
    """Distinct evaluable validation scores at checked prefix k, descending."""
    s = val.loc[val[f"eval_n{k}"], f"score_n{k}"].to_numpy(float)
    return np.sort(np.unique(s))[::-1]


def grid_rank(grid: np.ndarray, thr: float) -> int:
    """1-based rank of `thr` on the descending validation grid (1 = validation max).

    The threshold is always an element of the grid (the shared-`q` start uses
    `method='higher'` and the descent only steps onto grid values), so this is exact.
    """
    hit = np.flatnonzero(grid == thr)
    if hit.size != 1:
        raise AssertionError(f"threshold {thr!r} is not a unique validation grid value")
    return int(hit[0]) + 1


# ------------------------------------------------------------------ one cell
def run_cell(arm: str, budget: int, order_label: str, order: tuple[int, ...],
             seed: int, pns: tuple[int, ...], scored_by_fold: dict) -> dict:
    """One (arm, budget, order, seed) over the 3 rotation folds.

    Returns pooled development and retrospective rows plus per-fold/per-prefix rows.
    """
    per_prefix, budget_rows = [], []
    sel_first: dict = {2: 0, 3: 0, 4: 0, "none": 0}
    sel_tp = rep_tp = fp = 0
    sel_missed, rep_missed = [], []
    val_alarm_strs, val_alarm_counts = [], []
    sel_single = {k: 0 for k in pns}
    val_single = {k: 0 for k in pns}
    ranks_by_prefix = {k: [] for k in pns}
    lowered_by_prefix = {k: [] for k in pns}
    thr_by_prefix = {k: [] for k in pns}
    sel_abstained = rep_abstained = 0

    for fold, role in FOLDS.items():
        scored = scored_by_fold[fold]
        val = scored[(scored.recording == "normal") & (scored.split == "val")]
        pol = fit_policy_amended(val, budget, pns, order=order)
        thr = pol["thresholds"]
        assert pol["val_alarms"] <= budget, "order audit produced an inadmissible policy"

        a_val = policy_alarm(val, thr, pns)
        val_alarm_counts.append(int(a_val["alarm"].sum()))
        val_alarm_strs.append(f"{int(a_val['alarm'].sum())}/{N_VAL}")
        claimed = a_val.loc[a_val.alarm, "first_alarm_n"].astype(int).value_counts()
        for k in pns:
            budget_rows.append({
                "arm": arm, "budget": f"{budget}/120", "order": order_label,
                "seed": seed, "fold": fold, "checked_prefix": k,
                "val_alarms_claimed_at_this_prefix": int(claimed.get(k, 0)),
                "val_alarms_total": int(a_val["alarm"].sum()),
                "val_exposure": N_VAL, "unit": "normal validation burst",
                "evidence_status": EV_DEV})

        sel = scored[(scored.recording == "abnormal")
                     & (scored.rotation_block == role["calib"])]
        rep = scored[(scored.recording == "abnormal")
                     & (scored.rotation_block == role["report"])]
        test = scored[(scored.recording == "normal") & (scored.split == "test")]
        a_sel = policy_alarm(sel, thr, pns)
        a_rep = policy_alarm(rep, thr, pns)
        a_test = policy_alarm(test, thr, pns)

        sel_tp += int(a_sel["alarm"].sum())
        rep_tp += int(a_rep["alarm"].sum())
        fp += int(a_test["alarm"].sum())
        sel_abstained += int(a_sel["abstained"].sum())
        rep_abstained += int(a_rep["abstained"].sum())
        sel_missed += a_sel.loc[~a_sel.alarm, "burst"].astype(int).tolist()
        rep_missed += a_rep.loc[~a_rep.alarm, "burst"].astype(int).tolist()
        for k, c in a_sel.loc[a_sel.alarm, "first_alarm_n"].astype(int).value_counts().items():
            sel_first[int(k)] += int(c)
        sel_first["none"] += int((~a_sel["alarm"]).sum())

        for k in pns:
            g = val_grid(val, k)
            r = grid_rank(g, float(thr[k]))
            ranks_by_prefix[k].append(r)
            lowered_by_prefix[k].append(int(pol["ranks_lowered"][k]))
            thr_by_prefix[k].append(float(thr[k]))
            vs_single = int((val[f"eval_n{k}"] & (val[f"score_n{k}"] > thr[k])).sum())
            ss_single = int((sel[f"eval_n{k}"] & (sel[f"score_n{k}"] > thr[k])).sum())
            val_single[k] += vs_single
            sel_single[k] += ss_single
            per_prefix.append({
                "arm": arm, "budget": f"{budget}/120", "order": order_label,
                "order_prefixes": str(order), "seed": seed, "fold": fold,
                "checked_prefix": k, "threshold": round(float(thr[k]), 6),
                "threshold_rank_on_val_grid": r, "val_grid_distinct_values": int(g.size),
                "ranks_lowered_from_shared_q": int(pol["ranks_lowered"][k]),
                "shared_q_threshold": round(float(pol["shared_q_thresholds"][k]), 6),
                "single_check_val_alarms_of_120": vs_single,
                "single_check_selection_TP_of_7": ss_single,
                "selection_block": role["calib"],
                "evidence_status": EV_DEV, "unit": "burst"})

    n_alarmed_sel = sel_tp
    dev = {
        "arm": arm, "detector_family": ("supervised" if ARMS[arm]["supervised"]
                                        else "normal-only"),
        "decision_n": PRIMARY_N, "checked_prefixes": str(list(pns)),
        "threshold_rule": RULE_AMENDED, "order": order_label,
        "order_prefixes": str(order),
        "order_role": ORDER_ROLE.get(order_label, "diagnostic permutation"),
        "budget": f"{budget}/120 = {budget / N_VAL * 100:.2f}%", "seed": seed,
        "evidence_status": EV_DEV,
        "val_policy_alarms_per_fold": "/".join(f"{c}" for c in val_alarm_counts)
                                      + f" of {N_VAL} each",
        "val_policy_alarms_max": max(val_alarm_counts),
        "budget_respected": bool(max(val_alarm_counts) <= budget),
        "TP_of_21": sel_tp, "FN_of_21": N_ABN - sel_tp,
        "selection_recall": round(sel_tp / N_ABN, 4),
        "selection_missed_ids": str(sorted(sel_missed)),
        "selection_abstained": sel_abstained,
        "first_alarm_n2": sel_first[2], "first_alarm_n3": sel_first[3],
        "first_alarm_n4": sel_first[4], "first_alarm_none": sel_first["none"],
        "first_alarm_distribution": (f"n2 {sel_first[2]}/21 | n3 {sel_first[3]}/21 | "
                                     f"n4 {sel_first[4]}/21 | none {sel_first['none']}/21"),
        "mean_first_alarm_n_over_alarming": (
            round(float((2 * sel_first[2] + 3 * sel_first[3] + 4 * sel_first[4])
                        / n_alarmed_sel), 4) if n_alarmed_sel else np.nan),
        **{f"thr_rank_k{k}": (int(np.mean(ranks_by_prefix[k]))
                              if len(set(ranks_by_prefix[k])) == 1
                              else round(float(np.mean(ranks_by_prefix[k])), 2))
           for k in pns},
        **{f"ranks_lowered_k{k}": (int(np.mean(lowered_by_prefix[k]))
                                   if len(set(lowered_by_prefix[k])) == 1
                                   else round(float(np.mean(lowered_by_prefix[k])), 2))
           for k in pns},
        **{f"thr_k{k}": round(float(np.mean(thr_by_prefix[k])), 6) for k in pns},
        **{f"single_check_sel_TP_k{k}_of_21": sel_single[k] for k in pns},
        **{f"single_check_val_alarms_k{k}_of_360": val_single[k] for k in pns},
        "thr_ranks_identical_across_folds": bool(
            all(len(set(ranks_by_prefix[k])) == 1 for k in pns)),
        "n_abnormal_selection_decisions": N_ABN,
        "unit": "burst",
    }
    rep_row = {
        "arm": arm, "detector_family": dev["detector_family"],
        "decision_n": PRIMARY_N, "checked_prefixes": str(list(pns)),
        "threshold_rule": RULE_AMENDED, "order": order_label,
        "order_prefixes": str(order),
        "order_role": ORDER_ROLE.get(order_label, "diagnostic permutation"),
        "budget": dev["budget"], "seed": seed, "evidence_status": EV_REP,
        "val_policy_alarms_per_fold": dev["val_policy_alarms_per_fold"],
        "val_policy_alarms_max": dev["val_policy_alarms_max"],
        "budget_respected": dev["budget_respected"],
        "TP_of_21": rep_tp, "FN_of_21": N_ABN - rep_tp,
        "FP_of_381": fp, "TN_of_381": 3 * N_TEST - fp,
        "precision": round(rep_tp / (rep_tp + fp), 4) if rep_tp + fp else np.nan,
        "recall": round(rep_tp / N_ABN, 4),
        "f1": round(2 * rep_tp / (2 * rep_tp + fp + (N_ABN - rep_tp)), 4) if rep_tp else 0.0,
        "report_missed_ids": str(sorted(rep_missed)),
        "report_abstained": rep_abstained,
        "n_abnormal_report_decisions": N_ABN, "n_normal_test_decisions": 3 * N_TEST,
        "unit": "burst",
        "report_caveat": "retrospective/report — the abnormal report blocks and normal "
                         "test 472-598 were already consumed at G2 "
                         "(G2_holdout_consumption_audit.md). These numbers are printed "
                         "for completeness and MUST NOT be used to choose a descent "
                         "order.",
    }
    return {"dev": dev, "rep": rep_row, "per_prefix": per_prefix,
            "budget_attribution": budget_rows}


# ------------------------------------------------------------------------ main
def main() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    pns = policy_ns(PRIMARY_N)
    orders = _orders(pns)
    print("=" * 96)
    print("THRESHOLD-ORDER DEPENDENCE AUDIT (diagnostic; RA-09). n = 4, checked "
          f"prefixes {list(pns)}.")
    print(f"    {len(orders)} descent orders x 7 arms x 2 budgets x seeds x 3 folds. "
          "Headline default unchanged.")
    print("=" * 96)

    vs, _samples = build_all_v(pns)
    dev_rows, rep_rows, prefix_rows, budget_rows = [], [], [], []
    for arm in ARMS:
        for seed in arm_seeds(arm):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                scored_by_fold = {f: score_arm(arm, PRIMARY_N, f, seed, vs)[0]
                                  for f in FOLDS}
            for budget in BUDGETS:
                for label, order in orders.items():
                    c = run_cell(arm, budget, label, order, seed, pns, scored_by_fold)
                    dev_rows.append(c["dev"])
                    rep_rows.append(c["rep"])
                    prefix_rows += c["per_prefix"]
                    budget_rows += c["budget_attribution"]
        print(f"    {arm}: done, {time.perf_counter() - t0:.0f} s elapsed")

    dev = pd.DataFrame(dev_rows)
    rep = pd.DataFrame(rep_rows)
    pre = pd.DataFrame(prefix_rows)
    bud = pd.DataFrame(budget_rows)

    diag = pd.concat([dev, rep], ignore_index=True)
    diag.to_csv(OUT / "threshold_order_diagnostic.csv", index=False)
    pre.to_csv(OUT / "threshold_order_thresholds.csv", index=False)
    bud.to_csv(OUT / "threshold_order_budget_attribution.csv", index=False)

    # ------------------------------- the two named orders, side by side (dev only)
    keep = ["arm", "budget", "seed", "val_policy_alarms_max", "TP_of_21",
            "first_alarm_n2", "first_alarm_n3", "first_alarm_n4", "first_alarm_none",
            "mean_first_alarm_n_over_alarming",
            "thr_rank_k2", "thr_rank_k3", "thr_rank_k4",
            "single_check_sel_TP_k2_of_21", "single_check_sel_TP_k3_of_21",
            "single_check_sel_TP_k4_of_21"]
    d = dev[dev.order.isin(["desc_N_to_2", "asc_2_to_N"])]
    wide = d.pivot_table(index=["arm", "budget", "seed"], columns="order",
                         values=[c for c in keep if c not in ("arm", "budget", "seed")])
    wide.columns = [f"{a}__{b}" for a, b in wide.columns]
    wide = wide.reset_index()
    for c in [c for c in keep if c not in ("arm", "budget", "seed")]:
        wide[f"{c}__delta_asc_minus_desc"] = (wide[f"{c}__asc_2_to_N"]
                                              - wide[f"{c}__desc_N_to_2"])
    wide["evidence_status"] = EV_DEV
    wide["unit"] = "burst"
    wide.to_csv(OUT / "threshold_order_desc_vs_asc.csv", index=False)

    # ------------------------------- spread over all orders (dev only), per cell
    sp = (dev.groupby(["arm", "budget", "seed"])
          .agg(n_orders=("order", "nunique"),
               TP_min=("TP_of_21", "min"), TP_max=("TP_of_21", "max"),
               n_distinct_TP=("TP_of_21", "nunique"),
               first_n2_min=("first_alarm_n2", "min"),
               first_n2_max=("first_alarm_n2", "max"),
               mean_first_min=("mean_first_alarm_n_over_alarming", "min"),
               mean_first_max=("mean_first_alarm_n_over_alarming", "max"),
               n_distinct_threshold_vectors=("order", "count"))
          .reset_index())
    sig = dev.copy()
    sig["thr_vector"] = sig[[f"thr_k{k}" for k in pns]].astype(str).agg("|".join, axis=1)
    nv = (sig.groupby(["arm", "budget", "seed"]).thr_vector.nunique()
          .rename("n_distinct_threshold_vectors").reset_index())
    sp = sp.drop(columns=["n_distinct_threshold_vectors"]).merge(
        nv, on=["arm", "budget", "seed"])
    sp["TP_spread"] = sp.TP_max - sp.TP_min
    sp["first_alarm_n2_spread"] = sp.first_n2_max - sp.first_n2_min
    sp["evidence_status"] = EV_DEV
    sp["unit"] = "burst"
    sp.to_csv(OUT / "threshold_order_spread.csv", index=False)

    # ------------------------------- retrospective spread (labelled, never decisive)
    rsp = (rep.groupby(["arm", "budget", "seed"])
           .agg(FP_min=("FP_of_381", "min"), FP_max=("FP_of_381", "max"),
                TP_min=("TP_of_21", "min"), TP_max=("TP_of_21", "max"),
                f1_min=("f1", "min"), f1_max=("f1", "max")).reset_index())
    rsp["FP_spread"] = rsp.FP_max - rsp.FP_min
    rsp["TP_spread"] = rsp.TP_max - rsp.TP_min
    rsp["evidence_status"] = EV_REP
    rsp["unit"] = "burst"
    rsp["caveat"] = ("retrospective/report — printed for completeness; these blocks are "
                     "consumed and may not rank a descent order")
    rsp.to_csv(OUT / "threshold_order_spread_report.csv", index=False)

    # ---------------------------------------------------------------- §E9 checks
    checks = []
    checks.append({
        "check": "default reproduction: fit_policy_amended(order=DESCENT_ORDER_DEFAULT) "
                 "equals the unparameterised call used by every headline table",
        "result": str(_default_unchanged(vs, pns)), "unit": "bool",
        "evidence_status": EV_DEV})
    checks.append({
        "check": "§E3 admissibility under EVERY order: does any (arm, budget, order, "
                 "seed, fold) exceed its validation budget?",
        "result": f"{int((~dev.budget_respected).sum())}/{len(dev)} cells exceed the "
                  "budget (0 expected: the descent asserts its own compliance)",
        "unit": "cell", "evidence_status": EV_DEV})
    for budget in BUDGETS:
        s = sp[sp.budget.str.startswith(f"{budget}/")]
        checks.append({
            "check": f"§E9 identical-values trip at {budget}/120: how many arm-seed cells "
                     "give the SAME selection TP under all 6 orders, and the same "
                     "threshold vector?",
            "result": f"identical TP in {int((s.TP_spread == 0).sum())}/{len(s)} cells; "
                      f"a single distinct threshold vector in "
                      f"{int((s.n_distinct_threshold_vectors == 1).sum())}/{len(s)} cells. "
                      "Identical TP with several distinct threshold vectors is the "
                      "expected pattern: the orders land on different thresholds that "
                      "happen to classify the 21 selection bursts the same way",
            "unit": "arm-seed cell", "evidence_status": EV_DEV})
    checks.append({
        "check": "RA-09 reproduction (retrospective, for completeness only): TS at "
                 "6/120, FP_of_381 descending vs ascending",
        "result": _ra09_string(rep), "unit": "burst", "evidence_status": EV_REP})
    checks.append({
        "check": "abstentions counted as no alarm and kept in the denominator (§E4): "
                 "selection abstentions at n = 4 over the 21 abnormal bursts",
        "result": f"{int(dev.selection_abstained.max())}/21 abstained in the worst cell; "
                  "every abstaining burst is counted as FN",
        "unit": "burst", "evidence_status": EV_DEV})
    chk = pd.DataFrame(checks)
    chk.to_csv(OUT / "threshold_order_sanity_checks.csv", index=False)

    print("\n[1] desc vs asc, development evidence, seed 0, n = 4:")
    show = wide[wide.seed == 0][
        ["arm", "budget", "TP_of_21__desc_N_to_2", "TP_of_21__asc_2_to_N",
         "first_alarm_n2__desc_N_to_2", "first_alarm_n2__asc_2_to_N",
         "thr_rank_k2__desc_N_to_2", "thr_rank_k2__asc_2_to_N",
         "thr_rank_k4__desc_N_to_2", "thr_rank_k4__asc_2_to_N"]]
    print(show.to_string(index=False))
    print("\n[2] spread over all 6 orders (development evidence):")
    print(sp[["arm", "budget", "seed", "n_distinct_threshold_vectors", "TP_min",
              "TP_max", "TP_spread", "first_alarm_n2_spread"]].to_string(index=False))
    print("\n[3] retrospective/report spread (NOT decision evidence):")
    print(rsp[["arm", "budget", "seed", "TP_min", "TP_max", "FP_min", "FP_max",
               "FP_spread"]].to_string(index=False))
    print(f"\n[4] §E9 checks -> outputs/tables/threshold_order_sanity_checks.csv")
    print(chk[["check", "result"]].to_string(index=False))
    print(f"\ntotal runtime {time.perf_counter() - t0:.1f} s (CPU only)")
    return {"diag": diag, "dev": dev, "rep": rep, "prefix": pre, "budget": bud,
            "wide": wide, "spread": sp, "spread_report": rsp, "checks": chk}


def _default_unchanged(vs: dict, pns: tuple[int, ...]) -> bool:
    """The parameterised call with its default must equal the old unparameterised one."""
    ok = True
    for arm in ARMS:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sc = score_arm(arm, PRIMARY_N, 1, 0, vs)[0]
        val = sc[(sc.recording == "normal") & (sc.split == "val")]
        for budget in BUDGETS:
            a = fit_policy_amended(val, budget, pns)
            b = fit_policy_amended(val, budget, pns, order=DESCENT_ORDER_DEFAULT)
            c = fit_policy_amended(val, budget, pns, order=tuple(reversed(pns)))
            ok &= a["thresholds"] == b["thresholds"] == c["thresholds"]
    return bool(ok)


def _ra09_string(rep: pd.DataFrame) -> str:
    r = rep[(rep.arm == "TS") & (rep.budget.str.startswith("6/"))]
    d = int(r[r.order == "desc_N_to_2"].FP_of_381.iloc[0])
    a = int(r[r.order == "asc_2_to_N"].FP_of_381.iloc[0])
    return (f"descending {d}/381 pooled normal-test decisions, ascending {a}/381 "
            f"(3 folds x 127 bursts); difference {d - a}")


if __name__ == "__main__":
    main()
