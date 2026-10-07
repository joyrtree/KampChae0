# 역할: 2.7절 합성 이상(주입 변화) 데이터 생성
"""SC-P01..P04 v1 synthetic prefixes, re-coded from preregistration/injected_change_scenarios_card.md.

Deterministic transformations of canonical normal parents (first four samples);
the abnormal recording is never read. Injection scales are the sample std
(ddof=1) of eligible fit-parent prefix-4 channel means. Every generated array is
re-canonicalized with the G3 canonicalizer. Visibility (any finalized signal
change in samples 1..n of a labelled positive) is training/audit metadata only.
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from kamp.data_audit import CURRENT_QUANTUM, ROOT, SIGNALS, canonicalize
from kamp.features import load_canonical_bursts
from kamp.synthetic_nn_train.common import NS, write_json

DATA_OUT = ROOT / "data" / "generated" / "synthetic_prefixes"
SPLIT_MANIFEST = ROOT / "data" / "processed" / "burst_split_manifest.csv"
ROLE_BOUNDS = {"training": (0, 219), "development": (220, 351), "budget": (352, 411), "locked": (412, 471)}
SEVERITIES = (0.25, 0.5, 1.0, 2.0)
CARDS = {
    "SC-P01": dict(family="AI2_constant_shift", channel=2, severities=SEVERITIES, signs=(-1, 1), onsets=(1, 3),
                   label=1, training=True, lane="Track B", evidence="hypothetical degradation",
                   control_role="target", quality_flag="none", excluded=()),
    "SC-P02": dict(family="AI1_constant_shift", channel=1, severities=SEVERITIES, signs=(-1, 1), onsets=(1, 3),
                   label=1, training=True, lane="Track B", evidence="hypothetical degradation",
                   control_role="counter", quality_flag="none", excluded=()),
    "SC-P03": dict(family="all_channel_gain", channel=None, severities=(0.02,), signs=(0,), onsets=(1,),
                   label=0, training=False, lane="Track A", evidence="measurement corruption",
                   control_role="assumed-normal", quality_flag="calibration_gain_corruption",
                   excluded=("training",)),
    "SC-P04": dict(family="AI0_localized_sample3_shift", channel=0, severities=SEVERITIES, signs=(-1, 1),
                   onsets=(3,), label=1, training=False, lane="Track B", evidence="hypothetical degradation",
                   control_role="structural_counter", quality_flag="none", excluded=("training",)),
}
TRAINING_CARDS = ("SC-P01", "SC-P02")


def role_of(burst: int) -> str | None:
    for role, (lo, hi) in ROLE_BOUNDS.items():
        if lo <= burst <= hi:
            return role
    return None


def normal_parents(bursts=None) -> tuple[dict, pd.DataFrame]:
    """Canonical normal prefixes of parents 0..471 (or a subset); short ones excluded."""
    manifest = pd.read_csv(SPLIT_MANIFEST)
    manifest = manifest[manifest.recording.eq("normal")].set_index("burst")
    parents, excluded = {}, []
    for burst, g in load_canonical_bursts("normal").groupby("burst", sort=True):
        burst = int(burst)
        role = role_of(burst)
        if role is None or (bursts is not None and burst not in bursts):
            continue
        row = manifest.loc[burst]
        expected_split = "train" if role in ("training", "development") else "val"
        if row.split != expected_split or int(row.label) != 0 or int(row.n_samples) != len(g):
            raise AssertionError(f"parent {burst} disagrees with the frozen split manifest")
        if not g.Equipment_state.eq(0).all():
            raise AssertionError("scenario parents must be original normal bursts")
        info = dict(parent_id=f"N{burst:03d}", raw_split=expected_split, role=role, parent_n_samples=len(g))
        if len(g) < 4:
            excluded.append(dict(parent_burst=burst, **info, reason="parent shorter than 4"))
            continue
        parents[burst] = dict(info, signals=g.iloc[:4][SIGNALS].to_numpy(np.float64))
    return parents, pd.DataFrame(excluded)


def injection_scales(parents: dict, fit_bursts) -> np.ndarray:
    eligible = [b for b in sorted(fit_bursts) if b in parents]
    if len(eligible) < 2:
        raise ValueError("need at least two eligible fit parents")
    return np.stack([parents[b]["signals"].mean(axis=0) for b in eligible]).std(axis=0, ddof=1)


def canonical(values: np.ndarray) -> np.ndarray:
    return canonicalize(pd.DataFrame(values, columns=SIGNALS))[SIGNALS].to_numpy(np.float64)


def transform(parent: np.ndarray, card: str, severity: float, sign: int, onset: int, scales) -> np.ndarray:
    x = parent.copy()
    if card in ("SC-P01", "SC-P02"):
        c = CARDS[card]["channel"]
        x[onset - 1:, c] += sign * severity * scales[c]
    elif card == "SC-P03":
        x *= 1.02
    elif card == "SC-P04":
        x[2, 0] += sign * severity * scales[0]
    else:
        raise ValueError(card)
    return canonical(x)


def tag(severity: float) -> str:
    return f"{severity:g}".replace(".", "p")


def generate(parents: dict, source_bursts, scales, cards, role: str, id_prefix: str, control=False):
    """Children in card > severity > parent > sign > onset order (the training sample order)."""
    rows, values = [], []
    for card in cards:
        spec = CARDS[card]
        for severity in spec["severities"]:
            for burst in sorted(source_bursts):
                if burst not in parents:
                    continue
                parent = parents[burst]
                for sign in spec["signs"]:
                    for onset in spec["onsets"]:
                        child = transform(parent["signals"], card, severity, sign, onset, scales)
                        if control:
                            case = f"{id_prefix}.{card}.{parent['parent_id']}.s{tag(severity)}.sign{sign}.o{onset}"
                        else:
                            word = {1: "plus", -1: "minus", 0: "none"}[sign]
                            case = f"{id_prefix}.{card}.normal.{parent['parent_id']}.s{tag(severity)}.{word}.o{onset}"
                        row = dict(case_id=case, parent_id=parent["parent_id"], parent_burst=burst,
                                   raw_split=parent["raw_split"], role=role, card_id=card, family=spec["family"],
                                   severity=severity, sign=sign, onset=onset, label=spec["label"],
                                   training_eligible=spec["training"], lane=spec["lane"],
                                   evidence=spec["evidence"], control_role=spec["control_role"],
                                   quality_flag=spec["quality_flag"], parent_n_samples=parent["parent_n_samples"])
                        positive = spec["label"] == 1
                        for n in NS:
                            changed = bool(np.any(child[:n] != parent["signals"][:n]))
                            row[f"prefix_changed_n{n}"] = changed
                            row[f"visible_n{n}"] = positive and changed
                        row["actual_delta_max_abs"] = float(np.abs(child - parent["signals"]).max())
                        row["injection_erased"] = positive and not row["prefix_changed_n4"]
                        rows.append(row)
                        values.append(child)
    return pd.DataFrame(rows), np.stack(values)


def control_cases(fit_bursts, source_bursts, include_held=False):
    """Chronological-control children with scales fit on that direction's own parents."""
    fit_bursts, source_bursts = sorted(set(fit_bursts)), sorted(set(source_bursts))
    parents, excluded = normal_parents(set(fit_bursts) | set(source_bursts))
    eligible = [b for b in fit_bursts if b in parents]
    scales = injection_scales(parents, eligible)
    fit_hash = hashlib.sha256((json.dumps(eligible, sort_keys=True, indent=2, allow_nan=False) + "\n")
                              .encode()).hexdigest()[:12]
    cards = tuple(CARDS) if include_held else TRAINING_CARDS
    meta, values = generate(parents, source_bursts, scales, cards, "development",
                            f"prefix_v1.control-{fit_hash}", control=True)
    params = {"injection_scales": dict(zip(SIGNALS, map(float, scales))),
              "parameter_fit_parent_ids": [f"N{b:03d}" for b in eligible],
              "source_parent_ids": [f"N{b:03d}" for b in source_bursts if b in parents],
              "excluded": excluded.to_dict("records")}
    return meta, values, params


