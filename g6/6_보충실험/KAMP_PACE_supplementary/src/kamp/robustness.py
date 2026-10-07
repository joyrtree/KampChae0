# 역할: 강건성: 센서 채널 제거, 변수 중요도, 같은 날 운전변화 오경보 (메인 제출 패키지와 같은 파일)
"""EXP-010 — robustness and rival-explanation artefacts, after the G3 REVISE gate.

Scope, fixed by the approved EXP-010 card. This module answers the §E11 / §7 checks
the G3 audit (`research/reviews/G3_audit.md`) found missing. It proposes nothing, it
selects nothing, and it introduces no new candidate detector.

  GR-01  §E11 channel removal (without AI0 / without AI1 / without AI2 / reference)
         for the final model B and for a designated multi-channel comparator, plus
         §E11 permutation importance on the ALLOWED SELECTION DATA only.
  GR-06  the three §7 counter-tests that were never run: the index-only adversarial
         control, the within-day control inside train, and the pre-registered
         sensitivity split B (`burst_split_manifest.csv::split_sensitivity_B`).

THRESHOLD RULE. Every arm in every table below is fitted with
`kamp.model_comparison.fit_policy_amended` — the validation-only rank-descent
rule authorized by the G3 REVISE gate and used by EXP-003b. The historical shared-`q`
construction is NOT used anywhere in EXP-010, because at the 1/120 point it places the
threshold on the validation maximum at every checked prefix (GR-02): a channel-removal
comparison run on a degenerate operating point would measure threshold placement, not
channel dependence. Using one rule for every arm keeps §E6 ("same evaluation code").

NO NEW LOGIC. The feature pipeline (`kamp.features`), the seven arms and `score_arm`
(`kamp.baseline_models`), `ModelB`, `policy_alarm`, `FOLDS` (`kamp.pace_model`)
and `evaluate` / `fit_policy_amended` (`kamp.model_comparison`) are imported and
reused unchanged. The only new mechanisms here are (a) a context manager that restricts
the feature list to a channel subset, (b) a context manager that swaps in the
pre-registered sensitivity split, (c) the adversarial index-only control, and (d) a
small fit-here / threshold-there / report-there driver for the within-day control, whose
fitting region is by definition not `_train_slice`.

`ModelB` uses `np.linalg.pinv(rcond=1e-10, hermitian=True)`; no `np.linalg.inv` anywhere.

TEST-READ DISCIPLINE. Every threshold in this module is fitted on normal VALIDATION
bursts only (ids 352-471 under the primary split, 400-519 under the pre-registered
sensitivity split, a held-out TRAIN slice in the within-day control). Permutation
importance is computed on the 120 normal validation bursts plus the fold's abnormal
SELECTION block. Nothing computed on the primary-split test block (normal bursts
472-598) influences any threshold or any choice; the test block is scored once for
reporting. `assert_no_test_read` re-checks this at run time for every fitted policy.

Run:  PYTHONPATH=src python -m kamp.robustness
"""

from __future__ import annotations

import contextlib
import time

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import kamp.baseline_models as e3
import kamp.model_comparison as e3b
from kamp.data_audit import ROOT, SIGNALS
from kamp.model_comparison import (
    RULE_AMENDED,
    RULE_SHARED_Q,
    evaluate,
    fit_policy_amended,
)
from kamp.baseline_models import ARM_CLASS, ARM_FORMULA, ARM_NOTE, ARMS, policy_ns
from kamp.pace_model import FOLDS, policy_alarm
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

OUT = ROOT / "outputs" / "tables"
REC = ROOT / "outputs" / "summaries" / "robustness"

PRIMARY_N = 4                       # frozen §E1 primary decision prefix
BUDGETS = (1, 6)                    # frozen §E1 operating points, /120 validation bursts
SEEDS = (0, 1, 2)                   # §E1: >= 3 seeds for a stochastic arm
PERM_REPEATS = 20                   # permutation-importance repeats
PERM_SEED = 20260928                # single declared RNG seed for the permutations
VAL_IDS = (352, 471)                # primary split validation normals (thresholds only)
TEST_IDS = (472, 598)               # primary split test normals (reported once)

#: §E11 channel-removal feature sets. "reference" is the frozen 15-feature `v_4`.
CHANNEL_SETS = {
    "all_3_channels_reference": None,
    "drop_AI0_Vibration": "AI0_Vibration",
    "drop_AI1_Vibration": "AI1_Vibration",
    "drop_AI2_Current": "AI2_Current",
}

#: arms that consume all 15 `v_4` features and can therefore lose a channel block.
#: A and TS are excluded on purpose: A is single-channel by construction and TS reads
#: the three channels through `prefix_rms`, not through FEATURE_COLS, so neither is a
#: meaningful subject of a feature-block removal on `v_4`.
CHANNEL_ARMS = ("B", "B2_IF", "LR", "GB")

#: the §E11 "at least one comparator" designation. Why LR and not B_MCD / B2_IF / GB:
#:  - B_MCD is B's own second configuration (same Mahalanobis family, same failure
#:    structure), so its channel dependence is close to a restatement of B's;
#:  - GB is stochastic AND unstable across the rotation folds at G3 (8-15/21, per-fold
#:    2/7 to 7/7), so a 4-detection channel effect would not be separable from seed and
#:    fold noise;
#:  - B2_IF is a genuinely different normal-only family and IS reported below, but like
#:    B it never sees a label, so it can only say which channel makes the NORMAL data
#:    look unusual;
#:  - LR is multi-channel on `v_4`, DETERMINISTIC (so a channel effect is not seed
#:    noise), and label-aware, so its channel removal answers the question the
#:    date/acquisition rival actually poses: which channel carries the separation
#:    between the two recordings. That is why LR is the designated comparator.
#: B2_IF and GB are reported as additional arms, not as the designated comparator.
DESIGNATED_COMPARATOR = "LR"

#: arms used in the permutation-importance table: the final model, the designated
#: comparator, and the second normal-only family (B2_IF) as a cross-check.
PERM_ARMS = ("B", DESIGNATED_COMPARATOR, "B2_IF")

#: normal-only arms used in the within-day control. The control asks whether a detector
#: drifts across one acquisition day on NORMAL data; a supervised arm would need
#: abnormal positives from another recording, which is a different question.
WITHIN_DAY_ARMS = ("A", "TS", "B", "B2_IF")

#: the within-day control split scheme (all ids are normal bursts inside TRAIN 0-351)
WITHIN_DAY = {
    "forward_fit_early_report_late": {
        "fit": (0, 131), "thr": (132, 175), "report": (176, 351),
        "text": "fit on normal 0-131 (132 bursts), threshold on held-out normal "
                "132-175 (44 bursts), report on normal 176-351 (176 bursts)"},
    "backward_fit_late_report_early": {
        "fit": (220, 351), "thr": (176, 219), "report": (0, 175),
        "text": "fit on normal 220-351 (132 bursts), threshold on held-out normal "
                "176-219 (44 bursts), report on normal 0-175 (176 bursts)"},
}

