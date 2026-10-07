# 역할: 주입 변화 시나리오(전류·진동 수준 이동 등) 생성기: 정상 사이클에 변화를 넣어 합성 사례를 만든다
"""Deterministic SC-P01/P02/P03/P04 v1 generation and construction checks.

Only ``load_canonical_bursts('normal')`` is used. The abnormal CSV is never
opened, and training scales use eligible normal parents 0..219 exclusively.
Metadata and retained timestamps are separate from the (N, 4, 3) signal tensor.

BUILD requires an explicit reviewed design reference. Construction checks are
not independent scientific approval or evidence of a physical degradation law.

    PYTHONPATH=src python -m kamp.scenarios.prefix_scenarios --build \\
        --review-reference research/reviews/<resolved-design-review>.md
    PYTHONPATH=src python -m kamp.scenarios.prefix_scenarios --audit

``load_cases()`` deliberately omits locked parents. Read them only by explicitly
passing ``role='locked'`` after the model-selection freeze.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import CURRENT_QUANTUM, EXPECTED_SHA256, SIGNALS, canonicalize
from kamp.features import FEATURE_COLS, load_canonical_bursts

ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = ROOT / "data" / "generated" / "prefix_v1"
NORMAL_RAW = ROOT / "data" / "raw" / "press_data_normal.csv"
SPLIT_MANIFEST = ROOT / "data" / "processed" / "burst_split_manifest.csv"
CARD_FILE = ROOT / "preregistration" / "injected_change_scenarios_card.md"
SCOPE_FILE = ROOT / "preregistration" / "synthetic_execution_scope.md"
EXPECTED_SPLIT_SHA256 = "214cbfe2b5f3d5c57af318797749f27f8cfe25af1ad1c913966effa021cbde10"
GENERATOR_VERSION = "prefix_scenarios_v1"
SEED = 20261001  # recorded; transformations contain no stochastic operation
ROLE_BOUNDS = {"train": (0, 219), "dev": (220, 351),
               "budget": (352, 411), "locked": (412, 471)}
DEFAULT_READ_ROLES = ("train", "dev", "budget")
SEVERITIES = (0.25, 0.5, 1.0, 2.0)
PREFIX_GRID = (2, 3, 4)
SIGNS = (-1, 1)
CARD_ORDER = ("SC-P01", "SC-P02", "SC-P03", "SC-P04")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _write_json(path: Path, value: object) -> None:
    path.write_bytes(_json_bytes(value))


def _parent_id(burst: int) -> str:
    return f"N{burst:03d}"


def _role(burst: int) -> str | None:
    for name, (lo, hi) in ROLE_BOUNDS.items():
        if lo <= burst <= hi:
            return name
    return None


def _severity_tag(severity: float) -> str:
    return f"{severity:g}".replace(".", "p")


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path.resolve())


def frozen_config() -> dict:
    """Complete predeclared rules; no fitting or raw data read occurs here."""
    return {
        "generator_version": GENERATOR_VERSION,
        "card_version": 1,
        "card_ids": list(CARD_ORDER),
        "card_sha256": _sha256(CARD_FILE),
        "authorization_scope": _relative(SCOPE_FILE),
        "authorization_scope_sha256": _sha256(SCOPE_FILE),
        "seed": SEED,
        "randomness": "none; seed is provenance only",
        "expected_normal_raw_sha256": EXPECTED_SHA256[NORMAL_RAW.name],
        "expected_split_manifest_sha256": EXPECTED_SPLIT_SHA256,
        "recording": "normal",
        "channel_order": list(SIGNALS),
        "stored_prefix_length": 4,
        "minimum_parent_length": 4,
        "prefix_grid": list(PREFIX_GRID),
        "parent_roles": {r: {"start": lo, "end": hi,
                                "parent_ids": [_parent_id(b) for b in range(lo, hi + 1)]}
                         for r, (lo, hi) in ROLE_BOUNDS.items()},
        "parameter_fit_role": "train",
        "scale_definition": "sample std (ddof=1) between eligible parent prefix-4 channel means",
        "scale_parameter_parent_range": [0, 219],
        "canonicalizer": "kamp.data_audit.canonicalize; applied to parent and generated signals",
        "normal_loader": "kamp.features.load_canonical_bursts('normal')",
        "onset_convention": "one-based; first modified sample equals onset",
        "timing_scope": "onset=1 primary; onset=3 separate virtual timing sensitivity",
        "severity_depends_on_prefix": False,
        "model_input_whitelist": list(FEATURE_COLS),
        "forbidden_model_inputs": ["timestamp", "case_id", "parent_id", "role", "raw_split",
                                    "family", "severity", "sign", "onset", "original_label",
                                    "generated_label", "scenario_label", "quality_flag",
                                    "parent_n_samples", "prefix_visible", "actual_delta_max_abs"],
        "donor_ids": [],
        "scenarios": {
            "SC-P01": {"lane": "Track B", "evidence_class": "hypothetical degradation",
                       "control_role": "target", "family": "AI2_constant_shift",
                       "channel_index": 2, "formula": "x[t,c] += sign*s*scale[c] for t>=onset",
                       "severities": list(SEVERITIES), "signs": list(SIGNS), "onsets": [1, 3],
                       "modified_samples": "onset through sample 4", "generated_label": 1,
                       "training_eligible": True, "use_mode": "synthetic_training_and_evaluation"},
            "SC-P02": {"lane": "Track B", "evidence_class": "hypothetical degradation",
                       "control_role": "counter", "family": "AI1_constant_shift",
                       "channel_index": 1, "formula": "x[t,c] += sign*s*scale[c] for t>=onset",
                       "severities": list(SEVERITIES), "signs": list(SIGNS), "onsets": [1, 3],
                       "modified_samples": "onset through sample 4", "generated_label": 1,
                       "training_eligible": True, "use_mode": "synthetic_training_and_evaluation"},
            "SC-P03": {"lane": "Track A", "evidence_class": "measurement corruption",
                       "control_role": "assumed-normal", "family": "all_channel_gain",
                       "channel_index": None, "formula": "x[t,c] *= 1.02 for all 4 samples/channels",
                       "gain": 1.02, "severities": [0.02], "signs": [0], "onsets": [1],
                       "modified_samples": "all 4 samples", "generated_label": 0,
                       "training_eligible": False, "use_mode": "corruption_stress_only",
                       "quality_flag": "calibration_gain_corruption", "excluded_roles": ["train"]},
            "SC-P04": {"lane": "Track B", "evidence_class": "hypothetical degradation",
                       "control_role": "structural_counter", "family": "AI0_localized_sample3_shift",
                       "channel_index": 0, "formula": "x[3,AI0] += sign*s*scale[AI0]; others exact",
                       "severities": list(SEVERITIES), "signs": list(SIGNS), "onsets": [3],
                       "modified_samples": "sample 3 only", "generated_label": 1,
                       "training_eligible": False, "use_mode": "held_family_sensitivity",
                       "excluded_roles": ["train"]},
        },
        "interpretation_criterion": "gain requires no increase in SC-P03 alarms and no material loss on P02/P04 at same measured budget",
        "claim_scope": "generator-conditional sensitivity at fixed severity/prefix/budget; not field validation or real lead time",
    }


def _normal_parents(parent_ids: set[int] | None = None) -> tuple[dict[int, dict], pd.DataFrame]:
    """Read the normal recording only and verify the frozen split mapping."""
    if _sha256(NORMAL_RAW) != EXPECTED_SHA256[NORMAL_RAW.name]:
        raise RuntimeError("normal raw hash differs from the immutable data contract")
    if _sha256(SPLIT_MANIFEST) != EXPECTED_SPLIT_SHA256:
        raise RuntimeError("split manifest hash differs from frozen G1")
    manifest = pd.read_csv(SPLIT_MANIFEST)
    normal = manifest.loc[manifest["recording"].eq("normal")].set_index("burst")
    samples = load_canonical_bursts("normal")
    parents, exclusions = {}, []
    for burst, group in samples.groupby("burst", sort=True):
        burst = int(burst)
        if parent_ids is not None and burst not in parent_ids:
            continue
        role = _role(burst)
        if role is None:
            continue  # never transforms retrospective-report parents 472..598
        source = normal.loc[burst]
        expected_split = "train" if role in ("train", "dev") else "val"
        if source["split"] != expected_split or source["burst_id"] != _parent_id(burst):
            raise AssertionError(f"raw parent/split mismatch at {burst}")
        if int(source["n_samples"]) != len(group) or int(source["label"]) != 0:
            raise AssertionError(f"parent length or label mismatch at {burst}")
        if not group["Equipment_state"].eq(0).all():
            raise AssertionError("all scenario parents must retain original equipment label 0")
        if len(group) < 4:
            exclusions.append({"parent_id": _parent_id(burst), "parent_burst": burst,
                               "raw_split": expected_split, "role": role,
                               "parent_n_samples": len(group), "reason": "parent shorter than 4"})
            continue
        prefix = group.iloc[:4]
        parents[burst] = {"parent_id": _parent_id(burst), "raw_split": expected_split,
                          "role": role, "parent_n_samples": len(group),
                          "signals": prefix[SIGNALS].to_numpy(dtype=np.float64),
                          "timestamps_ns": prefix["ts"].astype("int64").to_numpy()}
    eligible_and_excluded = len(parents) + len(exclusions)
    planned_count = 472 if parent_ids is None else len(parent_ids)
    if eligible_and_excluded != planned_count:
        raise AssertionError(f"expected exactly {planned_count} planned parents, found {eligible_and_excluded}")
    exclusion_columns = ["parent_id", "parent_burst", "raw_split", "role", "parent_n_samples", "reason"]
    return parents, pd.DataFrame(exclusions, columns=exclusion_columns)


def _canonical_array(values: np.ndarray) -> np.ndarray:
    # The original canonicalizer remains the single implementation of the grids.
    return canonicalize(pd.DataFrame(values, columns=SIGNALS))[SIGNALS].to_numpy(dtype=np.float64)


def _transform(parent: np.ndarray, card_id: str, severity: float,
               sign: int, onset: int, scales: np.ndarray) -> np.ndarray:
    generated = parent.copy()
    if card_id == "SC-P01":
        generated[onset - 1:, 2] += sign * severity * scales[2]
    elif card_id == "SC-P02":
        generated[onset - 1:, 1] += sign * severity * scales[1]
    elif card_id == "SC-P03":
        generated *= 1.02
    elif card_id == "SC-P04":
        generated[2, 0] += sign * severity * scales[0]
    else:
        raise ValueError(f"unknown scenario {card_id!r}")
    return _canonical_array(generated)


def _write_npz(path: Path, **arrays: np.ndarray) -> None:
    """Fixed zip timestamps and entry order make NPZ bytes rerun-identical."""
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in sorted(arrays):
            buffer = io.BytesIO()
            np.save(buffer, arrays[name], allow_pickle=False)
            info = zipfile.ZipInfo(f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, buffer.getvalue(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def case_features(values: np.ndarray, prefix_n: int) -> np.ndarray:
    """Original causal v_n in FEATURE_COLS order, using samples 1..prefix_n only."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 3 or values.shape[2] != 3 or prefix_n not in PREFIX_GRID or values.shape[1] < prefix_n:
        raise ValueError("expected (N, >=prefix_n, 3) values and prefix_n in {2,3,4}")
    prefix = values[:, :prefix_n, :]
    stats = [prefix.mean(axis=1), prefix.std(axis=1, ddof=1), prefix.min(axis=1),
             prefix.max(axis=1), np.abs(np.diff(prefix, axis=1)).mean(axis=1)]
    return np.stack(stats, axis=2).reshape(len(values), len(FEATURE_COLS))


