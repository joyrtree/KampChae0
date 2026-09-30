---
name: kamp-synthetic-data
description: Procedure for KAMP synthetic scenarios — PLAN scenario cards (targeted + counter + assumed-normal) and, after team approval, BUILD deterministic generators with provenance, then hand to critic for AUDIT. Use only when rules/SYNTHETIC.md §S0 allows.
---

# KAMP Synthetic-Data Procedure

Requirements: `rules/SYNTHETIC.md` (S0–S9). Check §S0 and the current G4 release decision first. PLAN follows the failure map; BUILD needs named-card approval.

## PLAN
1. Read B's finalized real-data failure map, the competing-hypothesis diagnostic, and the proposed C. State why each scenario is needed; no card is evidence that C works.
2. Plan at least one model-independent Track A corruption or train-normal-supported operating-change card, and one Track B target plus counter and assumed-normal controls (§S0/§S4). Each card separately declares scenario lane, §S1 evidence class, control role, and stress-test/training eligibility.
3. Use `templates/SCENARIO_CARD.md` to predeclare source/donor splits, formula, unchanged channels, train-normal-derived severity levels, seed, onset and virtual endpoint, length filter, labels, input whitelist, kill criterion, claim limit, and CPU cost. Keep severity independent of prefix (§S8); fixed-severity first-alarm prefix is virtual timing only.
4. Hand named cards to the lead for the G4 gate. BUILD remains forbidden until the team approves the individual cards and use modes.

Candidate families from earlier work (question types, not fixed laws; strengths must be re-derived from train-normal data):

| Family | First construction | Required check |
|---|---|---|
| Normal amplitude variation | Scale current and/or vibration within train-normal inter-burst variability | Normality is an assumption; report false alarms with exposure |
| Apparent-frequency drift of sampled current | Shift a periodic template within a burst from a train-normal reference | It is an apparent sampled-signal change, not measured speed; check seams |
| Measurement damage | Missing mask, spike, noise, channel lag; fault label unchanged | Quality flag and abstention reported separately |
| Electrical hypothetical degradation | Disturb current periodic structure at a fixed severity after `t0`, RMS matched | Favors any current-periodicity module; must be paired with counter-tests |
| Vibration-only hypothetical degradation | Change AI0 or AI1 envelope/variance, current kept exactly | Verify current unchanged |
| Combined | Independent electrical + vibration changes | Report separately |

Severity grid (`rules/SYNTHETIC.md` §S8): each severity level `s` is its own scenario card and generation run — do not encode severity as a function of prefix index inside one burst (median burst length makes a within-burst ramp to the decision prefix meaningless). Report first-alarm rate as a severity × prefix grid, one denominator per cell. Write the §S8 kill criterion and the Track B claim-scope sentence on the card before running any severity level.

## BUILD (approved card IDs only)
1. Verify raw and split-manifest hashes.
2. Implement a deterministic generator in `src/kamp/synth/` for approved card IDs and use modes only, with version, formula, seed, severity, source/donor IDs, config.
3. Keep timestamps and burst boundaries; keep original and generated labels in separate fields; whitelist model features so scenario metadata cannot leak.
4. Write outputs and a per-variant provenance table to `data/generated/<scenario>/`; report counts by source/split/family/severity and excluded short bursts.
5. Rerun from config and confirm identical hashes.

## AUDIT (by critic)
Split isolation; no abnormal-recording-derived parameters; control channels exactly unchanged; timestamps and lengths; pre-onset equality; post-onset change; label correctness; deterministic rerun; any planted answer cue. An all-perfect detection result is a possible generator bug.
