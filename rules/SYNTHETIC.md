# rules/SYNTHETIC.md — Synthetic-Data Guardrails

Owner of: when and how generated data may be used. Procedure: `.claude/skills/kamp-synthetic-data/SKILL.md`. Role: `.claude/agents/synthetic-data-engineer.md`.

## S0. G4 PLAN and approval-gated BUILD
- After G3 approval and release of G4 by the team, the G4 package must contain a **PLAN** for both scenario lanes (§S1): at least one model-independent Track A card and a Track B target, counter, and assumed-normal set rooted in B's finalized failure map. Plan these after the already completed real-data failure analysis and competing-hypothesis check, before choosing a new ensemble or intervention; the historical real-only G4 plans remain in the record. This G4 planning requirement supersedes the conditional tier recorded on 2026-09-28; record the team's approval of this change in `research/DECISIONS.md`.
- If R2c or another R2/R3 row remains OPEN, resolve or accurately carry its status at the G4 gate; synthetic PLAN cannot make it MET. Keep the PLAN minimal under the 2026-10-02 model freeze. Only approved cards are eligible for BUILD.
- BUILD requires a separate, explicit team APPROVE at the G4 gate for each named card ID, its use mode (stress-test or training eligibility), and source splits. Approval of the PLAN or C alone is not BUILD approval. Real-recording evidence remains the headline, with its consumed-evidence status stated honestly.

## S1. Evidence classes and scenario lanes — never pooled
| Evidence class | Allowed meaning | Forbidden inference |
|---|---|---|
| Supplied real recordings | Observed behavior in the supplied files; report/test blocks are retrospective and already consumed by design feedback (`STATE.md`) | independent untouched confirmation; many independent failures; real lead time |
| Assumed harmless operating change | False-alarm stress test under a stated transformation | confirmed real load/speed change |
| Measurement corruption | Sensor/data-quality robustness, including quality flags and abstention | equipment-fault label because a sensor is damaged |
| Hypothetical degradation | Sensitivity to specified injection severity and virtual timing under a generator | confirmed physical degradation law or real failure time |

`Scenario lane` is independent of `Evidence class` and `Control role`:
- **Track A — model-independent robustness:** predeclare a measurement corruption or train-normal-supported operating change without tailoring it to C. Its equipment-fault label is unchanged; report false alarms, quality flags, and abstentions separately. It tests stability under imperfect measurements, not fault recognition.
- **Track B — fault-logic injection:** after the failure map, state a data-grounded but hypothetical structural perturbation on real normal parent bursts. Its target must have a counter and an assumed-normal control (§S4). It tests generator-conditional severity sensitivity, not a proven fault mechanism.

Never pool real, Track A, and Track B into a single F1 or treat generated siblings as independent real failures. Cards record all three fields separately; the Track B assumed-normal control usually has `Evidence class: assumed harmless operating change`.

## S2. Split first, fit on train-normal
- Use the data engineer's split manifest. Every offspring and donor stays in its parent's split. For synthetic-assisted development, assign training, development, and locked synthetic-evaluation roles at the **real-parent** level before BUILD; siblings and donors cannot cross roles. Record unique parent counts separately from generated-child counts.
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
Before anything is called "generated": scenario card, approved split/source IDs, code and config, generation command, raw and manifest hashes, per-output provenance, counts by source/split/family/severity, changed/unchanged channel checks, deterministic rerun, independent audit by `critic`. A model trained with generated positives is a separate candidate, compared with real-only baselines on the supplied real recordings under their declared retrospective/report status (`STATE.md`); its probability refers to the generator's label process, not field failure probability.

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
- **Claim scope, mandatory on every new Track B card:** "This scenario characterizes generator-conditional sensitivity to a stated injected severity at a fixed prefix and alarm budget. A matched OFF/ON result here can guide development but is not independent evidence of field value; the supplied real-data OFF/ON read is retrospective and already consumed by design feedback (`rules/CREATIVITY.md` K10)." Historical cards retain their predeclared wording. Do not write
  "detects earlier" about real failures — write "alarms at a lower injected severity at the same prefix
  and budget" or report the first alarm prefix **within a fixed-severity scenario**. A virtual onset or
  endpoint is a generator landmark, not an observed maintenance lead time.

## S9. G4 PLAN minimum and G5 interpretation
- G4 names one Track A family and a Track B target/counter/assumed-normal set. Cards freeze formula, train-normal-derived severity grid, parent/donor split, seed, onset convention, unchanged channels, model-input whitelist, use mode, paired IDs, sanity checks, and a predeclared kill criterion. A card is not a generated result.
- Under the prospective G4 route, approved and audited Track A/Track B scenarios may support **synthetic-first development**: compare existing models, then an ensemble and its intervention on parent-separated development groups. Freeze the generator and selection rule before any locked synthetic evaluation. At G5, report unchanged real-only B, other existing models, the ensemble OFF, intervention ON, and any separately approved synthetic-assisted variant under the same real split, prefix policy, and normal-alarm budget; the real read is retrospective, not fresh validation. Track A reports false alarms, quality/abstention, and exposure; Track B reports severity × prefix first-alarm rates with a denominator in each cell and controls. A model trained with generated positives is separately named and its probability refers to generator labels (§S6). No scenario targeted to an intervention can be sole evidence of field value.
- Within-burst onsets may be studied only as a separately declared virtual-timing sensitivity question with sufficient pre- and post-onset samples. They do not replace §S8's independent severity × prefix grid and must never be presented as observed progression in the 0.3 s decision prefix.

## Sources (ideas adapted, not copied)
- google-research/tuning_playbook (30.3k★) — scientific/nuisance/fixed hyperparameter separation; the basis
  for keeping severity and prefix as independent axes (§S8) instead of mapping one onto the other.
- K-Dense-AI/scientific-agent-skills (46.9k★), `experimental-design` skill — factorial design and "design
  fixed before data collection"; the severity grid is a small factorial design, reinforcing §S3.
- chaos-mesh/chaos-mesh (7.9k★), chaostoolkit/chaostoolkit (2.0k★) — a steady-state hypothesis is checked
  before fault injection; if it fails, the method is not applied and no result is reported. Basis for the
  §S8 kill criterion treating the assumed-normal check as a precondition on reporting, not an afterthought.
- sdv-dev/SDV (3.6k★) — synthetic-data quality reported per property, never pooled into one score;
  independent confirmation of the existing §S7 rule (no change made to §S7).

- [numenta/NAB](https://github.com/numenta/NAB) (2.1k stars, checked 2026-09-30) — streaming anomaly evaluation distinguishes timing and false-positive costs. We borrow first-alarm and false-alarm exposure reporting, not NAB scoring windows or a claim of real lead time.
- Team-supplied CATCH-RG archive (KAMP 2025, inspected for this amendment) — reliability-gated channel masking and included corruption scenario files motivate Track A; no mask, architecture, generator, or fault law is imported. This archive is a design reference, not a runtime dependency.

Rationale and the file-by-file diff against the original external draft: `research/proposals/G4_SYNTHETIC_HANDOFF_v2.md`.