def _visible_fields(generated: np.ndarray, parent: np.ndarray, positive: bool) -> dict:
    fields = {}
    for n in PREFIX_GRID:
        changed = bool(np.any(generated[:n] != parent[:n]))
        fields[f"prefix_changed_n{n}"] = changed
        fields[f"prefix_visible_n{n}"] = positive and changed
    fields["actual_delta_max_abs"] = float(np.abs(generated - parent).max())
    fields["injection_erased"] = positive and not fields["prefix_changed_n4"]
    return fields


def generate_for_parents(fit_ids, source_ids, include_held: bool = False) -> tuple[pd.DataFrame, np.ndarray, dict]:
    """In-memory chronological-control positives with own-fit-block scales.

    Both ID lists are normal burst integers in 0..351, never locked/report raw
    parents. Default returns P01/P02 only. ``include_held=True`` also returns P03
    and P04 with training_eligible=False for sensitivity evaluation. No output is
    written and no scale from the primary 0..219 fit is reused.
    """
    fit_ids = sorted(set(int(b) for b in fit_ids))
    source_ids = sorted(set(int(b) for b in source_ids))
    if not fit_ids or not source_ids or min(fit_ids + source_ids) < 0 or max(fit_ids + source_ids) > 351:
        raise ValueError("chronological controls require explicit nonempty normal IDs in 0..351")
    parents, excluded = _normal_parents(set(fit_ids + source_ids))
    eligible_fit = [b for b in fit_ids if b in parents]
    if len(eligible_fit) < 2:
        raise ValueError("need at least two eligible own-fit-block parents")
    scales = np.stack([parents[b]["signals"].mean(axis=0) for b in eligible_fit]).std(axis=0, ddof=1)
    config = frozen_config()
    cards = CARD_ORDER if include_held else CARD_ORDER[:2]
    rows, values = [], []
    fit_hash = hashlib.sha256(_json_bytes(eligible_fit)).hexdigest()[:12]
    for card_id in cards:
        spec = config["scenarios"][card_id]
        for severity in spec["severities"]:
            for burst in source_ids:
                if burst not in parents:
                    continue
                parent = parents[burst]
                for sign in spec["signs"]:
                    for onset in spec["onsets"]:
                        generated = _transform(parent["signals"], card_id, severity, sign, onset, scales)
                        row = {"case_id": f"prefix_v1.control-{fit_hash}.{card_id}.{parent['parent_id']}.s{_severity_tag(severity)}.sign{sign}.o{onset}",
                               "parent_id": parent["parent_id"], "parent_burst": burst, "raw_split": parent["raw_split"],
                               "role": "control_fit" if burst in fit_ids else "control_evaluation", "card_id": card_id,
                               "severity_card_id": f"{card_id}.v1.s{_severity_tag(severity)}", "card_version": 1,
                               "family": spec["family"], "severity": severity, "sign": sign, "onset": onset,
                               "seed": SEED, "original_label": 0, "scenario_label": spec["generated_label"],
                               "generated_label": spec["generated_label"], "training_eligible": spec["training_eligible"],
                               "use_mode": spec["use_mode"], "quality_flag": spec.get("quality_flag", "none"),
                               "parent_n_samples": parent["parent_n_samples"], "saved_n_samples": 4}
                        row.update(_visible_fields(generated, parent["signals"], spec["generated_label"] == 1))
                        rows.append(row)
                        values.append(generated)
    params = {"injection_scales": {ch: float(s) for ch, s in zip(SIGNALS, scales)},
              "parameter_fit_parent_ids": [_parent_id(b) for b in eligible_fit],
              "excluded_fit_parent_ids": [_parent_id(b) for b in fit_ids if b not in parents],
              "excluded_source_parent_ids": [_parent_id(b) for b in source_ids if b not in parents],
              "source_parent_ids": [_parent_id(b) for b in source_ids if b in parents],
              "all_exclusions": excluded.to_dict("records"), "scale_ddof": 1}
    return pd.DataFrame(rows), np.stack(values), params


