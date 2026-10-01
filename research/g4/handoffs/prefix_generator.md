# SC-P v1 generator handoff — 2026-10-01

Mode: **BUILD complete; construction checks passed; independent critic audit pending.** No model was trained or scored by this producer. The bounded execution scope and v1.2 independent design disposition authorized construction after the pre-BUILD corrections; they do not establish a physical or field claim.

Producer: synthetic-data-engineer role with kamp-synthetic-data skill and generator contract. Code: `src/kamp/synth/prefix_scenarios.py`; import has no side effects. Inputs are immutable normal CSV, frozen G1 split manifest, SC-P_v1 card, execution scope, and the resolved independent design-review record. The abnormal CSV is not opened. The manifest records their exact SHA-256 hashes plus generator/canonicalizer/feature-source hashes.

Executed command:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m kamp.synth.prefix_scenarios \
  --build --review-reference research/reviews/G4_P_v1_design_review.md --audit
```

The complete machine rules were written and hashed in `data/generated/prefix_v1/config.json` before parameters were fitted or children generated. Training-only scales are sample SDs of eligible parents' canonical prefix-4 channel means, ddof=1; normal source parents are 0–219 exclusively. Each injection is finalized by the original `kamp.data_audit.canonicalize()` function. Severity-specific card IDs and generation-run IDs are explicit. P03 and P04 have no training-role children. P03 remains equipment label0, measurement corruption, stress-only; P04 is held-family sensitivity only.

| Role | All source parents | Eligible >=4 | Short excluded | Children |
|---|---:|---:|---:|---:|
| train 0–219 | 220 | 211 | 9 | 6,752 |
| dev 220–351 | 132 | 123 | 9 | 5,043 |
| budget 352–411 | 60 | 57 | 3 | 2,337 |
| locked 412–471 | 60 | 59 | 1 | 2,419 |
| total | 472 | 450 | 22 | 16,551 |

The synthetic estimand conditions on parent length >=4. `excluded_parents.csv` names all 22 parents by role; `counts.csv` retains family, severity, onset and unique-parent/child denominators. These exclusions must not be applied to real scoring or normal-budget threshold fitting: all original parents remain exposed, and undefined prefixes follow the frozen sequential-policy abstention rule.

API for the model producer:

```python
from kamp.synth.prefix_scenarios import (
    load_cases, load_timestamps, case_features, generate_for_parents,
)
metadata, samples = load_cases(role="dev")  # samples: (N, 4, 3)
X_n = case_features(samples, prefix_n=2)    # (N, 15), original FEATURE_COLS order
timestamps_ns = load_timestamps(role="dev")  # (N, 4), separate bookkeeping
```

`load_cases(role=None)` concatenates train/dev/budget only. Locked access requires explicit `role="locked"`; its payload is never loaded by the default API. Metadata includes `case_id`, `parent_id` (Nxxx), integer `parent_burst`, raw split, role, umbrella `card_id` (SC-P01/P02/P03/P04), `severity_card_id`, family, severity, sign, onset, original/generated/scenario labels, use mode, training eligibility, quality flag, saved/original lengths, config/payload/per-case hashes, and payload row order. None is a model feature. Signal-only NPZ arrays are float64; timestamps are a separate int64 ns array. Only the first four samples are saved; the original full burst length remains metadata.

Visibility comes from actual exact generated-minus-parent equality after canonicalization. `prefix_visible_n2/n3/n4` are positive-and-changed flags; `prefix_changed_n2/n3/n4` also describe P03. `actual_delta_max_abs` records realized change and `injection_erased` counts any fully snapped-away positive. The completed dataset has zero erased children. Onset3 P01/P02 prefixes are bit-identical to parents at n2. Scenario labels remain 1 at absent prefixes; alarms there are premature/absent-prefix alarms, not label0 false positives.

Chronological controls use:

```python
metadata, samples, params = generate_for_parents(
    fit_ids=range(0, 132), source_ids=range(0, 132), include_held=False,
)
```

This helper is restricted to explicit normal integer burst IDs 0–351 and returns P01/P02 by default. It refits generator scales on its own eligible fit IDs and returns fitted/excluded IDs and scales in `params`; it never reuses the primary 0–219 scale. `include_held=True` additionally supplies P03/P04 with `training_eligible=False` for evaluation. It writes nothing and rejects locked/report source IDs. Root owns matching actual-normal fit IDs at each prefix and preserving all undefined real/control cases.

Construction checks are recorded in `construction_checks.csv` and `construction_report.json`: train-only fitted scales; role/sibling separation; exact specified transformations after snapping; canonical idempotence; unchanged channels; pre-onset equality; onset3 prefix2 equality; timestamps and saved/original lengths; label separation; finite values; complete severity/onset coverage; unique case IDs; safe default locked omission. An independent-directory rerun matched **13/13** core output-file SHA-256 hashes, including the machine manifest and fixed-timestamp deterministic NPZ containers.

Additional executed API checks compared `case_features` against the original `_prefix_stats` on the first 128 training children at each n=2/3/4: exact equality (maximum absolute error 0 at all three prefixes). Replacing every later sample by a very large value left each prefix's features exactly unchanged. Own-fit chronological generation returned 4,128 forward positives from 129 eligible fit parents and 3,936 reverse positives from 123 eligible fit parents; fit IDs/scales differed as required, and a locked source ID was rejected. These checks exercised only training/control sources; no locked model scores were computed.

Critic must independently recompute the invariants before model use. A successful construction audit cannot validate physical degradation, remove acquisition/date confounding, or prove the perturbations are distinguishable. Constant offsets provide simple statistical cues by design; their utility and cue dominance belong to the approved model comparison. The locked construction payload may be checked for formula fidelity without being scored for model selection.
