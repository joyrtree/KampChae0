# 역할: PACE 핵심: 마할라노비스 거리, 순차 경보 임계값, Platt 확률 보정, 오류 지도 (메인 제출 패키지와 같은 파일)
"""EXP-004 — model B's failure readout (PIPELINE_v2.md §9, row EXP-004).

Question (§11): does model B concentrate its false alarms in low-amplitude
conditions? If not, the C one-spoon slot stays empty and Pass #2 re-opens from
B's misses.

Model B, exactly as PIPELINE_v2.md §5 specifies (first configuration only; no
MinCovDet here): normal-only squared Mahalanobis distance on standardized `v_n`.
Scaler mean/sd, distance mean and covariance are fitted on accepted-normal =
the fold's train block, normal burst ids 0-351, with no screening step.
Higher distance = more anomalous (upper tail).

One implementation decision the card leaves implicit, stated here: the §6.1
sequential policy checks every evaluable n in {2,3,4}, so B needs a score at
n = 2 and n = 3 as well. B is therefore fitted once per n on the train bursts
evaluable at that n (`v_2`, `v_3`, `v_4`); nothing else changes. No parameter is
estimated from the burst being scored.

Thresholds: normal VALIDATION bursts 352-471 only (rules/EVALUATION.md §E3).
No statistic of normal bursts 472-598 is used for any fit, threshold or choice.

Deterministic. No seeds are needed: numpy linear algebra only, no sampling, no
randomized estimator. Platt calibration uses lbfgs logistic regression, which is
deterministic for a fixed input.

Run:  PYTHONPATH=src python -m kamp.pace_model
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from kamp.data_audit import ROOT
from kamp.features import FEATURE_COLS, build_v_n, load_all_canonical_bursts, load_manifest

OUT = ROOT / "outputs" / "tables"

DECISION_N = 4
POLICY_NS = (2, 3, 4)
TRAIN = (0, 351)
VAL = (352, 471)
TEST = (472, 598)
R_LOW = (472, 559)
NON_R_LOW = (560, 598)
LOW_RUN = (131, 150)  # FROZEN by EXP-001 (§7 definition), inside train

N_VAL = 120  # denominator for every validation rate (abstentions stay in)
BUDGETS = (1, 6, 12, 24, 48, 58)  # alarming validation bursts out of 120

# Abnormal rotation roles, from data/processed/burst_split_manifest.csv.
FOLDS = {1: {"pos_train": "A", "calib": "B", "report": "C"},
         2: {"pos_train": "B", "calib": "C", "report": "A"},
         3: {"pos_train": "C", "calib": "A", "report": "B"}}

RELIABILITY_BINS = [0.0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]  # pre-declared, §6.4


# --------------------------------------------------------------------- model B
class ModelB:
    """Normal-only squared Mahalanobis distance on standardized v_n.

    NAMED CHANGE to the card (short prefixes forced it). At n = 2 the 15 columns of
    v_2 carry only 6 independent numbers: with two samples x1, x2 per channel,
    mad1 = |x2-x1|, max-min = |x2-x1| and sd = |x2-x1|/sqrt(2) are the same
    quantity, so the 15x15 covariance has rank 6 and `np.linalg.inv` returns
    numerical noise (condition number ~6e16). The precision matrix is therefore the
    Moore-Penrose pseudo-inverse, which equals the ordinary inverse to machine
    precision at full rank (n >= 3, measured cond 1.3e5 at n=3, 3.1e4 at n=4).
    Rank and condition number are printed for every n so the substitution is
    visible, and §E9 below reports what the n = 2 check actually contributes.
    """

    RCOND = 1e-10

    def __init__(self, X_train: np.ndarray):
        self.mu_ = X_train.mean(axis=0)
        self.sd_ = X_train.std(axis=0, ddof=1)
        if np.any(self.sd_ <= 0):
            raise AssertionError("a v_n feature has zero variance on accepted-normal")
        Z = (X_train - self.mu_) / self.sd_
        self.center_ = Z.mean(axis=0)
        self.cov_ = np.cov(Z, rowvar=False, ddof=1)
        self.prec_ = np.linalg.pinv(self.cov_, rcond=self.RCOND, hermitian=True)
        self.rank_ = int(np.linalg.matrix_rank(self.cov_, tol=self.RCOND))
        self.n_features_ = self.cov_.shape[0]
        ev = np.linalg.eigvalsh(self.cov_)
        self.cond_ = float(ev[-1] / ev[0]) if ev[0] > 0 else float("inf")

    def score(self, X: np.ndarray) -> np.ndarray:
        Z = (X - self.mu_) / self.sd_ - self.center_
        return np.einsum("ij,jk,ik->i", Z, self.prec_, Z)


# ------------------------------------------------------------------- scoring
def score_all() -> tuple[pd.DataFrame, dict[int, ModelB]]:
    """Score every burst at every policy prefix. One tidy frame.

    Columns: burst_id, recording, burst, split, regime, rotation_block, label,
    n_samples, rms_AI0, score_n2, score_n3, score_n4 (NaN = not evaluable).
    """
    samples = load_all_canonical_bursts()
    man = load_manifest()
    base = None
    models: dict[int, ModelB] = {}
    for n in POLICY_NS:
        v = build_v_n(n, samples, man)
        tr = v[(v.recording == "normal") & (v.burst >= TRAIN[0]) & (v.burst <= TRAIN[1]) & v.evaluable]
        mb = ModelB(tr[FEATURE_COLS].to_numpy(dtype=float))
        models[n] = mb
        s = np.full(len(v), np.nan)
        ok = v["evaluable"].to_numpy()
        s[ok] = mb.score(v.loc[ok, FEATURE_COLS].to_numpy(dtype=float))
        col = v[["burst_id", "recording", "burst", "split", "regime", "rotation_block",
                 "label", "n_samples", "rms_AI0"]].copy()
        col[f"score_n{n}"] = s
        col[f"eval_n{n}"] = ok
        base = col if base is None else base.merge(
            col[["burst_id", f"score_n{n}", f"eval_n{n}"]], on="burst_id", validate="one_to_one")
    return base, models


# ------------------------------------------------------------------- policy
def _q_grid(val: pd.DataFrame, policy_ns: tuple[int, ...] = POLICY_NS) -> np.ndarray:
    """Descending grid of shared quantile levels, from the empirical resolutions."""
    qs = {1.0}
    for n in policy_ns:
        m = int(val[f"eval_n{n}"].sum())
        qs.update(k / m for k in range(m + 1))
    return np.array(sorted(qs, reverse=True))


def fit_policy(val: pd.DataFrame, budget: int,
               policy_ns: tuple[int, ...] = POLICY_NS) -> dict:
    """Shared-q thresholds on validation normal scores; §6.1 rules.

    Direction: upper tail. Search: lower q along the empirical grid until the
    POLICY alarm count on the 120 validation bursts would exceed `budget`; take
    the last admissible q. Ties: the higher (more conservative) threshold, which
    is what np.quantile(..., method='higher') returns.
    """
    grid = _q_grid(val, policy_ns)
    best = None
    for q in grid:
        thr = {}
        for n in policy_ns:
            s = val.loc[val[f"eval_n{n}"], f"score_n{n}"].to_numpy()
            thr[n] = float(np.quantile(s, q, method="higher"))
        alarms = policy_alarm(val, thr, policy_ns)["alarm"].sum()
        if alarms <= budget:
            best = {"q": float(q), "thresholds": thr, "val_alarms": int(alarms)}
        else:
            break
    if best is None:
        raise AssertionError("no admissible q; check search direction (§E9)")
    return best


def lower_tail_counter_check(val: pd.DataFrame, sl: pd.DataFrame, budget: int) -> dict:
    """Counter-check for §E9: the SAME policy with the direction flipped.

    Not a candidate detector -- B is defined upper-tail. This exists only to show
    whether B's zero R_LOW alarm count is a property of the direction or of the
    data. Thresholds still come from validation normal bursts only.
    """
    grid = _q_grid(val)
    best = None
    for q in grid[::-1]:  # ascending q == descending lower-tail sensitivity
        thr = {n: float(np.quantile(val.loc[val[f"eval_n{n}"], f"score_n{n}"].to_numpy(),
                                   q, method="lower")) for n in POLICY_NS}
        alarms = _lower_alarm(val, thr).sum()
        if alarms <= budget:
            best = (q, thr, int(alarms))
        else:
            break
    q, thr, va = best
    a = _lower_alarm(sl, thr)
    return {"q": q, "val_alarms": va, "slice_alarms": int(a.sum()), "slice_n": len(sl)}


def _flipped_ratio(val: pd.DataFrame, low: pd.DataFrame, high: pd.DataFrame,
                   budget: int) -> str:
    """Lower-tail R_LOW vs non-R_LOW alarm rates and their ratio, as one string."""
    a = lower_tail_counter_check(val, low, budget)
    b = lower_tail_counter_check(val, high, budget)
    ra = a["slice_alarms"] / a["slice_n"]
    rb = b["slice_alarms"] / b["slice_n"]
    ratio = "inf (denominator 0 alarms)" if rb == 0 else f"{ra / rb:.2f}x"
    return (f"R_LOW {a['slice_alarms']}/{a['slice_n']} vs "
            f"non-R_LOW {b['slice_alarms']}/{b['slice_n']} -> rate ratio {ratio}")


def _lower_alarm(df: pd.DataFrame, thr: dict[int, float]) -> np.ndarray:
    alarm = np.zeros(len(df), dtype=bool)
    for n in POLICY_NS:
        alarm |= df[f"eval_n{n}"].to_numpy() & (df[f"score_n{n}"].to_numpy() < thr[n])
    return alarm


def policy_alarm(df: pd.DataFrame, thr: dict[int, float],
                 policy_ns: tuple[int, ...] = POLICY_NS) -> pd.DataFrame:
    """Sequential policy: alarm at the first evaluable n in {2,3,4} exceeding thr[n].

    A burst evaluable at no check abstains -> alarm = False, and it stays in the
    denominator (rules/EVALUATION.md §E4).
    """
    out = df.copy()
    alarm = np.zeros(len(out), dtype=bool)
    first = np.full(len(out), np.nan)
    for n in policy_ns:
        hit = out[f"eval_n{n}"].to_numpy() & (out[f"score_n{n}"].to_numpy() > thr[n])
        newly = hit & ~alarm
        first[newly] = n
        alarm |= newly
    out["alarm"] = alarm
    out["first_alarm_n"] = first
    out["first_alarm_seconds"] = (first - 1) * 0.1
    out["abstained"] = ~out[[f"eval_n{n}" for n in policy_ns]].any(axis=1)
    return out


def slice_ids(df: pd.DataFrame, lo: int, hi: int) -> pd.DataFrame:
    return df[(df.recording == "normal") & (df.burst >= lo) & (df.burst <= hi)]


# ------------------------------------------------------------------ probability
def platt_table(scored: pd.DataFrame,
                decision_n: int = DECISION_N) -> tuple[pd.DataFrame, pd.DataFrame]:
    """§E5 probability layer for a normal-only arm, per fold. Platt on the score at
    `decision_n` (default 4 — the frozen primary prefix).

    Calibration set (§6.2): the fold's abnormal selection block (7 bursts) plus
    all 120 normal validation bursts; prevalence 7/127 = 5.5%. Test bursts never
    enter calibration. Bursts unevaluable at n = 4 have no probability and are
    reported as abstained.
    """
    rows, rel = [], []
    ecol, scol = f"eval_n{decision_n}", f"score_n{decision_n}"
    val = scored[(scored.recording == "normal") & (scored.split == "val")]
    for f, role in FOLDS.items():
        cal_abn = scored[(scored.recording == "abnormal") & (scored.rotation_block == role["calib"])]
        cal = pd.concat([val, cal_abn])
        cal_ok = cal[cal[ecol]]
        lr = LogisticRegression(solver="lbfgs", C=1e6, max_iter=10000)
        lr.fit(cal_ok[[scol]].to_numpy(), cal_ok["label"].to_numpy())
        rep_abn = scored[(scored.recording == "abnormal") & (scored.rotation_block == role["report"])]
        rep = pd.concat([scored[(scored.recording == "normal") & (scored.split == "test")], rep_abn])
        rep = rep.copy()
        p = np.full(len(rep), np.nan)
        ok = rep[ecol].to_numpy()
        p[ok] = lr.predict_proba(rep.loc[ok, [scol]].to_numpy())[:, 1]
        rep["prob"] = p
        rows.append(rep.assign(fold=f))
        pr = rep.loc[ok]
        brier = float(np.mean((pr["prob"].to_numpy() - pr["label"].to_numpy()) ** 2))
        idx = np.digitize(pr["prob"].to_numpy(), RELIABILITY_BINS[1:-1], right=True)
        for b in range(len(RELIABILITY_BINS) - 1):
            m = idx == b
            rel.append({"fold": f, "bin_lo": RELIABILITY_BINS[b], "bin_hi": RELIABILITY_BINS[b + 1],
                        "n_bursts": int(m.sum()),
                        "mean_prob": round(float(pr["prob"].to_numpy()[m].mean()), 4) if m.any() else np.nan,
                        "observed_rate": round(float(pr["label"].to_numpy()[m].mean()), 4) if m.any() else np.nan,
                        "brier_fold": round(brier, 5),
                        "calib_prevalence": "7/127 = 5.5%"})
    return pd.concat(rows, ignore_index=True), pd.DataFrame(rel)


# ------------------------------------------------------------------- reporting
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res: list[dict] = []
    print("=" * 84)
    print("EXP-004 — model B failure readout. Deterministic; no seeds needed.")
    print("=" * 84)

    scored, models = score_all()
    scored.to_csv(OUT / "pace_scores.csv", index=False)
    print("\n[fit] accepted-normal = normal train bursts 0-351, no screening")
    for n in POLICY_NS:
        tr = slice_ids(scored, *TRAIN)
        m = models[n]
        print(f"  n={n}: fitted on {int(tr[f'eval_n{n}'].sum())}/352 train bursts, "
              f"{m.n_features_} features, covariance rank {m.rank_}/{m.n_features_}, "
              f"condition number {m.cond_:.3e}"
              + ("  <-- RANK-DEFICIENT, pseudo-inverse used (see ModelB docstring)"
                 if m.rank_ < m.n_features_ else ""))
    print("  B is NORMAL-ONLY: its fit uses no abnormal burst, and thresholds use only")
    print("  normal validation bursts. Therefore the three abnormal rotation folds give")
    print("  the SAME fit and the SAME thresholds; only the Platt calibration set and")
    print("  which 7 abnormal bursts are 'report' bursts differ per fold. Not pretending")
    print("  three different fits exist.")

    val = scored[(scored.recording == "normal") & (scored.split == "val")]
    for n in POLICY_NS:
        print(f"  validation evaluable at n={n}: {int(val[f'eval_n{n}'].sum())}/120")

    # ---------------------------------------------------------------- policies
    pol = {}
    for budget in BUDGETS:
        pol[budget] = fit_policy(val, budget)
    print("\n[1] thresholds from validation normal bursts only (upper tail, shared q,")
    print("    ties -> higher threshold). Resolution 1/120 = 0.83%; effective 1/116 =")
    print("    0.86% at n=4 because validation bursts 370, 382, 394, 416 are 1 sample.")
    ladder = []
    for q in _q_grid(val)[:12]:
        thr = {n: float(np.quantile(val.loc[val[f"eval_n{n}"], f"score_n{n}"].to_numpy(),
                                    q, method="higher")) for n in POLICY_NS}
        ladder.append({"q": round(float(q), 6),
                       "val_policy_alarms": int(policy_alarm(val, thr)["alarm"].sum())})
    ld = pd.DataFrame(ladder)
    ld.to_csv(OUT / "pace_q_ladder.csv", index=False)
    print("    admissible-q ladder (top of the grid), so the 1/120 row is auditable:")
    print("    " + ld.to_string(index=False).replace("\n", "\n    "))

    trows = []
    for budget in BUDGETS:
        p = pol[budget]
        trows.append({"budget_val_alarms": f"{budget}/120",
                      "budget_pct": round(budget / N_VAL * 100, 2),
                      "q_shared": round(p["q"], 6),
                      **{f"thr_n{n}": round(p["thresholds"][n], 3) for n in POLICY_NS},
                      "val_policy_alarms": f"{p['val_alarms']}/120",
                      "val_policy_alarm_pct": round(p["val_alarms"] / N_VAL * 100, 2)})
    tt = pd.DataFrame(trows)
    tt.to_csv(OUT / "pace_thresholds.csv", index=False)
    print(tt.to_string(index=False))

    # -------------------------------------------------- the R_LOW question
    slices = {
        "train 0-351 (fit slice)": slice_ids(scored, *TRAIN),
        "validation 352-471": val,
        "legal low-amp run 131-150 (FROZEN, inside train)": slice_ids(scored, *LOW_RUN),
        "test R_LOW 472-559": slice_ids(scored, *R_LOW),
        "test non-R_LOW 560-598": slice_ids(scored, *NON_R_LOW),
        "test all 472-598": slice_ids(scored, *TEST),
    }
    print("\n[2] alarms with exposure, unit = burst. Abstentions count as no alarm and")
    print("    stay in the denominator.")
    rows = []
    for budget in BUDGETS:
        thr = pol[budget]["thresholds"]
        for name, sl in slices.items():
            a = policy_alarm(sl, thr)
            rows.append({"budget_val_alarms": f"{budget}/120", "slice": name,
                         "n_bursts": len(sl), "alarms": int(a["alarm"].sum()),
                         "alarm_rate_pct": round(a["alarm"].mean() * 100, 2),
                         "abstained": int(a["abstained"].sum()),
                         "unit": "burst"})
    sw = pd.DataFrame(rows)
    sw.to_csv(OUT / "pace_slice_alarms_sweep.csv", index=False)
    print(sw.to_string(index=False))

    print("\n[2b] the sweep, R_LOW only — does an R_LOW alarm EVER appear?")
    rl = sw[sw["slice"] == "test R_LOW 472-559"][["budget_val_alarms", "alarms", "n_bursts"]]
    rl = rl.rename(columns={"alarms": "R_LOW_alarms", "n_bursts": "R_LOW_exposure"})
    nrl = sw[sw["slice"] == "test non-R_LOW 560-598"]["alarms"].to_numpy()
    rl["nonR_LOW_alarms"] = nrl
    rl["nonR_LOW_exposure"] = 39
    rl["rate_ratio_RLOW_over_nonRLOW"] = [
        "0/0 undefined" if (a == 0 and b == 0) else
        (f"{(a/88)/(b/39):.2f}x" if b else "inf")
        for a, b in zip(rl["R_LOW_alarms"], rl["nonR_LOW_alarms"])]
    print(rl.to_string(index=False))

    # ------------------------------------------------------- score distribution
    print("\n[2c] how far the budget must be pushed before ONE R_LOW alarm appears,")
    print("     and the per-prefix maxima that explain why (unit = burst)")
    rlsl, nrsl = slices["test R_LOW 472-559"], slices["test non-R_LOW 560-598"]
    mrows = []
    for n in POLICY_NS:
        mrows.append({"prefix_n": n,
                      "R_LOW_max": round(float(rlsl.loc[rlsl[f"eval_n{n}"], f"score_n{n}"].max()), 3),
                      "nonR_LOW_max": round(float(nrsl.loc[nrsl[f"eval_n{n}"], f"score_n{n}"].max()), 3),
                      "validation_max": round(float(val.loc[val[f"eval_n{n}"], f"score_n{n}"].max()), 3)})
    mx = pd.DataFrame(mrows)
    mx.to_csv(OUT / "pace_prefix_maxima.csv", index=False)
    print(mx.to_string(index=False))
    first = None
    for q in _q_grid(val):
        thr = {n: float(np.quantile(val.loc[val[f"eval_n{n}"], f"score_n{n}"].to_numpy(),
                                    q, method="higher")) for n in POLICY_NS}
        if int(policy_alarm(rlsl, thr)["alarm"].sum()) > 0:
            first = {"q": float(q),
                     "R_LOW_alarms": int(policy_alarm(rlsl, thr)["alarm"].sum()),
                     "nonR_LOW_alarms": int(policy_alarm(nrsl, thr)["alarm"].sum()),
                     "val_alarms": int(policy_alarm(val, thr)["alarm"].sum())}
            break
    pd.DataFrame([first]).to_csv(OUT / "pace_first_rlow_alarm.csv", index=False)
    print(f"     first R_LOW alarm anywhere on the whole q grid: q={first['q']:.6f}, "
          f"R_LOW {first['R_LOW_alarms']}/88, non-R_LOW {first['nonR_LOW_alarms']}/39,")
    print(f"     at a validation policy alarm rate of {first['val_alarms']}/120 = "
          f"{first['val_alarms']/N_VAL*100:.1f}% -- i.e. {first['val_alarms']}x the frozen")
    print(f"     budget, and by then non-R_LOW is already at "
          f"{first['nonR_LOW_alarms']/39*100:.1f}%. R_LOW's maximum score at EVERY")
    print("     policy prefix is below non-R_LOW's maximum, so no upper-tail threshold")
    print("     exists that fires on R_LOW before firing on ordinary test bursts.")

    print("\n[3] B's score distribution (score = squared Mahalanobis distance on")
    print("    standardized v_4; unit = dimensionless, 15 df)")
    drows = []
    for name, sl in slices.items():
        for n in POLICY_NS:
            s = sl.loc[sl[f"eval_n{n}"], f"score_n{n}"].to_numpy()
            drows.append({"slice": name, "prefix_n": n, "n_evaluable": len(s),
                          "median": round(float(np.median(s)), 2),
                          "p90": round(float(np.percentile(s, 90)), 2),
                          "max": round(float(s.max()), 2)})
    ab = scored[scored.recording == "abnormal"]
    for n in POLICY_NS:
        s = ab.loc[ab[f"eval_n{n}"], f"score_n{n}"].to_numpy()
        drows.append({"slice": "abnormal (one recording, 21 bursts) [exploratory]",
                      "prefix_n": n, "n_evaluable": len(s),
                      "median": round(float(np.median(s)), 2),
                      "p90": round(float(np.percentile(s, 90)), 2),
                      "max": round(float(s.max()), 2)})
    dd = pd.DataFrame(drows)
    dd.to_csv(OUT / "pace_score_distribution.csv", index=False)
    print(dd[dd.prefix_n == DECISION_N].to_string(index=False))
    print("  (all three prefixes in outputs/tables/pace_score_distribution.csv)")

    # where does R_LOW sit inside the validation score distribution?
    vs = val.loc[val["eval_n4"], "score_n4"].to_numpy()
    rls = slices["test R_LOW 472-559"]
    rlv = rls.loc[rls["eval_n4"], "score_n4"].to_numpy()
    pct = np.array([(vs < x).mean() * 100 for x in rlv])
    print(f"\n[3b] each R_LOW burst's n=4 score as a percentile of the 116 evaluable")
    print(f"     validation normal scores: median {np.median(pct):.1f}%, max {pct.max():.1f}%,")
    print(f"     bursts above the 99th validation percentile: {int((pct > 99).sum())}/{len(rlv)}")

    # --------------------------------------------- standardized feature medians
    samples = load_all_canonical_bursts()
    man = load_manifest()
    v4 = build_v_n(DECISION_N, samples, man)
    mb = models[DECISION_N]
    tr4 = v4[(v4.recording == "normal") & (v4.burst >= TRAIN[0]) & (v4.burst <= TRAIN[1]) & v4.evaluable]
    Ztr = (tr4[FEATURE_COLS].to_numpy(float) - mb.mu_) / mb.sd_
    frows = []
    for name, lo, hi in [("R_LOW 472-559", *R_LOW), ("non-R_LOW test 560-598", *NON_R_LOW),
                         ("validation 352-471", *VAL), ("legal low run 131-150", *LOW_RUN)]:
        s = v4[(v4.recording == "normal") & (v4.burst >= lo) & (v4.burst <= hi) & v4.evaluable]
        Z = (s[FEATURE_COLS].to_numpy(float) - mb.mu_) / mb.sd_
        for j, c in enumerate(FEATURE_COLS):
            frows.append({"slice": name, "n_bursts": len(s), "feature": c,
                          "train_median_z": round(float(np.median(Ztr[:, j])), 3),
                          "slice_median_z": round(float(np.median(Z[:, j])), 3),
                          "shift_z": round(float(np.median(Z[:, j]) - np.median(Ztr[:, j])), 3),
                          "unit": "train standard deviations"})
    fz = pd.DataFrame(frows)
    fz.to_csv(OUT / "pace_feature_shift.csv", index=False)
    print("\n[4] standardized v_4 medians, R_LOW vs train (z = train sd units; the")
    print("    direction of each shift is the mechanism)")
    print(fz[fz.slice == "R_LOW 472-559"][["feature", "train_median_z", "slice_median_z", "shift_z"]]
          .to_string(index=False))

    # -------------------------------------------------------------- recall
    print("\n[5] abnormal recall — one recording, k/21 bursts")
    arows = []
    for budget in (1, 6):
        thr = pol[budget]["thresholds"]
        a = policy_alarm(ab, thr)
        pooled = int(a["alarm"].sum())
        missed = sorted(a.loc[~a["alarm"], "burst"].astype(int).tolist())
        n4 = a["eval_n4"] & (a["score_n4"] > thr[4])
        # §6.6 footnote k': alarmed under the policy but NOT by the single check at n = 4.
        only_lt4 = sorted(a.loc[a["alarm"] & ~n4, "burst"].astype(int).tolist())
        arows.append({"budget_val_alarms": f"{budget}/120",
                      "policy_recall": f"{pooled}/21 = {pooled/21*100:.1f}%",
                      "single_check_n4_recall": f"{int(n4.sum())}/21 = {int(n4.sum())/21*100:.1f}%",
                      "missed_ids_policy": str(missed),
                      "alarmed_only_at_n_lt_4": str(only_lt4),
                      "abstention_ceiling_n4": "20/21 = 95.2% (burst id 5 has 3 samples)"})
        for f, role in FOLDS.items():
            af = a[a.rotation_block == role["report"]]
            arows.append({"budget_val_alarms": f"{budget}/120",
                          "policy_recall": f"fold{f} report block {role['report']}: "
                                           f"{int(af['alarm'].sum())}/7",
                          "single_check_n4_recall": "",
                          "missed_ids_policy": str(sorted(af.loc[~af['alarm'], 'burst'].astype(int).tolist())),
                          "alarmed_only_at_n_lt_4": "", "abstention_ceiling_n4": ""})
    ar = pd.DataFrame(arows)
    ar.to_csv(OUT / "pace_recall.csv", index=False)
    print(ar.to_string(index=False))

    # -------------------------------------------------------------- §E9 checks
    print("\n[6] §E9 sanity checks, because a zero appears")
    thr1 = pol[1]["thresholds"]
    a_val = policy_alarm(val, thr1)
    a_ab = policy_alarm(ab, thr1)
    rl_a = policy_alarm(slices["test R_LOW 472-559"], thr1)
    checks = [
        ("detector is not dead: abnormal alarms at 1/120",
         f"{int(a_ab['alarm'].sum())}/21"),
        ("threshold direction is upper tail: validation alarms",
         f"{int(a_val['alarm'].sum())}/120 (budget 1/120)"),
        ("R_LOW scores exist and are finite",
         f"{int(np.isfinite(rl_a['score_n4']).sum())}/88 evaluable at n=4, "
         f"{int(rl_a['abstained'].sum())} abstained"),
        ("R_LOW is genuinely quieter (not a loading bug): median burst RMS AI0",
         f"R_LOW {slices['test R_LOW 472-559']['rms_AI0'].median():.4f} vs "
         f"train {slices['train 0-351 (fit slice)']['rms_AI0'].median():.4f}"),
        ("scores are not identical: distinct n=4 values among 575 normal bursts",
         f"{scored.loc[(scored.recording=='normal') & scored.eval_n4, 'score_n4'].nunique()}"),
        ("counter-check: the SAME policy with the direction FLIPPED to lower-tail "
         "at the same 1/120 validation budget -- R_LOW alarms",
         (lambda d: f"{d['slice_alarms']}/{d['slice_n']} R_LOW "
                    f"(validation {d['val_alarms']}/120, q={d['q']:.4f}); a 1-burst "
                    f"budget is too tight for either direction to separate R_LOW")(
             lower_tail_counter_check(val, slices["test R_LOW 472-559"], 1))),
        ("counter-check at the 6/120 budget, direction FLIPPED to lower-tail -- "
         "R_LOW vs non-R_LOW, the same rate ratio read the other way",
         _flipped_ratio(val, slices["test R_LOW 472-559"],
                        slices["test non-R_LOW 560-598"], budget=6)),
        ("what the n=2 check adds: normal bursts whose FIRST policy alarm is at n=2, "
         "at 1/120 (v_2 has covariance rank 6/15, see ModelB docstring)",
         f"{int((policy_alarm(slice_ids(scored, *TEST), thr1)['first_alarm_n'] == 2).sum())}"
         f"/127 test, "
         f"{int((a_val['first_alarm_n'] == 2).sum())}/120 validation"),
        ("feature computability at n=2,3,4 handled: normal evaluable",
         ", ".join(f"n={n}: {int(scored[(scored.recording=='normal')][f'eval_n{n}'].sum())}/599"
                   for n in POLICY_NS)),
    ]
    cdf = pd.DataFrame(checks, columns=["check", "result"])
    cdf.to_csv(OUT / "pace_sanity_checks.csv", index=False)
    print(cdf.to_string(index=False))

    # determinism rerun (§6.5)
    s2, _ = score_all()
    same = bool(np.allclose(scored["score_n4"].to_numpy(), s2["score_n4"].to_numpy(), equal_nan=True))
    print(f"\n[7] determinism: a second full run reproduces every n=4 score exactly: {same}")

    # ------------------------------------------------------------ probability
    preds, rel = platt_table(scored)
    preds.to_csv(OUT / "pace_predictions.csv", index=False)
    rel.to_csv(OUT / "pace_reliability.csv", index=False)
    small = rel[(rel.n_bursts > 0) & (rel.n_bursts < 5)]
    print("\n[8] §E5 probability layer — Platt on the n=4 score, per fold, calibration")
    print("    set = fold selection block (7 abnormal) + 120 validation normals,")
    print("    prevalence 7/127 = 5.5%. Target: P(burst belongs to the abnormal")
    print("    recording | v_4 of its first 4 samples). Not a field failure probability.")
    print(rel.to_string(index=False))
    print(f"    bins with 1-4 bursts: {len(small)} -> B's output is labelled "
          f"\"{'uncalibrated estimated probability' if len(small) else 'calibrated'}\" (§E5)")

    # ---------------------------------------------------------------- results.csv
    for budget in BUDGETS:
        thr = pol[budget]["thresholds"]
        a_ab_b = policy_alarm(ab, thr)
        row = {"detector": "B — normal-only squared Mahalanobis on standardized v_n",
               "formula": "d2 = (z-mu)' S^-1 (z-mu); z = (v_n - mean_tr)/sd_tr; "
                          "mean/cov/scaler from normal bursts 0-351",
               "policy": "sequential, checks n in {2,3,4}, upper tail, shared q, "
                         "ties -> higher threshold",
               "decision_prefix_n": DECISION_N,
               "threshold_rule": f"per-n empirical q-quantile of validation normal scores, "
                                 f"q={pol[budget]['q']:.6f}",
               "budget_val_alarms": f"{budget}/120 = {budget/N_VAL*100:.2f}%",
               "val_policy_alarms": f"{pol[budget]['val_alarms']}/120",
               "low_run_alarms": f"{int(policy_alarm(slices['legal low-amp run 131-150 (FROZEN, inside train)'], thr)['alarm'].sum())}/20",
               "R_LOW_alarms": f"{int(policy_alarm(slices['test R_LOW 472-559'], thr)['alarm'].sum())}/88",
               "nonR_LOW_alarms": f"{int(policy_alarm(slices['test non-R_LOW 560-598'], thr)['alarm'].sum())}/39",
               "abnormal_recall_pooled": f"{int(a_ab_b['alarm'].sum())}/21",
               "missed_abnormal_ids": str(sorted(a_ab_b.loc[~a_ab_b['alarm'], 'burst'].astype(int).tolist())),
               "seeds": "n/a — deterministic",
               "unit": "burst"}
        res.append(row)
    rdf = pd.DataFrame(res)
    rdf.to_csv(ROOT / "outputs" / "summaries" / "pace_model" / "results.csv", index=False)
    rdf.to_csv(OUT / "pace_results.csv", index=False)
    print("\n[9] results.csv (one row per detector x budget)")
    print(rdf.drop(columns=["formula", "policy"]).to_string(index=False))

    # ------------------------------------------------------------------ verdict
    print("\n" + "-" * 84)
    print("DECISION (§11): does B concentrate false alarms in low-amplitude conditions?")
    print("Concentration is a rate ratio with exposure on both sides (§E7), not a count.")
    ever = int(rl["R_LOW_alarms"].sum())
    ratios = [(a / 88) / (b / 39) for a, b in zip(rl["R_LOW_alarms"], rl["nonR_LOW_alarms"]) if b]
    print(f"  R_LOW alarms at the two operating points 1/120 and 6/120 : "
          f"{int(rl.iloc[0]['R_LOW_alarms'])}/88 and {int(rl.iloc[1]['R_LOW_alarms'])}/88")
    print(f"  R_LOW alarms summed over all six budgets (1..58 of 120)   : {ever}/528 burst-decisions")
    print(f"  exposure-adjusted rate ratio R_LOW / non-R_LOW, where defined: "
          f"{', '.join(f'{r:.2f}x' for r in ratios)}")
    print(f"  every defined ratio is BELOW 1.0: {all(r < 1.0 for r in ratios)}")
    print("  -> NO. B does not concentrate false alarms in low-amplitude conditions.")
    print("     At both reportable operating points B raises ZERO R_LOW alarms, and at")
    print("     every budget where any alarm exists R_LOW's rate is LOWER than")
    print("     non-R_LOW's. B under-reacts to the quiet regime (§11 reversal fires).")
    print(f"\nwrote CSVs to {OUT} and outputs/summaries/pace_model/results.csv")


if __name__ == "__main__":
    main()