def build_primary(out: Path = DATA_OUT) -> dict:
    """Primary dataset: all four roles, scales from eligible parents 0..219 only."""
    parents, excluded = normal_parents()
    train = [b for b, p in parents.items() if p["role"] == "training"]
    scales = injection_scales(parents, train)
    data = {}
    out.mkdir(parents=True, exist_ok=True)
    for role in ROLE_BOUNDS:
        bursts = [b for b, p in parents.items() if p["role"] == role]
        cards = tuple(c for c in CARDS if role not in CARDS[c]["excluded"])
        meta, values = generate(parents, bursts, scales, cards, role, "g4r")
        data[role] = (meta, values)
        meta.to_csv(out / f"{role}_metadata.csv", index=False, float_format="%.17g", lineterminator="\n")
        with zipfile.ZipFile(out / f"{role}_prefixes.npz", "w", zipfile.ZIP_DEFLATED) as z:
            buffer = io.BytesIO()
            np.save(buffer, values.astype("<f8"), allow_pickle=False)
            z.writestr(zipfile.ZipInfo("signals.npy", date_time=(1980, 1, 1, 0, 0, 0)), buffer.getvalue())
    excluded.to_csv(out / "excluded_parents.csv", index=False, lineterminator="\n")
    checks = audit(data, parents, scales)
    checks.to_csv(out / "construction_checks.csv", index=False, lineterminator="\n")
    write_json(out / "summary.json", {"injection_scales": dict(zip(SIGNALS, map(float, scales))),
                                      "scale_fit_parents": len(train),
                                      "children": {r: len(m) for r, (m, _) in data.items()},
                                      "excluded_short_parents": len(excluded),
                                      "construction_passed": bool(checks.passed.all())})
    return data


