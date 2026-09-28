# rules/SYNTHETIC.md — Synthetic-Data Guardrails

Owner of: when and how generated data may be used. Procedure: `.claude/skills/kamp-synthetic-data/SKILL.md`. Role: `.claude/agents/synthetic-data-engineer.md`.

## S0. When synthetic work may start
- Not before G3. Scenario cards (PLAN) may be written at G4 when a measured failure of model B, or an untestable-on-real-data question from the approved proposal, needs them.
- BUILD requires a team APPROVE at a gate for the named scenario set.
- Synthetic work never displaces R2 work. **Tier (2026-09-28 team decision, `research/DECISIONS.md`):** if R2 or R3 rows are OPEN/BLOCKED, synthetic work stays OPTIONAL. Once G3 is APPROVEd and R2/R3 are MET, a Track B PLAN (target + counter + assumed-normal, §S4) becomes ESSENTIAL and a Track A PLAN becomes RECOMMENDED — BUILD stays gated exactly as the bullet above regardless of tier.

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

## S8. Severity is a scientific variable, prefix is not (amendment, 2026-09-28)
- Severity `s` (scenario strength) and prefix `n` (the existing decision-latency axis, `rules/EVALUATION.md`)
  are reported as independent axes: a severity × prefix grid, one first-alarm rate per cell with its own
  denominator. Do not encode severity as a function of prefix index inside a single burst — median burst
  length (`results/g1/06_bursts_normal.csv`) is far too short for a within-burst ramp to carry "weak → strong"
  meaning. Each severity level is its own scenario card and generation run.
- `Control role` (target / counter / assumed-normal / none) is a field independent of `Track` (§S1). `Track`
  states what may be claimed from a card; `Control role` states its place in the §S4 target/counter/assumed-
  normal design. Do not fold both into one two-way split — a card can be `Track: assumed-normal change` and
  `Control role: assumed-normal` at once, or `Track: hypothetical degradation` and `Control role: target`.
- **Kill criterion, written on the card before any severity level is run:** the grid cell and comparison the
  target scenario must win, and the assumed-normal false-alarm rate that must not rise, for the result to
  count as evidence. If the assumed-normal precondition fails at a severity level, that level's target result
  is not reported as usable evidence.
- **Claim scope, mandatory on every Track B card:** "This scenario characterizes sensitivity to a stated
  injected severity at a fixed prefix and alarm budget. It is not evidence for the intervention; the
  intervention's evidence is the real-data OFF/ON ablation (`rules/CREATIVITY.md` K10)." Do not write
  "detects earlier" — write "alarms at a lower injected severity at the same prefix and budget."

## Sources (checked 2026-09-28; ideas adapted, not copied)
- google-research/tuning_playbook (30.3k★) — scientific/nuisance/fixed hyperparameter separation; the basis
  for keeping severity and prefix as independent axes (§S8) instead of mapping one onto the other.
- K-Dense-AI/scientific-agent-skills (46.9k★), `experimental-design` skill — factorial design and "design
  fixed before data collection"; the severity grid is a small factorial design, reinforcing §S3.
- chaos-mesh/chaos-mesh (7.9k★), chaostoolkit/chaostoolkit (2.0k★) — a steady-state hypothesis is checked
  before fault injection; if it fails, the method is not applied and no result is reported. Basis for the
  §S8 kill criterion treating the assumed-normal check as a precondition on reporting, not an afterthought.
- sdv-dev/SDV (3.6k★) — synthetic-data quality reported per property, never pooled into one score;
  independent confirmation of the existing §S7 rule (no change made to §S7).

Rationale and the file-by-file diff against the original external draft: `research/proposals/G4_SYNTHETIC_HANDOFF_v2.md`.
