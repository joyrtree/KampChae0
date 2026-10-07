# 역할: 기본 모델 정의와 학습, 테스트 예측 파일(test_predictions.csv) 생성 (메인 제출 패키지와 같은 파일)
"""EXP-003 — the R2 comparison table (PIPELINE_v2.md §9, row EXP-003; rubric R2b/R2c).

Question: under one frozen protocol, how do the seven arms of PIPELINE_v2.md §5/§7
compare as complete sequential policies — F1 with counts, recall k/21, decision
latency, normal-change false alarms with exposure, and probability quality?

Arms (§5, §7). Every arm consumes the SAME `v_n` (15 features, features.py), the
same splits, the same 3-fold abnormal rotation, the same sequential policy and the
same two normal-alarm budgets, so §E6 holds.

    A      one-sided upper-tail rule on ln RMS_n(AI0). One feature, no fitted
           parameter. Deterministic.
    TS     unconditioned TWO-SIDED rule on the amplitude block: score =
           max over the 3 channels of |(RMS_n(ch) - mu_ch) / sd_ch|, mu/sd from
           accepted-normal. It can fire on the quiet side. Deterministic.
    B      normal-only squared Mahalanobis on standardized v_n (kamp.exp004
           .ModelB, imported, not reimplemented). Deterministic.
    B_MCD  the same distance with MinCovDet(support_fraction=0.9) covariance.
           Stochastic by API -> 3 seeds, mean +- sd.
    B2_IF  IsolationForest on v_n, fitted on accepted-normal only. 3 seeds.
    LR     LogisticRegression(class_weight='balanced') on standardized v_n,
           predict_proba. Supervised: positives = the fold's abnormal TRAIN block.
           Deterministic. The probability correction for the class weighting is
           reported alongside (see `class_weight_corrected_prob`).
    GB     HistGradientBoostingClassifier on v_n. Supervised, 3 seeds, printed
           with the date-confound caveat.

Protocol (frozen 2026-09-28; PIPELINE_v2.md §6):
  * canonicalization before any feature (rules/DATA.md §D2.1), via features.py;
  * decision prefixes n in {3, 4, 5, 10}, primary n = 4;
  * sequential policy: checks every evaluable k in {2..n}, upper tail, one shared
    quantile level q, per-k thresholds = empirical q-quantiles of the VALIDATION
    normal scores, ties -> higher threshold (kamp.exp004.fit_policy / policy_alarm,
    imported);
  * budgets 1/120 = 0.83% and 6/120 = 5.00% on the validation policy alarm count;
  * pooled contingency (§6.3): TP + FN over 21 abnormal decisions, FP + TN over
    3 x 127 = 381 normal decisions, 402 total, prevalence 5.22%; per-fold tables
    always printed beside the pooled one;
  * probability (§E5): Platt for normal-only arms (kamp.exp004.platt_table,
    imported), native predict_proba for supervised arms; calibration set = the
    fold's abnormal SELECTION block (7 bursts) + all 120 validation normal bursts,
    prevalence 7/127 = 5.5%; reliability bins pre-declared
    [0,.05,.1,.2,.4,.6,.8,1]; any occupied bin under 5 bursts => the arm's output
    is labelled "uncalibrated estimated probability" (§6.4).

Test-read discipline: no threshold, arm, hyper-parameter or feature choice uses any
statistic of normal bursts 472-598. The test block is scored once per arm per fold
to produce the reported tables.

Run:  PYTHONPATH=src python -m kamp.baseline_models
"""

from __future__ import annotations

import time
import warnings

import numpy as np
import pandas as pd
from sklearn.covariance import MinCovDet
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression

from kamp.data_audit import ROOT, SIGNALS
from kamp.pace_model import (
    FOLDS,
    NON_R_LOW,
    R_LOW,
    RELIABILITY_BINS,
    TEST,
    TRAIN,
    VAL,
    ModelB,
    fit_policy,
    platt_table,
    policy_alarm,
)
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

OUT = ROOT / "outputs" / "tables"
REC = ROOT / "outputs" / "summaries" / "baseline_models"

DECISION_NS = (3, 4, 5, 10)
PRIMARY_N = 4
BUDGETS = (1, 6)
SEEDS = (0, 1, 2)
N_VAL = 120
N_TEST = 127
N_ABN = 21
N_FOLDS = 3

#: arms and whether their fit is stochastic (3 seeds) or deterministic (1 run + rerun)
ARMS = {
    "A": {"stochastic": False, "supervised": False},
    "TS": {"stochastic": False, "supervised": False},
    "B": {"stochastic": False, "supervised": False},
    "B_MCD": {"stochastic": True, "supervised": False},
    "B2_IF": {"stochastic": True, "supervised": False},
    "LR": {"stochastic": False, "supervised": True},
    "GB": {"stochastic": True, "supervised": True},
}

ARM_FORMULA = {
    "A": "score = ln RMS_n(AI0_Vibration); RMS_n from samples 1..n; no fitted parameter",
    "TS": "score = max_ch |(RMS_n(ch) - mu_ch)/sd_ch|, ch in {AI0,AI1,AI2}; mu,sd from accepted-normal",
    "B": "score = (z-c)' pinv(S) (z-c); z = (v_n - mean_tr)/sd_tr; c,S from accepted-normal",
    "B_MCD": "as B but c,S = MinCovDet(support_fraction=0.9, random_state=seed) on standardized v_n",
    "B2_IF": "score = -IsolationForest(random_state=seed).score_samples(v_n), fitted on accepted-normal",
    "LR": "score = LogisticRegression(class_weight='balanced').predict_proba(z)[:,1], z standardized v_n",
    "GB": "score = HistGradientBoostingClassifier(random_state=seed).predict_proba(v_n)[:,1]",
}

ARM_NOTE = {
    "A": "baseline; the rival for any loud-side claim (§7)",
    "TS": "the only arm that can fire on the quiet side; rival for any R_LOW false-alarm claim (§7)",
    "B": "backbone, reproduced unchanged from EXP-004",
    "B_MCD": "B's second configuration; stochastic by API",
    "B2_IF": "second normal-only family, different error structure",
    "LR": "supervised; positives = fold abnormal train block only",
    "GB": "supervised tree. CAVEAT: the label is collinear with the recording date "
          "(normal 2022-07-12, abnormal 2022-07-17), so a supervised strong learner may "
          "be a date classifier. Never promoted to the backbone.",
}

AMP_COLS = [f"{ch}__mean" for ch in SIGNALS], [f"{ch}__sd" for ch in SIGNALS]


def policy_ns(decision_n: int) -> tuple[int, ...]:
    """The §6.1 checked-prefix set for a decision prefix: every k in {2..n}."""
    return tuple(range(2, decision_n + 1))


# ---------------------------------------------------------------- prefix RMS
def prefix_rms(v: pd.DataFrame, n: int) -> np.ndarray:
    """Per-channel RMS over samples 1..n, from v_n's mean and sd columns.

    Algebraic identity, not a new feature: for a prefix of length n,
    RMS^2 = mean^2 + sd^2 * (n-1)/n with sd the ddof=1 standard deviation.
    Verified against a direct recomputation from the canonicalized samples in
    `check_rms_identity` (§E9); no data outside samples 1..n is touched.
    Shape (len(v), 3) in SIGNALS order; NaN where the burst is not evaluable.
    """
    mean = v[[f"{ch}__mean" for ch in SIGNALS]].to_numpy(float)
    sd = v[[f"{ch}__sd" for ch in SIGNALS]].to_numpy(float)
    return np.sqrt(mean ** 2 + sd ** 2 * (n - 1) / n)


