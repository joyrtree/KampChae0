# rules/SYNTHETIC.md — Synthetic-Data Guardrails

Owner of: when and how generated data may be used. Procedure: `.claude/skills/kamp-synthetic-data/SKILL.md`. Role: `.claude/agents/synthetic-data-engineer.md`.

## S0. When synthetic work may start
- Not before G3. Scenario cards (PLAN) may be written at G4 when a measured failure of model B, or an untestable-on-real-data question from the approved proposal, needs them.
- BUILD requires a team APPROVE at a gate for the named scenario set.
- Synthetic work never displaces R2 work. If R2 rows are OPEN, synthetic work is OPTIONAL.

## S1. Four evidence tracks — never pooled
| Track | Allowed meaning | Forbidden inference |
|---|---|---|
| Untouched real recordings | Observed behavior in the supplied files | many independent failures; real lead time |
| Assumed harmless operating change | False-alarm stress test under a stated transformation | confirmed real load/speed change |
| Measurement corruption | Sensor/data-quality robustness, incl. abstention | equipment-fault label because a sensor is damaged |
| Hypothetical degradation | Sensitivity and virtual timing under a stated generator | real degradation law or real failure time |

## S2. Split first, fit on train-normal
- Use the data engineer's split manifest. Every offspring and donor stays in its parent's split.
- Generator parameters come from training-normal bursts only. Held-out bursts may be transformed with a frozen rule for stress tests.
- The abnormal recording does not set the main generator's shapes or strengths. A scenario that mimics it is labelled `abnormal-derived exploration`.

## S3. Freeze before comparison
Formulas, severities, onsets, seeds, and source IDs are frozen before model comparison. They are not tuned after seeing results to make any model win.

## S4. Targeted plus counter-scenario
A scenario that favors a module (e.g. current-periodicity disruption for a module that models current periodicity) is always paired with a counter-scenario where the module should have no built-in advantage (e.g. vibration-only change with current left exactly unchanged) and an assumed-normal scenario (false-alarm check). Adaptive modules also get a slow-anomaly absorption test.

## S5. Labels and timing
- Original `Equipment_state`, generated scenario labels, and measurement-quality flags are separate fields.
- Onset `t0` and virtual endpoint `t1` are generator landmarks. Declare whether the first modified sample is `t0` or `t0+1` and make labels match.
- Preserve timestamps and burst boundaries unless timing damage is the scenario. Never concatenate bursts across gaps into a fake degradation history.

## S6. BUILD evidence and model use
Before anything is called "generated": scenario card, approved split/source IDs, code and config, generation command, raw and manifest hashes, per-output provenance, counts by source/split/family/severity, changed/unchanged channel checks, deterministic rerun, independent audit by `critic`. A model trained with generated positives is a separate candidate, compared against the normal-only baseline on untouched real data; its probability refers to the generator's label process.

## S7. Reporting scope
Report by family and severity with counts and denominators; a pooled synthetic F1 is insufficient. A new seed of the same formula is not a new fault mechanism. Synthetic results never replace real-recording results as headline evidence.
