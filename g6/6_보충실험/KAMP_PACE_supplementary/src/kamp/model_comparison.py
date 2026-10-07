# 역할: 동일 조건 모델 비교: 공동 예산 임계값 규칙, 판정 시점 0.1-0.9초 (메인 제출 패키지와 같은 파일)
"""EXP-003b — the R2 comparison table, repaired after the G3 REVISE gate decision.

EXP-003b does NOT replace EXP-003. `src/kamp/baseline_models.py`,
`outputs/tables/baseline_*.csv` and `research/experiments/EXP-003/` stay on disk exactly as
they were produced at G3 and remain the historical record. This module writes only
`outputs/tables/compare_*.csv` and `outputs/summaries/model_comparison/results.csv`, and it
re-imports every arm, feature and policy function from the EXP-003 / EXP-004 modules
so that no algorithm is duplicated.

What it repairs (objection ids from `research/reviews/G3_audit.md`):

  GR-02  the frozen 1/120 operating point was DEGENERATE. The G2 implementation used
         one shared quantile level `q` across all checked prefixes, and the audit
         verified that for all 7 arms the resulting per-`n` thresholds sit exactly on
         the VALIDATION MAXIMUM at every checked prefix, i.e. the policy alarms only
         above the single most extreme validation burst and raises 0/120 validation
         alarms against a budget of 1/120. `precision = 1.0000` is then a statement
         about threshold placement, not about discrimination.

         THRESHOLD-POLICY AMENDMENT, authorized by the G3 REVISE gate decision and
         recorded as such in research/experiments/EXP-003b/README.md.

         The shared-`q` construction was ALREADY non-compliant with §E3's own
         wording: §E3 asks for "the most sensitive threshold whose full-policy alarm
         fraction stays within the budget", and a threshold sitting on the validation
         maximum is not the most sensitive admissible one. The amendment therefore
         moves the implementation TOWARDS §E3 and changes no frozen value in
         `rules/EVALUATION.md` §E1–§E5: same split, same prefix set, same sequential
         policy, same budgets (1/120 and 6/120), same causal inputs, same
         test-blindness. See `fit_policy_amended`.

         Both rules are run for every arm and both are reported, so the effect of the
         amendment is visible (column `threshold_rule`).

  GR-05  the frozen §E1 sensitivity sweep n = 2…10 was never run. It is run here for
         every arm, every budget and both threshold rules, with an explicit §E9
         treatment of the F1 = 1.0000 rows the audit found at n = 7 and n = 8.

  GR-04  `FP_of_381` triples the false alarms of a fold-invariant normal-only arm,
         because the same 127 test bursts are scored three times by the same
         detector. The pooled convention is KEPT (it is what makes the abnormal
         rotation honest for positives) and the replication is made visible by the
         new `distinct_FP_bursts_of_127` column plus a measured
         `fp_sets_identical_across_folds` flag.

  GR-02/E9 machine-readable caveats: `degenerate_operating_point` and
         `precision_interpretation` columns are written into the CSVs themselves, and
         are computed from the actual thresholds (is the threshold the validation
         maximum? does the policy use any of its budget?), never hardcoded.

  GR-07  the Brier ranking mixed two probability code paths. §E5 is FROZEN and its
         split is kept exactly: supervised arms (LR, GB) keep their declared
         `predict_proba`, normal-only arms keep Platt on the allowed selection block.
         What is unified here is the EVALUATION path: every arm's declared
         probability goes through the same Brier / reliability code, a
         `probability_source` column names the method per arm, and
         `calib_prevalence` is reported correctly per arm family (the G3 file printed
         the Platt set's 7/127 = 5.5% on the supervised rows too, where no such
         calibration set exists). A uniform-Platt variant for the supervised arms is
         written to a SEPARATE file labelled sensitivity-only; it is not a protocol
         change and is not used in any headline row.

Unchanged and inherited, not re-implemented: `v_n` (`kamp.features`), the seven arms
and `score_arm` (`kamp.baseline_models`), `ModelB`, `fit_policy` (shared-`q`),
`policy_alarm`, `platt_table`, `FOLDS`, `RELIABILITY_BINS` (`kamp.pace_model`).
`ModelB` uses `np.linalg.pinv(rcond=1e-10, hermitian=True)`; no `inv` anywhere.

Run:  PYTHONPATH=src python -m kamp.model_comparison
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd

from kamp.data_audit import ROOT
from kamp.baseline_models import (
    ARM_FORMULA,
    ARM_NOTE,
    ARMS,
    N_ABN,
    N_FOLDS,
    N_TEST,
    N_VAL,
    PRIMARY_N,
    _pos_slice,
    _slices,
    _train_slice,
    build_all_v,
    policy_ns,
    probabilities,
    score_arm,
)
from kamp.pace_model import (
    FOLDS,
    RELIABILITY_BINS,
    fit_policy,
    platt_table,
    policy_alarm,
)
OUT = ROOT / "outputs" / "tables"
REC = ROOT / "outputs" / "summaries" / "model_comparison"

#: the full frozen §E1 sensitivity sweep (EXP-003 ran only the reported subset)
SWEEP_NS = tuple(range(2, 11))
#: the frozen reported prefixes (§E1 row 6); the probability layer is computed here
REPORTED_NS = (3, 4, 5, 10)
BUDGETS = (1, 6)
SEEDS = (0, 1, 2)

#: Evidence label carried by every row of the headline R2 comparison table (FA-09).
#: The table's TP/FN come from the abnormal ROTATION REPORT blocks and its FP/TN from
#: the normal TEST block 472-598; `research/reviews/G2_holdout_consumption_audit.md`
#: established that both were read at G2 and that those reads changed design, so no
#: block in this dataset is `untouched` and these rows are retrospective by
#: construction. `evidence_status` is a constant column here because every row of this
#: table shares the same status; EXP-011's tables vary it per row.
EVIDENCE_STATUS_R2 = (
    "retrospective/report — TP/FN from the abnormal rotation REPORT blocks, FP/TN from "
    "the normal TEST block 472-598; both were already consumed by design feedback at "
    "G2 (research/reviews/G2_holdout_consumption_audit.md). Thresholds are still fitted "
    "on the 120 normal VALIDATION bursts only (no code-level test fitting), but these "
    "numbers may NOT carry a model-selection argument on their own. The "
    "selection/development view of the same arms is outputs/tables/early_*.csv."
)

#: the two threshold rules compared in every table
RULE_SHARED_Q = "shared_q_historical"
RULE_AMENDED = "amended_rank_descent"
RULES = (RULE_SHARED_Q, RULE_AMENDED)

RULE_TEXT = {
    RULE_SHARED_Q:
        "one shared quantile level q across all checked prefixes; per-k threshold = "
        "empirical q-quantile of the 120 validation normal scores (np.quantile "
        "method='higher'); q lowered along the empirical grid, last admissible q taken. "
        "G2 implementation, kept here as the HISTORICAL row (EXP-003)",
    RULE_AMENDED:
        "shared-q as above, then a validation-only rank descent: for k = N, N-1, ..., 2 "
        "lower thr[k] to the next lower DISTINCT validation score while the FULL-POLICY "
        "validation alarm count stays within the budget. Upper tail; ties -> the higher "
        "(more conservative) threshold, i.e. a burst alarms only if score > thr, so "
        "bursts tied at the threshold value do not alarm. Result: no single threshold "
        "can be lowered one rank without exceeding the budget (locally maximal "
        "sensitivity). AMENDMENT authorized by the G3 REVISE gate decision; it moves "
        "the implementation towards §E3's 'most sensitive threshold within the budget' "
        "and changes no frozen §E1-§E5 value",
}


# --------------------------------------------------------- threshold amendment
def _val_arrays(val: pd.DataFrame, pns: tuple[int, ...]):
    """Validation scores/evaluability as arrays, in checked-prefix order."""
    S = np.column_stack([val[f"score_n{k}"].to_numpy(float) for k in pns])
    E = np.column_stack([val[f"eval_n{k}"].to_numpy(bool) for k in pns])
    return S, E


def _alarm_count(S: np.ndarray, E: np.ndarray, thr: list[float]) -> int:
    """Full-policy alarm count. Same formula as `policy_alarm`, array form.

    Used only inside the threshold search (it is called thousands of times); every
    fitted policy is re-checked against `policy_alarm` itself in `fit_policy_amended`.
    """
    alarm = np.zeros(S.shape[0], dtype=bool)
    for j in range(S.shape[1]):
        alarm |= E[:, j] & (S[:, j] > thr[j])
    return int(alarm.sum())


#: the DEFAULT descent order of the amendment: checks taken k = N, N-1, ..., 2.
DESCENT_ORDER_DEFAULT = "desc_N_to_2"


def descent_index_sequence(pns: tuple[int, ...], order) -> tuple[int, ...]:
    """Which checked prefixes the rank descent visits, in which order.

    `order` is either one of the two named strings or an explicit tuple of checked
    prefixes (a permutation of `pns`). The return value is the corresponding sequence
    of column indices into `pns`.

    DIAGNOSTIC PARAMETER. `DESCENT_ORDER_DEFAULT` reproduces the headline behaviour
    exactly and is the only value used by any headline table; the alternatives exist
    for `research/reviews/threshold_order_check.md` (re-audit finding RA-09).
    """
    if order == DESCENT_ORDER_DEFAULT:
        return tuple(range(len(pns) - 1, -1, -1))
    if order == "asc_2_to_N":
        return tuple(range(len(pns)))
    seq = tuple(order)
    if sorted(seq) != sorted(pns):
        raise ValueError(f"explicit descent order {seq} is not a permutation of {pns}")
    return tuple(pns.index(k) for k in seq)


def fit_policy_amended(val: pd.DataFrame, budget: int, pns: tuple[int, ...],
                       order=DESCENT_ORDER_DEFAULT) -> dict:
    """Validation-only, non-degenerate thresholds for the sequential policy.

    Step 1 — the unchanged shared-`q` search (`kamp.pace_model.fit_policy`).
    Step 2 — rank descent, checks taken in order k = N, N-1, ..., 2: lower thr[k] to
    the next lower distinct validation score as long as the FULL-POLICY validation
    alarm count stays <= budget. Alarms are monotone non-decreasing in every lowering,
    so the search is well defined and the end state is COORDINATE-WISE / LOCALLY
    MAXIMAL **under the order it was given**: no single threshold can be lowered one
    rank without breaking the budget. It is NOT a unique maximum over the joint
    threshold grid, and a different visiting order can end somewhere else — measured in
    `research/reviews/threshold_order_check.md`.

    Direction: upper tail. Tie rule: strict `>` at the threshold value, so validation
    bursts tied at the threshold do NOT alarm (the conservative side, identical to the
    shared-`q` rule's `method='higher'`). Resolution: the empirical validation grid at
    each checked prefix (at most one distinct score per evaluable validation burst).

    `order` is a DIAGNOSTIC parameter; its default is the headline behaviour and every
    headline table calls this function without it.

    Only the 120 normal VALIDATION bursts are read. No abnormal burst and no normal
    burst 472-598 touches any threshold.
    """
    base = fit_policy(val, budget, pns)
    thr = [float(base["thresholds"][k]) for k in pns]
    S, E = _val_arrays(val, pns)
    grids = [np.sort(np.unique(S[E[:, j], j]))[::-1] for j in range(len(pns))]
    lowered = [0] * len(pns)
    for j in descent_index_sequence(pns, order):
        while True:
            below = grids[j][grids[j] < thr[j]]
            if below.size == 0:
                break
            trial = list(thr)
            trial[j] = float(below[0])
            if _alarm_count(S, E, trial) <= budget:
                thr = trial
                lowered[j] += 1
            else:
                break
    thresholds = {k: thr[j] for j, k in enumerate(pns)}
    val_alarms = int(policy_alarm(val, thresholds, pns)["alarm"].sum())
    assert val_alarms == _alarm_count(S, E, thr), "search helper disagrees with policy_alarm"
    assert val_alarms <= budget, "amended policy exceeds the budget (§E3)"
    return {"q": float("nan"), "thresholds": thresholds, "val_alarms": val_alarms,
            "descent_order": (order if isinstance(order, str) else str(tuple(order))),
            "ranks_lowered": {k: lowered[j] for j, k in enumerate(pns)},
            "shared_q": float(base["q"]),
            "shared_q_thresholds": dict(base["thresholds"]),
            "shared_q_val_alarms": int(base["val_alarms"])}


def fit_policy_rule(rule: str, val: pd.DataFrame, budget: int,
                    pns: tuple[int, ...]) -> dict:
    if rule == RULE_SHARED_Q:
        p = fit_policy(val, budget, pns)
        return {**p, "ranks_lowered": {k: 0 for k in pns},
                "shared_q": p["q"], "shared_q_thresholds": dict(p["thresholds"]),
                "shared_q_val_alarms": p["val_alarms"]}
    if rule == RULE_AMENDED:
        return fit_policy_amended(val, budget, pns)
    raise ValueError(rule)


def threshold_degeneracy(val: pd.DataFrame, thr: dict[int, float],
                         pns: tuple[int, ...], budget: int, val_alarms: int) -> dict:
    """§E9 machine-readable degeneracy check, computed from the actual thresholds.

    An operating point is flagged DEGENERATE when the policy cannot use its budget:
    either the threshold equals the validation maximum at every checked prefix (so the
    policy alarms only above the single most extreme validation burst), or the
    full-policy validation alarm count is 0 against a budget of >= 1.
    """
    at_max = 0
    for k in pns:
        s = val.loc[val[f"eval_n{k}"], f"score_n{k}"].to_numpy(float)
        at_max += int(np.isclose(thr[k], s.max(), rtol=0, atol=0))
    all_at_max = at_max == len(pns)
    degenerate = bool(all_at_max or (val_alarms == 0 and budget >= 1))
    if degenerate:
        interp = (f"DEGENERATE: threshold equals the validation maximum at "
                  f"{at_max}/{len(pns)} checked prefixes and the full policy raises "
                  f"{val_alarms}/120 validation alarms against a budget of {budget}/120. "
                  "Precision here measures threshold placement, not discrimination "
                  "(§E9); read false alarms at the 6/120 point instead")
    else:
        interp = (f"non-degenerate: threshold below the validation maximum at "
                  f"{len(pns) - at_max}/{len(pns)} checked prefixes and the full policy "
                  f"uses {val_alarms}/120 of its {budget}/120 budget")
    return {"degenerate_operating_point": degenerate,
            "checks_at_validation_max": f"{at_max}/{len(pns)}",
            "precision_interpretation": interp}


def thr_vs_test_max(scored: pd.DataFrame, thr: dict[int, float],
                    pns: tuple[int, ...]) -> str:
    """§E9's pre-written explanation for a zero test FP, per checked prefix.

    Reads the test block once, for reporting only (no threshold, no selection).
    """
    test = scored[(scored.recording == "normal") & (scored.split == "test")]
    parts = []
    for k in pns:
        tm = float(test.loc[test[f"eval_n{k}"], f"score_n{k}"].max())
        parts.append(f"k={k}: thr {thr[k]:.4g} vs test max {tm:.4g} "
                     f"({'thr ABOVE the whole test block' if thr[k] >= tm else 'test exceeds thr'})")
    return " | ".join(parts)


# ------------------------------------------------------------------ evaluation
def _scored_cache(vs: dict[int, pd.DataFrame]) -> dict:
    """(arm, decision_n, fold, seed) -> scored frame. Fills lazily."""
    return {}


def get_scored(cache: dict, arm: str, decision_n: int, fold: int, seed: int,
               vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    key = (arm, decision_n, fold, seed)
    if key not in cache:
        cache[key] = score_arm(arm, decision_n, fold, seed, vs)[0]
    return cache[key]


def evaluate(arm: str, decision_n: int, budget: int, seed: int, rule: str,
             vs: dict[int, pd.DataFrame], cache: dict,
             with_slices: bool = True) -> dict:
    """One arm x prefix x budget x seed x threshold rule, over the 3 rotation folds.

    Same §6.3 pooled convention as EXP-003 (kept on purpose, GR-04): TP+FN over 21
    abnormal decisions, FP+TN over 3 x 127 = 381 normal decisions. New: the distinct
    normal test bursts behind those FPs, and whether the per-fold FP sets are equal.
    """
    pns = policy_ns(decision_n)
    per_fold, slice_rows, lat_rows = [], [], []
    tp = fp = 0
    fp_sets: list[frozenset] = []
    deg_flags, deg_texts, at_max, val_alarm_strs = [], [], [], []
    for fold, role in FOLDS.items():
        scored = get_scored(cache, arm, decision_n, fold, seed, vs)
        val = scored[(scored.recording == "normal") & (scored.split == "val")]
        pol = fit_policy_rule(rule, val, budget, pns)
        thr = pol["thresholds"]
        deg = threshold_degeneracy(val, thr, pns, budget, pol["val_alarms"])
        deg_flags.append(deg["degenerate_operating_point"])
        deg_texts.append(deg["precision_interpretation"])
        at_max.append(deg["checks_at_validation_max"])
        val_alarm_strs.append(f"{pol['val_alarms']}/120")
        test = scored[(scored.recording == "normal") & (scored.split == "test")]
        rep = scored[(scored.recording == "abnormal")
                     & (scored.rotation_block == role["report"])]
        a_test = policy_alarm(test, thr, pns)
        a_rep = policy_alarm(rep, thr, pns)
        fp_ids = sorted(a_test.loc[a_test.alarm, "burst"].astype(int).tolist())
        fp_sets.append(frozenset(fp_ids))
        tp += int(a_rep["alarm"].sum())
        fp += len(fp_ids)
        per_fold.append({
            "arm": arm, "decision_n": decision_n, "threshold_rule": rule,
            "budget": f"{budget}/120", "seed": seed, "fold": fold,
            "pos_train_block": role["pos_train"], "calib_block": role["calib"],
            "report_block": role["report"],
            "val_policy_alarms": f"{pol['val_alarms']}/120",
            "val_policy_alarm_pct": round(pol["val_alarms"] / N_VAL * 100, 2),
            "TP": int(a_rep["alarm"].sum()), "FN": 7 - int(a_rep["alarm"].sum()),
            "FP": len(fp_ids), "TN": N_TEST - len(fp_ids),
            "fp_burst_ids": str(fp_ids),
            "abnormal_report": "7 bursts (one recording)",
            "normal_test": f"{N_TEST} bursts",
            "missed_report_ids": str(sorted(a_rep.loc[~a_rep.alarm, "burst"].astype(int).tolist())),
            "abstained_report": int(a_rep["abstained"].sum()),
            "abstained_test": int(a_test["abstained"].sum()),
            "thr_at_decision_n": round(thr[decision_n], 6),
            "shared_q_thr_at_decision_n": round(pol["shared_q_thresholds"][decision_n], 6),
            "ranks_lowered_at_decision_n": pol["ranks_lowered"][decision_n],
            "shared_q_val_alarms": f"{pol['shared_q_val_alarms']}/120",
            **deg, "unit": "burst"})
        for _, r in a_rep.iterrows():
            lat_rows.append({"arm": arm, "decision_n": decision_n,
                             "threshold_rule": rule, "budget": f"{budget}/120",
                             "seed": seed, "fold": fold,
                             "abnormal_burst": int(r["burst"]),
                             "n_samples": int(r["n_samples"]), "alarm": bool(r["alarm"]),
                             "first_alarm_n": r["first_alarm_n"],
                             "first_alarm_seconds": r["first_alarm_seconds"]})
        if with_slices:
            for name, sl in _slices(test).items():
                a = policy_alarm(sl, thr, pns)
                slice_rows.append({"arm": arm, "decision_n": decision_n,
                                   "threshold_rule": rule, "budget": f"{budget}/120",
                                   "seed": seed, "fold": fold, "slice": name,
                                   "exposure_bursts": len(sl),
                                   "alarms": int(a["alarm"].sum()),
                                   "alarm_rate_pct": round(a["alarm"].mean() * 100, 2),
                                   "abstained": int(a["abstained"].sum()),
                                   "unit": "burst"})
    fn, tn = N_ABN - tp, N_FOLDS * N_TEST - fp
    prec = tp / (tp + fp) if tp + fp else np.nan
    rec = tp / N_ABN
    f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
    distinct_fp = sorted(set().union(*fp_sets)) if fp_sets else []
    lat = pd.DataFrame(lat_rows)
    alarmed = lat[lat.alarm] if len(lat) else lat
    pooled = {
        "arm": arm, "detector_formula": ARM_FORMULA[arm], "decision_n": decision_n,
        "threshold_rule": rule, "checked_prefixes": str(list(pns)),
        "budget": f"{budget}/120 = {budget / N_VAL * 100:.2f}%", "seed": seed,
        "val_policy_alarms_per_fold": "/".join(sorted(set(val_alarm_strs))),
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "distinct_FP_bursts_of_127": len(distinct_fp),
        "distinct_FP_burst_ids": str(distinct_fp),
        "fp_sets_identical_across_folds": bool(len(set(fp_sets)) == 1),
        "n_abnormal_decisions": N_ABN, "n_normal_decisions": N_FOLDS * N_TEST,
        "n_decisions_total": N_ABN + N_FOLDS * N_TEST,
        "prevalence_pct": round(N_ABN / (N_ABN + N_FOLDS * N_TEST) * 100, 2),
        "class_ratio_abn_to_norm": f"1:{N_FOLDS * N_TEST / N_ABN:.2f}",
        "precision": round(prec, 4) if np.isfinite(prec) else np.nan,
        "recall": round(rec, 4), "f1": round(f1, 4),
        "policy_recall_k_over_21": f"{tp}/21 = {rec * 100:.1f}%",
        "missed_abnormal_ids": str(sorted(lat.loc[~lat.alarm, "abnormal_burst"].tolist())),
        "degenerate_operating_point": bool(all(deg_flags)),
        "degenerate_in_n_folds": f"{sum(deg_flags)}/{N_FOLDS}",
        "checks_at_validation_max": "/".join(sorted(set(at_max))),
        "precision_interpretation": deg_texts[0],
        "latency_median_n": float(alarmed["first_alarm_n"].median()) if len(alarmed) else np.nan,
        "latency_min_n": float(alarmed["first_alarm_n"].min()) if len(alarmed) else np.nan,
        "latency_max_n": float(alarmed["first_alarm_n"].max()) if len(alarmed) else np.nan,
        "unit": "burst",
    }
    return {"pooled": pooled, "per_fold": per_fold, "slices": slice_rows,
            "latency": lat_rows}


# ----------------------------------------------------------------- probability
def frozen_calib_prevalence(vs: dict[int, pd.DataFrame],
                            decision_n: int) -> dict[int, str]:
    """MEASURED prevalence of the FROZEN §E5 Platt calibration set, per rotation fold.

    §E5's normal-only path calibrates on the fold's abnormal SELECTION block plus the
    120 normal validation bursts, but Platt is fitted on `cal_ok` — only the bursts
    EVALUABLE at `decision_n` (`kamp.pace_model.platt_table`). The nominal
    string "7/127 = 5.5%" therefore names a set that is never fitted in any fold.

    Evaluability is a property of the burst, not of the arm or of the seed, so this
    measurement is arm- and seed-independent and is made ONCE here (CLAUDE.md §6, one
    source per fact). Both the headline R2 table (`calib_meta` below) and
    `kamp.earliness_interaction.dev_probability` import this function rather than
    measuring the same quantity twice. Re-audit findings RA-07 / FA-13.

    Unit: bursts. Denominator: the per-fold Platt calibration set (abnormal selection
    block + 120 normal validation bursts, restricted to bursts evaluable at
    `decision_n`). Not pooled — one string per fold.
    """
    v = vs[decision_n]
    prev = {}
    for f, role in FOLDS.items():
        n_pos = int(((v.recording == "abnormal")
                     & (v.rotation_block == role["calib"]) & v.evaluable).sum())
        n_neg = int(((v.recording == "normal") & (v.split == "val") & v.evaluable).sum())
        prev[f] = (f"{n_pos}/{n_pos + n_neg} = "
                   f"{n_pos / (n_pos + n_neg) * 100:.2f}% "
                   f"(evaluable at n = {decision_n}; the nominal 7/127 = 5.5% is NOT the "
                   "measured set — RA-07)")
    return prev


def calib_meta(arm: str, decision_n: int, vs: dict[int, pd.DataFrame]) -> dict:
    """Per-arm §E5 path description and the prevalence of its OWN calibration set.

    GR-07 defect being fixed: the G3 reliability file stamped the Platt set's
    "7/127 = 5.5%" on the supervised rows, where no Platt set exists. The prevalence
    below is per FOLD and is measured, not assumed.

    FA-13 (final re-audit): the normal-only branch used to print the same nominal
    "7/127 = 5.5%" that EXP-011 measured to be wrong in all three folds. It now calls
    `frozen_calib_prevalence`, the single measured source.
    """
    if not ARMS[arm]["supervised"]:
        return {"probability_source": "Platt on the score (§E5 normal-only path)",
                "calib_set": "fold abnormal SELECTION block + 120 normal validation "
                             "bursts, restricted to the bursts EVALUABLE at the "
                             "decision prefix (`cal_ok`); the unevaluable bursts never "
                             "enter the Platt fit",
                "calib_prevalence": frozen_calib_prevalence(vs, decision_n)}
    n_neg = int(len(_train_slice(vs[decision_n])))
    prev = {}
    for f, role in FOLDS.items():
        n_pos = int(len(_pos_slice(vs[decision_n], role["pos_train"])))
        prev[f] = (f"n/a (no Platt set). Supervised TRAINING prevalence "
                   f"{n_pos}/{n_pos + n_neg} = {n_pos / (n_pos + n_neg) * 100:.1f}% "
                   f"(fold {f} abnormal train block, evaluable at n = {decision_n})")
    return {"probability_source": "native predict_proba (§E5 supervised path)",
            "calib_set": "none — the declared §E5 path for a supervised arm is its own "
                         "predict_proba; the model is TRAINED on accepted-normal + the "
                         "fold abnormal TRAIN block",
            "calib_prevalence": prev}


def reliability_unified(preds: pd.DataFrame, arm: str, decision_n: int,
                        meta: dict, prob_col: str = "prob") -> pd.DataFrame:
    """ONE Brier / reliability code path for every arm (§E6 'same evaluation code').

    The probability itself is whatever §E5 declares for that arm — this function does
    not recalibrate anything. Bins are the pre-declared §6.4 edges.
    """
    rows = []
    for fold, g in preds.groupby("fold"):
        pr = g[np.isfinite(g[prob_col])]
        brier = float(np.mean((pr[prob_col].to_numpy() - pr["label"].to_numpy()) ** 2))
        idx = np.digitize(pr[prob_col].to_numpy(), RELIABILITY_BINS[1:-1], right=True)
        for b in range(len(RELIABILITY_BINS) - 1):
            m = idx == b
            rows.append({"arm": arm, "decision_n": decision_n, "fold": int(fold),
                         "prob_col": prob_col,
                         "probability_source": meta["probability_source"],
                         "calibration_set": meta["calib_set"],
                         "calib_prevalence": meta["calib_prevalence"][int(fold)],
                         "bin_lo": RELIABILITY_BINS[b], "bin_hi": RELIABILITY_BINS[b + 1],
                         "n_bursts": int(m.sum()),
                         "mean_prob": round(float(pr[prob_col].to_numpy()[m].mean()), 4)
                         if m.any() else np.nan,
                         "observed_rate": round(float(pr["label"].to_numpy()[m].mean()), 4)
                         if m.any() else np.nan,
                         "brier_fold": round(brier, 6),
                         "n_report_bursts": len(pr),
                         "report_set": "127 normal test + 7 abnormal report bursts"})
    return pd.DataFrame(rows)


def uniform_platt_sensitivity(arm: str, decision_n: int, seed: int,
                              vs: dict[int, pd.DataFrame], cache: dict) -> list[dict]:
    """SENSITIVITY ONLY — not a protocol change, not used in any headline row.

    §E5 is FROZEN and declares `predict_proba` for supervised arms. This function asks
    one question the audit (GR-07) raised: what would the Brier of a supervised arm be
    if its score went through the SAME Platt layer the normal-only arms use? The answer
    is reported in its own file and never replaces the declared probability.
    """
    rows = []
    for fold in FOLDS:
        scored = get_scored(cache, arm, decision_n, fold, seed, vs)
        preds, _rel = platt_table(scored, decision_n)
        g = preds[preds.fold == fold]
        pr = g[np.isfinite(g["prob"])]
        rows.append({"arm": arm, "decision_n": decision_n, "fold": fold, "seed": seed,
                     "variant": "uniform Platt on the arm's own score",
                     "brier_fold": round(float(np.mean(
                         (pr["prob"].to_numpy() - pr["label"].to_numpy()) ** 2)), 6),
                     "status": "SENSITIVITY ONLY — §E5 (FROZEN) declares native "
                               "predict_proba for supervised arms; this row is not a "
                               "protocol change and is not used in any headline table",
                     "unit": "burst"})
    return rows


# ------------------------------------------------------------------------ main
def main() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    REC.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()
    print("=" * 96)
    print("EXP-003b — R2 comparison table, post-REVISE. 7 arms x n = 2..10 x budgets")
    print("           {1,6}/120 x 3 folds x TWO threshold rules (historical shared-q and")
    print("           the amended rank-descent rule authorized by the G3 REVISE gate).")
    print("           EXP-003's own artefacts are NOT touched.")
    print("=" * 96)

    vs, _samples = build_all_v(SWEEP_NS)
    cache: dict = _scored_cache(vs)

    # ------------------------------------------------- the sweep and the tables
    pooled_rows, fold_rows, slice_rows, lat_rows = [], [], [], []
    for arm, spec in ARMS.items():
        seeds = SEEDS if spec["stochastic"] else (0,)
        print(f"\n--- arm {arm}: "
              f"{'stochastic, 3 seeds' if spec['stochastic'] else 'DECLARED deterministic, 1 run + rerun check'}")
        for decision_n in SWEEP_NS:
            for rule in RULES:
                for budget in BUDGETS:
                    for seed in seeds:
                        r = evaluate(arm, decision_n, budget, seed, rule, vs, cache,
                                     with_slices=decision_n in REPORTED_NS)
                        r["pooled"]["stochastic"] = spec["stochastic"]
                        r["pooled"]["seed_label"] = ("seed 0 / deterministic"
                                                     if not spec["stochastic"]
                                                     else f"seed {seed}")
                        r["pooled"]["arm_note"] = ARM_NOTE[arm]
                        r["pooled"]["threshold_rule_text"] = RULE_TEXT[rule]
                        pooled_rows.append(r["pooled"])
                        fold_rows += r["per_fold"]
                        slice_rows += r["slices"]
                        lat_rows += r["latency"]
        print(f"    done, {time.perf_counter() - t_start:.0f} s elapsed")

    pooled = pd.DataFrame(pooled_rows)
    folds = pd.DataFrame(fold_rows)
    slices = pd.DataFrame(slice_rows)
    latency = pd.DataFrame(lat_rows)
    pooled.to_csv(OUT / "compare_pooled_contingency.csv", index=False)
    folds.to_csv(OUT / "compare_per_fold_contingency.csv", index=False)
    slices.to_csv(OUT / "compare_test_slice_alarms.csv", index=False)
    latency.to_csv(OUT / "compare_latency.csv", index=False)

    # ------------------------------------- reproduction check against EXP-003
    old = pd.read_csv(OUT / "baseline_pooled_contingency.csv")
    new = pooled[pooled.threshold_rule == RULE_SHARED_Q]
    cmp_rows = []
    for _, o in old.iterrows():
        m = new[(new.arm == o.arm) & (new.decision_n == o.decision_n)
                & (new.budget == o.budget) & (new.seed == o.seed)]
        assert len(m) == 1, (o.arm, o.decision_n, o.budget, o.seed)
        m = m.iloc[0]
        cmp_rows.append({"arm": o.arm, "decision_n": o.decision_n, "budget": o.budget,
                         "seed": o.seed,
                         "baseline_TP_FP_FN_TN": f"{o.TP}/{o.FP}/{o.FN}/{o.TN}",
                         "compare_sharedq_TP_FP_FN_TN": f"{m.TP}/{m.FP}/{m.FN}/{m.TN}",
                         "identical": bool(o.TP == m.TP and o.FP == m.FP
                                           and o.FN == m.FN and o.TN == m.TN),
                         "baseline_f1": o.f1, "compare_sharedq_f1": m.f1})
    cmp = pd.DataFrame(cmp_rows)
    cmp.to_csv(OUT / "compare_repro_vs_exp003.csv", index=False)
    print(f"\n[0] reproduction check vs EXP-003 (shared-q rows): "
          f"{int(cmp.identical.sum())}/{len(cmp)} rows identical on TP/FP/FN/TN")
    assert cmp.identical.all(), "EXP-003b does not reproduce EXP-003 under the old rule"

    # ------------------------------------------------- the threshold amendment
    print("\n[1] THRESHOLD AMENDMENT (authorized by the G3 REVISE gate decision):")
    print("    historical shared-q vs amended rank descent, at the primary prefix n = 4.")
    amend = folds[(folds.decision_n == PRIMARY_N) & (folds.seed == 0)][
        ["arm", "budget", "fold", "threshold_rule", "shared_q_thr_at_decision_n",
         "thr_at_decision_n", "ranks_lowered_at_decision_n", "shared_q_val_alarms",
         "val_policy_alarms", "checks_at_validation_max",
         "degenerate_operating_point"]]
    amend.to_csv(OUT / "compare_threshold_amendment.csv", index=False)
    print(amend[amend.fold == 1].to_string(index=False))

    # --------------------------------------------- the n = 2..10 frozen sweep
    sw = (pooled.groupby(["arm", "threshold_rule", "budget", "decision_n"])
          .agg(n_seeds=("seed", "nunique"),
               TP_mean=("TP", "mean"), TP_sd=("TP", lambda s: s.std(ddof=1)),
               FP_mean=("FP", "mean"), FP_sd=("FP", lambda s: s.std(ddof=1)),
               distinct_FP_mean=("distinct_FP_bursts_of_127", "mean"),
               f1_mean=("f1", "mean"), f1_sd=("f1", lambda s: s.std(ddof=1)),
               precision_mean=("precision", "mean"),
               degenerate=("degenerate_operating_point", "all"),
               val_alarms=("val_policy_alarms_per_fold", "first"))
          .reset_index())
    for c in ("TP_sd", "FP_sd", "f1_sd"):
        sw[c] = sw[c].fillna(0.0)
    sw = sw.round(4)
    sw["unit"] = "burst"
    sw.to_csv(OUT / "compare_sensitivity_sweep_n2_10.csv", index=False)
    print("\n[2] frozen §E1 sensitivity sweep n = 2..10 (EXP-003 ran only {3,4,5,10}).")
    print("    Model B, both rules, both budgets — TP/21, FP/381, F1:")
    b = sw[(sw.arm == "B")].pivot_table(
        index="decision_n", columns=["threshold_rule", "budget"],
        values=["TP_mean", "FP_mean", "f1_mean"])
    print(b.to_string())

    # ------------------------------------------------------- distinct FP file
    dfp = pooled[["arm", "decision_n", "threshold_rule", "budget", "seed", "FP",
                  "distinct_FP_bursts_of_127", "distinct_FP_burst_ids",
                  "fp_sets_identical_across_folds"]].copy()
    dfp["fp_counting_note"] = np.where(
        dfp.fp_sets_identical_across_folds,
        "the 3 rotation folds produce the SAME fit and the SAME thresholds for this arm "
        "(normal-only, fold-invariant), so the same test bursts are counted once per "
        "fold: FP_of_381 = 3 x distinct_FP_bursts_of_127",
        "the per-fold FP sets differ (thresholds/fits differ per fold), so FP_of_381 is "
        "not a simple multiple of the distinct count")
    dfp.to_csv(OUT / "compare_distinct_fp_bursts.csv", index=False)
    print("\n[3] GR-04 — FP replication made visible at n = 4, 6/120, seed 0:")
    print(dfp[(dfp.decision_n == PRIMARY_N) & (dfp.budget == "6/120 = 5.00%")
              & (dfp.seed == 0)][
        ["arm", "threshold_rule", "FP", "distinct_FP_bursts_of_127",
         "distinct_FP_burst_ids", "fp_sets_identical_across_folds"]].to_string(index=False))

    # ------------------------------------------------- §E5 probability layer
    print("\n[4] §E5 probability layer — DECLARED path per arm, ONE evaluation path.")
    rel_rows, cal_rows, sens_rows, pred_rows, bs_rows = [], [], [], [], []
    for arm in ARMS:
        st = bool(ARMS[arm]["stochastic"])
        arm_seeds = SEEDS if st else (0,)
        for decision_n in REPORTED_NS:
            meta = calib_meta(arm, decision_n, vs)
            # FA-13: the Brier of a stochastic arm is measured on EVERY declared seed
            # (§E1 rule 10 / §E9 rule 10). The reliability bins and the prediction dump
            # stay on the first declared seed — they are per-burst diagnostics, not a
            # ranking number — and say so in their own `seed` / `seeds_note` column.
            for seed in arm_seeds:
                preds = probabilities(arm, decision_n, seed, vs)
                for pc in ("prob",) + (("prob_corrected",) if arm == "LR" else ()):
                    r = reliability_unified(preds, arm, decision_n, meta, pc)
                    per_fold = r.groupby("fold").brier_fold.first()
                    bs_rows.append({
                        "arm": arm, "decision_n": decision_n, "prob_col": pc,
                        "seed": seed, "stochastic": st,
                        "brier_mean_over_folds": round(float(per_fold.mean()), 6),
                        "brier_per_fold": str([round(x, 6) for x in per_fold.tolist()]),
                        "n_folds": int(len(per_fold)),
                        "probability_source": meta["probability_source"],
                        "unit": "probability (Brier, mean over the 3 rotation folds)"})
                    if seed == arm_seeds[0]:
                        rel_rows.append(r)
                if seed == arm_seeds[0]:
                    keep = ["arm", "decision_n", "seed", "fold", "burst_id", "recording",
                            "burst", "split", "regime", "load_proxy", "label",
                            "n_samples", f"score_n{decision_n}", "prob",
                            "prob_corrected", "prob_source"]
                    pred_rows.append(
                        preds[[c for c in keep if c in preds.columns]]
                        .rename(columns={f"score_n{decision_n}": "score_at_decision_n"}))
                    if ARMS[arm]["supervised"]:
                        sens_rows += uniform_platt_sensitivity(arm, decision_n, seed,
                                                               vs, cache)
    rel = pd.concat(rel_rows, ignore_index=True)
    rel.to_csv(OUT / "compare_reliability.csv", index=False)
    pd.concat(pred_rows, ignore_index=True).to_csv(OUT / "compare_predictions.csv",
                                                   index=False)
    bs = pd.DataFrame(bs_rows)
    bs["seeds_note"] = (
        "one row per DECLARED seed. The reliability bins (compare_reliability.csv) and "
        "the per-burst dump (compare_predictions.csv) are written for the first "
        "declared seed only; the headline Brier in the R2 table is the mean ± sd over "
        "these rows.")
    bs.to_csv(OUT / "compare_brier_seeds.csv", index=False)
    for (arm, dn, pc), g in rel.groupby(["arm", "decision_n", "prob_col"]):
        occ = g[g.n_bursts > 0]
        thin = occ[occ.n_bursts < 5]
        st = bool(ARMS[arm]["stochastic"])
        sb = (bs[(bs.arm == arm) & (bs.decision_n == dn) & (bs.prob_col == pc)]
              .sort_values("seed"))
        per_seed = sb.brier_mean_over_folds.tolist()
        mean_over_seeds = float(np.mean(per_seed))
        sd_over_seeds = (float(np.std(per_seed, ddof=1)) if len(per_seed) > 1
                         else float("nan"))
        cal_rows.append({
            "arm": arm, "decision_n": dn, "prob_col": pc,
            "probability_source": g.probability_source.iloc[0],
            "calibration_set": g.calibration_set.iloc[0],
            # one entry per ROTATION FOLD, labelled. The old `.unique()` silently
            # collapsed folds 1 and 2 for the normal-only arms (their measured Platt
            # prevalence is the same 7/123) and left the reader unable to tell which
            # fold a string belonged to — FA-13 / rule 4 (every number carries its
            # denominator).
            "calib_prevalence": " | ".join(
                f"fold {int(f)}: {s}" for f, s in
                g.sort_values("fold").groupby("fold").calib_prevalence.first().items()),
            "occupied_bins_per_fold": f"{len(occ)}/{3 * (len(RELIABILITY_BINS) - 1)}",
            "bins_with_1_to_4_bursts": len(thin),
            "brier_mean_over_folds": round(mean_over_seeds, 6),
            "brier_sd_over_seeds": ("" if not st else round(sd_over_seeds, 6)),
            "brier_seeds": str(sb.seed.tolist()),
            "n_seeds": len(per_seed),
            "brier_per_seed": str([round(x, 6) for x in per_seed]),
            "brier_mean_sd_text": (
                f"{mean_over_seeds:.6f} ± {sd_over_seeds:.6f} (mean ± sd over "
                f"{len(per_seed)} declared seeds {sb.seed.tolist()}, each a mean over "
                "the 3 rotation folds)" if st else
                f"{mean_over_seeds:.6f} (deterministic arm: declared deterministic and "
                "rerun-verified, so no sd — this is 1 run, not 3 identical seeds)"),
            "brier_per_fold": str([round(x, 6) for x in
                                   g.groupby("fold").brier_fold.first().tolist()]),
            "brier_per_fold_note": (
                f"the 3 per-fold values above are seed {int(sb.seed.iloc[0])}; every "
                "declared seed is in outputs/tables/compare_brier_seeds.csv"),
            "E5_label": "uncalibrated estimated probability" if len(thin)
                        else "calibration checkable"})
    cal = pd.DataFrame(cal_rows)
    cal.to_csv(OUT / "compare_calibration_labels.csv", index=False)
    print(cal[cal.decision_n == PRIMARY_N].to_string(index=False))
    sens = pd.DataFrame(sens_rows)
    sens.to_csv(OUT / "compare_probability_sensitivity.csv", index=False)
    print("\n    [4b] SENSITIVITY ONLY (not a protocol change): supervised arms' Brier if")
    print("         their score went through the normal-only Platt layer instead:")
    print(sens[sens.decision_n == PRIMARY_N].groupby("arm").brier_fold.mean()
          .round(6).to_string())

    # ---------------------------------------------------------- §E9 checks
    print("\n[5] §E9 checks (0%, 100%, zero alarms, identical values -> suspect a bug first)")
    checks = []
    p4 = pooled[pooled.decision_n == PRIMARY_N]
    for arm in ARMS:
        for rule in RULES:
            for budget in BUDGETS:
                r = p4[(p4.arm == arm) & (p4.threshold_rule == rule)
                       & (p4.budget.str.startswith(f"{budget}/"))]
                checks.append({
                    "check": f"{arm} @ n=4 {budget}/120 [{rule}]: detector not dead",
                    "result": f"TP {r.TP.mean():.2f}/21", "unit": "burst"})
    worst = folds.groupby(["arm", "threshold_rule", "budget"]).val_policy_alarm_pct.max()
    for (arm, rule, budget), w in worst.items():
        lim = 0.83 if budget == "1/120" else 5.0
        checks.append({
            "check": f"{arm} [{rule}] {budget}: measured validation policy alarm rate "
                     "never exceeds its budget (§E3, §9 rejection criterion)",
            "result": f"max {w:.2f}% over folds and prefixes; budget {lim:.2f}%; "
                      f"admissible = {'YES' if w <= lim + 1e-9 else 'NO'}",
            "unit": "% of 120"})
    # degeneracy before/after the amendment
    for rule in RULES:
        sub = p4[p4.threshold_rule == rule]
        for budget in BUDGETS:
            s = sub[sub.budget.str.startswith(f"{budget}/")]
            checks.append({
                "check": f"§E9/GR-02 degeneracy at n=4, {budget}/120 [{rule}]: how many "
                         "arms sit on a degenerate operating point?",
                "result": f"{int(s.degenerate_operating_point.sum())}/{len(s)} arm-seed "
                          f"rows flagged degenerate; validation alarms achieved "
                          f"{sorted(set(s.val_policy_alarms_per_fold))}",
                "unit": "arm-seed row"})
    # the F1 = 1.0000 rows of the sweep
    ones = pooled[(pooled.f1 >= 1.0) | (pooled.precision >= 1.0) | (pooled.FP == 0)]
    checks.append({
        "check": "§E9 100%/zero-alarm trip: how many sweep rows report F1 = 1.0000, and "
                 "how many report FP = 0?",
        "result": f"F1 = 1.0000 in {int((pooled.f1 >= 1.0).sum())}/{len(pooled)} rows; "
                  f"FP = 0 in {int((pooled.FP == 0).sum())}/{len(pooled)} rows; "
                  f"precision = 1.0000 in {int((pooled.precision >= 1.0).sum())} rows. "
                  "Each F1 = 1.0000 row is decomposed in "
                  "outputs/tables/compare_e9_f1_one_decomposition.csv",
        "unit": "table row"})
    # A/TS distinct-score check carried over (GR-10)
    for arm in ("A", "TS"):
        sc = get_scored(cache, arm, PRIMARY_N, 1, 0, vs)
        nrm = sc[(sc.recording == "normal") & sc[f"eval_n{PRIMARY_N}"]]
        v = nrm[f"score_n{PRIMARY_N}"]
        dup = v[v.duplicated(keep=False)]
        ids = sorted(nrm.loc[dup.index, "burst"].astype(int).tolist())
        checks.append({
            "check": f"§E9 identical-values trip (GR-10): {arm} n=4 distinct scores among "
                     f"{len(nrm)} evaluable normal bursts; if fewer, name the tied bursts",
            "result": f"{v.nunique()} distinct; tied burst ids {ids if ids else 'none'}",
            "unit": "score value"})
    # determinism, declared per arm
    for arm, spec in ARMS.items():
        if spec["stochastic"]:
            checks.append({"check": f"{arm}: DECLARED stochastic — reported as 3 seeds "
                                    "(0,1,2), mean ± sd (§E9 rule 10)",
                           "result": "3 seeds run", "unit": "seed"})
            continue
        a = score_arm(arm, PRIMARY_N, 1, 0, vs)[0]
        b2 = score_arm(arm, PRIMARY_N, 1, 0, vs)[0]
        checks.append({
            "check": f"{arm}: DECLARED deterministic — a second fit+score run reproduces "
                     "every n=4 score exactly (not reported as three identical seeds)",
            "result": str(bool(np.allclose(a[f"score_n{PRIMARY_N}"].to_numpy(float),
                                           b2[f"score_n{PRIMARY_N}"].to_numpy(float),
                                           equal_nan=True))),
            "unit": "bool"})
    for arm in ARMS:
        for rule in RULES:
            for budget in BUDGETS:
                sc = get_scored(cache, arm, PRIMARY_N, 1, 0, vs)
                val = sc[(sc.recording == "normal") & (sc.split == "val")]
                pol = fit_policy_rule(rule, val, budget, policy_ns(PRIMARY_N))
                checks.append({
                    "check": f"{arm} @ n=4 {budget}/120 [{rule}]: §E9 pre-written "
                             "explanation for a zero test FP — is the threshold above "
                             "the whole test block at each checked prefix?",
                    "result": thr_vs_test_max(sc, pol["thresholds"], policy_ns(PRIMARY_N)),
                    "unit": "score"})
    # does the amendment change the submission-facing prediction file (arm B, n = 4)?
    nrow = ndiff = 0
    for budget in BUDGETS:
        for fold, role in FOLDS.items():
            sc = get_scored(cache, "B", PRIMARY_N, fold, 0, vs)
            val = sc[(sc.recording == "normal") & (sc.split == "val")]
            rep = pd.concat([sc[(sc.recording == "normal") & (sc.split == "test")],
                             sc[(sc.recording == "abnormal")
                                & (sc.rotation_block == role["report"])]])
            cols = ["burst_id", "alarm", "first_alarm_n"]
            aa = {r: policy_alarm(rep, fit_policy_rule(r, val, budget, policy_ns(PRIMARY_N))
                                  ["thresholds"], policy_ns(PRIMARY_N))[cols]
                  .set_index("burst_id") for r in RULES}
            m = aa[RULE_SHARED_Q].join(aa[RULE_AMENDED], rsuffix="_am")
            same_first = (m.first_alarm_n == m.first_alarm_n_am) | (
                m.first_alarm_n.isna() & m.first_alarm_n_am.isna())
            ndiff += int((m.alarm != m.alarm_am).sum()) + int((~same_first).sum())
            nrow += len(m)
    checks.append({
        "check": "does the threshold amendment change the submission-facing prediction "
                 "file? Arm B at n = 4, both operating points, all 3 folds: per-burst "
                 "alarm decision and first-alarm prefix, shared-q vs amended",
        "result": f"{ndiff} differing cells over {nrow} burst-decision rows "
                  "(= the 804 rows of outputs/tables/test_predictions.csv)",
        "unit": "burst-decision row"})
    checks.append({
        "check": "EXP-003b reproduces EXP-003 exactly under the historical shared-q rule "
                 "(so the amended rows are the only change)",
        "result": f"{int(cmp.identical.sum())}/{len(cmp)} pooled rows identical on "
                  "TP/FP/FN/TN", "unit": "table row"})
    checks.append({
        "check": "amended thresholds read only the 120 normal VALIDATION bursts "
                 "(§E3): nothing from normal bursts 472-598 enters fit_policy_amended",
        "result": "verified by construction — fit_policy_amended is called with "
                  "scored[(recording=='normal') & (split=='val')] only, and asserts its "
                  "own budget compliance against policy_alarm", "unit": "bool"})

    # ---- the §E9 decomposition of every F1 = 1.0000 row (GR-05: B at n = 7, 8)
    dec_rows = []
    for _, r in pooled[pooled.f1 >= 1.0].iterrows():
        n, arm, rule, seed = int(r.decision_n), r.arm, r.threshold_rule, int(r.seed)
        budget = int(r.budget.split("/")[0])
        pns = policy_ns(n)
        firsts, single, evaluable = {}, 0, 0
        margin = ""
        for fold, role in FOLDS.items():
            scored = get_scored(cache, arm, n, fold, seed, vs)
            val = scored[(scored.recording == "normal") & (scored.split == "val")]
            pol = fit_policy_rule(rule, val, budget, pns)
            rep = scored[(scored.recording == "abnormal")
                         & (scored.rotation_block == role["report"])]
            a = policy_alarm(rep, pol["thresholds"], pns)
            for k, c in a[a.alarm].groupby("first_alarm_n").size().items():
                firsts[int(k)] = firsts.get(int(k), 0) + int(c)
            single += int((rep[f"eval_n{n}"]
                           & (rep[f"score_n{n}"] > pol["thresholds"][n])).sum())
            evaluable += int(rep[f"eval_n{n}"].sum())
            if fold == 1:
                margin = thr_vs_test_max(scored, pol["thresholds"], pns)
        dec_rows.append({
            "arm": arm, "decision_n": n, "threshold_rule": rule, "budget": r.budget,
            "seed": seed, "TP_of_21": int(r.TP), "FP_of_381": int(r.FP),
            "distinct_FP_bursts_of_127": int(r.distinct_FP_bursts_of_127),
            "f1": r.f1, "n_checks_in_policy": len(pns),
            "first_alarm_prefix_distribution": str(dict(sorted(firsts.items()))),
            "single_check_at_n_TP_of_21": single,
            "abnormal_evaluable_at_n_of_21": evaluable,
            "degenerate_operating_point": bool(r.degenerate_operating_point),
            "checks_at_validation_max": r.checks_at_validation_max,
            "threshold_vs_test_max_per_check": margin,
            "val_policy_alarms": r.val_policy_alarms_per_fold,
            "E9_reading": "POLICY number, not a single-check number: the policy checks "
                          f"{len(pns)} prefixes (k = 2..{n}) and alarms at the first one "
                          f"that exceeds its threshold, while the single check AT n = {n} "
                          f"alone gives {single}/21 and only {evaluable}/21 abnormal "
                          "bursts are even evaluable at that length. Combined with the "
                          "threshold-placement column, this is monotone accumulation of "
                          "the sequential policy, not discrimination at n",
            "unit": "burst"})
    dec = pd.DataFrame(dec_rows)
    dec.to_csv(OUT / "compare_e9_f1_one_decomposition.csv", index=False)
    print("\n[5b] §E9 decomposition of every F1 = 1.0000 row in the sweep:")
    if len(dec):
        print(dec[["arm", "decision_n", "threshold_rule", "budget", "TP_of_21",
                   "FP_of_381", "single_check_at_n_TP_of_21",
                   "abnormal_evaluable_at_n_of_21", "degenerate_operating_point",
                   "first_alarm_prefix_distribution"]].to_string(index=False))
    chk = pd.DataFrame(checks)
    chk.to_csv(OUT / "compare_sanity_checks.csv", index=False)
    print(f"\n     {len(chk)} §E9 rows -> outputs/tables/compare_sanity_checks.csv")

    # ------------------------------------------------------- the R2 table
    print("\n" + "=" * 96)
    print(f"[6] R2 COMPARISON TABLE (post-REVISE), primary prefix n = {PRIMARY_N}.")
    print("    One row = one detector x threshold rule x operating point (§E7).")
    agg = (slices[(slices.decision_n == PRIMARY_N) & (slices.seed == 0)]
           .groupby(["arm", "threshold_rule", "budget", "slice"])
           .agg(alarms=("alarms", "sum"), exposure=("exposure_bursts", "sum"),
                abstained=("abstained", "sum")).reset_index())
    agg["alarm_rate_pct"] = (agg.alarms / agg.exposure * 100).round(2)
    agg["unit"] = "burst"
    agg.to_csv(OUT / "compare_test_slice_alarms_pooled.csv", index=False)

    # RA-02 carry-over: the threshold-placement caveat, computed once per R2 row so a
    # reader of compare_r2_comparison_table.csv ALONE can see that `degenerate_operating
    # _point = False` is a statement about VALIDATION only, and that a zero report/test
    # FP may still be threshold placement rather than proved robustness. Reporting only:
    # the test block is read here to describe the row, never to fit or select anything.
    def _thr_placement(arm: str, rule: str, budget: int, seed: int) -> tuple[str, str]:
        pns = policy_ns(PRIMARY_N)
        above = {k: 0 for k in pns}
        for fold in FOLDS:
            scored = get_scored(cache, arm, PRIMARY_N, fold, seed, vs)
            val = scored[(scored.recording == "normal") & (scored.split == "val")]
            thr = fit_policy_rule(rule, val, budget, pns)["thresholds"]
            test = scored[(scored.recording == "normal") & (scored.split == "test")]
            for k in pns:
                tm = float(test.loc[test[f"eval_n{k}"], f"score_n{k}"].max())
                above[k] += int(thr[k] >= tm)
        per_check = " | ".join(
            f"k={k}: thr above the whole normal test block in {above[k]}/{N_FOLDS} folds"
            for k in pns)
        n_all = sum(1 for k in pns if above[k] == N_FOLDS)
        return per_check, n_all

    r2 = []
    for arm in ARMS:
        for rule in RULES:
            for budget in BUDGETS:
                sub = pooled[(pooled.arm == arm) & (pooled.decision_n == PRIMARY_N)
                             & (pooled.threshold_rule == rule)
                             & (pooled.budget.str.startswith(f"{budget}/"))]
                ag = agg[(agg.arm == arm) & (agg.threshold_rule == rule)
                         & (agg.budget == f"{budget}/120")].set_index("slice")
                cl = cal[(cal.arm == arm) & (cal.prob_col == "prob")
                         & (cal.decision_n == PRIMARY_N)].iloc[0]
                lat = latency[(latency.arm == arm) & (latency.decision_n == PRIMARY_N)
                              & (latency.threshold_rule == rule)
                              & (latency.budget == f"{budget}/120") & latency.alarm]
                st = ARMS[arm]["stochastic"]
                seed0 = int(sub.seed.iloc[0])
                thr_place, n_above_all = _thr_placement(arm, rule, budget, seed0)
                fp_pooled = int(round(sub.FP.mean()))
                deg_val = bool(sub.degenerate_operating_point.all())
                zero_fp_reading = (
                    (f"FP = {fp_pooled}/381 on THIS test block. "
                     f"degenerate_operating_point = {deg_val} is a VALIDATION-only "
                     "statement (\u00a7E3, 120 validation bursts); it does not certify "
                     "the point on the report/test block. The threshold still sits "
                     f"above the ENTIRE normal test block at {n_above_all}/"
                     f"{len(policy_ns(PRIMARY_N))} checked prefixes in all {N_FOLDS} "
                     "folds, so a zero report FP here must NOT be read as proved "
                     "robustness. Out-of-fit-region false alarms are reported "
                     "separately by EXP-010's within-day control.")
                    if fp_pooled == 0 else
                    (f"FP = {fp_pooled}/381 on this test block; "
                     f"degenerate_operating_point = {deg_val} is a VALIDATION-only "
                     "statement. See threshold_vs_test_max_per_check for placement."))
                r2.append({
                    "detector": arm,
                    "detector_family": "supervised" if ARMS[arm]["supervised"] else "normal-only",
                    "detector_formula": ARM_FORMULA[arm],
                    "detector_input": (f"v_{PRIMARY_N} (15 causal prefix features)"
                                       if arm not in ("A", "TS")
                                       else f"amplitude block of v_{PRIMARY_N} (prefix RMS)"),
                    "detector_fit_set": ("normal train 0-351 (accepted-normal) + fold "
                                         "abnormal train block" if ARMS[arm]["supervised"]
                                         else "normal train 0-351 (accepted-normal)"),
                    "detector_prefix_n": PRIMARY_N,
                    "detector_seeds": ("3 seeds (0,1,2), mean ± sd" if st
                                       else "deterministic (declared + rerun-verified)"),
                    "threshold_rule": rule,
                    "threshold_rule_text": RULE_TEXT[rule],
                    "policy_checked_prefixes": str(list(policy_ns(PRIMARY_N))),
                    "policy_direction": "upper tail",
                    "policy_budget": f"{budget}/120 = {budget / N_VAL * 100:.2f}%",
                    "policy_val_alarms_achieved": "/".join(
                        sorted(set(sub.val_policy_alarms_per_fold))),
                    "TP_of_21": (f"{sub.TP.mean():.2f} ± {sub.TP.std(ddof=1):.2f}" if st
                                 else f"{int(sub.TP.iloc[0])}"),
                    "FP_of_381": int(round(sub.FP.mean())),
                    "FN_of_21": int(round(sub.FN.mean())),
                    "TN_of_381": int(round(sub.TN.mean())),
                    "distinct_FP_bursts_of_127": round(
                        float(sub.distinct_FP_bursts_of_127.mean()), 2),
                    "distinct_FP_burst_ids": sub.distinct_FP_burst_ids.iloc[0],
                    "fp_sets_identical_across_folds": bool(
                        sub.fp_sets_identical_across_folds.all()),
                    "fp_counting_note": (
                        "the 3 folds share one fit and one threshold for this arm, so "
                        "FP_of_381 counts the SAME test bursts three times: "
                        "FP_of_381 = 3 x distinct_FP_bursts_of_127"
                        if bool(sub.fp_sets_identical_across_folds.all()) else
                        "per-fold FP sets differ, so FP_of_381 is not a multiple of the "
                        "distinct count"),
                    "precision": round(float(sub.precision.mean()), 4),
                    "recall_k_over_21": f"{sub.TP.mean():.2f}/21 = {sub.recall.mean() * 100:.1f}%",
                    "F1": (f"{sub.f1.mean():.4f} ± {sub.f1.std(ddof=1):.4f}" if st
                           else f"{sub.f1.iloc[0]:.4f}"),
                    "degenerate_operating_point": bool(sub.degenerate_operating_point.all()),
                    "checks_at_validation_max": "/".join(
                        sorted(set(sub.checks_at_validation_max))),
                    "precision_interpretation": sub.precision_interpretation.iloc[0],
                    "threshold_vs_test_max_per_check": thr_place,
                    "zero_report_fp_reading": zero_fp_reading,
                    "missed_abnormal_ids": sub.missed_abnormal_ids.iloc[0],
                    "latency_median_prefix_samples": (float(lat.first_alarm_n.median())
                                                      if len(lat) else np.nan),
                    "latency_formula": "median over all alarming abnormal report bursts of "
                                       "the pooled 3-fold latency frame (one fixed formula, "
                                       "not a mean of per-fold medians)",
                    "test_R_LOW_alarms": f"{int(ag.loc['test_R_LOW_472_559', 'alarms'])}/264",
                    "test_nonR_LOW_alarms": f"{int(ag.loc['test_nonR_LOW_560_598', 'alarms'])}/117",
                    "test_LOAD_A_alarms": f"{int(ag.loc['test_LOAD_A', 'alarms'])}/315",
                    "test_LOAD_B_alarms": f"{int(ag.loc['test_LOAD_B', 'alarms'])}/66",
                    "brier_mean": cl.brier_mean_over_folds,
                    "brier_sd_over_seeds": cl.brier_sd_over_seeds,
                    "brier_seeds": cl.brier_seeds,
                    "brier_per_seed": cl.brier_per_seed,
                    "brier_mean_sd_text": cl.brier_mean_sd_text,
                    "probability_source": cl.probability_source,
                    "calibration_set": cl.calibration_set,
                    "calib_prevalence": cl.calib_prevalence,
                    "probability_status": cl.E5_label,
                    "evidence_status": EVIDENCE_STATUS_R2,
                    "note": ARM_NOTE[arm],
                    "unit": "burst",
                })
    r2df = pd.DataFrame(r2)
    r2df.to_csv(OUT / "compare_r2_comparison_table.csv", index=False)
    r2df.to_csv(REC / "results.csv", index=False)
    show = ["detector", "threshold_rule", "policy_budget", "policy_val_alarms_achieved",
            "TP_of_21", "FP_of_381", "distinct_FP_bursts_of_127", "FN_of_21",
            "precision", "F1", "latency_median_prefix_samples",
            "degenerate_operating_point", "brier_mean", "probability_source"]
    print(r2df[show].to_string(index=False))

    print(f"\ntotal runtime {time.perf_counter() - t_start:.1f} s (CPU only)")
    print(f"wrote compare_*.csv to {OUT} and {REC}/results.csv")
    print("EXP-003's own files were not modified.")
    return {"pooled": pooled, "folds": folds, "slices": slices, "latency": latency,
            "rel": rel, "cal": cal, "sweep": sw, "r2": r2df, "checks": chk,
            "decomp": dec, "cmp": cmp, "vs": vs}


if __name__ == "__main__":
    main()