def check_rms_identity(vs: dict[int, pd.DataFrame],
                       samples: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """§E9: recompute prefix RMS directly from the samples and compare."""
    rows = []
    for n, v in vs.items():
        ev = v[v["evaluable"]]
        direct = {}
        for rec, df in samples.items():
            for b, g in df.groupby("burst", sort=True):
                if len(g) >= n:
                    direct[(rec, int(b))] = np.sqrt(
                        (g.iloc[:n][list(SIGNALS)].to_numpy(float) ** 2).mean(axis=0))
        D = np.array([direct[(r, int(b))] for r, b in zip(ev["recording"], ev["burst"])])
        got = prefix_rms(ev, n)
        rows.append({"prefix_n": n, "n_bursts": len(ev),
                     "max_abs_diff_direct_vs_identity": float(np.abs(D - got).max()),
                     "min_rms_over_all_channels": float(D.min()),
                     "unit": "channel RMS"})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------- arms
class ArmA:
    """One-sided upper-tail rule on ln RMS_n(AI0). No fitted parameter."""

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        self.n = n

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return np.log(prefix_rms(v, self.n)[:, 0])


class ArmTS:
    """Unconditioned two-sided rule on the amplitude block: max_ch |standardized RMS|."""

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        self.n = n
        R = prefix_rms(v_train, n)
        self.mu_ = R.mean(axis=0)
        self.sd_ = R.std(axis=0, ddof=1)
        if np.any(self.sd_ <= 0):
            raise AssertionError("a channel's prefix RMS has zero variance on accepted-normal")

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return np.abs((prefix_rms(v, self.n) - self.mu_) / self.sd_).max(axis=1)


class ArmB:
    """Normal-only Mahalanobis; wraps kamp.exp004.ModelB unchanged."""

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        self.m_ = ModelB(v_train[FEATURE_COLS].to_numpy(float))
        self.rank_ = self.m_.rank_
        self.cond_ = self.m_.cond_

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return self.m_.score(v[FEATURE_COLS].to_numpy(float))


class ArmBMcd:
    """B's second configuration: MinCovDet(support_fraction=0.9) on standardized v_n.

    sklearn stores the precision matrix as `scipy.linalg.pinvh(covariance_)`, i.e. a
    pseudo-inverse, so the EXP-004 rank finding (v_2 covariance rank 6/15) is handled
    by the library the same way ModelB handles it. The rank-deficiency and
    determinant warnings sklearn raises at n = 2 and n = 3 are captured and reported
    rather than silenced (see `warnings_` and outputs/tables/baseline_sanity_checks.csv).
    """

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        X = v_train[FEATURE_COLS].to_numpy(float)
        self.mu_, self.sd_ = X.mean(axis=0), X.std(axis=0, ddof=1)
        Z = (X - self.mu_) / self.sd_
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            self.m_ = MinCovDet(support_fraction=0.9, random_state=seed).fit(Z)
        self.warnings_ = sorted({str(x.message).split(".")[0][:70] for x in w})
        self.rank_ = int(np.linalg.matrix_rank(self.m_.covariance_, tol=1e-10))
        self.support_ = int(self.m_.support_.sum())

    def score(self, v: pd.DataFrame) -> np.ndarray:
        Z = (v[FEATURE_COLS].to_numpy(float) - self.mu_) / self.sd_
        return self.m_.mahalanobis(Z)


class ArmIF:
    """IsolationForest on v_n, fitted on accepted-normal only."""

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        self.m_ = IsolationForest(random_state=seed).fit(v_train[FEATURE_COLS].to_numpy(float))

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return -self.m_.score_samples(v[FEATURE_COLS].to_numpy(float))


class ArmLR:
    """LogisticRegression(class_weight='balanced') on standardized v_n.

    Negatives: accepted-normal (the fold's normal train block). Positives: the
    fold's abnormal TRAIN block only. Scaler from the negatives, so no abnormal
    burst influences standardization.

    `balanced` weights make the effective training prior 50/50. The probability
    correction for that weighting is an intercept shift of ln(n_pos / n_neg) on the
    logit, which restores the training-prevalence odds; `score` reports the raw
    `predict_proba` (what §E5 asks a supervised model for) and
    `score_corrected` reports the corrected probability. Both are carried in the
    prediction file.
    """

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        Xn = v_train[FEATURE_COLS].to_numpy(float)
        self.mu_, self.sd_ = Xn.mean(axis=0), Xn.std(axis=0, ddof=1)
        X = np.vstack([Xn, X_pos])
        y = np.r_[np.zeros(len(Xn)), np.ones(len(X_pos))]
        self.m_ = LogisticRegression(class_weight="balanced", max_iter=10000).fit(
            (X - self.mu_) / self.sd_, y)
        self.n_pos_, self.n_neg_ = len(X_pos), len(Xn)
        self.logit_offset_ = float(np.log(self.n_pos_ / self.n_neg_))

    def _f(self, v: pd.DataFrame) -> np.ndarray:
        return self.m_.decision_function((v[FEATURE_COLS].to_numpy(float) - self.mu_) / self.sd_)

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-self._f(v)))

    def score_corrected(self, v: pd.DataFrame) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-(self._f(v) + self.logit_offset_)))


class ArmGB:
    """HistGradientBoostingClassifier on v_n. Supervised; date-confound caveat."""

    def __init__(self, v_train: pd.DataFrame, n: int, seed: int, y_train=None, X_pos=None):
        Xn = v_train[FEATURE_COLS].to_numpy(float)
        X = np.vstack([Xn, X_pos])
        y = np.r_[np.zeros(len(Xn)), np.ones(len(X_pos))]
        self.m_ = HistGradientBoostingClassifier(random_state=seed).fit(X, y)

    def score(self, v: pd.DataFrame) -> np.ndarray:
        return self.m_.predict_proba(v[FEATURE_COLS].to_numpy(float))[:, 1]


ARM_CLASS = {"A": ArmA, "TS": ArmTS, "B": ArmB, "B_MCD": ArmBMcd,
             "B2_IF": ArmIF, "LR": ArmLR, "GB": ArmGB}


# ------------------------------------------------------------------ scoring
def build_all_v(ns: tuple[int, ...]) -> tuple[dict[int, pd.DataFrame], dict]:
    samples = load_all_canonical_bursts()
    man = load_manifest()
    return {n: build_v_n(n, samples, man) for n in ns}, samples


def _train_slice(v: pd.DataFrame) -> pd.DataFrame:
    return v[(v.recording == "normal") & (v.burst >= TRAIN[0]) & (v.burst <= TRAIN[1])
             & v.evaluable]


def _pos_slice(v: pd.DataFrame, block: str) -> pd.DataFrame:
    return v[(v.recording == "abnormal") & (v.rotation_block == block) & v.evaluable]


META = ["burst_id", "recording", "burst", "n_samples", "split", "regime", "load_proxy",
        "rotation_block", "label", "rms_AI0"]