def load_role(role: str, out: Path = DATA_OUT):
    meta = pd.read_csv(out / f"{role}_metadata.csv")
    with np.load(out / f"{role}_prefixes.npz") as z:
        values = z["signals"].copy()
    if len(meta) != len(values):
        raise AssertionError("metadata/payload mismatch")
    return meta, values


def audit(data: dict, parents: dict, scales) -> pd.DataFrame:
    """Construction invariants per role: formula, untouched channels, onset, visibility, coverage."""
    rows = []
    for role, (meta, values) in data.items():
        ok = np.isfinite(values).all() and meta.case_id.is_unique
        for i, r in enumerate(meta.itertuples(index=False)):
            p = parents[r.parent_burst]["signals"]
            x = values[i]
            ok &= np.array_equal(x, transform(p, r.card_id, r.severity, r.sign, r.onset, scales))
            ok &= np.array_equal(x, canonical(x)) and parents[r.parent_burst]["role"] == role
            spec = CARDS[r.card_id]
            if spec["channel"] is not None:
                c = spec["channel"]
                others = [j for j in range(3) if j != c]
                ok &= np.array_equal(x[:, others], p[:, others])
                ok &= np.array_equal(x[:r.onset - 1], p[:r.onset - 1])
                rows_changed = [2] if r.card_id == "SC-P04" else list(range(r.onset - 1, 4))
                untouched = [t for t in range(4) if t not in rows_changed]
                ok &= np.array_equal(x[untouched, c], p[untouched, c])
                tol = (CURRENT_QUANTUM / 2 if c == 2 else 5e-5) + 1e-12
                ok &= np.abs(x[rows_changed, c] - p[rows_changed, c] - r.sign * r.severity * scales[c]).max() <= tol
            else:
                ok &= not np.array_equal(x, p)
            for n in NS:
                ok &= getattr(r, f"visible_n{n}") == (spec["label"] == 1 and bool(np.any(x[:n] != p[:n])))
        role_parents = {p["parent_id"] for p in parents.values() if p["role"] == role}
        for card, spec in CARDS.items():
            expected = 0 if role in spec["excluded"] else (len(role_parents) * len(spec["severities"])
                                                           * len(spec["signs"]) * len(spec["onsets"]))
            ok &= int(meta.card_id.eq(card).sum()) == expected
        ok &= set(meta.parent_id) == role_parents
        rows.append(dict(role=role, children=len(meta), unique_parents=meta.parent_id.nunique(), passed=bool(ok)))
    return pd.DataFrame(rows)
