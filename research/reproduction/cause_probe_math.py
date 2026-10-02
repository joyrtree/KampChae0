"""Bounded saved-state CPU/BLAS probe: no training, no selection, no relaxed comparison.

prepare() constructs one immutable input pack shared by every fresh child.
The 17x17 solve probe uses only the actual normal-fit contribution plus ridge;
it is explicitly NOT the complete original positive/normal training Hessian.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import os
import platform
import sys

PREFIXES = (2, 3, 4)
SCOPES = ("primary", "forward", "reverse")


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")


def _locations(repo):
    primary = repo / "results/g4/sequential_v3"
    return {"primary": primary, "forward": primary/"controls/forward",
            "reverse": primary/"controls/reverse"}


def _forward(item, Xraw, np, expit):
    weights = [np.asarray(w, dtype=np.float64) for w in item["weights"]]
    X = (Xraw-np.asarray(item["mu"], dtype=np.float64))/np.asarray(item["sd"], dtype=np.float64)
    hidden = np.tanh(X @ weights[0] + weights[1])
    logits = hidden @ weights[2] + weights[3]
    return X, hidden, logits, expit(logits), weights


def prepare(repo: Path, out: Path) -> dict:
    import numpy as np
    from scipy.special import expit
    from kamp.prefix_study import raw_frames
    from kamp.features import FEATURE_COLS
    from kamp.exp004_failure_readout import ModelB

    repo, out = Path(repo).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shared_path, fixed_path = out/"shared_inputs.npz", out/"fixed_matrices.npz"
    manifest_path = out/"probe_input_manifest.json"
    if any(p.exists() for p in (shared_path, fixed_path, manifest_path)):
        raise RuntimeError("probe input pack already exists; do not overwrite evidence")
    freeze = json.loads((repo/"results/g5/final_v3/freeze_manifest.json").read_text())
    _, frames = raw_frames()
    shared, fixed, records = {}, {}, {}
    for scope, directory in _locations(repo).items():
        contract_path, model_path = directory/"scope.json", directory/"models.json"
        contract = json.loads(contract_path.read_text())
        model_rel = str(model_path.relative_to(repo))
        if _sha(model_path) != freeze["hashes"][model_rel]:
            raise RuntimeError("frozen saved model differs: "+model_rel)
        models = json.loads(model_path.read_text())
        records[scope] = {
            "fit": contract["fit"], "evaluation": contract["evaluation"],
            "model_path": model_rel, "model_sha256": _sha(model_path),
            "scope_path": str(contract_path.relative_to(repo)),
            "scope_sha256": _sha(contract_path), "matrices": {},
        }
        for n in PREFIXES:
            f = frames[n]
            fit = f.loc[f.burst.between(*contract["fit"]) & f.evaluable]
            evaluation = f.loc[f.burst.between(*contract["evaluation"]) & f.evaluable]
            Xfit = fit[FEATURE_COLS].to_numpy(dtype=np.float64)
            Xeval = evaluation[FEATURE_COLS].to_numpy(dtype=np.float64)
            key = scope+"__n"+str(n)
            shared["fit__"+key] = Xfit
            shared["eval__"+key] = Xeval
            shared["fit_ids__"+key] = fit.burst_id.to_numpy(dtype=str)
            shared["eval_ids__"+key] = evaluation.burst_id.to_numpy(dtype=str)
            baseline = ModelB(Xfit)
            fixed["cov__"+key] = baseline.cov_.copy()
            fixed["standardized_eval__"+key] = (Xeval-baseline.mu_)/baseline.sd_-baseline.center_
            item = models["SYN-HCAP.s0"][str(n)]
            _, h, z, p, w = _forward(item, Xfit, np, expit)
            A = np.column_stack((h, np.ones(len(h), dtype=np.float64)))
            theta = np.r_[w[2], np.asarray(w[3]).reshape(-1)]
            mass = np.full(len(A), .5/len(A), dtype=np.float64)
            # Actual saved head/encoder, normal-fit contribution only; no refit.
            H = A.T @ ((mass*p*(1-p))[:, None]*A) + .001*np.eye(A.shape[1])
            g = A.T @ (mass*p) + .001*theta
            if H.shape != (17, 17) or g.shape != (17,):
                raise RuntimeError("normal-only Hessian probe dimension differs")
            fixed["H__"+key], fixed["g__"+key] = H, g
            records[scope]["matrices"][str(n)] = {
                "fit_rows": len(Xfit), "evaluation_rows": len(Xeval),
                "input_order": "frozen manifest order; causal evaluable normal rows only",
                "normal_hessian_dimension": 17,
                "normal_hessian_min_eigenvalue": float(np.linalg.eigvalsh(H).min()),
                "normal_hessian_condition": float(np.linalg.cond(H)),
                "solve_probe": "SYN-HCAP.s0 frozen encoder/head; normal-fit half-mass plus ridge .001; positive contribution omitted; no training",
            }
    np.savez_compressed(shared_path, **shared)
    np.savez_compressed(fixed_path, **fixed)
    manifest = {
        "status": "PREPARED", "new_training": False, "new_selection": False,
        "feature_columns": list(FEATURE_COLS), "prefixes": list(PREFIXES),
        "shared_inputs_sha256": _sha(shared_path),
        "fixed_matrices_sha256": _sha(fixed_path),
        "source_sha256": _sha(Path(__file__)),
        "scope_metadata": records,
        "fixed_covariance_origin": "ModelB constructor once in prepare; identical covariance/Z bytes reused across all children",
        "normal_hessian_scope": "normal-fit contribution plus ridge only; not the complete original training objective Hessian",
        "original_strict_reproduction_disposition_changed": False,
    }
    _write_json(manifest_path, manifest)
    return manifest


def child(repo: Path, out: Path, variant: str) -> None:
    # Parent must start a new interpreter with BLAS environment set BEFORE imports.
    import numpy as np
    import scipy
    from scipy.special import expit
    import threadpoolctl
    from kamp.exp004_failure_readout import ModelB
    import contextlib
    import io

    repo, out = Path(repo).resolve(), Path(out).resolve()
    if not variant or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in variant):
        raise ValueError("unsafe variant name")
    array_path, context_path = out/(variant+".npz"), out/(variant+"_context.json")
    if array_path.exists() or context_path.exists():
        raise RuntimeError("variant evidence already exists")
    manifest = json.loads((out/"probe_input_manifest.json").read_text())
    if _sha(out/"shared_inputs.npz") != manifest["shared_inputs_sha256"] or _sha(out/"fixed_matrices.npz") != manifest["fixed_matrices_sha256"]:
        raise RuntimeError("shared input pack changed")
    if _sha(Path(__file__)) != manifest["source_sha256"]:
        raise RuntimeError("probe implementation changed after preparation")
    arrays, checks = {}, {}
    with np.load(out/"shared_inputs.npz", allow_pickle=False) as shared, np.load(out/"fixed_matrices.npz", allow_pickle=False) as fixed:
        for scope in SCOPES:
            record = manifest["scope_metadata"][scope]
            model_path = repo/record["model_path"]
            if _sha(model_path) != record["model_sha256"]:
                raise RuntimeError("frozen model changed before child")
            models = json.loads(model_path.read_text())
            checks[scope] = {"model_sha256": _sha(model_path)}
            for n in PREFIXES:
                key = scope+"__n"+str(n)
                Xfit, Xeval = shared["fit__"+key], shared["eval__"+key]
                arrays["fit_ids__"+key] = shared["fit_ids__"+key]
                arrays["eval_ids__"+key] = shared["eval_ids__"+key]
                for detector in sorted(models):
                    item = models[detector][str(n)]
                    X, hidden, logits, probabilities, _ = _forward(item, Xeval, np, expit)
                    suffix = key+"__"+detector.replace(".", "_")
                    arrays["standardized__"+suffix] = X
                    arrays["hidden__"+suffix] = hidden
                    arrays["logits__"+suffix] = logits
                    arrays["probability__"+suffix] = probabilities
                # Closed-form baseline parameters are reconstructed; no network/head optimization.
                baseline = ModelB(Xfit)
                arrays["B_mean__"+key] = baseline.mu_
                arrays["B_scale__"+key] = baseline.sd_
                arrays["B_center__"+key] = baseline.center_
                arrays["B_covariance__"+key] = baseline.cov_
                arrays["B_precision__"+key] = baseline.prec_
                arrays["B_scores__"+key] = baseline.score(Xeval)
                arrays["B_rank__"+key] = np.asarray(baseline.rank_, dtype=np.int64)
                fixed_covariance = fixed["cov__"+key]
                fixed_precision = np.linalg.pinv(fixed_covariance, rcond=ModelB.RCOND, hermitian=True)
                arrays["fixed_covariance_eigenvalues__"+key] = np.linalg.eigvalsh(fixed_covariance)
                arrays["fixed_covariance_precision__"+key] = fixed_precision
                Zeval = fixed["standardized_eval__"+key]
                arrays["fixed_covariance_scores__"+key] = np.einsum("ij,jk,ik->i", Zeval, fixed_precision, Zeval)
                H, g = fixed["H__"+key], fixed["g__"+key]
                direction = np.linalg.solve(H, g)  # one solve only; never apply a step
                arrays["fixed_normal_H_eigenvalues__"+key] = np.linalg.eigvalsh(H)
                arrays["fixed_normal_solve__"+key] = direction
                arrays["fixed_normal_solve_residual__"+key] = H @ direction-g
    np.savez_compressed(array_path, **arrays)
    info = threadpoolctl.threadpool_info()
    runtime = io.StringIO()
    with contextlib.redirect_stdout(runtime):
        np.show_runtime()
    versions = {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}
    context = {
        "variant": variant, "versions": versions, "platform": platform.platform(),
        "environment": {k:os.environ.get(k) for k in ("PYTHONHASHSEED", "OPENBLAS_CORETYPE", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_VERBOSE")},
        "threadpools": info, "numpy_runtime": runtime.getvalue(),
        "cpu_affinity_count": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "shared_inputs_sha256": manifest["shared_inputs_sha256"],
        "fixed_matrices_sha256": manifest["fixed_matrices_sha256"],
        "model_checks": checks, "arrays": len(arrays), "output_sha256": _sha(array_path),
        "new_training": False, "new_selection": False,
        "normal_solve_scope": manifest["normal_hessian_scope"],
        "original_strict_reproduction_disposition_changed": False,
    }
    _write_json(context_path, context)
    print(json.dumps({"variant": variant, "arrays": len(arrays), "threadpools": info, "training": False}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("prepare", "child"))
    p.add_argument("variant", nargs="?")
    args = p.parse_args()
    repo = Path(__file__).resolve().parents[2]
    out = repo/"research/reproduction/cause_probe"
    if args.phase == "prepare":
        print(json.dumps(prepare(repo, out), indent=2))
    else:
        if args.variant is None:
            p.error("child requires VARIANT")
        child(repo, out, args.variant)
