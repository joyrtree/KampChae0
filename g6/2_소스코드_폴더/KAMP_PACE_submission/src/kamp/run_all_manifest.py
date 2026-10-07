# 역할: 생성 결과 파일의 해시 기록(재현성 확인)
"""Output manifest and determinism harness for `notebooks/RUN_ALL.ipynb` (EXP-005, R6).

This module owns two things so that the entry notebook keeps no logic of its own:

1. :func:`build_manifest` — walk exactly the files the Run-All notebook regenerates,
   hash each one, and label it with

   * ``producer``        — which `src/kamp` module writes it;
   * ``revision_status`` — see :data:`REVISION_STATUS` below;
   * ``determinism``     — ``must_be_identical`` or ``declared_non_deterministic``,
     with a written reason for every declared file.

2. :func:`compare_manifests` — join two manifests produced by two independent
   clean-kernel executions and report md5 agreement per file. This is what
   ``outputs/tables/repro_determinism_rerun.csv`` holds.

Coverage is *checked*, not assumed: :func:`build_manifest` raises if any file under
``outputs/tables/`` or any ``outputs/summaries/*/results.csv`` is neither matched by
a group pattern nor listed in :data:`META_EXCLUDED`. A new output therefore cannot slip
past the determinism check by being forgotten.

Nothing here is ever hand-edited; ``run_all_manifest.csv`` is itself a regenerated
output and is sorted by path so that its row ORDER is stable.

Why the manifest file itself is not byte-stable (RA-13)
-------------------------------------------------------
``run_all_manifest.csv`` stores the md5 of every row, including the files declared
non-deterministic in :data:`NON_DETERMINISTIC`. Those md5s change between two clean
kernel runs by construction, so the manifest changes too. That is the intended
behaviour — a manifest that hashed only the reproducible files would hide the declared
ones — but it means the manifest can never be a row of itself, and it is why
``run_all_manifest.csv`` sits in :data:`META_EXCLUDED` rather than in a group. The
determinism claim is therefore made over the manifest's ROWS, by
:func:`compare_manifests`, and never over the manifest file's own bytes. The same
applies to ``repro_determinism_rerun.csv``, which copies those md5 pairs.
"""

from __future__ import annotations

import hashlib
import pathlib
import sys

import pandas as pd

#: The `revision_status` vocabulary, with the meaning that goes into the report. Three
#: generations of artefact live in `outputs/tables/` at once and a reader must be able to
#: tell them apart from the CSV alone.
REVISION_STATUS: dict[str, str] = {
    "shared_unrevised":
        "EXP-001 / EXP-004 — preprocessing, features and model B's failure readout. "
        "Unchanged by the G3 REVISE decision and consumed by every later generation.",
    "historical_pre_revision":
        "EXP-003 — the R2 table AS SUBMITTED to the G3 gate, under the shared-`q` "
        "threshold rule. Kept verbatim so research/reviews/G3_audit.md stays checkable; "
        "EXP-003b diffs against it. Not the current headline.",
    "current_post_revision":
        "EXP-003b / EXP-010 — the current headline R2 table under the amended "
        "validation-only rank-descent rule authorized by the G3 REVISE decision, plus "
        "the robustness artefacts. These are the numbers the report quotes.",
    "retrospective_development_audit":
        "EXP-011 / the threshold-order audit — DEVELOPMENT EVIDENCE produced AFTER "
        "research/reviews/G2_holdout_consumption_audit.md established that no block in "
        "this dataset is untouched. They re-derive how a choice was made (which "
        "backbone; how much of the amended rule is its arbitrary descent order) using "
        "selection/development evidence only, and every row carries its own "
        "`evidence_status`. They change NO headline number and set no threshold: they "
        "are audit artefacts about the development history, not a third R2 result.",
}