def _input_hashes(review_path: Path) -> dict:
    paths = [NORMAL_RAW, SPLIT_MANIFEST, CARD_FILE, SCOPE_FILE, Path(__file__),
             ROOT / "src" / "kamp" / "data_audit.py", ROOT / "src" / "kamp" / "features.py", review_path]
    return {_relative(p): _sha256(p) for p in paths}


def build(output_dir: Path = OUTPUT_DIR, *, review_reference: str | Path) -> dict:
    """BUILD approved v1 cards, with an explicit independent design-review path.

    Merely providing a path does not confer approval: the invoking lead owns
    verifying that its blockers were resolved. This function records that exact
    review and the user's authorization rather than claiming team acceptance.
    """
    output_dir = Path(output_dir)
    review_path = Path(review_reference)
    if not review_path.is_absolute():
        review_path = ROOT / review_path
    if not review_path.is_file():
        raise ValueError("BUILD requires an existing independent design-review reference")
    config = frozen_config()
    config_hash = hashlib.sha256(_json_bytes(config)).hexdigest()
    output_dir.mkdir(parents=True, exist_ok=True)
    # Freeze machine rules before reading fitting parents or generating children.
    _write_json(output_dir / "config.json", config)
    parents, exclusions = _normal_parents()
    fit_ids = [b for b, p in parents.items() if p["role"] == "train"]
    parent_means = np.stack([parents[b]["signals"].mean(axis=0) for b in fit_ids])
    scales = parent_means.std(axis=0, ddof=1)
    if len(fit_ids) < 2 or not np.isfinite(scales).all() or (scales <= 0).any():
        raise AssertionError("training-only injection scales must be finite and positive")

    all_metadata, output_hashes, generation_runs = [], {}, []
    dataset_id = f"prefix_v1-{config_hash[:12]}"
    for role in ROLE_BOUNDS:
        rows, signals, timestamps = [], [], []
        role_parents = [(b, p) for b, p in parents.items() if p["role"] == role]
        for card_id in CARD_ORDER:
            spec = config["scenarios"][card_id]
            if role in spec.get("excluded_roles", []):
                continue
            for severity in spec["severities"]:
                run_id = f"{card_id}.v1.s{_severity_tag(severity)}.{role}"
                generation_runs.append({"generation_run_id": run_id, "card_id": card_id,
                                        "severity": severity, "role": role,
                                        "unique_parent_count": len(role_parents),
                                        "child_count": len(role_parents) * len(spec["signs"]) * len(spec["onsets"])})
                for burst, parent in role_parents:
                    for sign in spec["signs"]:
                        for onset in spec["onsets"]:
                            generated = _transform(parent["signals"], card_id, severity, sign, onset, scales)
                            sign_tag = {1: "plus", -1: "minus", 0: "none"}[sign]
                            case_id = f"{dataset_id}.{card_id}.normal.{parent['parent_id']}.s{_severity_tag(severity)}.{sign_tag}.o{onset}"
                            row = {"case_id": case_id, "parent_id": parent["parent_id"],
                                   "parent_burst": burst, "donor_ids": "[]", "source_recording": "normal",
                                   "raw_split": parent["raw_split"], "role": role, "card_id": card_id,
                                   "card_version": 1, "severity_card_id": f"{card_id}.v1.s{_severity_tag(severity)}",
                                   "family": spec["family"], "severity": severity,
                                   "sign": sign, "seed": SEED, "onset": onset,
                                   "virtual_endpoint": 4, "generation_run_id": run_id,
                                   "lane": spec["lane"], "evidence_class": spec["evidence_class"],
                                   "control_role": spec["control_role"], "use_mode": spec["use_mode"],
                                   "training_eligible": spec["training_eligible"],
                                   "original_label": 0, "original_equipment_state": 0,
                                   "generated_label": spec["generated_label"],
                                   "scenario_label": spec["generated_label"],
                                   "quality_flag": spec.get("quality_flag", "none"),
                                   "parent_n_samples": parent["parent_n_samples"], "saved_n_samples": 4,
                                   "config_sha256": config_hash,
                                   "case_signal_sha256": hashlib.sha256(generated.astype("<f8").tobytes()).hexdigest(),
                                   "case_timestamp_sha256": hashlib.sha256(parent["timestamps_ns"].astype("<i8").tobytes()).hexdigest(),
                                   "payload_row": len(rows)}
                            row.update(_visible_fields(generated, parent["signals"], spec["generated_label"] == 1))
                            rows.append(row)
                            signals.append(generated)
                            timestamps.append(parent["timestamps_ns"])
        payload_path = output_dir / f"{role}_prefixes.npz"
        _write_npz(payload_path, signals=np.stack(signals).astype("<f8"),
                   timestamps_ns=np.stack(timestamps).astype("<i8"))
        payload_hash = _sha256(payload_path)
        metadata = pd.DataFrame(rows)
        metadata["generated_file"] = payload_path.name
        metadata["generated_file_sha256"] = payload_hash
        metadata.to_csv(output_dir / f"{role}_metadata.csv", index=False, float_format="%.17g", lineterminator="\n")
        output_hashes[payload_path.name] = payload_hash
        output_hashes[f"{role}_metadata.csv"] = _sha256(output_dir / f"{role}_metadata.csv")
        all_metadata.append(metadata)

    metadata = pd.concat(all_metadata, ignore_index=True)
    if not metadata["case_id"].is_unique:
        raise AssertionError("case IDs must be globally unique within the complete dataset")
    counts = metadata.groupby(["source_recording", "raw_split", "role", "card_id", "family", "severity", "onset"],
                              sort=True, dropna=False).agg(child_count=("case_id", "size"),
                                                          unique_parent_count=("parent_id", "nunique")).reset_index()
    counts.to_csv(output_dir / "counts.csv", index=False, float_format="%.17g", lineterminator="\n")
    exclusions.to_csv(output_dir / "excluded_parents.csv", index=False, lineterminator="\n")
    for name in ("config.json", "counts.csv", "excluded_parents.csv"):
        output_hashes[name] = _sha256(output_dir / name)
    role_inventory = {}
    for role, (lo, hi) in ROLE_BOUNDS.items():
        excluded = exclusions.loc[exclusions["role"].eq(role), "parent_id"].tolist()
        ids = [p["parent_id"] for p in parents.values() if p["role"] == role]
        role_inventory[role] = {"planned_parent_count": hi - lo + 1, "eligible_parent_count": len(ids),
                                "eligible_parent_ids": ids, "excluded_short_parent_count": len(excluded),
                                "excluded_short_parent_ids": excluded,
                                "generated_child_count": int(metadata["role"].eq(role).sum())}
    manifest = {
        "dataset_id": dataset_id, "generator_version": GENERATOR_VERSION,
        "config_sha256": config_hash, "card_version": 1, "card_ids": list(CARD_ORDER),
        "card_sha256": config["card_sha256"], "scenarios": config["scenarios"],
        "approval_status": "user-authorized scope; lead cleared independent design blockers before BUILD",
        "gate_decision_reference": _relative(SCOPE_FILE),
        "independent_design_review_reference": _relative(review_path),
        "independent_audit_status": "PENDING_CRITIC; self checks do not approve model use",
        "input_sha256": _input_hashes(review_path), "output_sha256": output_hashes,
        "parameter_fit_parent_ids": [_parent_id(b) for b in fit_ids],
        "injection_scales": {ch: float(s) for ch, s in zip(SIGNALS, scales)},
        "scale_ddof": 1, "scale_fit_unique_parent_count": len(fit_ids),
        "source_parent_ids_by_role": {r: item["eligible_parent_ids"] for r, item in role_inventory.items()},
        "donor_parent_ids_by_role": {r: [] for r in ROLE_BOUNDS}, "role_inventory": role_inventory,
        "generation_runs": generation_runs,
        "per_severity_cards": [{"severity_card_id": f"{cid}.v1.s{_severity_tag(s)}", "card_id": cid,
                                "card_version": 1, "severity": s, "formula": config["scenarios"][cid]["formula"]}
                               for cid in CARD_ORDER for s in config["scenarios"][cid]["severities"]],
        "model_input_whitelist": list(FEATURE_COLS), "tensor_channel_order": list(SIGNALS),
        "signal_tensor_shape_per_case": [4, 3], "timestamp_payload_key": "timestamps_ns",
        "default_loader_roles": list(DEFAULT_READ_ROLES), "locked_access": "explicit role='locked' only",
        "original_label_meaning": "unchanged parent Equipment_state=0",
        "generated_label_meaning": "hypothetical-degradation scenario label; P03 equipment label remains 0",
        "prefix_visible_rule": "scenario_label==1 and any finalized generated-parent signal delta in samples 1..prefix_n",
        "quantization_erased_children": int(metadata["injection_erased"].sum()),
        "severity_levels": list(SEVERITIES), "prefix_grid": list(PREFIX_GRID), "seeds": [SEED],
        "audit_checks": ["input hashes", "train-only scales", "role isolation", "exact formula after canonicalization",
                         "unchanged channels", "pre-onset equality", "onset3 prefix2 equality", "timestamps",
                         "labels", "finite arrays", "card coverage", "case uniqueness", "deterministic rerun"],
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "limitations": ["first four samples only; original full parent length is metadata",
                        "excluded synthetic short parents do not authorize excluding them from real scoring",
                        "current shifts can also reflect acquisition differences",
                        "no invented perturbation is a validated physical fault",
                        "construction audit may read locked payloads without model scoring or selection"],
    }
    _write_json(output_dir / "scenario_manifest.json", manifest)
    (output_dir / "scenario_manifest.sha256").write_text(_sha256(output_dir / "scenario_manifest.json") + "\n")
    return manifest


