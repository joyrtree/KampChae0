# 역할: 2.7절 단계 ②~⑤: 출력층 재학습, 정상-합성 혼합(CAPMix), 난이도·영향(IMPACT) 가중, 실제 정상 추가
"""EXP-015 stages B-C: guarded counter-learning weights and one final convex head.

The frozen SYN-OVCE hidden layer is the representation. Positives are the visible
unmixed children plus paired input-space and latent-space mixups with their own
normal parent (lambda=.5, targets 1/.5/.5, one third of nominal mass each). A
logistic head (ridge on all 17 coefficients, Newton) is refit per mode:

  HOFF   uniform, unmixed visible children only      HCAP  uniform, all three depths
  HFAIL  static teacher-difficulty rank factor       HINF  reference-normal influence rank
  HSEQ   difficulty x influence with a signed-risk cell guard
  HSHUFF HSEQ factors permuted within cells          HMORE extra reference normals

Influence uses the exact head Hessian computed by double backprop (Hessian-vector
products with unit vectors), as in the registered run. The teacher, references
and visibility only shape training weights; inference uses the final head alone.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from scipy.special import expit
from torch.nn import functional as F

from kamp.synthetic_nn_train.common import FIT, HEAD_MODES, NS, PROTOCOL, REFERENCE, SEEDS, normal_matrix, prefix_features
from kamp.synthetic_nn_train.scenarios import canonical, normal_parents

RIDGE = PROTOCOL["ridge_all_head_coefficients"]
MAX_ITER = PROTOCOL["newton_max_iter"]
TOL = PROTOCOL["gradient_norm_tolerance"]
LAMBDA = PROTOCOL["mixup_lambda"]
SHUFFLE_OFFSET = PROTOCOL["shuffle_seed_offset"]
CELL = ["family", "severity", "sign", "onset", "mixup_depth"]


def bce(logits, target):
    return np.logaddexp(0., logits) - target * logits


def mix(a, b):
    return LAMBDA * a + (1 - LAMBDA) * b


def objective(theta, A, y, w):
    return float(w @ bce(A @ theta, y) + .5 * RIDGE * (theta @ theta))


def solve_head(A, y, w):
    """Damped Newton with Armijo backtracking to gradient norm < tol."""
    theta, converged = np.zeros(A.shape[1]), False
    for iteration in range(MAX_ITER):
        p = expit(A @ theta)
        g = A.T @ (w * (p - y)) + RIDGE * theta
        H = A.T @ ((w * p * (1 - p))[:, None] * A) + RIDGE * np.eye(A.shape[1])
        if np.linalg.norm(g) < TOL:
            converged = True
            break
        step = np.linalg.solve(H, g)
        start, rate = objective(theta, A, y, w), 1.
        while objective(theta - rate * step, A, y, w) > start - 1e-4 * rate * (g @ step):
            rate *= .5
            if rate < 2 ** -30:
                raise RuntimeError("Newton line search failed")
        theta -= rate * step
    p = expit(A @ theta)
    g = A.T @ (w * (p - y)) + RIDGE * theta
    H = A.T @ ((w * p * (1 - p))[:, None] * A) + RIDGE * np.eye(A.shape[1])
    if not (converged or np.linalg.norm(g) < TOL):
        raise RuntimeError(f"head did not converge: {np.linalg.norm(g)}")
    return theta, H, dict(iterations=iteration + 1, gradient_norm=float(np.linalg.norm(g)),
                          objective=objective(theta, A, y, w),
                          min_hessian_eigenvalue=float(np.linalg.eigvalsh(H).min()))


def autograd_hessian(theta, A, y, w):
    """Exact head Hessian by Hessian-vector products of the torch objective."""
    t = torch.tensor(theta, dtype=torch.float64, requires_grad=True)
    a, yy, ww = torch.from_numpy(A), torch.from_numpy(y), torch.from_numpy(w)
    loss = torch.sum(ww * (F.softplus(a @ t) - yy * (a @ t))) + .5 * RIDGE * torch.sum(t * t)
    columns = []
    for i in range(len(theta)):
        v = torch.zeros_like(t)
        v[i] = 1
        (g,) = torch.autograd.grad(loss, [t], retain_graph=True, create_graph=True)
        (hv,) = torch.autograd.grad(torch.sum(g * v), [t], create_graph=True)
        columns.append(hv.detach().numpy())
    return np.column_stack(columns)


def head_inputs(net, X):
    return np.column_stack([net.hidden(X), np.ones(len(X))])


def positives(encoder, teacher, meta, values, n, parents):
    """Visible children, input mixtures and latent mixtures with their teacher losses."""
    keep = meta.card_id.isin(["SC-P01", "SC-P02"]).to_numpy()
    m = meta.loc[keep].reset_index(drop=True)
    child = values[keep]
    parent = np.stack([parents[int(b)]["signals"] for b in m.parent_burst])
    mixture = canonical(mix(child, parent).reshape(-1, 3)).reshape(child.shape)
    visible = np.any(child[:, :n] != parent[:, :n], axis=(1, 2))
    mix_visible = np.any(mixture[:, :n] != parent[:, :n], axis=(1, 2))
    X1, X0, Xm = prefix_features(child, n), prefix_features(parent, n), prefix_features(mixture, n)
    A1, A0, Am = head_inputs(encoder, X1), head_inputs(encoder, X0), head_inputs(encoder, Xm)
    A = np.concatenate([A1, Am, mix(A1, A0)])
    y = np.r_[np.ones(len(m)), np.full(2 * len(m), .5)]
    vis = np.r_[visible, mix_visible, visible]
    rows = pd.concat([m.assign(mixup_depth=d) for d in ("unmixed", "input", "latent")], ignore_index=True)
    rows["visible"], rows["target"] = vis, y
    z1, h1 = teacher.logit(X1), teacher.hidden(X1)
    h0 = teacher.hidden(X0)
    zm = teacher.logit(Xm)
    zl = mix(h1, h0) @ teacher.w + teacher.c
    teacher_loss = bce(np.r_[z1, zm, zl], y)
    base = vis.astype(float) / (6 * len(m))
    return A, y, base, rows, teacher_loss


def influence(theta, H, A, y, A_ref):
    """I_i = -grad_i^T H^-1 grad(reference-normal mean BCE): >0 raises reference risk."""
    g_ref = A_ref.T @ expit(A_ref @ theta) / len(A_ref)
    return -(((expit(A @ theta) - y)[:, None] * A) @ np.linalg.solve(H, g_ref))


def cell_factors(rows, difficulty, infl, seed, base):
    """Rank factors within each visible scenario/depth cell, normalized to preserve cell mass."""
    out = {mode: np.ones(len(rows)) for mode in ("SYN-HFAIL", "SYN-HINF", "SYN-HSEQ", "SYN-HSHUFF")}
    rank_d, rank_i = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
    guard = np.zeros(len(rows), bool)
    report, rng = [], np.random.default_rng(seed + SHUFFLE_OFFSET)
    for key, g in rows[rows.visible].groupby(CELL, sort=True):
        ix = g.index.to_numpy()
        k = len(ix)

        def rank(x):
            return (pd.Series(x).rank(method="average").to_numpy() - 1) / (k - 1) if k > 1 else np.array([.5])

        d, i = rank(difficulty[ix]), rank(infl[ix])
        rank_d[ix], rank_i[ix] = d, i
        f = {"SYN-HFAIL": .5 + d, "SYN-HINF": 1 - .5 * i, "SYN-HSEQ": (1 + .5 * d * (infl[ix] <= 0)) * (1 - .5 * i)}
        f = {name: v / v.mean() for name, v in f.items()}
        before = float(np.sum(base[ix] * (f["SYN-HSEQ"] - 1) * infl[ix]))
        if before > 1e-12:
            f["SYN-HSEQ"] = np.ones(k)
            guard[ix] = True
        after = float(np.sum(base[ix] * (f["SYN-HSEQ"] - 1) * infl[ix]))
        if after > 1e-12:
            raise AssertionError("signed risk guard failed")
        f["SYN-HSHUFF"] = rng.permutation(f["SYN-HSEQ"])
        for name, v in f.items():
            if not np.isclose(np.sum(base[ix] * v), np.sum(base[ix]), rtol=1e-12, atol=1e-14):
                raise AssertionError("cell positive mass changed")
            out[name][ix] = v
        report.append(dict(zip(CELL, key), visible_rows=k, guard_fallback=bool(guard[ix].any()),
                           predicted_risk_delta_before=before, predicted_risk_delta_after=after))
    return out, rank_d, rank_i, guard, pd.DataFrame(report)


def train_heads(source, frames, meta, values, fit=FIT, reference=REFERENCE, seeds=SEEDS):
    parents, _ = normal_parents(set(meta.parent_burst.astype(int)))
    models, audits, cells, convergence = {}, [], [], []
    for seed in seeds:
        for n in NS:
            encoder, teacher = source[("SYN-OVCE", seed)][n], source[("TEACHER", seed)][n]
            A0 = head_inputs(encoder, normal_matrix(frames[n], fit))
            Ar = head_inputs(encoder, normal_matrix(frames[n], reference))
            Ap, yp, wp, rows, teacher_loss = positives(encoder, teacher, meta, values, n, parents)
            A = np.concatenate([A0, Ap])
            y = np.r_[np.zeros(len(A0)), yp]
            w = np.r_[np.full(len(A0), .5 / len(A0)), wp]
            uniform, H, info_uniform = solve_head(A, y, w)
            H_auto = autograd_hessian(uniform, A, y, w)
            if not np.allclose(H, H_auto, rtol=1e-10, atol=1e-12):
                raise AssertionError("autograd Hessian disagrees with the analytic head Hessian")
            infl = influence(uniform, H_auto, Ap, yp, Ar)
            main_loss = bce(Ap @ uniform, yp)
            difficulty = teacher_loss / (teacher_loss + main_loss + 1e-8)
            factors, rank_d, rank_i, guard, report = cell_factors(rows, difficulty, infl, seed, wp)
            audit = rows[["case_id", "parent_id"] + CELL + ["visible", "target"]].copy()
            audit["detector_seed"], audit["prefix"], audit["base_mass"] = seed, n, wp
            audit["teacher_loss"], audit["relative_difficulty"] = teacher_loss, difficulty
            audit["normal_risk_influence"], audit["difficulty_rank"] = infl, rank_d
            audit["influence_rank"], audit["guard_fallback"] = rank_i, guard
            for name, v in factors.items():
                audit[name + "_factor"] = v
            audits.append(audit)
            report["seed"], report["prefix"] = seed, n
            cells.append(report)
            for mode in HEAD_MODES:
                aa, yy, ww = A, y, w.copy()
                if mode == "SYN-HOFF":
                    k = len(Ap) // 3
                    aa, yy = np.concatenate([A0, Ap[:k]]), np.r_[np.zeros(len(A0)), np.ones(k)]
                    ww = np.r_[w[:len(A0)], wp[:k] * 3]
                elif mode in factors:
                    ww[len(A0):] *= factors[mode]
                elif mode == "SYN-HMORE":
                    negatives = len(A0) + len(Ar)
                    aa, yy = np.concatenate([A0, Ar, Ap]), np.r_[np.zeros(negatives), yp]
                    ww = np.r_[np.full(negatives, .5 / negatives), wp]
                theta, info = (uniform, info_uniform) if mode == "SYN-HCAP" else solve_head(aa, yy, ww)[0::2]
                models.setdefault((mode, seed), {})[n] = encoder.with_head(theta)
                ref_bce = float(bce(Ar @ theta, np.zeros(len(Ar))).mean())
                uniform_bce = float(bce(Ar @ uniform, np.zeros(len(Ar))).mean())
                mass = float(wp.sum()) if mode == "SYN-HMORE" else float(ww[len(A0):].sum())
                convergence.append(dict(detector=mode, seed=seed, prefix=n, normal_parents=len(A0),
                                        reference_normal_parents=len(Ar), positive_mass=mass,
                                        fit_start=fit[0], fit_end=fit[1], reference_start=reference[0],
                                        reference_end=reference[1], reference_bce=ref_bce,
                                        uniform_reference_bce=uniform_bce, delta_reference_bce=ref_bce - uniform_bce,
                                        **info))
            print(f"g4r heads seed={seed} n={n}", flush=True)
    return (models, pd.concat(audits, ignore_index=True), pd.concat(cells, ignore_index=True),
            pd.DataFrame(convergence))