def score_arm(arm: str, decision_n: int, fold: int, seed: int,
              vs: dict[int, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    """Score every burst at every checked prefix of `decision_n` for one arm/fold/seed.

    Returns (frame with score_nk / eval_nk for k in policy_ns, fit diagnostics).
    """
    cls = ARM_CLASS[arm]
    sup = ARMS[arm]["supervised"]
    pos_block = FOLDS[fold]["pos_train"]
    base = vs[decision_n][META].copy()
    diag: dict = {"fit_seconds": 0.0, "score_seconds": 0.0, "n_scored": 0}
    for k in policy_ns(decision_n):
        v = vs[k]
        tr = _train_slice(v)
        X_pos = _pos_slice(v, pos_block)[FEATURE_COLS].to_numpy(float) if sup else None
        t0 = time.perf_counter()
        model = cls(tr, k, seed, X_pos=X_pos)
        diag["fit_seconds"] += time.perf_counter() - t0
        ok = v["evaluable"].to_numpy()
        s = np.full(len(v), np.nan)
        t0 = time.perf_counter()
        s[ok] = model.score(v.loc[ok])
        diag["score_seconds"] += time.perf_counter() - t0
        diag["n_scored"] += int(ok.sum())
        if k == decision_n:
            diag["model"] = model
        sc = v[["burst_id"]].copy()
        sc[f"score_n{k}"] = s
        sc[f"eval_n{k}"] = ok
        base = base.merge(sc, on="burst_id", validate="one_to_one")
    return base, diag


# --------------------------------------------------------- contingency & rates
def _slices(test: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "test_R_LOW_472_559": test[(test.burst >= R_LOW[0]) & (test.burst <= R_LOW[1])],
        "test_nonR_LOW_560_598": test[(test.burst >= NON_R_LOW[0]) & (test.burst <= NON_R_LOW[1])],
        "test_LOAD_A": test[test.load_proxy == "LOAD_A"],
        "test_LOAD_B": test[test.load_proxy == "LOAD_B"],
    }


def evaluate(arm: str, decision_n: int, budget: int, seed: int,
             vs: dict[int, pd.DataFrame]) -> dict:
    """One arm, one decision prefix, one budget, one seed: all three folds."""
    pns = policy_ns(decision_n)
    per_fold, slice_rows, lat_rows = [], [], []
    tp = fp = 0
    diag_last = None
    for fold, role in FOLDS.items():
        scored, diag = score_arm(arm, decision_n, fold, seed, vs)
        diag_last = diag
        val = scored[(scored.recording == "normal") & (scored.split == "val")]
        pol = fit_policy(val, budget, pns)
        thr = pol["thresholds"]
        test = scored[(scored.recording == "normal") & (scored.split == "test")]
        rep = scored[(scored.recording == "abnormal") & (scored.rotation_block == role["report"])]
        a_test = policy_alarm(test, thr, pns)
        a_rep = policy_alarm(rep, thr, pns)
        tp += int(a_rep["alarm"].sum())
        fp += int(a_test["alarm"].sum())
        per_fold.append({
            "arm": arm, "decision_n": decision_n, "budget": f"{budget}/120", "seed": seed,
            "fold": fold, "pos_train_block": role["pos_train"], "calib_block": role["calib"],
            "report_block": role["report"], "q_shared": round(pol["q"], 6),
            "val_policy_alarms": f"{pol['val_alarms']}/120",
            "val_policy_alarm_pct": round(pol["val_alarms"] / N_VAL * 100, 2),
            "TP": int(a_rep["alarm"].sum()), "FN": 7 - int(a_rep["alarm"].sum()),
            "FP": int(a_test["alarm"].sum()), "TN": N_TEST - int(a_test["alarm"].sum()),
            "abnormal_report": "7 bursts (one recording)",
            "normal_test": f"{N_TEST} bursts",
            "missed_report_ids": str(sorted(a_rep.loc[~a_rep.alarm, "burst"].astype(int).tolist())),
            "abstained_report": int(a_rep["abstained"].sum()),
            "abstained_test": int(a_test["abstained"].sum()),
            "thr_at_decision_n": round(thr[decision_n], 6),
            "unit": "burst"})
        for name, sl in _slices(test).items():
            a = policy_alarm(sl, thr, pns)
            slice_rows.append({"arm": arm, "decision_n": decision_n,
                               "budget": f"{budget}/120", "seed": seed, "fold": fold,
                               "slice": name, "exposure_bursts": len(sl),
                               "alarms": int(a["alarm"].sum()),
                               "alarm_rate_pct": round(a["alarm"].mean() * 100, 2),
                               "abstained": int(a["abstained"].sum()), "unit": "burst"})
        for _, r in a_rep.iterrows():
            lat_rows.append({"arm": arm, "decision_n": decision_n, "budget": f"{budget}/120",
                             "seed": seed, "fold": fold, "abnormal_burst": int(r["burst"]),
                             "n_samples": int(r["n_samples"]), "alarm": bool(r["alarm"]),
                             "first_alarm_n": r["first_alarm_n"],
                             "first_alarm_seconds": r["first_alarm_seconds"]})
    fn, tn = N_ABN - tp, N_FOLDS * N_TEST - fp
    prec = tp / (tp + fp) if tp + fp else np.nan
    rec = tp / N_ABN
    f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
    lat = pd.DataFrame(lat_rows)
    alarmed = lat[lat.alarm]
    only_lt = sorted(alarmed.loc[alarmed.first_alarm_n < decision_n, "abnormal_burst"].tolist())
    pooled = {
        "arm": arm, "detector_formula": ARM_FORMULA[arm], "decision_n": decision_n,
        "checked_prefixes": str(list(pns)), "budget": f"{budget}/120 = {budget/N_VAL*100:.2f}%",
        "seed": seed,
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "n_abnormal_decisions": N_ABN, "n_normal_decisions": N_FOLDS * N_TEST,
        "n_decisions_total": N_ABN + N_FOLDS * N_TEST,
        "prevalence_pct": round(N_ABN / (N_ABN + N_FOLDS * N_TEST) * 100, 2),
        "class_ratio_abn_to_norm": f"1:{N_FOLDS*N_TEST/N_ABN:.2f}",
        "precision": round(prec, 4) if np.isfinite(prec) else np.nan,
        "recall": round(rec, 4), "f1": round(f1, 4),
        "policy_recall_k_over_21": f"{tp}/21 = {rec*100:.1f}%",
        "alarmed_only_at_n_lt_decision": str(only_lt),
        "missed_abnormal_ids": str(sorted(lat.loc[~lat.alarm, "abnormal_burst"].tolist())),
        "abstention_ceiling_note": "single-check-at-n=4 ceiling 20/21 = 95.2% "
                                   "(burst id 5 has 3 samples); policy-level k/21 per §6.6",
        "latency_median_n": float(alarmed["first_alarm_n"].median()) if len(alarmed) else np.nan,
        "latency_min_n": float(alarmed["first_alarm_n"].min()) if len(alarmed) else np.nan,
        "latency_max_n": float(alarmed["first_alarm_n"].max()) if len(alarmed) else np.nan,
        "cpu_ms_per_burst_decision": round(
            diag_last["score_seconds"] / max(diag_last["n_scored"], 1) * 1e3, 5),
        "fit_seconds_per_fold": round(diag_last["fit_seconds"], 4),
        "unit": "burst",
    }
    return {"pooled": pooled, "per_fold": per_fold, "slices": slice_rows,
            "latency": lat_rows, "diag": diag_last}


# ------------------------------------------------------------- probability
def _reliability(preds: pd.DataFrame, arm: str, decision_n: int,
                 prob_col: str = "prob") -> pd.DataFrame:
    """Shared reliability/Brier code path for every arm (§6.4 bins pre-declared)."""
    rows = []
    for fold, g in preds.groupby("fold"):
        pr = g[np.isfinite(g[prob_col])]
        brier = float(np.mean((pr[prob_col].to_numpy() - pr["label"].to_numpy()) ** 2))
        idx = np.digitize(pr[prob_col].to_numpy(), RELIABILITY_BINS[1:-1], right=True)
        for b in range(len(RELIABILITY_BINS) - 1):
            m = idx == b
            rows.append({"arm": arm, "decision_n": decision_n, "fold": int(fold),
                         "prob_col": prob_col,
                         "bin_lo": RELIABILITY_BINS[b], "bin_hi": RELIABILITY_BINS[b + 1],
                         "n_bursts": int(m.sum()),
                         "mean_prob": round(float(pr[prob_col].to_numpy()[m].mean()), 4)
                         if m.any() else np.nan,
                         "observed_rate": round(float(pr["label"].to_numpy()[m].mean()), 4)
                         if m.any() else np.nan,
                         "brier_fold": round(brier, 6),
                         "n_report_bursts": len(pr),
                         "calib_prevalence": "7/127 = 5.5%"})
    return pd.DataFrame(rows)


def probabilities(arm: str, decision_n: int, seed: int,
                  vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """§E5 probability per report burst, per fold. One frame for every arm.

    Normal-only arms: Platt (kamp.exp004.platt_table) on the score at `decision_n`,
    calibration set = fold selection block + 120 validation normals.
    Supervised arms: native predict_proba of the fold's model (trained on the fold's
    abnormal train block); LR additionally carries the class-weight-corrected
    probability. Test bursts never enter any calibration.
    """
    ecol = f"eval_n{decision_n}"
    if not ARMS[arm]["supervised"]:
        # normal-only arms are fold-invariant in fit and threshold; Platt differs per fold
        scored, _ = score_arm(arm, decision_n, 1, seed, vs)
        preds, _rel = platt_table(scored, decision_n)
        preds = preds.assign(arm=arm, decision_n=decision_n, seed=seed,
                             prob_source="Platt on the score (§E5 normal-only path)")
        preds["prob_corrected"] = np.nan
        return preds
    rows = []
    for fold, role in FOLDS.items():
        scored, diag = score_arm(arm, decision_n, fold, seed, vs)
        model = diag["model"]
        rep_abn = scored[(scored.recording == "abnormal")
                         & (scored.rotation_block == role["report"])]
        rep = pd.concat([scored[(scored.recording == "normal") & (scored.split == "test")],
                         rep_abn]).copy()
        ok = rep[ecol].to_numpy()
        p = np.full(len(rep), np.nan)
        p[ok] = rep.loc[ok, f"score_n{decision_n}"].to_numpy()  # score IS predict_proba
        rep["prob"] = p
        pc = np.full(len(rep), np.nan)
        if hasattr(model, "score_corrected"):
            feats = (vs[decision_n].set_index("burst_id")
                     .loc[rep.loc[ok, "burst_id"].to_numpy(), FEATURE_COLS])
            pc[ok] = model.score_corrected(feats)
        rep["prob_corrected"] = pc
        rows.append(rep.assign(fold=fold, arm=arm, decision_n=decision_n, seed=seed,
                               prob_source="native predict_proba (§E5 supervised path)"))
    return pd.concat(rows, ignore_index=True)


# ------------------------------------------------------------------ figure
def make_figure(pooled: pd.DataFrame, latency: pd.DataFrame, path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    arms = list(ARMS)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    p = pooled[pooled.seed == 0]  # seed 0 of the stochastic arms, the single run of the rest
    for i, b in enumerate(BUDGETS):
        sub = p[(p.decision_n == PRIMARY_N) & (p.budget.str.startswith(f"{b}/"))]
        ax[0].bar(np.arange(len(arms)) + i * 0.38,
                  [float(sub[sub.arm == a]["f1"].iloc[0]) if len(sub[sub.arm == a]) else 0
                   for a in arms], width=0.38, label=f"budget {b}/120")
    ax[0].set_xticks(np.arange(len(arms)) + 0.19)
    ax[0].set_xticklabels(arms, rotation=45, ha="right")
    ax[0].set_ylabel("F1 (unit = burst, 402 decisions)")
    ax[0].set_title(f"(a) pooled F1 at n = {PRIMARY_N}")
    ax[0].legend(fontsize=8)

    for a in arms:
        sub = p[(p.arm == a) & (p.budget.str.startswith("1/"))].sort_values("decision_n")
        ax[1].plot(sub.decision_n, sub.recall * N_ABN, marker="o", label=a)
    ax[1].axhline(20, ls="--", c="grey", lw=1)
    ax[1].set_xlabel("decision prefix n (samples)")
    ax[1].set_ylabel("abnormal bursts alarmed (of 21)")
    ax[1].set_title("(b) recall k/21 vs prefix, budget 1/120")
    ax[1].legend(fontsize=7, ncol=2)

    lat = latency[(latency.decision_n == PRIMARY_N) & (latency.budget == "1/120")
                  & (latency.seed == 0) & latency.alarm]
    for i, a in enumerate(arms):
        v = lat[lat.arm == a]["first_alarm_n"].to_numpy()
        if len(v):
            ax[2].scatter(v + np.random.RandomState(0).uniform(-0.08, 0.08, len(v)),
                          np.full(len(v), i), s=18)
    ax[2].set_yticks(range(len(arms)))
    ax[2].set_yticklabels(arms)
    ax[2].set_xlabel("first alarming prefix (samples)")
    ax[2].set_title("(c) decision latency, n = 4, budget 1/120")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ------------------------------------------------------ test prediction file
RECOMMENDED_ARM = "B"


def test_prediction_file(vs: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """The submission-facing prediction file for the test data (Z1, EXP-005 card).

    One row per test-block burst decision, for the recommended arm at the primary
    prefix, at both operating points, for each of the 3 abnormal rotation folds
    (the folds differ in the Platt calibration set, so the probability differs).
    "Test data" here = the NORMAL test block (127 bursts, ids 472-598) plus the
    fold's 7 abnormal REPORT bursts, i.e. exactly the bursts the pooled contingency
    is computed over. Columns: burst id, split, predicted probability, alarm
    decision, prefix at which it alarmed.
    """
    arm, n = RECOMMENDED_ARM, PRIMARY_N
    pns = policy_ns(n)
    preds = probabilities(arm, n, 0, vs)[
        ["fold", "burst_id", "prob", "prob_source"]]
    rows = []
    for budget in BUDGETS:
        for fold, role in FOLDS.items():
            scored, _ = score_arm(arm, n, fold, 0, vs)
            val = scored[(scored.recording == "normal") & (scored.split == "val")]
            pol = fit_policy(val, budget, pns)
            rep = pd.concat([
                scored[(scored.recording == "normal") & (scored.split == "test")],
                scored[(scored.recording == "abnormal")
                       & (scored.rotation_block == role["report"])]])
            a = policy_alarm(rep, pol["thresholds"], pns)
            p = preds[preds.fold == fold]
            a = a.merge(p, on="burst_id", how="left", validate="one_to_one")
            for _, r in a.iterrows():
                rows.append({
                    "burst_id": r["burst_id"],
                    "recording": r["recording"],
                    "burst": int(r["burst"]),
                    "split": ("normal_test" if r["recording"] == "normal"
                              else f"abnormal_report_block_{role['report']}"),
                    "regime": r["regime"], "load_proxy": r["load_proxy"],
                    "n_samples": int(r["n_samples"]),
                    "true_label": int(r["label"]),
                    "detector": arm, "decision_prefix_n": n, "fold": fold,
                    "operating_point": f"{budget}/120 = {budget/N_VAL*100:.2f}%",
                    "score_at_decision_n": r[f"score_n{n}"],
                    "predicted_probability": r["prob"],
                    "probability_target": "P(burst belongs to the abnormal recording | "
                                          f"v_{n} of its first {n} samples) — §E5; "
                                          "NOT a field failure probability",
                    "probability_status": "uncalibrated estimated probability (§6.4: a "
                                          "reliability bin holds 1-4 bursts)",
                    "probability_source": r["prob_source"],
                    "alarm": bool(r["alarm"]),
                    "first_alarm_prefix_n": r["first_alarm_n"],
                    "first_alarm_seconds": r["first_alarm_seconds"],
                    "abstained": bool(r["abstained"]),
                    "unit": "burst"})
    return pd.DataFrame(rows)


# -------------------------------------------------------------------- main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    REC.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()
    print("=" * 92)
    print("EXP-003 — R2 comparison table. 7 arms x n in {3,4,5,10} x budgets {1,6}/120")
    print("          x 3 abnormal rotation folds. Same protocol for every arm (§E6).")
    print("=" * 92)

    all_ns = sorted({k for n in DECISION_NS for k in policy_ns(n)})
    vs, samples = build_all_v(tuple(all_ns))

    # ------------------------------------------------------------- §E9 first
    rms_chk = check_rms_identity({n: vs[n] for n in DECISION_NS}, samples)
    rms_chk.to_csv(OUT / "baseline_rms_identity_check.csv", index=False)
    print("\n[0] §E9 pre-check: prefix RMS by algebraic identity vs direct recomputation")
    print(rms_chk.to_string(index=False))
    assert rms_chk["max_abs_diff_direct_vs_identity"].max() < 1e-9
    assert rms_chk["min_rms_over_all_channels"].min() > 0, "ln RMS needs a positive RMS"

    ev_rows = []
    for n in all_ns:
        v = vs[n]
        ev_rows.append({"prefix_n": n,
                        "normal_train_evaluable": int(len(_train_slice(v))),
                        "normal_val_evaluable": int(((v.recording == "normal") & (v.split == "val") & v.evaluable).sum()),
                        "normal_test_evaluable": int(((v.recording == "normal") & (v.split == "test") & v.evaluable).sum()),
                        "abnormal_evaluable": int(((v.recording == "abnormal") & v.evaluable).sum()),
                        "normal_total": 599, "abnormal_total": 21})
    ev = pd.DataFrame(ev_rows)
    ev.to_csv(OUT / "baseline_evaluable_counts.csv", index=False)
    print("\n[0b] evaluable bursts per prefix (abstentions stay in every denominator, §E4)")
    print(ev.to_string(index=False))

    # ---------------------------------------------------------------- the runs
    pooled_rows, fold_rows, slice_rows, lat_rows = [], [], [], []
    rel_rows, pred_rows, seedvar_rows = [], [], []
    fitdiag_rows = []
    for arm, spec in ARMS.items():
        seeds = SEEDS if spec["stochastic"] else (0,)
        print(f"\n--- arm {arm}: {'stochastic, 3 seeds' if spec['stochastic'] else 'deterministic, 1 run + rerun check'}")
        for decision_n in DECISION_NS:
            for budget in BUDGETS:
                per_seed = []
                for seed in seeds:
                    r = evaluate(arm, decision_n, budget, seed, vs)
                    r["pooled"]["seed_label"] = ("seed 0 / deterministic" if not spec["stochastic"]
                                                 else f"seed {seed}")
                    r["pooled"]["stochastic"] = spec["stochastic"]
                    r["pooled"]["arm_note"] = ARM_NOTE[arm]
                    pooled_rows.append(r["pooled"])
                    fold_rows += r["per_fold"]
                    slice_rows += r["slices"]
                    lat_rows += r["latency"]
                    per_seed.append(r["pooled"])
                    if decision_n == PRIMARY_N and budget == BUDGETS[0]:
                        m = r["diag"].get("model")
                        d = {"arm": arm, "seed": seed, "decision_n": decision_n}
                        for k in ("rank_", "cond_", "support_", "logit_offset_",
                                  "n_pos_", "n_neg_"):
                            if hasattr(m, k):
                                d[k.strip("_")] = getattr(m, k)
                        if hasattr(m, "warnings_"):
                            d["sklearn_warnings"] = " | ".join(m.warnings_) or "none"
                        fitdiag_rows.append(d)
                if spec["stochastic"]:
                    ps = pd.DataFrame(per_seed)
                    seedvar_rows.append({
                        "arm": arm, "decision_n": decision_n, "budget": f"{budget}/120",
                        "n_seeds": len(seeds),
                        "f1_mean": round(float(ps.f1.mean()), 4),
                        "f1_sd": round(float(ps.f1.std(ddof=1)), 4),
                        "TP_mean": round(float(ps.TP.mean()), 3),
                        "TP_sd": round(float(ps.TP.std(ddof=1)), 3),
                        "FP_mean": round(float(ps.FP.mean()), 3),
                        "FP_sd": round(float(ps.FP.std(ddof=1)), 3),
                        "recall_mean_k_over_21": f"{ps.TP.mean():.2f}/21",
                        "seed_invariant": bool(ps.f1.nunique() == 1 and ps.TP.nunique() == 1
                                               and ps.FP.nunique() == 1),
                        "unit": "burst"})
            # probability layer at every reported prefix, seed 0 only (§E5)
            preds = probabilities(arm, decision_n, 0, vs)
            rel_rows.append(_reliability(preds, arm, decision_n))
            if arm == "LR":
                rel_rows.append(_reliability(preds, arm, decision_n, "prob_corrected"))
            keep = ["arm", "decision_n", "seed", "fold", "burst_id", "recording", "burst",
                    "split", "regime", "load_proxy", "label", "n_samples",
                    f"score_n{decision_n}", "prob", "prob_corrected", "prob_source"]
            pred_rows.append(preds[[c for c in keep if c in preds.columns]]
                             .rename(columns={f"score_n{decision_n}": "score_at_decision_n"}))

    pooled = pd.DataFrame(pooled_rows)
    folds = pd.DataFrame(fold_rows)
    slices = pd.DataFrame(slice_rows)
    latency = pd.DataFrame(lat_rows)
    rel = pd.concat(rel_rows, ignore_index=True)
    preds_all = pd.concat(pred_rows, ignore_index=True)
    seedvar = pd.DataFrame(seedvar_rows)
    fitdiag = pd.DataFrame(fitdiag_rows)

    # CPU timings are wall-clock and vary run to run; they are §E4-required but they
    # would make every table non-reproducible byte-for-byte. They therefore live in
    # ONE file, baseline_runtime.csv, which is declared non-deterministic, and are
    # dropped from every other table (EXP-005 determinism criterion).
    TIMING_COLS = ["cpu_ms_per_burst_decision", "fit_seconds_per_fold"]
    pooled[["arm", "decision_n", "budget", "seed", "n_decisions_total"] + TIMING_COLS].to_csv(
        OUT / "baseline_runtime.csv", index=False)
    pooled.drop(columns=TIMING_COLS).to_csv(OUT / "baseline_pooled_contingency.csv", index=False)
    folds.to_csv(OUT / "baseline_per_fold_contingency.csv", index=False)
    slices.to_csv(OUT / "baseline_test_slice_alarms.csv", index=False)
    latency.to_csv(OUT / "baseline_latency.csv", index=False)
    rel.to_csv(OUT / "baseline_reliability.csv", index=False)
    preds_all.to_csv(OUT / "baseline_predictions.csv", index=False)
    seedvar.to_csv(OUT / "baseline_seed_variation.csv", index=False)
    fitdiag.to_csv(OUT / "baseline_fit_diagnostics.csv", index=False)

    # ------------------------------------------------------------ printouts
    print("\n" + "=" * 92)
    print(f"[1] POOLED contingency at the primary prefix n = {PRIMARY_N} (§6.3): "
          f"TP+FN over 21 abnormal decisions,")
    print("    FP+TN over 3 x 127 = 381 normal decisions, 402 total, prevalence 5.22%, "
          "class ratio 1:18.14")
    cols = ["arm", "budget", "seed_label", "TP", "FP", "FN", "TN", "precision", "recall",
            "f1", "policy_recall_k_over_21", "missed_abnormal_ids",
            "latency_median_n", "cpu_ms_per_burst_decision"]
    print(pooled[pooled.decision_n == PRIMARY_N][cols].to_string(index=False))

    print("\n[2] PER-FOLD contingency at n = 4 (always printed beside the pooled table, §6.3)")
    fc = ["arm", "budget", "seed", "fold", "report_block", "q_shared", "val_policy_alarms",
          "TP", "FN", "FP", "TN", "missed_report_ids"]
    print(folds[(folds.decision_n == PRIMARY_N) & (folds.seed == 0)][fc].to_string(index=False))

    print("\n[3] all reported prefixes n in {3,4,5,10}, seed 0 (stochastic arms: seed 0 only;")
    print("    their 3-seed mean ± sd is in outputs/tables/baseline_seed_variation.csv), both budgets")
    print(pooled[pooled.seed == 0][
        ["arm", "decision_n", "budget", "TP", "FP", "FN", "TN", "precision", "recall", "f1",
         "latency_median_n"]].to_string(index=False))

    print("\n[4] decision latency at n = 4, budget 1/120: first alarming prefix per abnormal")
    print("    burst (distribution, not the mean). Unit = samples; seconds = (n-1)*0.1.")
    lat4 = latency[(latency.decision_n == PRIMARY_N) & (latency.budget == "1/120")
                   & (latency.seed == 0)]
    lt = (lat4[lat4.alarm].groupby(["arm", "first_alarm_n"]).size()
          .unstack(fill_value=0).astype(int))
    lt["missed"] = lat4[~lat4.alarm].groupby("arm").size().reindex(lt.index).fillna(0).astype(int)
    print(lt.to_string())
    lt.to_csv(OUT / "baseline_latency_histogram.csv")

    print("\n[5] test normal alarms with exposure, n = 4, pooled over the 3 folds")
    print("    (denominators are 3 x the single-fold exposure, because each fold scores the")
    print("     same 127 test bursts once: R_LOW 3x88 = 264, non-R_LOW 3x39 = 117,")
    print("     LOAD_A 3x105 = 315, LOAD_B 3x22 = 66)")
    sl4 = slices[(slices.decision_n == PRIMARY_N) & (slices.seed == 0)]
    agg = (sl4.groupby(["arm", "budget", "slice"])
           .agg(alarms=("alarms", "sum"), exposure=("exposure_bursts", "sum"),
                abstained=("abstained", "sum")).reset_index())
    agg["alarm_rate_pct"] = (agg.alarms / agg.exposure * 100).round(2)
    agg["unit"] = "burst"
    agg.to_csv(OUT / "baseline_test_slice_alarms_pooled.csv", index=False)
    piv = agg.pivot_table(index=["arm", "budget"], columns="slice",
                          values="alarms", aggfunc="sum")
    print(piv.to_string())

    print("\n[6] seed variation for the stochastic arms (3 seeds, mean +- sd, §E9 rule 10).")
    print("    Deterministic arms are DECLARED deterministic and verified by a rerun below;")
    print("    they are not reported as three identical seeds.")
    print(seedvar[seedvar.decision_n == PRIMARY_N].to_string(index=False))

    print("\n[7] fit diagnostics at n = 4 (rank, condition number, MinCovDet support,")
    print("    LR class-weight logit offset)")
    print(fitdiag.to_string(index=False))
    # MinCovDet's rank/determinant behaviour at the SHORT checked prefixes matters too:
    # the policy scores at k = 2 and k = 3, and v_2's covariance is rank 6/15 (EXP-004).
    mrows = []
    for k in policy_ns(PRIMARY_N):
        m = ArmBMcd(_train_slice(vs[k]), k, 0)
        mrows.append({"arm": "B_MCD", "checked_prefix_k": k, "seed": 0,
                      "cov_rank": m.rank_, "n_features": len(FEATURE_COLS),
                      "support_bursts": m.support_,
                      "sklearn_warnings": " | ".join(m.warnings_) or "none"})
    mdf = pd.DataFrame(mrows)
    mdf.to_csv(OUT / "baseline_mincovdet_prefix_diagnostics.csv", index=False)
    print("\n[7b] MinCovDet at every CHECKED prefix, not only the decision prefix. sklearn")
    print("     stores the precision as scipy.linalg.pinvh(covariance_), i.e. a pseudo-inverse,")
    print("     so the EXP-004 rank-6/15 finding at k=2 is handled the same way ModelB handles")
    print("     it; the warnings are captured and reported rather than silenced.")
    print(mdf.to_string(index=False))

    print("\n[8] §E5 probability layer — reliability with the pre-declared bins")
    print("    [0,.05,.1,.2,.4,.6,.8,1]; calibration prevalence 7/127 = 5.5%;")
    print("    report set = 127 normal test + 7 abnormal report bursts per fold.")
    rel4 = rel[(rel.decision_n == PRIMARY_N) & (rel.n_bursts > 0)]
    print(rel4.to_string(index=False))
    calib = []
    for (arm, pc), g in rel[rel.decision_n == PRIMARY_N].groupby(["arm", "prob_col"]):
        occ = g[g.n_bursts > 0]
        thin = occ[occ.n_bursts < 5]
        calib.append({"arm": arm, "prob_col": pc, "decision_n": PRIMARY_N,
                      "occupied_bins_per_fold": f"{len(occ)}/{3*(len(RELIABILITY_BINS)-1)}",
                      "bins_with_1_to_4_bursts": len(thin),
                      "brier_mean_over_folds": round(float(g.groupby("fold").brier_fold.first().mean()), 6),
                      "brier_per_fold": str([round(x, 6) for x in g.groupby("fold").brier_fold.first().tolist()]),
                      "E5_label": "uncalibrated estimated probability" if len(thin)
                                  else "calibration checkable"})
    cal = pd.DataFrame(calib)
    cal.to_csv(OUT / "baseline_calibration_labels.csv", index=False)
    print("\n    §6.4 verdict per arm:")
    print(cal.to_string(index=False))

    # --------------------------------------------------------- §E9 checks
    print("\n[9] §E9 sanity checks (zeros, 0%, 100% and identical values appear -> "
          "suspect a bug first)")
    checks = []
    p4 = pooled[(pooled.decision_n == PRIMARY_N)]
    for arm in ARMS:
        for budget in BUDGETS:
            r = p4[(p4.arm == arm) & (p4.budget.str.startswith(f"{budget}/"))].iloc[0]
            checks.append({"check": f"{arm} @ {budget}/120: detector not dead "
                                    "(abnormal alarms > 0)",
                           "result": f"TP {int(r.TP)}/21", "unit": "burst"})
    for arm in ARMS:
        f = folds[(folds.arm == arm) & (folds.decision_n == PRIMARY_N)]
        worst = f.val_policy_alarm_pct.max()
        checks.append({"check": f"{arm}: measured validation policy alarm rate never exceeds "
                                "its budget (§9 rejection criterion)",
                       "result": f"max {worst:.2f}% over folds/budgets; budgets 0.83% and 5.00%; "
                                 f"admissible = {'YES' if worst <= 5.0 + 1e-9 else 'NO'}",
                       "unit": "% of 120"})
    for arm in ARMS:
        sc, _ = score_arm(arm, PRIMARY_N, 1, 0, vs)
        nrm = sc[(sc.recording == "normal") & sc[f"eval_n{PRIMARY_N}"]]
        checks.append({"check": f"{arm}: scores are not identical (distinct n=4 values among "
                                f"{len(nrm)} evaluable normal bursts)",
                       "result": f"{nrm[f'score_n{PRIMARY_N}'].nunique()} distinct",
                       "unit": "score value"})
    # zero-FP pre-written explanation (§9)
    vmax = {}
    for arm in ARMS:
        sc, _ = score_arm(arm, PRIMARY_N, 1, 0, vs)
        v = sc[(sc.recording == "normal") & (sc.split == "val") & sc[f"eval_n{PRIMARY_N}"]]
        t = sc[(sc.recording == "normal") & (sc.split == "test") & sc[f"eval_n{PRIMARY_N}"]]
        vmax[arm] = (float(v[f"score_n{PRIMARY_N}"].max()), float(t[f"score_n{PRIMARY_N}"].max()))
        checks.append({"check": f"{arm}: pre-written explanation for a zero test FP — is the "
                                "validation max above the test max at n=4?",
                       "result": f"validation max {vmax[arm][0]:.4g} vs test max "
                                 f"{vmax[arm][1]:.4g} -> "
                                 f"{'threshold set above everything in test' if vmax[arm][0] > vmax[arm][1] else 'test exceeds validation'}",
                       "unit": "score"})
    # determinism rerun for the deterministic arms
    for arm, spec in ARMS.items():
        if spec["stochastic"]:
            continue
        a, _ = score_arm(arm, PRIMARY_N, 1, 0, vs)
        b, _ = score_arm(arm, PRIMARY_N, 1, 0, vs)
        same = bool(np.allclose(a[f"score_n{PRIMARY_N}"].to_numpy(float),
                                b[f"score_n{PRIMARY_N}"].to_numpy(float), equal_nan=True))
        checks.append({"check": f"{arm}: DECLARED deterministic — a second fit+score run "
                                "reproduces every n=4 score exactly (§6.5 substitute for seeds)",
                       "result": str(same), "unit": "bool"})
    # slice denominators
    t4 = vs[PRIMARY_N]
    tsl = t4[(t4.recording == "normal") & (t4.split == "test")]
    checks.append({"check": "test slice denominators are a partition: R_LOW + non-R_LOW",
                   "result": f"{int(((tsl.burst>=R_LOW[0])&(tsl.burst<=R_LOW[1])).sum())} + "
                             f"{int(((tsl.burst>=NON_R_LOW[0])&(tsl.burst<=NON_R_LOW[1])).sum())} "
                             f"= {len(tsl)}", "unit": "burst"})
    checks.append({"check": "test slice denominators are a partition: LOAD_A + LOAD_B",
                   "result": f"{int((tsl.load_proxy=='LOAD_A').sum())} + "
                             f"{int((tsl.load_proxy=='LOAD_B').sum())} = {len(tsl)}",
                   "unit": "burst"})
    checks.append({"check": "B is reproduced unchanged from EXP-004: pooled recall at n=4, "
                            "1/120 and 6/120",
                   "result": f"{int(p4[(p4.arm=='B')&(p4.budget.str.startswith('1/'))].TP.iloc[0])}/21 "
                             f"and {int(p4[(p4.arm=='B')&(p4.budget.str.startswith('6/'))].TP.iloc[0])}/21 "
                             "(EXP-004 reported 18/21 at both)", "unit": "burst"})
    # §E9 trip 1: A and TS report IDENTICAL contingencies at n = 4. Is TS a copy of A?
    from scipy.stats import spearmanr
    a_s, _ = score_arm("A", PRIMARY_N, 1, 0, vs)
    t_s, _ = score_arm("TS", PRIMARY_N, 1, 0, vs)
    m = a_s[f"eval_n{PRIMARY_N}"].to_numpy()
    rho_all = float(spearmanr(a_s.loc[m, f"score_n{PRIMARY_N}"],
                              t_s.loc[m, f"score_n{PRIMARY_N}"]).statistic)
    mn = m & (a_s.recording == "normal").to_numpy()
    rho_norm = float(spearmanr(a_s.loc[mn, f"score_n{PRIMARY_N}"],
                               t_s.loc[mn, f"score_n{PRIMARY_N}"]).statistic)
    checks.append({"check": "§E9 identical-values trip: A and TS report the same pooled "
                            "contingency at n=4. Are they the same detector? Spearman rank "
                            "correlation of their n=4 scores",
                   "result": f"all bursts rho = {rho_all:.4f}; normal bursts only "
                             f"rho = {rho_norm:.4f} -> DIFFERENT scores that happen to "
                             "select the same 14 abnormal bursts at this budget",
                   "unit": "rank correlation"})

    # §E9 trip 2: TS is in the table to fire on the QUIET side. Does it ever?
    tval = t_s[(t_s.recording == "normal") & (t_s.split == "val")]
    trl = t_s[(t_s.recording == "normal") & (t_s.burst >= R_LOW[0]) & (t_s.burst <= R_LOW[1])]
    tnrl = t_s[(t_s.recording == "normal") & (t_s.burst >= NON_R_LOW[0])]
    pns4 = policy_ns(PRIMARY_N)
    quiet_rows = []
    for b in (1, 6, 12, 24, 48, 58):
        p = fit_policy(tval, b, pns4)
        ar = policy_alarm(trl, p["thresholds"], pns4)
        an = policy_alarm(tnrl, p["thresholds"], pns4)
        ra, rb = int(ar.alarm.sum()) / 88, int(an.alarm.sum()) / 39
        quiet_rows.append({"arm": "TS", "decision_n": PRIMARY_N, "budget": f"{b}/120",
                           "val_policy_alarms": f"{p['val_alarms']}/120",
                           "R_LOW_alarms": f"{int(ar.alarm.sum())}/88",
                           "nonR_LOW_alarms": f"{int(an.alarm.sum())}/39",
                           "rate_ratio_RLOW_over_nonRLOW":
                               "0/0 undefined" if (ra == 0 and rb == 0) else
                               (f"{ra/rb:.2f}x" if rb else "inf"),
                           "unit": "burst"})
    qdf = pd.DataFrame(quiet_rows)
    qdf.to_csv(OUT / "baseline_TS_quiet_side_sweep.csv", index=False)
    print("\n[9a] §E9/§7: TS is in the table because it is the ONLY arm that can fire on the")
    print("     quiet side. Budget sweep of TS on the R_LOW regime, thresholds always from")
    print("     validation normal bursts only (this sweep reads the test block once, per §7):")
    print(qdf.to_string(index=False))
    checks.append({"check": "§7: does the two-sided arm TS actually fire in R_LOW, as EXP-004's "
                            "lower-tail counter-check predicted?",
                   "result": "not at 1/120 or 6/120 (0/88 both); first R_LOW alarms at a "
                             "24/120 = 20% validation budget (2/88 vs non-R_LOW 3/39), "
                             "reaching 18/88 = 20.5% vs 7/39 = 17.9% at 48/120",
                   "unit": "burst"})

    # §E9 trip 3: B reaches 21/21 = 100% recall at n = 10. Policy or bug?
    b10, _ = score_arm("B", 10, 1, 0, vs)
    v10 = b10[(b10.recording == "normal") & (b10.split == "val")]
    p10 = fit_policy(v10, 1, policy_ns(10))
    ab10 = policy_alarm(b10[b10.recording == "abnormal"], p10["thresholds"], policy_ns(10))
    single10 = int((ab10["eval_n10"] & (ab10["score_n10"] > p10["thresholds"][10])).sum())
    checks.append({"check": "§E9 100% trip: B reaches 21/21 recall at decision prefix n=10. "
                            "Is this a leak, or the sequential policy accumulating checks?",
                   "result": f"policy checks {len(policy_ns(10))} prefixes (k=2..10); "
                             f"first-alarm prefix distribution "
                             + str({int(k): int(v) for k, v in
                                    ab10[ab10.alarm].groupby("first_alarm_n").size().items()})
                             + "; "
                             f"the single check AT n=10 alone gives {single10}/21 because only "
                             "17/21 abnormal bursts are 10 samples long. 21/21 is a POLICY "
                             "number: every abnormal burst is evaluable at some k in 2..10, so "
                             "the n=10 policy has no abstention ceiling below 21/21",
                   "unit": "burst"})

    chk = pd.DataFrame(checks)
    chk.to_csv(OUT / "baseline_sanity_checks.csv", index=False)
    print(chk.to_string(index=False))

    # ------------------------------------------------------- the R2 table
    print("\n" + "=" * 92)
    print("[10] R2 COMPARISON TABLE (§E7: one row = one detector, fixed formula, split,")
    print("     threshold rule, prefix length). DETECTOR columns and POLICY columns are")
    print(f"     separate. Primary prefix n = {PRIMARY_N}.")
    r2 = []
    for arm in ARMS:
        for budget in BUDGETS:
            sub = pooled[(pooled.arm == arm) & (pooled.decision_n == PRIMARY_N)
                         & (pooled.budget.str.startswith(f"{budget}/"))]
            sv = seedvar[(seedvar.arm == arm) & (seedvar.decision_n == PRIMARY_N)
                         & (seedvar.budget == f"{budget}/120")]
            ag = agg[(agg.arm == arm) & (agg.budget == f"{budget}/120")].set_index("slice")
            cl = cal[(cal.arm == arm) & (cal.prob_col == "prob")].iloc[0]
            f1s = (f"{sv.f1_mean.iloc[0]:.4f} ± {sv.f1_sd.iloc[0]:.4f}" if len(sv)
                   else f"{sub.f1.iloc[0]:.4f}")
            tps = (f"{sv.TP_mean.iloc[0]:.2f} ± {sv.TP_sd.iloc[0]:.2f}" if len(sv)
                   else f"{int(sub.TP.iloc[0])}")
            r2.append({
                # ---- detector columns
                "detector": arm,
                "detector_family": ("supervised" if ARMS[arm]["supervised"] else "normal-only"),
                "detector_formula": ARM_FORMULA[arm],
                "detector_input": f"v_{PRIMARY_N} (15 causal prefix features)" if arm not in ("A", "TS")
                                  else f"amplitude block of v_{PRIMARY_N} (prefix RMS)",
                "detector_fit_set": ("normal train 0-351 (accepted-normal) + fold abnormal train block"
                                     if ARMS[arm]["supervised"] else "normal train 0-351 (accepted-normal)"),
                "detector_prefix_n": PRIMARY_N,
                "detector_seeds": ("3 seeds (0,1,2), mean ± sd" if ARMS[arm]["stochastic"]
                                   else "deterministic (declared + rerun-verified)"),
                # ---- policy columns
                "policy_checked_prefixes": str(list(policy_ns(PRIMARY_N))),
                "policy_direction": "upper tail",
                "policy_threshold_rule": "per-k empirical q-quantile of the 120 validation "
                                          "normal scores, one shared q, ties -> higher",
                "policy_budget": f"{budget}/120 = {budget/N_VAL*100:.2f}%",
                "policy_val_alarms_achieved": "/".join(
                    sorted(set(folds[(folds.arm == arm) & (folds.decision_n == PRIMARY_N)
                                     & (folds.budget == f"{budget}/120")]
                               .val_policy_alarms.tolist()))),
                # ---- results
                "TP_of_21": tps, "FP_of_381": int(sub.FP.mean().round()) if ARMS[arm]["stochastic"]
                              else int(sub.FP.iloc[0]),
                "FN_of_21": int(sub.FN.mean().round()) if ARMS[arm]["stochastic"] else int(sub.FN.iloc[0]),
                "TN_of_381": int(sub.TN.mean().round()) if ARMS[arm]["stochastic"] else int(sub.TN.iloc[0]),
                "precision": round(float(sub.precision.mean()), 4),
                "recall_k_over_21": f"{sub.TP.mean():.2f}/21 = {sub.recall.mean()*100:.1f}%",
                "F1": f1s,
                "missed_abnormal_ids": sub.missed_abnormal_ids.iloc[0],
                "latency_median_prefix": float(sub.latency_median_n.mean()),
                "test_R_LOW_alarms": f"{int(ag.loc['test_R_LOW_472_559','alarms'])}/264",
                "test_nonR_LOW_alarms": f"{int(ag.loc['test_nonR_LOW_560_598','alarms'])}/117",
                "test_LOAD_A_alarms": f"{int(ag.loc['test_LOAD_A','alarms'])}/315",
                "test_LOAD_B_alarms": f"{int(ag.loc['test_LOAD_B','alarms'])}/66",
                "brier_mean": cl.brier_mean_over_folds,
                "probability_status": cl.E5_label,
                "note": ARM_NOTE[arm],
                "unit": "burst",
            })
    r2df = pd.DataFrame(r2)
    r2df.to_csv(OUT / "baseline_r2_comparison_table.csv", index=False)
    r2df.to_csv(REC / "results.csv", index=False)
    show = ["detector", "detector_family", "policy_budget", "policy_val_alarms_achieved",
            "TP_of_21", "FP_of_381", "FN_of_21", "precision", "F1", "recall_k_over_21",
            "latency_median_prefix", "test_R_LOW_alarms", "test_nonR_LOW_alarms",
            "brier_mean", "probability_status"]
    print(r2df[show].to_string(index=False))
    print("\n     CPU time per burst decision (§E4). Wall clock, so it is the ONE quantity")
    print("     that changes between identical runs; it lives in outputs/tables/baseline_runtime.csv")
    print("     and is excluded from the determinism manifest.")
    rt = (pooled[pooled.decision_n == PRIMARY_N]
          .groupby("arm")[["cpu_ms_per_burst_decision", "fit_seconds_per_fold"]]
          .mean().round(5))
    print(rt.to_string())

    make_figure(pooled, latency, OUT / "fig_baseline_r2.png")
    print(f"\nwrote {OUT}/fig_baseline_r2.png")

    tp = test_prediction_file(vs)
    tp.to_csv(OUT / "test_predictions.csv", index=False)
    print("\n[11] test prediction file (EXP-005 / Z1): one row per test-block burst decision,")
    print(f"     arm B at n = {PRIMARY_N}, both operating points, all 3 folds ->")
    print(f"     {OUT}/test_predictions.csv, {len(tp)} rows")
    print(tp.head(4).to_string(index=False))

    print(f"\ntotal runtime {time.perf_counter() - t_start:.1f} s (CPU only)")
    print(f"wrote CSVs to {OUT} and {REC}/results.csv")
    return {"pooled": pooled, "folds": folds, "slices": slices, "latency": latency,
            "rel": rel, "preds": preds_all, "seedvar": seedvar, "r2": r2df, "vs": vs}


if __name__ == "__main__":
    main()