#: Ordered groups of Run-All outputs. Order here is the order the notebook runs them,
#: which is a DEPENDENCY order: EXP-003b reads an EXP-003 file; EXP-010, EXP-011 and the
#: threshold-order audit all import from `kamp.model_comparison`; EXP-011 also
#: imports EXP-010's WITHIN_DAY constant.
GROUPS: tuple[dict, ...] = (
    {
        "producer": "kamp.preprocessing_checks",
        "revision_status": "shared_unrevised",
        "patterns": ("outputs/tables/prep_*.csv",
                     "outputs/summaries/preprocessing_checks/results.csv"),
    },
    {
        "producer": "kamp.pace_model",
        "revision_status": "shared_unrevised",
        "patterns": ("outputs/tables/pace_*.csv",
                     "outputs/summaries/pace_model/results.csv"),
    },
    {
        "producer": "kamp.baseline_models",
        "revision_status": "historical_pre_revision",
        "patterns": ("outputs/tables/baseline_*.csv",
                     "outputs/tables/test_predictions.csv",
                     "outputs/tables/fig_baseline_r2.png",
                     "outputs/summaries/baseline_models/results.csv"),
    },
    {
        "producer": "kamp.model_comparison",
        "revision_status": "current_post_revision",
        "patterns": ("outputs/tables/compare_*.csv",
                     "outputs/summaries/model_comparison/results.csv"),
    },
    {
        "producer": "kamp.robustness",
        "revision_status": "current_post_revision",
        "patterns": ("outputs/tables/robust_*.csv",
                     "outputs/summaries/robustness/results.csv"),
    },
    {
        "producer": "kamp.earliness_interaction",
        "revision_status": "retrospective_development_audit",
        "patterns": ("outputs/tables/early_*.csv",
                     "outputs/tables/early_detection_frontier.csv",
                     "outputs/tables/fig_early_*.png",
                     "outputs/summaries/earliness_interaction/results.csv"),
    },
    {
        "producer": "kamp.threshold_order_check",
        "revision_status": "retrospective_development_audit",
        "patterns": ("outputs/tables/threshold_order_*.csv",),
    },
)

#: Files DECLARED non-deterministic, each with the reason. They are listed in the
#: manifest (never silently dropped) but are excluded from the identity denominator.
NON_DETERMINISTIC: dict[str, str] = {
    "outputs/tables/baseline_runtime.csv":
        "wall-clock CPU time per burst decision (rules/EVALUATION.md §E4). Wall clock "
        "is not byte-reproducible; the timings were moved out of every substantive "
        "EXP-003 table into this file so the tables stay byte-identical.",
    "outputs/tables/robust_runtime.csv":
        "wall-clock runtime of the EXP-010 pass (rules/EVALUATION.md §E4), plus the "
        "declared seeds. Only the `wall_seconds` column varies; the seed columns "
        "(`seeds_stochastic_arms`, `perm_seed`, `perm_repeats`) are fixed constants.",
    "outputs/tables/early_runtime_determinism.csv":
        "wall-clock fit/score time per fold and per burst decision for the three "
        "backbones (rules/EVALUATION.md §E4). The non-timing columns "
        "(`declared_stochastic`, `rerun_reproduces_scores_exactly`, "
        "`determinism_note`) are fixed; only the four second/millisecond columns vary. "
        "No substantive EXP-011 table carries a timing — `EXP-011/results.csv` points "
        "at this file instead of quoting a number, the same split EXP-003 made.",
}

#: Run-All meta-outputs that are deliberately NOT rows of the manifest, with the reason.
#: `run_all_manifest.csv` cannot hash itself; `repro_determinism_rerun.csv` is written
#: by the harness AFTER both executions, so it is not an output of either execution.
META_EXCLUDED: dict[str, str] = {
    "outputs/tables/run_all_manifest.csv":
        "the manifest itself — it cannot contain its own hash, and because it stores the "
        "md5 of the DECLARED non-deterministic files its own bytes change between two "
        "clean-kernel runs by construction (RA-13). The determinism claim is made over "
        "its rows by compare_manifests(), never over this file's bytes.",
    "outputs/tables/repro_determinism_rerun.csv":
        "written by compare_manifests() after both clean-kernel runs, not by either run; "
        "it copies the declared files' differing md5 pair, so it is not byte-stable "
        "either (RA-13)",
    "outputs/tables/repro_determinism_rerun_pre_revision.csv":
        "frozen copy of the PRE-REVISION (2026-09-28, 50/50) determinism comparison, "
        "kept as the historical record; not regenerated by any run",
}

#: Where coverage is enforced.
COVERAGE_GLOBS: tuple[str, ...] = (
    "outputs/tables/*",
    "outputs/summaries/*/results.csv",
)

IDENTICAL = "must_be_identical"
DECLARED_ND = "declared_non_deterministic"