def _selected_roles(role: str | None) -> tuple[str, ...]:
    if role is None:
        return DEFAULT_READ_ROLES
    if role not in ROLE_BOUNDS:
        raise ValueError(f"role must be one of {tuple(ROLE_BOUNDS)}, or None (locked omitted)")
    return (role,)


def _read_role(role: str, output_dir: Path) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    manifest = json.loads((output_dir / "scenario_manifest.json").read_text())
    expected_manifest_hash = (output_dir / "scenario_manifest.sha256").read_text().strip()
    if _sha256(output_dir / "scenario_manifest.json") != expected_manifest_hash:
        raise AssertionError("scenario manifest hash mismatch")
    names = (f"{role}_metadata.csv", f"{role}_prefixes.npz")
    for name in names:
        if _sha256(output_dir / name) != manifest["output_sha256"][name]:
            raise AssertionError(f"generated output hash mismatch: {name}")
    metadata = pd.read_csv(output_dir / names[0])
    with np.load(output_dir / names[1], allow_pickle=False) as payload:
        if set(payload.files) != {"signals", "timestamps_ns"}:
            raise AssertionError("payload must contain only signals and separate timestamps")
        signals = payload["signals"].copy()
        timestamps = payload["timestamps_ns"].copy()
    if signals.shape != (len(metadata), 4, 3) or timestamps.shape != (len(metadata), 4):
        raise AssertionError("payload and metadata disagree")
    if not metadata["role"].eq(role).all() or not np.array_equal(metadata["payload_row"], np.arange(len(metadata))):
        raise AssertionError("role metadata or row order is inconsistent")
    if role == "train" and metadata["card_id"].isin(["SC-P03", "SC-P04"]).any():
        raise AssertionError("P03/P04 must never enter training")
    return metadata, signals, timestamps