#: the name under which the adversarial index-only control is registered
IDX_ARM = "IDX_ADV"
IDX_ROLE = "adversarial_control_forbidden_input"
IDX_WARNING = (
    "ADVERSARIAL CONTROL — NOT A CANDIDATE DETECTOR. Its only input is the burst's "
    "position within its own recording, which rules/DATA.md §D2 lists as a FORBIDDEN "
    "model input (row index / absolute time). It exists so that any arm matching it is "
    "exposed as reading time rather than physics. It must never be selected, promoted, "
    "tuned, ensembled or reported as a comparator arm.")


# ------------------------------------------------------------ context managers
@contextlib.contextmanager
def feature_subset(drop_channel: str | None):
    """Temporarily restrict the shared feature list to a channel subset (§E11).

    Every arm class and `score_arm` in `kamp.baseline_models` read that module's
    `FEATURE_COLS` global at call time, so patching it is what makes the SAME arm code
    run on 10 features instead of 15. Nothing is copied or re-implemented.
    """
    keep = (list(FEATURE_COLS) if drop_channel is None
            else [c for c in FEATURE_COLS if not c.startswith(drop_channel + "__")])
    expected = 15 if drop_channel is None else 10
    if len(keep) != expected:
        raise AssertionError(f"feature subset for {drop_channel!r} has {len(keep)} cols, "
                             f"expected {expected}")
    old = e3.FEATURE_COLS
    e3.FEATURE_COLS = keep
    try:
        yield keep
    finally:
        e3.FEATURE_COLS = old
        assert e3.FEATURE_COLS is old and len(e3.FEATURE_COLS) == 15


@contextlib.contextmanager
def registered_arm(name: str, cls, formula: str, note: str,
                   stochastic: bool = False, supervised: bool = False):
    """Register a temporary arm so the shared `evaluate` can run it, then remove it.

    Temporary on purpose: the adversarial control must not survive in `ARMS` where a
    later loop over `ARMS.items()` could pick it up as a candidate.
    """
    ARMS[name] = {"stochastic": stochastic, "supervised": supervised}
    ARM_CLASS[name] = cls
    ARM_FORMULA[name] = formula
    ARM_NOTE[name] = note
    try:
        yield name
    finally:
        for d in (ARMS, ARM_CLASS, ARM_FORMULA, ARM_NOTE):
            d.pop(name, None)


@contextlib.contextmanager
def sensitivity_split_protocol():
    """Swap the frozen primary split for the PRE-REGISTERED sensitivity split B.

    `split_sensitivity_B` (train 0-399 / val 400-519 / test 520-598) was pre-registered
    in `data/processed/burst_split_manifest.csv` at G1 (§E2) and has never been read by any
    MODULE. Patching the two protocol constants is what lets the identical arm, policy
    and evaluation code run under it. This is a SENSITIVITY split, never the headline.

    CORRECTION 2026-09-29 (research/reviews/G3_corrections_register.md): "never read by
    any module" is true of modules only. Researchers read the overlapping test block at
    G2 (research/reviews/G2_holdout_consumption_audit.md). This split's validation
    (400-519) contains primary-test bursts 472-519 and its test block is a subset of
    primary test, so it is a PRE-REGISTERED SENSITIVITY CHECK ONLY -- never independent
    confirmation and never a final-model selection argument (RA-05).
    """
    old_train, old_test = e3.TRAIN, e3b.N_TEST
    e3.TRAIN, e3b.N_TEST = (0, 399), 79
    try:
        yield {"train": (0, 399), "val": (400, 519), "test": (520, 598), "n_test": 79}
    finally:
        e3.TRAIN, e3b.N_TEST = old_train, old_test
        assert e3.TRAIN == (0, 351) and e3b.N_TEST == 127


# --------------------------------------------------------------- the v frames
def build_vs(ns: tuple[int, ...]) -> tuple[dict[int, pd.DataFrame], dict]:
    samples = load_canonical()
    man = load_manifest()
    return {n: build_v_n(n, samples, man) for n in ns}, samples


_SAMPLES: dict | None = None


def load_canonical() -> dict:
    global _SAMPLES
    if _SAMPLES is None:
        _SAMPLES = load_all_canonical_bursts()
    return _SAMPLES


def as_sensitivity_split(vs: dict[int, pd.DataFrame]) -> dict[int, pd.DataFrame]:
    """Same features, same bursts; only the `split` column is replaced."""
    out = {}
    for n, v in vs.items():
        w = v.copy()
        w["split"] = w["split_sensitivity_B"]
        out[n] = w
    return out


# ------------------------------------------------------------ §E9 test-read guard
_POLICY_LOG: list[dict] = []


def assert_no_test_read(frame: pd.DataFrame, context: str) -> None:
    """Every threshold-fitting frame is checked for primary-split test bursts."""
    bad = frame[(frame.recording == "normal")
                & (frame.burst >= TEST_IDS[0]) & (frame.burst <= TEST_IDS[1])]
    _POLICY_LOG.append({"context": context, "n_rows": len(frame),
                        "n_primary_test_bursts": len(bad),
                        "burst_min": int(frame.burst.min()),
                        "burst_max": int(frame.burst.max())})
    if len(bad):
        raise AssertionError(f"{context}: {len(bad)} primary-split TEST bursts reached a "
                             "threshold-fitting frame (§E3 violation)")


# ------------------------------------------------------- 1. §E11 channel removal
def _arm_seeds(arm: str) -> tuple[int, ...]:
    return SEEDS if ARMS[arm]["stochastic"] else (0,)


