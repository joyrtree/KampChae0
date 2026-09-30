#!/usr/bin/env python3
"""Validate aligned binary decisions and report per-cell paired error diagnostics.
Not a threshold, calibration, approval, or physical-fault validator.
"""
import argparse
import csv
import itertools
from collections import defaultdict
from pathlib import Path

CELL = ("evidence", "family", "severity", "role", "prefix", "budget", "policy", "label")
IDENTITY = ("parent_id", "case_id") + CELL[:-1]
REQUIRED = ("detector",) + IDENTITY + ("label", "alarm")

def analyze(path, role):
    detectors = defaultdict(dict)
    case_meta = {}
    parent_roles = {}
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = set(REQUIRED) - set(reader.fieldnames or [])
        if missing:
            raise ValueError("missing columns: " + ", ".join(sorted(missing)))
        for row in reader:
            if any(not row.get(k, "").strip() for k in REQUIRED):
                raise ValueError("empty required value")
            if row["role"] not in {"training", "development", "locked", "retrospective"}:
                raise ValueError("unknown evidence role")
            if row["label"] not in {"0", "1"} or row["alarm"] not in {"0", "1"}:
                raise ValueError("label/alarm must be 0 or 1; encode abstention per approved card")
            parent = row["parent_id"]
            if parent in parent_roles and parent_roles[parent] != row["role"]:
                raise ValueError("parent occurs in multiple roles: " + parent)
            parent_roles[parent] = row["role"]
            stable = tuple(row[k] for k in ("parent_id", "evidence", "family", "severity", "role", "label"))
            case = row["case_id"]
            if case in case_meta and case_meta[case] != stable:
                raise ValueError("case metadata or label mismatch: " + case)
            case_meta[case] = stable
            if row["role"] != role:
                continue
            key = tuple(row[k] for k in IDENTITY)
            target = detectors[row["detector"]]
            if key in target:
                raise ValueError("duplicate detector/case/policy row")
            target[key] = row
    if len(detectors) < 2:
        raise ValueError("need at least two detectors in the requested role")
    names = sorted(detectors)
    expected = set(detectors[names[0]])
    if any(set(detectors[n]) != expected for n in names[1:]):
        raise ValueError("detectors have different case/prefix/budget/policy coverage; no intersection allowed")
    output = []
    for left, right in itertools.combinations(names, 2):
        groups = defaultdict(list)
        for key in sorted(expected):
            a, b = detectors[left][key], detectors[right][key]
            groups[tuple(a[k] for k in CELL)].append((a, b))
        for cell, rows in sorted(groups.items()):
            counts = [0, 0, 0, 0]
            parents = defaultdict(lambda: [0, 0, 0, 0, 0])
            for a, b in rows:
                wrong_a = a["alarm"] != a["label"]
                wrong_b = b["alarm"] != b["label"]
                index = 0 if wrong_a and wrong_b else 1 if wrong_a else 2 if wrong_b else 3
                counts[index] += 1
                parents[a["parent_id"]][index] += 1
                parents[a["parent_id"]][4] += 1
            rates = [sum(v[i] / v[4] for v in parents.values()) / len(parents) for i in range(4)]
            output.append(dict(zip(CELL, cell), left=left, right=right,
                children=len(rows), unique_parents=len(parents),
                both_wrong=counts[0], left_only_wrong=counts[1],
                right_only_wrong=counts[2], neither_wrong=counts[3],
                parent_mean_both_wrong=rates[0], parent_mean_left_only_wrong=rates[1],
                parent_mean_right_only_wrong=rates[2], parent_mean_neither_wrong=rates[3],
                parent_mean_left_error=rates[0]+rates[1],
                parent_mean_right_error=rates[0]+rates[2],
                diagnostic_oracle_error=rates[0]))
    return output

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--role", choices=("development", "locked", "retrospective"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        rows = analyze(args.predictions, args.role)
    except ValueError as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} paired cells to {args.out}")

if __name__ == "__main__":
    main()