def load_cases(role: str | None = None, output_dir: Path = OUTPUT_DIR) -> tuple[pd.DataFrame, np.ndarray]:
    """Return separate metadata and canonical (N,4,3) signals; omit locked by default.

    Only causal v_n features computed from ``signals[:, :n, :]`` may be model
    inputs. Visible positive labels are ``metadata.prefix_visible_n2/n3/n4``.
    Parent ID, full parent length, timestamps and scenario fields are bookkeeping.
    """
    loaded = [_read_role(r, Path(output_dir)) for r in _selected_roles(role)]
    return pd.concat([item[0] for item in loaded], ignore_index=True), np.concatenate([item[1] for item in loaded])


def load_timestamps(role: str | None = None, output_dir: Path = OUTPUT_DIR) -> np.ndarray:
    """Retained ns timestamps in the identical order as load_cases; never an input."""
    return np.concatenate([_read_role(r, Path(output_dir))[2] for r in _selected_roles(role)])


def audit(output_dir: Path = OUTPUT_DIR, *, deterministic_rerun: bool = True) -> dict:
    """Recompute construction invariants; locked is read only for formula checks.

    An independent critic must rerun/review these checks before model use. Claim
    validity, utility and simple offset-cue dominance require separate evaluation.
    """
    output_dir = Path(output_dir)
    manifest = json.loads((output_dir / "scenario_manifest.json").read_text())
    config = json.loads((output_dir / "config.json").read_text())
    if hashlib.sha256(_json_bytes(config)).hexdigest() != manifest["config_sha256"]:
        raise AssertionError("configuration hash mismatch")
    if config != frozen_config():
        raise AssertionError("saved configuration differs from current predeclared cards")
    for name, expected in manifest["input_sha256"].items():
        path = Path(name)
        if not path.is_absolute():
            path = ROOT / path
        if _sha256(path) != expected:
            raise AssertionError(f"input hash mismatch: {name}")
    parents, exclusions = _normal_parents()
    fit_ids = [b for b, p in parents.items() if p["role"] == "train"]
    fitted = np.stack([parents[b]["signals"].mean(axis=0) for b in fit_ids]).std(axis=0, ddof=1)
    scales = np.array([manifest["injection_scales"][ch] for ch in SIGNALS])
    if not np.array_equal(fitted, scales) or manifest["parameter_fit_parent_ids"] != [_parent_id(b) for b in fit_ids]:
        raise AssertionError("scale fit must match eligible training parents exactly")
    checks, all_metadata = [], []
    for role in ROLE_BOUNDS:
        metadata, signals, timestamps = _read_role(role, output_dir)
        all_metadata.append(metadata)
        if not np.isfinite(signals).all():
            raise AssertionError(f"nonfinite generated values in {role}")
        for i, row in enumerate(metadata.to_dict("records")):
            parent = parents[int(row["parent_burst"])]
            card_id = row["card_id"]
            spec = config["scenarios"][card_id]
            expected = _transform(parent["signals"], card_id, float(row["severity"]),
                                  int(row["sign"]), int(row["onset"]), scales)
            actual = signals[i]
            if not np.array_equal(actual, expected) or not np.array_equal(actual, _canonical_array(actual)):
                raise AssertionError(f"exact canonical formula/idempotence failed: {row['case_id']}")
            if parent["role"] != role or parent["parent_id"] != row["parent_id"] or parent["raw_split"] != row["raw_split"]:
                raise AssertionError("source parent role/split isolation failed")
            if not np.array_equal(timestamps[i], parent["timestamps_ns"]):
                raise AssertionError("parent timestamps were changed")
            if int(row["saved_n_samples"]) != 4 or int(row["parent_n_samples"]) != parent["parent_n_samples"]:
                raise AssertionError("saved prefix or original parent length changed")
            if int(row["original_label"]) != 0 or int(row["generated_label"]) != spec["generated_label"] or int(row["scenario_label"]) != spec["generated_label"]:
                raise AssertionError("original/generated labels were conflated")
            if card_id != "SC-P03":
                c = int(spec["channel_index"])
                other_channels = [j for j in range(3) if j != c]
                if not np.array_equal(actual[:, other_channels], parent["signals"][:, other_channels]):
                    raise AssertionError("unchanged control channel modified")
                if not np.array_equal(actual[:int(row["onset"]) - 1], parent["signals"][:int(row["onset"]) - 1]):
                    raise AssertionError("pre-onset signals changed")
                if int(row["onset"]) == 3 and not np.array_equal(actual[:2], parent["signals"][:2]):
                    raise AssertionError("onset3 prefix2 must be bit-identical to normal parent")
                modified = np.zeros((4, 3), dtype=bool)
                if card_id == "SC-P04":
                    modified[2, 0] = True
                    if not np.array_equal(actual[~modified], parent["signals"][~modified]):
                        raise AssertionError("P04 must modify sample3 AI0 only")
                else:
                    modified[int(row["onset"]) - 1:, c] = True
                delta = actual[modified] - parent["signals"][modified]
                nominal = int(row["sign"]) * float(row["severity"]) * scales[c]
                tolerance = (CURRENT_QUANTUM / 2 if c == 2 else 0.00005) + 1e-12
                if np.max(np.abs(delta - nominal)) > tolerance:
                    raise AssertionError("requested signed shift exceeds canonical snapping tolerance")
            elif np.array_equal(actual, parent["signals"]) or row["quality_flag"] != "calibration_gain_corruption":
                raise AssertionError("P03 corruption absent or quality label missing")
            for n in PREFIX_GRID:
                expected_visible = spec["generated_label"] == 1 and bool(np.any(actual[:n] != parent["signals"][:n]))
                if bool(row[f"prefix_visible_n{n}"]) != expected_visible:
                    raise AssertionError("prefix visibility is inconsistent with first-modified onset")
        parent_ids = set(metadata["parent_id"])
        inventory = manifest["role_inventory"][role]
        if parent_ids != set(inventory["eligible_parent_ids"]) or len(metadata) != inventory["generated_child_count"]:
            raise AssertionError("role coverage/count mismatch")
        excluded_ids = exclusions.loc[exclusions["role"].eq(role), "parent_id"].tolist()
        if excluded_ids != inventory["excluded_short_parent_ids"]:
            raise AssertionError("excluded-short parent list mismatch")
        for card_id in CARD_ORDER:
            spec = config["scenarios"][card_id]
            selected = metadata.loc[metadata["card_id"].eq(card_id)]
            expected_children = 0 if role in spec.get("excluded_roles", []) else len(parent_ids) * len(spec["severities"]) * len(spec["signs"]) * len(spec["onsets"])
            if len(selected) != expected_children:
                raise AssertionError(f"card coverage mismatch: {role}/{card_id}")
            if expected_children:
                for severity in spec["severities"]:
                    for onset in spec["onsets"]:
                        cell = selected.loc[selected["severity"].eq(severity) & selected["onset"].eq(onset)]
                        if cell["parent_id"].nunique() != len(parent_ids) or len(cell) != len(parent_ids) * len(spec["signs"]):
                            raise AssertionError("severity/onset cell denominator mismatch")
        checks.append({"role": role, "child_count": len(metadata), "unique_parent_count": len(parent_ids),
                       "finite_signals": True, "canonical_idempotence": True, "exact_formula": True,
                       "control_channels_exact": True, "pre_onset_exact": True,
                       "onset3_prefix2_exact": True, "timestamps_exact": True,
                       "original_labels_separate": True, "coverage_complete": True,
                       "excluded_short_parent_count": len(excluded_ids)})
    complete = pd.concat(all_metadata, ignore_index=True)
    if not complete["case_id"].is_unique or complete.groupby("parent_id")["role"].nunique().max() != 1:
        raise AssertionError("case ID uniqueness or sibling-role isolation failed")
    safe_metadata, safe_signals = load_cases(output_dir=output_dir)
    if safe_metadata["role"].eq("locked").any() or len(safe_signals) != len(safe_metadata):
        raise AssertionError("default loader exposed locked cases")
    tracked = list(manifest["output_sha256"]) + ["scenario_manifest.json", "scenario_manifest.sha256"]
    original_hashes = {name: _sha256(output_dir / name) for name in tracked}
    rerun = None
    if deterministic_rerun:
        with tempfile.TemporaryDirectory(prefix="kamp-prefix-audit-") as tmp:
            build(Path(tmp), review_reference=manifest["independent_design_review_reference"])
            rerun_hashes = {name: _sha256(Path(tmp) / name) for name in tracked}
            differences = [name for name in tracked if original_hashes[name] != rerun_hashes[name]]
            if differences:
                raise AssertionError(f"deterministic rerun hash mismatch: {differences}")
            rerun = {"files_compared": len(tracked), "identical_files": len(tracked),
                     "sha256": original_hashes, "passed": True}
    pd.DataFrame(checks).to_csv(output_dir / "construction_checks.csv", index=False, lineterminator="\n")
    report = {"construction_passed": True, "child_count": len(complete),
              "unique_parent_count": complete["parent_id"].nunique(), "role_checks": checks,
              "parameter_fit_unique_parent_count": len(fit_ids),
              "train_only_scale_fit_exact": True, "case_ids_unique": True,
              "siblings_role_isolated": True, "default_loader_excludes_locked": True,
              "input_tensor_excludes_metadata_and_timestamps": True,
              "deterministic_rerun": rerun,
              "independent_critic_status": "PENDING; these are generator construction checks",
              "claim_validity": "not established by construction; no physical or field claim"}
    _write_json(output_dir / "construction_report.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="generate after lead clears reviewed design blockers")
    parser.add_argument("--audit", action="store_true", help="run construction checks and independent-directory rerun")
    parser.add_argument("--review-reference", help="required with --build; independent design review path")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    if not args.build and not args.audit:
        parser.error("choose --build and/or --audit explicitly; importing never generates")
    if args.build:
        if not args.review_reference:
            parser.error("--build requires --review-reference after its blockers are resolved")
        result = build(args.output_dir, review_reference=args.review_reference)
        summaries = {r: {k: v for k, v in item.items() if not k.endswith("_ids")}
                     for r, item in result["role_inventory"].items()}
        print(json.dumps({"generator_version": result["generator_version"], "role_inventory": summaries}, indent=2))
    if args.audit:
        result = audit(args.output_dir)
        print(json.dumps({k: result[k] for k in ("construction_passed", "child_count", "unique_parent_count", "deterministic_rerun")}, indent=2))


if __name__ == "__main__":
    main()