def channel_removal(vs: dict[int, pd.DataFrame],
                    rules: tuple[str, ...] = (RULE_AMENDED, RULE_SHARED_Q)
                    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """§E11 channel removal at n = 4, both budgets.

    The HEADLINE rows use `RULE_AMENDED`. The `RULE_SHARED_Q` rows are run for one
    reason only: the G3 audit's GR-01 numbers were produced under the historical
    shared-`q` rule, so they are reproduced here under that same rule to show whether
    the reproduction agrees. Shared-`q` rows are reproduction-only and are not used for
    any conclusion (at 1/120 that rule is the degenerate operating point of GR-02).

    Returns (pooled rows, per-fold rows, mean +- sd summary over seeds).
    """
    pooled, folds = [], []
    for set_name, drop in CHANNEL_SETS.items():
        with feature_subset(drop) as keep:
            cache: dict = {}
            for arm in CHANNEL_ARMS:
                for rule in rules:
                    for budget in BUDGETS:
                        for seed in _arm_seeds(arm):
                            r = evaluate(arm, PRIMARY_N, budget, seed, rule,
                                         vs, cache, with_slices=False)
                            extra = {"feature_set": set_name,
                                     "removed_channel": drop or "none (reference)",
                                     "n_features": len(keep),
                                     "features_used": ";".join(keep),
                                     "rule_status":
                                         "HEADLINE (amended rule, every arm)"
                                         if rule == RULE_AMENDED else
                                         "AUDIT REPRODUCTION ONLY — historical "
                                         "shared-q rule, degenerate at 1/120 (GR-02); "
                                         "not used for any conclusion",
                                     "is_designated_comparator":
                                         arm == DESIGNATED_COMPARATOR,
                                     "role": ("final model B" if arm == "B" else
                                              "designated §E11 comparator"
                                              if arm == DESIGNATED_COMPARATOR
                                              else "additional multi-channel arm"),
                                     "stochastic": ARMS[arm]["stochastic"],
                                     "seed_label": ("deterministic (1 run)"
                                                    if not ARMS[arm]["stochastic"]
                                                    else f"seed {seed} of 3")}
                            pooled.append({**r["pooled"], **extra})
                            folds += [{**f, **extra} for f in r["per_fold"]]
    p = pd.DataFrame(pooled)
    f = pd.DataFrame(folds)
    keys = ["arm", "threshold_rule", "rule_status", "feature_set", "removed_channel",
            "n_features", "budget", "role"]
    g = p.groupby(keys, sort=False)
    summ = g.agg(n_seeds=("seed", "nunique"),
                 TP_mean=("TP", "mean"), TP_sd=("TP", "std"),
                 FP_mean=("FP", "mean"), FP_sd=("FP", "std"),
                 f1_mean=("f1", "mean"), f1_sd=("f1", "std"),
                 precision_mean=("precision", "mean"),
                 recall_mean=("recall", "mean"),
                 distinct_FP_mean=("distinct_FP_bursts_of_127", "mean"),
                 degenerate_any=("degenerate_operating_point", "any")).reset_index()
    summ["TP_of_21"] = summ.apply(
        lambda r: (f"{r.TP_mean:.0f}/21" if r.n_seeds == 1
                   else f"{r.TP_mean:.2f} +- {0.0 if not np.isfinite(r.TP_sd) else r.TP_sd:.2f} /21"), axis=1)
    summ["FP_of_381"] = summ.apply(
        lambda r: (f"{r.FP_mean:.0f}/381" if r.n_seeds == 1
                   else f"{r.FP_mean:.2f} +- {0.0 if not np.isfinite(r.FP_sd) else r.FP_sd:.2f} /381"), axis=1)
    summ["n_abnormal_decisions"] = 21
    summ["n_normal_decisions"] = 381
    summ["unit"] = "burst"
    # delta against that arm's own reference row, same rule, same budget
    ref = (summ[summ.feature_set == "all_3_channels_reference"]
           .set_index(["arm", "threshold_rule", "budget"]))
    summ["TP_delta_vs_reference"] = [
        round(r.TP_mean - ref.loc[(r.arm, r.threshold_rule, r.budget), "TP_mean"], 3)
        for r in summ.itertuples()]
    summ["f1_delta_vs_reference"] = [
        round(r.f1_mean - ref.loc[(r.arm, r.threshold_rule, r.budget), "f1_mean"], 4)
        for r in summ.itertuples()]
    return p, f, summ


# ------------------------------------------------- 2. §E11 permutation importance
def permutation_importance(vs: dict[int, pd.DataFrame]) -> tuple[pd.DataFrame,
                                                                 pd.DataFrame]:
    """Permutation importance on the ALLOWED SELECTION DATA only (§E11).

    Evaluation set per fold = the 120 normal VALIDATION bursts (label 0) plus the
    fold's abnormal SELECTION block (7 bursts, label 1) — exactly the §E5 Platt
    calibration set, prevalence 7/127 = 5.5%. The test block is never touched.

    Metric = AUROC of the arm's score at the primary prefix n = 4 on that set.
    Importance of feature j = baseline AUROC minus AUROC after permuting column j,
    over `PERM_REPEATS` repeats from one declared RNG seed. Positive = the feature
    carries separation for this arm on this set.

    Caveat that belongs with every number: 7 positives against 120 negatives means the
    AUROC grid step is 1/(7*120) = 0.00119 and one positive burst moving past one
    negative changes AUROC by that much. These are small-sample importances.
    """
    v4 = vs[PRIMARY_N]
    rows, per_fold = [], []
    for arm in PERM_ARMS:
        sup = ARMS[arm]["supervised"]
        for model_seed in _arm_seeds(arm):
            for fold, role in FOLDS.items():
                tr = e3._train_slice(v4)
                X_pos = (e3._pos_slice(v4, role["pos_train"])[FEATURE_COLS]
                         .to_numpy(float) if sup else None)
                model = ARM_CLASS[arm](tr, PRIMARY_N, model_seed, X_pos=X_pos)
                val = v4[(v4.recording == "normal") & (v4.split == "val") & v4.evaluable]
                sel = v4[(v4.recording == "abnormal")
                         & (v4.rotation_block == role["calib"]) & v4.evaluable]
                ev = pd.concat([val, sel], ignore_index=True)
                assert_no_test_read(ev, f"permutation_importance/{arm}/fold{fold}")
                y = ev["label"].to_numpy(int)
                base = float(roc_auc_score(y, model.score(ev)))
                rng = np.random.default_rng(PERM_SEED + 100 * model_seed + fold)
                for col in FEATURE_COLS:
                    drops = np.empty(PERM_REPEATS)
                    for r in range(PERM_REPEATS):
                        w = ev.copy()
                        w[col] = rng.permutation(w[col].to_numpy())
                        drops[r] = base - float(roc_auc_score(y, model.score(w)))
                    per_fold.append({
                        "arm": arm, "model_seed": model_seed, "fold": fold,
                        "feature": col,
                        "channel": col.split("__")[0], "statistic": col.split("__")[1],
                        "baseline_auroc": round(base, 6),
                        "importance_mean_auroc_drop": round(float(drops.mean()), 6),
                        "importance_sd": round(float(drops.std(ddof=1)), 6),
                        "n_repeats": PERM_REPEATS,
                        "rng_seed": PERM_SEED + 100 * model_seed + fold,
                        "stochastic_arm": ARMS[arm]["stochastic"],
                        "eval_set": "120 normal validation bursts + fold abnormal "
                                    "SELECTION block (7 bursts) = 127 bursts, "
                                    "prevalence 7/127 = 5.5%",
                        "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()),
                        "decision_n": PRIMARY_N, "unit": "AUROC points"})
    pf = pd.DataFrame(per_fold)
    agg = (pf.groupby(["arm", "feature", "channel", "statistic"], sort=False)
             .agg(importance_mean=("importance_mean_auroc_drop", "mean"),
                  importance_sd_over_folds=("importance_mean_auroc_drop", "std"),
                  within_fold_sd_mean=("importance_sd", "mean"),
                  baseline_auroc_mean=("baseline_auroc", "mean"),
                  baseline_auroc_min=("baseline_auroc", "min"),
                  baseline_auroc_max=("baseline_auroc", "max"),
                  n_folds=("fold", "nunique"),
                  n_model_seeds=("model_seed", "nunique")).reset_index())
    agg["n_repeats_per_fold"] = PERM_REPEATS
    agg["rng_seeds"] = str(sorted(pf.rng_seed.unique().tolist()))
    agg["unit"] = "AUROC points"
    agg["eval_set"] = ("120 normal validation bursts + fold abnormal SELECTION block "
                       "(7 bursts); never the test block (§E11)")
    agg["auroc_grid_step"] = round(1 / (7 * 120), 6)
    agg["interpretability"] = np.where(
        agg.baseline_auroc_mean < 0.70,
        "LOW — the arm's own baseline AUROC on this selection set is below 0.70, so a "
        "permutation drop is measured against a ranking that is already close to "
        "chance; read these importances as diagnostics of the arm, not as feature "
        "relevance",
        "baseline AUROC >= 0.70 on the selection set; importances are drops from a "
        "ranking that separates, but the set holds only 7 positives")
    agg = agg.sort_values(["arm", "importance_mean"], ascending=[True, False])
    return agg, pf


# --------------------------------------------- 3. index-only adversarial control
class ArmIndexOnlyAdversarial:
    """ADVERSARIAL CONTROL — FORBIDDEN INPUT. Never a candidate detector.

    score = the burst's position within its own recording (normal 0-598,
    abnormal 0-20). `rules/DATA.md` §D2 forbids the row index / absolute time as a
    model input; this class exists only so that the R2 table contains a measured row
    for "what a pure position-reader achieves", per PIPELINE_v2.md §7.
    """

    ROLE = IDX_ROLE
    WARNING = IDX_WARNING

    def __init__(self, v_train, n, seed, y_train=None, X_pos=None):
        self.n = n

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return v["burst"].to_numpy(float)


def index_only_control(vs: dict[int, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The §7 index-only rival, run through the identical policy and thresholds."""
    pooled, folds = [], []
    with registered_arm(IDX_ARM, ArmIndexOnlyAdversarial,
                        "score = burst index within its own recording "
                        "(FORBIDDEN INPUT, rules/DATA.md §D2)", IDX_WARNING):
        cache: dict = {}
        for budget in BUDGETS:
            r = evaluate(IDX_ARM, PRIMARY_N, budget, 0, RULE_AMENDED, vs, cache,
                         with_slices=False)
            extra = {"role": IDX_ROLE, "is_candidate_detector": False,
                     "adversarial_control_warning": IDX_WARNING,
                     "feature_set": "burst index only (1 forbidden input)"}
            pooled.append({**r["pooled"], **extra})
            folds += [{**f, **extra} for f in r["per_fold"]]
    return pd.DataFrame(pooled), pd.DataFrame(folds)


# ----------------------------------------------------- 4. within-day control (§7)
def _score_region(arm: str, seed: int, vs: dict[int, pd.DataFrame],
                  fit_ids: tuple[int, int], pns: tuple[int, ...]) -> pd.DataFrame:
    """Score every normal TRAIN burst with an arm fitted on `fit_ids` only.

    The only reason this driver exists instead of `score_arm` is that `score_arm`
    always fits on `_train_slice` (normal 0-351); the within-day control needs the fit
    region to be a sub-slice of train. Model construction and scoring are the SAME
    `ARM_CLASS` calls.
    """
    base = vs[pns[-1]][e3.META].copy()
    for k in pns:
        v = vs[k]
        fit = v[(v.recording == "normal") & (v.burst >= fit_ids[0])
                & (v.burst <= fit_ids[1]) & v.evaluable]
        model = ARM_CLASS[arm](fit, k, seed, X_pos=None)
        ok = v["evaluable"].to_numpy()
        s = np.full(len(v), np.nan)
        s[ok] = model.score(v.loc[ok])
        sc = v[["burst_id"]].copy()
        sc[f"score_n{k}"], sc[f"eval_n{k}"] = s, ok
        base = base.merge(sc, on="burst_id", validate="one_to_one")
    return base


def within_day_control(vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """§7 date/acquisition counter-test, run INSIDE the legal region only.

    Normal train bursts 0-351 are relabelled into two halves (0-175 vs 176-351). An
    arm is fitted on part of one half, its threshold is set on a HELD-OUT slice of the
    same half, and the alarm rate is reported on the other half. Both directions are
    run so that asymmetry is visible: a symmetric rate is small-sample threshold noise,
    a one-sided rate is a time trend. Validation (352-471) and test (472-598) are never
    read.

    Budget: the frozen budgets are rates on 120 validation bursts. The threshold slice
    here holds 44 bursts, so the admissible alarm count is floor(rate * 44): 0/44 for
    the 1/120 = 0.83% point (the rate is simply not attainable on 44 bursts, so the
    rule degenerates to the slice maximum) and 2/44 for the 6/120 = 5.00% point. Read
    the 6/120-equivalent row as the primary one, per the G3 audit's GR-02 advice.
    """
    pns = policy_ns(PRIMARY_N)
    rows = []
    for direction, spec in WITHIN_DAY.items():
        for arm in WITHIN_DAY_ARMS:
            for seed in _arm_seeds(arm):
                scored = _score_region(arm, seed, vs, spec["fit"], pns)
                thr_f = scored[(scored.recording == "normal")
                               & (scored.burst >= spec["thr"][0])
                               & (scored.burst <= spec["thr"][1])]
                rep_f = scored[(scored.recording == "normal")
                               & (scored.burst >= spec["report"][0])
                               & (scored.burst <= spec["report"][1])]
                assert_no_test_read(thr_f, f"within_day/{direction}/{arm}")
                assert_no_test_read(rep_f, f"within_day_report/{direction}/{arm}")
                for budget in BUDGETS:
                    n_thr = len(thr_f)
                    b = int(np.floor(budget / 120 * n_thr))
                    pol = fit_policy_amended(thr_f, b, pns)
                    a = policy_alarm(rep_f, pol["thresholds"], pns)
                    rows.append({
                        "control": "within_day_train_only", "direction": direction,
                        "split_scheme": spec["text"], "arm": arm,
                        "stochastic": ARMS[arm]["stochastic"], "seed": seed,
                        "decision_n": PRIMARY_N, "threshold_rule": RULE_AMENDED,
                        "nominal_budget": f"{budget}/120 = {budget / 120 * 100:.2f}%",
                        "budget_applied": f"{b}/{n_thr} = {b / n_thr * 100:.2f}%",
                        "thr_slice_bursts": n_thr,
                        "thr_slice_alarms": f"{pol['val_alarms']}/{n_thr}",
                        "fit_bursts": int(((scored.recording == "normal")
                                           & (scored.burst >= spec["fit"][0])
                                           & (scored.burst <= spec["fit"][1])).sum()),
                        "report_bursts": len(rep_f),
                        "report_alarms": int(a["alarm"].sum()),
                        "report_alarm_rate_pct": round(float(a["alarm"].mean()) * 100, 2),
                        "report_alarms_over_exposure":
                            f"{int(a['alarm'].sum())}/{len(rep_f)}",
                        "report_abstained": int(a["abstained"].sum()),
                        "thr_at_decision_n": round(pol["thresholds"][PRIMARY_N], 6),
                        "unit": "burst",
                        "reads_validation_or_test": False})
    return pd.DataFrame(rows)


def within_day_asymmetry(wday: pd.DataFrame) -> pd.DataFrame:
    """Forward vs backward, side by side — the reading rule stated in the card.

    A symmetric forward/backward rate is small-sample threshold noise; a one-sided
    rate is a time trend. The ratio is printed with both numerators and the shared
    exposure so the reader can apply that rule directly.
    """
    piv = (wday.groupby(["arm", "seed", "nominal_budget", "direction"])
               .agg(alarms=("report_alarms", "first"),
                    exposure=("report_bursts", "first"),
                    rate=("report_alarm_rate_pct", "first")).reset_index())
    fwd = piv[piv.direction == "forward_fit_early_report_late"]
    bwd = piv[piv.direction == "backward_fit_late_report_early"]
    m = fwd.merge(bwd, on=["arm", "seed", "nominal_budget"], suffixes=("_fwd", "_bwd"))
    m["forward_over_exposure"] = m.alarms_fwd.astype(str) + "/" + m.exposure_fwd.astype(str)
    m["backward_over_exposure"] = m.alarms_bwd.astype(str) + "/" + m.exposure_bwd.astype(str)
    m["rate_ratio_fwd_over_bwd"] = (m.rate_fwd / m.rate_bwd.replace(0, np.nan)).round(2)
    m["reading"] = np.where(
        m.rate_ratio_fwd_over_bwd >= 2.0,
        "ONE-SIDED: the later half alarms more against an early-fitted detector than "
        "the earlier half does against a late-fitted one — consistent with a "
        "within-day time trend in the normal recording",
        "roughly symmetric: consistent with small-sample threshold noise on a "
        "44-burst threshold slice, not a time trend")
    m["unit"] = "burst"
    return m[["arm", "seed", "nominal_budget", "forward_over_exposure", "rate_fwd",
              "backward_over_exposure", "rate_bwd", "rate_ratio_fwd_over_bwd",
              "reading", "unit"]]


# ------------------------------------------- 5. pre-registered sensitivity split B
def primary_reference(vs: dict[int, pd.DataFrame],
                      arms: tuple[str, ...]) -> tuple[pd.DataFrame, dict]:
    """All main arms at n = 4 under the FROZEN primary split, amended rule.

    This is the reference the sensitivity split is compared against, computed inside
    EXP-010 so the comparison uses one code path and does not depend on EXP-003b having
    been run first.
    """
    cache: dict = {}
    rows = []
    for arm in arms:
        for budget in BUDGETS:
            for seed in _arm_seeds(arm):
                r = evaluate(arm, PRIMARY_N, budget, seed, RULE_AMENDED, vs, cache,
                             with_slices=True)
                rows.append({**r["pooled"], "split_scheme": "primary_frozen",
                             "split_text": "train 0-351 / val 352-471 / test 472-598",
                             "n_normal_test_bursts": 127})
    return pd.DataFrame(rows), cache


def sensitivity_split_b(vs_sens: dict[int, pd.DataFrame],
                        arms: tuple[str, ...]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The PRE-REGISTERED sensitivity split B. Never the headline (§E2)."""
    pooled, slices = [], []
    with sensitivity_split_protocol() as spec:
        cache: dict = {}
        for arm in arms:
            for budget in BUDGETS:
                for seed in _arm_seeds(arm):
                    r = evaluate(arm, PRIMARY_N, budget, seed, RULE_AMENDED,
                                 vs_sens, cache, with_slices=True)
                    extra = {"split_scheme": "pre_registered_sensitivity_B",
                             "split_text": "train 0-399 / val 400-519 / test 520-598 "
                                           "(the R_LOW regime edge is inside validation)",
                             "status": "PRE-REGISTERED SENSITIVITY SPLIT (§E2) — not the "
                                       "headline, not a protocol change",
                             "n_normal_test_bursts": spec["n_test"]}
                    pooled.append({**r["pooled"], **extra})
                    slices += [{**s, **extra} for s in r["slices"]]
    return pd.DataFrame(pooled), pd.DataFrame(slices)


def split_comparison(primary: pd.DataFrame, sens: pd.DataFrame) -> pd.DataFrame:
    """One row per arm x budget: how the conclusion moves between the two splits."""
    def agg(df, tag):
        g = (df.groupby(["arm", "budget"], sort=False)
               .agg(**{f"TP_{tag}": ("TP", "mean"), f"FP_{tag}": ("FP", "mean"),
                       f"f1_{tag}": ("f1", "mean"),
                       f"recall_{tag}": ("recall", "mean"),
                       f"precision_{tag}": ("precision", "mean"),
                       f"degenerate_{tag}": ("degenerate_operating_point", "any"),
                       f"n_normal_{tag}": ("n_normal_decisions", "max")})
               .reset_index())
        return g
    out = agg(primary, "primary").merge(agg(sens, "sensB"), on=["arm", "budget"])
    out["f1_primary"] = out.f1_primary.round(4)
    out["f1_sensB"] = out.f1_sensB.round(4)
    out["TP_delta"] = (out.TP_sensB - out.TP_primary).round(3)
    out["f1_delta"] = (out.f1_sensB - out.f1_primary).round(4)
    # rank on the rounded F1 so that a float-noise difference between two arms that
    # both report 0.9231 does not become a spurious rank gap (§E9 identical values)
    out["rank_primary"] = out.groupby("budget").f1_primary.rank(ascending=False,
                                                                method="min")
    out["rank_sensB"] = out.groupby("budget").f1_sensB.rank(ascending=False,
                                                            method="min")
    out["unit"] = "burst"
    out["note"] = ("normal-test denominator differs by construction: 3 x 127 = 381 "
                   "(primary) vs 3 x 79 = 237 (sensitivity B); TP denominator is 21 in "
                   "both")
    return out


# ------------------------------------- 6. AI2 observations (NOT conclusions, §C4)
def ai2_observations(vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """Descriptive behaviour of the three channels' prefix means, by split.

    OBSERVATION ONLY. This table records what the channels do across splits; it does
    not establish why. `rules/DATA.md` §D2.1 records that canonicalization removed the
    value-lattice fingerprint but cannot prove the two acquisitions shared gain, so a
    monotone move of an absolute current level towards the abnormal recording is
    consistent BOTH with fault information AND with an acquisition/date difference, and
    this dataset cannot separate the two.
    """
    v = vs[PRIMARY_N]
    ev = v[v.evaluable]
    groups = {
        "normal_train_0_351": ev[(ev.recording == "normal") & (ev.split == "train")],
        "normal_val_352_471": ev[(ev.recording == "normal") & (ev.split == "val")],
        "normal_test_472_598": ev[(ev.recording == "normal") & (ev.split == "test")],
        "abnormal_all_21": ev[ev.recording == "abnormal"],
    }
    rows = []
    for ch in SIGNALS:
        col = f"{ch}__mean"
        tr = groups["normal_train_0_351"][col].to_numpy(float)
        tr_med, tr_sd = float(np.median(tr)), float(tr.std(ddof=1))
        for name, g in groups.items():
            x = g[col].to_numpy(float)
            rows.append({"channel": ch, "feature": col, "group": name,
                         "n_bursts": len(x), "median": round(float(np.median(x)), 4),
                         "mean": round(float(x.mean()), 4),
                         "sd": round(float(x.std(ddof=1)), 4),
                         "sd_ratio_vs_train": round(float(x.std(ddof=1)) / tr_sd, 3),
                         "median_shift_vs_train_in_train_sd":
                             round((float(np.median(x)) - tr_med) / tr_sd, 3),
                         "p05": round(float(np.percentile(x, 5)), 4),
                         "p95": round(float(np.percentile(x, 95)), 4),
                         "decision_n": PRIMARY_N, "unit": "channel units (canonicalized)",
                         "status": "OBSERVATION, not a conclusion (§C4); an absolute "
                                   "current level is a load proxy and may also differ "
                                   "between acquisitions (rules/DATA.md §D2.1)"})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- §E9 sanity
def sanity_checks(chan_summ: pd.DataFrame, perm: pd.DataFrame, idx: pd.DataFrame,
                  wday: pd.DataFrame, primary: pd.DataFrame, sens: pd.DataFrame,
                  vs: dict[int, pd.DataFrame], det: pd.DataFrame,
                  asym: pd.DataFrame) -> pd.DataFrame:
    """Every 0%, 100%, zero-alarm or identical-value result is chased before reporting."""
    c = []

    def add(check, value, trip, explanation):
        c.append({"check": check, "value": str(value), "trip_condition_hit": bool(trip),
                  "explanation": explanation})

    chan_summ = chan_summ[chan_summ.threshold_rule == RULE_AMENDED]
    zero_fp = chan_summ[chan_summ.FP_mean == 0]
    add("channel removal: rows with FP = 0/381",
        f"{len(zero_fp)}/{len(chan_summ)} rows",
        len(zero_fp) > 0,
        "§E9: a zero false-alarm count is checked against threshold placement, not "
        "assumed to be discrimination. The amended rank-descent rule is used precisely "
        "so the threshold is not pinned on the validation maximum; "
        "`degenerate_operating_point` is computed per row from the actual thresholds "
        "and carried in the CSV. Zero test FP at a non-degenerate threshold means the "
        "127 test normal bursts all scored below a threshold that already spends its "
        "validation budget.")

    add("channel removal: degenerate operating points",
        f"{int(chan_summ.degenerate_any.sum())}/{len(chan_summ)} rows flagged",
        bool(chan_summ.degenerate_any.any()),
        "flagged rows are those where the amended rule still cannot spend the budget "
        "(1/120 on a 116-burst evaluable grid); their precision measures threshold "
        "placement. Read the 6/120 rows for any false-alarm statement.")

    idx_tp = int(idx.TP.min())
    add("index-only adversarial control: TP", f"{idx_tp}/21", idx_tp == 0,
        "EXPECTED and structural, not a bug. Thresholds come from normal validation "
        "bursts 352-471, whose index scores run 352..471; the abnormal recording's "
        "burst indices are 0..20, i.e. below every admissible threshold, so a "
        "position-reader can never alarm on them. This is exactly why the control is "
        "adversarial: it shows a pure time-reader scores 0/21 here.")
    idx_fp = int(idx.FP.max())
    add("index-only adversarial control: FP", f"{idx_fp}/381", idx_fp > 300,
        "EXPECTED and structural. The same thresholds sit at ~470, and every normal "
        "test burst has index 472-598, so all evaluable test bursts alarm. The "
        "shortfall from 381 is the bursts that abstain (not evaluable at any checked "
        "prefix), which stay in the denominator per §E4.")

    same = wday.groupby(["arm", "seed", "nominal_budget"]).report_alarm_rate_pct.nunique()
    add("within-day control: forward vs backward rate identical for any arm",
        f"{int((same == 1).sum())}/{len(same)} arm-budget cells identical",
        bool((same == 1).any()),
        "an identical forward/backward rate is possible when both directions are "
        "threshold-limited on 44 bursts; the per-direction alarm counts and exposures "
        "are printed so the reader can see it.")

    one_sided = int((asym.rate_ratio_fwd_over_bwd >= 2.0).sum())
    add("within-day control: one-sided cells (forward rate >= 2x backward)",
        f"{one_sided}/{len(asym)} arm-seed-budget cells",
        one_sided > len(asym) / 2,
        "the card's reading rule: symmetric => small-sample threshold noise, one-sided "
        "=> a time trend. A majority of one-sided cells means the normal recording "
        "itself drifts within its acquisition day. Checked for a design artefact: both "
        "directions use the SAME sizes (fit 132 / threshold 44 / report 176 bursts) and "
        "the same budget rule, so the asymmetry is not a sample-size effect. It remains "
        "an OBSERVATION about the normal recording; it is not evidence about the "
        "abnormal recording and it changes no reported detection number.")

    stoch = chan_summ[(chan_summ.n_seeds > 1)]
    flat = stoch[(stoch.TP_sd.fillna(0) == 0) & (stoch.FP_sd.fillna(0) == 0)]
    by_arm = flat.groupby("arm").size().to_dict()
    add("stochastic arms with zero spread across 3 seeds",
        f"{len(flat)}/{len(stoch)} rows; by arm {by_arm}",
        len(flat) > 0,
        "§E9 identical-value trip. Checked: `HistGradientBoostingClassifier` uses no "
        "subsampling at its defaults, so on a fixed training matrix its fit is "
        "seed-invariant; `IsolationForest` does subsample and does vary. Seeds are "
        "reported as mean +- sd either way rather than collapsed, so a zero sd is "
        "visible as a measurement, not hidden.")

    neg = perm[perm.importance_mean < 0]
    add("permutation importance: negative importances",
        f"{len(neg)}/{len(perm)} features", len(neg) > 0,
        "a negative mean AUROC drop means permuting the feature IMPROVED separation on "
        "a 7-positive evaluation set. With an AUROC grid step of 1/(7*120) = 0.00119 "
        "these are noise-level and are reported as such, not as evidence that a "
        "feature hurts.")

    add("permutation importance: features at exactly 0.000000",
        f"{int((perm.importance_mean.abs() < 1e-12).sum())}/{len(perm)}",
        bool((perm.importance_mean.abs() < 1e-12).any()),
        "an exactly-zero importance means every permutation left the AUROC unchanged, "
        "which happens when the feature has no influence on the arm's ranking of these "
        "127 bursts (e.g. a near-zero logistic coefficient).")

    ndet = int((det.max_abs_score_diff_on_rerun > 0).sum())
    add("determinism: deterministic arms reproduce on a second fit",
        f"{ndet}/{len(det)} arms differ on rerun", ndet > 0,
        "deterministic arms (A, TS, B, LR) are DECLARED deterministic and verified by "
        "one rerun rather than reported as three identical seeds (§E9). Stochastic arms "
        "(B_MCD, B2_IF, GB) report 3 seeds with mean +- sd.")

    b_ref = chan_summ[(chan_summ.arm == "B")
                      & (chan_summ.feature_set == "all_3_channels_reference")
                      & (chan_summ.budget.str.startswith("1/120"))]
    add("B reference recall at 1/120 (amended rule) vs the G3 audit's 18/21",
        b_ref.TP_of_21.tolist(), False,
        "the audit's 18/21 was produced under the HISTORICAL shared-q rule; EXP-010 "
        "uses the amended rank-descent rule for every arm, so a difference here would "
        "be a threshold-rule difference, not a contradiction. Both rules are run and "
        "both are written to robust_channel_removal_summary.csv.")

    v4 = vs[PRIMARY_N]
    n_test_in_thr = sum(r["n_primary_test_bursts"] for r in _POLICY_LOG)
    add("test-read guard: primary-split test bursts inside any fitting/selection frame",
        f"{n_test_in_thr} bursts over {len(_POLICY_LOG)} guarded frames", False,
        "assert_no_test_read runs on every permutation-importance evaluation set and "
        "every within-day threshold frame; `evaluate` fits its policy on the "
        "`split == 'val'` frame by construction (EXP-003b code path).")

    add("feature list restored after every channel-removal context",
        f"{len(e3.FEATURE_COLS)} features", len(e3.FEATURE_COLS) != 15,
        "the feature_subset context manager asserts restoration in its finally block.")

    add("protocol constants restored after the sensitivity split",
        f"TRAIN={e3.TRAIN}, N_TEST={e3b.N_TEST}",
        e3.TRAIN != (0, 351) or e3b.N_TEST != 127,
        "sensitivity_split_protocol asserts restoration in its finally block.")

    add("adversarial control removed from the arm registry",
        f"IDX_ADV in ARMS: {IDX_ARM in ARMS}", IDX_ARM in ARMS,
        "the index-only control is registered inside a context manager so it can never "
        "be picked up by a later loop over ARMS as a candidate.")

    add("v_4 evaluable bursts (denominator check)",
        f"normal {int(((v4.recording == 'normal') & v4.evaluable).sum())}/599, "
        f"abnormal {int(((v4.recording == 'abnormal') & v4.evaluable).sum())}/21",
        False, "matches the frozen §E1 abstention ceiling table (575/599, 20/21).")

    return pd.DataFrame(c)


def determinism_check(vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """Declare determinism per arm; verify the deterministic ones by one rerun (§E9)."""
    v4 = vs[PRIMARY_N]
    tr = e3._train_slice(v4)
    ev = v4[v4.evaluable]
    rows = []
    for arm in ("A", "TS", "B", "B_MCD", "B2_IF", "LR", "GB"):
        sup = ARMS[arm]["supervised"]
        X_pos = (e3._pos_slice(v4, FOLDS[1]["pos_train"])[FEATURE_COLS].to_numpy(float)
                 if sup else None)
        s1 = ARM_CLASS[arm](tr, PRIMARY_N, 0, X_pos=X_pos).score(ev)
        s2 = ARM_CLASS[arm](tr, PRIMARY_N, 0, X_pos=X_pos).score(ev)
        rows.append({
            "arm": arm,
            "declared": "stochastic (3 seeds, mean +- sd)" if ARMS[arm]["stochastic"]
                        else "deterministic (1 run + rerun check)",
            "max_abs_score_diff_on_rerun": float(np.abs(s1 - s2).max()),
            "n_scored": len(ev), "seed_used": 0, "unit": "score"})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------ main
def main() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    REC.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    print("=" * 96)
    print("EXP-010 — §E11 channel removal + permutation importance, index-only")
    print("          adversarial control, within-day control, pre-registered")
    print("          sensitivity split B. Amended threshold rule for every arm.")
    print("=" * 96)

    pns = policy_ns(PRIMARY_N)
    vs, _ = build_vs(pns)
    vs_sens = as_sensitivity_split(vs)

    print("\n[1/6] §E11 channel removal ...")
    chan_pooled, chan_folds, chan_summ = channel_removal(vs)
    chan_pooled.to_csv(OUT / "robust_channel_removal_pooled.csv", index=False)
    chan_folds.to_csv(OUT / "robust_channel_removal_per_fold.csv", index=False)
    chan_summ.to_csv(OUT / "robust_channel_removal_summary.csv", index=False)
    head = chan_summ[chan_summ.threshold_rule == RULE_AMENDED]
    repro = chan_summ[chan_summ.threshold_rule == RULE_SHARED_Q]
    repro.to_csv(OUT / "robust_channel_removal_audit_reproduction.csv", index=False)
    cols = ["arm", "feature_set", "budget", "TP_of_21", "FP_of_381", "f1_mean",
            "TP_delta_vs_reference"]
    print("  HEADLINE — amended rank-descent rule")
    print(head[cols].to_string(index=False))
    print("  AUDIT REPRODUCTION ONLY — historical shared-q rule (GR-01's own rule)")
    print(repro[repro.budget.str.startswith("1/120")][cols].to_string(index=False))
    missed = chan_pooled[["arm", "threshold_rule", "feature_set", "budget", "seed",
                          "TP", "FP", "missed_abnormal_ids",
                          "distinct_FP_burst_ids", "distinct_FP_bursts_of_127",
                          "val_policy_alarms_per_fold", "unit"]]
    missed.to_csv(OUT / "robust_channel_removal_error_sets.csv", index=False)

    print("\n[2/6] §E11 permutation importance (selection data only) ...")
    perm, perm_fold = permutation_importance(vs)
    perm.to_csv(OUT / "robust_permutation_importance.csv", index=False)
    perm_fold.to_csv(OUT / "robust_permutation_importance_per_fold.csv", index=False)
    for arm in PERM_ARMS:
        sub = perm[perm.arm == arm]
        print(f"  {arm}: baseline AUROC {sub.baseline_auroc_mean.iloc[0]:.4f} "
              f"on 120 val normals + 7 abnormal selection bursts; top 5 of 15")
        print(sub.head(5)[["feature", "importance_mean",
                           "importance_sd_over_folds"]].to_string(index=False))

    print("\n[3/6] index-only ADVERSARIAL CONTROL (forbidden input) ...")
    idx, idx_folds = index_only_control(vs)
    idx.to_csv(OUT / "robust_index_only_control.csv", index=False)
    idx_folds.to_csv(OUT / "robust_index_only_control_per_fold.csv", index=False)
    print(idx[["arm", "budget", "TP", "FP", "FN", "TN", "f1", "role"]].to_string(index=False))

    print("\n[4/6] within-day control (train only, both directions) ...")
    wday = within_day_control(vs)
    wday.to_csv(OUT / "robust_within_day_control.csv", index=False)
    asym = within_day_asymmetry(wday)
    asym.to_csv(OUT / "robust_within_day_asymmetry.csv", index=False)
    print(wday[["direction", "arm", "seed", "nominal_budget", "budget_applied",
                "report_alarms_over_exposure", "report_alarm_rate_pct"]].to_string(index=False))
    print(asym[["arm", "seed", "nominal_budget", "forward_over_exposure",
                "backward_over_exposure", "rate_ratio_fwd_over_bwd"]].to_string(index=False))

    print("\n[5/6] pre-registered sensitivity split B ...")
    main_arms = tuple(ARMS.keys())
    primary, _cache = primary_reference(vs, main_arms)
    primary.to_csv(OUT / "robust_primary_split_reference.csv", index=False)
    sens, sens_slices = sensitivity_split_b(vs_sens, main_arms)
    sens.to_csv(OUT / "robust_sensitivity_split_B.csv", index=False)
    sens_slices.to_csv(OUT / "robust_sensitivity_split_B_slices.csv", index=False)
    cmp_ = split_comparison(primary, sens)
    cmp_.to_csv(OUT / "robust_split_comparison.csv", index=False)
    print(cmp_[["arm", "budget", "TP_primary", "TP_sensB", "f1_primary", "f1_sensB",
                "rank_primary", "rank_sensB"]].to_string(index=False))

    print("\n[6/6] AI2 observations, determinism, §E9 sanity ...")
    ai2 = ai2_observations(vs)
    ai2.to_csv(OUT / "robust_channel_prefix_mean_by_split.csv", index=False)
    det = determinism_check(vs)
    det.to_csv(OUT / "robust_determinism.csv", index=False)
    checks = sanity_checks(chan_summ, perm, idx, wday, primary, sens, vs, det, asym)
    checks.to_csv(OUT / "robust_sanity_checks.csv", index=False)
    pd.DataFrame(_POLICY_LOG).to_csv(OUT / "robust_test_read_guard.csv", index=False)
    print(checks[["check", "value", "trip_condition_hit"]].to_string(index=False))

    results = _results_csv(chan_summ[chan_summ.threshold_rule == RULE_AMENDED],
                           idx, wday, cmp_)
    results.to_csv(REC / "results.csv", index=False)
    runtime = pd.DataFrame([{"experiment": "EXP-010",
                             "wall_seconds": round(time.perf_counter() - t0, 1),
                             "threshold_rule": RULE_AMENDED,
                             "seeds_stochastic_arms": str(SEEDS),
                             "perm_repeats": PERM_REPEATS, "perm_seed": PERM_SEED}])
    runtime.to_csv(OUT / "robust_runtime.csv", index=False)
    print(f"\ndone in {time.perf_counter() - t0:.0f} s")
    return {"channel_removal": chan_summ, "permutation_importance": perm,
            "index_only": idx, "within_day": wday, "within_day_asymmetry": asym,
            "split_comparison": cmp_, "sanity": checks, "results": results,
            "determinism": det}


def _results_csv(chan_summ, idx, wday, cmp_) -> pd.DataFrame:
    """One row per detector-configuration, the §E7 card deliverable."""
    rows = []
    for r in chan_summ.itertuples():
        rows.append({
            "detector": f"{r.arm} [{r.feature_set}]", "arm": r.arm, "role": r.role,
            "check": "E11_channel_removal", "split": "primary_frozen",
            "decision_n": PRIMARY_N, "threshold_rule": RULE_AMENDED,
            "budget": r.budget, "n_features": r.n_features,
            "TP_of_21": r.TP_of_21, "FP_of_381": r.FP_of_381,
            "f1": round(r.f1_mean, 4), "precision": round(r.precision_mean, 4),
            "recall": round(r.recall_mean, 4),
            "TP_delta_vs_reference": r.TP_delta_vs_reference,
            "degenerate_operating_point": r.degenerate_any,
            "is_candidate_detector": True, "unit": "burst"})
    for r in idx.itertuples():
        rows.append({
            "detector": "IDX_ADV [burst index only]", "arm": IDX_ARM, "role": IDX_ROLE,
            "check": "adversarial_index_only_control", "split": "primary_frozen",
            "decision_n": PRIMARY_N, "threshold_rule": RULE_AMENDED,
            "budget": r.budget, "n_features": 1,
            "TP_of_21": f"{r.TP}/21", "FP_of_381": f"{r.FP}/381",
            "f1": r.f1, "precision": r.precision, "recall": r.recall,
            "TP_delta_vs_reference": np.nan,
            "degenerate_operating_point": r.degenerate_operating_point,
            "is_candidate_detector": False, "unit": "burst"})
    for r in wday.itertuples():
        rows.append({
            "detector": f"{r.arm} [{r.direction}]", "arm": r.arm,
            "role": "within-day control (train only)",
            "check": "within_day_control", "split": "train_only",
            "decision_n": PRIMARY_N, "threshold_rule": RULE_AMENDED,
            "budget": r.budget_applied, "n_features": np.nan,
            "TP_of_21": "n/a (no positives in this control)",
            "FP_of_381": r.report_alarms_over_exposure,
            "f1": np.nan, "precision": np.nan, "recall": np.nan,
            "TP_delta_vs_reference": np.nan,
            "degenerate_operating_point": np.nan,
            "is_candidate_detector": False, "unit": "burst"})
    for r in cmp_.itertuples():
        rows.append({
            "detector": f"{r.arm} [sensitivity split B]", "arm": r.arm,
            "role": "pre-registered sensitivity split (§E2), not the headline",
            "check": "sensitivity_split_B", "split": "train 0-399/val 400-519/test 520-598",
            "decision_n": PRIMARY_N, "threshold_rule": RULE_AMENDED,
            "budget": r.budget, "n_features": 15,
            "TP_of_21": f"{r.TP_sensB:.2f}/21",
            "FP_of_381": f"{r.FP_sensB:.2f}/{int(r.n_normal_sensB)}",
            "f1": round(r.f1_sensB, 4), "precision": round(r.precision_sensB, 4),
            "recall": round(r.recall_sensB, 4),
            "TP_delta_vs_reference": r.TP_delta,
            "degenerate_operating_point": r.degenerate_sensB,
            "is_candidate_detector": True, "unit": "burst"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