def _md5(path: pathlib.Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def build_manifest(root: pathlib.Path, write: bool = True) -> pd.DataFrame:
    """Hash and label every Run-All output under ``root``.

    Raises ``AssertionError`` if a file that the pipeline wrote is covered by neither a
    group pattern nor :data:`META_EXCLUDED`.
    """
    root = pathlib.Path(root)
    rows: list[dict] = []
    seen: set[str] = set()

    for group in GROUPS:
        for pattern in group["patterns"]:
            for path in sorted(root.glob(pattern)):
                rel = path.relative_to(root).as_posix()
                if rel in seen:
                    continue
                seen.add(rel)
                nd_reason = NON_DETERMINISTIC.get(rel)
                rows.append({
                    "path": rel,
                    "bytes": path.stat().st_size,
                    "md5": _md5(path),
                    "producer": group["producer"],
                    "revision_status": group["revision_status"],
                    "revision_status_meaning": REVISION_STATUS[group["revision_status"]],
                    "determinism": DECLARED_ND if nd_reason else IDENTICAL,
                    "determinism_reason": nd_reason or
                        "deterministic by construction; must be md5-identical across "
                        "two clean-kernel Run Alls",
                })

    present: set[str] = set()
    for pattern in COVERAGE_GLOBS:
        for path in root.glob(pattern):
            if path.is_file():
                present.add(path.relative_to(root).as_posix())
    uncovered = sorted(present - seen - set(META_EXCLUDED))
    assert not uncovered, (
        "these pipeline outputs are in neither GROUPS nor META_EXCLUDED, so the "
        f"determinism check would silently skip them: {uncovered}")

    missing = sorted(set(NON_DETERMINISTIC) - seen)
    assert not missing, f"declared non-deterministic but not produced: {missing}"

    man = pd.DataFrame(rows).sort_values("path", kind="mergesort").reset_index(drop=True)
    if write:
        out = root / "outputs" / "tables" / "run_all_manifest.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        man.to_csv(out, index=False)
    return man


def summarise(man: pd.DataFrame) -> str:
    """One-line denominator statement for the notebook to print."""
    n = len(man)
    k = int((man.determinism == IDENTICAL).sum())
    nd = n - k
    by_rev = man.revision_status.value_counts().to_dict()
    unknown = sorted(set(by_rev) - set(REVISION_STATUS))
    assert not unknown, f"undocumented revision_status label(s): {unknown}"
    parts = ", ".join(f"{v} {kk}" for kk, v in sorted(by_rev.items()))
    return (f"{n} output files regenerated ({parts}); "
            f"{k} of {n} must be md5-identical across two clean-kernel Run Alls, "
            f"{nd} declared non-deterministic with a written reason")


def compare_manifests(run1_csv, run2_csv, out_csv=None) -> pd.DataFrame:
    """Join two Run-All manifests on ``path`` and report md5 agreement per file."""
    a = pd.read_csv(run1_csv)
    b = pd.read_csv(run2_csv)
    merged = a.merge(b, on="path", how="outer", suffixes=("_run1", "_run2"),
                     indicator="presence")
    rows = []
    for r in merged.itertuples():
        both = r.presence == "both"
        identical = bool(both and r.md5_run1 == r.md5_run2)
        det = r.determinism_run1 if isinstance(r.determinism_run1, str) else r.determinism_run2
        if not both:
            note = f"present in {'run 1' if r.presence == 'left_only' else 'run 2'} only"
        elif det == DECLARED_ND:
            note = ("declared non-deterministic: " +
                    str(r.determinism_reason_run1).split(".")[0])
        else:
            note = ("byte-identical across two clean-kernel Run Alls" if identical
                    else "DIFFERS between two clean-kernel Run Alls — investigate")
        rows.append({
            "path": r.path,
            "producer": r.producer_run1 if both else (r.producer_run1 or r.producer_run2),
            "revision_status": r.revision_status_run1 if both else (
                r.revision_status_run1 or r.revision_status_run2),
            "determinism": det,
            "bytes_run1": r.bytes_run1, "md5_run1": r.md5_run1,
            "bytes_run2": r.bytes_run2, "md5_run2": r.md5_run2,
            "identical": identical,
            "note": note,
        })
    cmp = pd.DataFrame(rows).sort_values("path", kind="mergesort").reset_index(drop=True)
    if out_csv is not None:
        cmp.to_csv(out_csv, index=False)
    return cmp


def verdict(cmp: pd.DataFrame) -> dict:
    """Numerator / denominator of the determinism claim."""
    required = cmp[cmp.determinism == IDENTICAL]
    declared = cmp[cmp.determinism == DECLARED_ND]
    return {
        "files_compared": len(cmp),
        "files_required_identical": len(required),
        "files_identical": int(required.identical.sum()),
        "files_declared_non_deterministic": len(declared),
        "failures": sorted(required.loc[~required.identical, "path"].tolist()),
        "passed": bool(required.identical.all()),
    }


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "compare":
        cmp = compare_manifests(sys.argv[2], sys.argv[3],
                                sys.argv[4] if len(sys.argv) > 4 else None)
        v = verdict(cmp)
        print(v)
        sys.exit(0 if v["passed"] else 1)
    from kamp.data_audit import ROOT  # noqa: E402
    print(summarise(build_manifest(ROOT)))
