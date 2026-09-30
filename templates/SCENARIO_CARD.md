# Scenario Card SC-### — <name>

## Identity
- Generator version / card version:
- Scenario lane: Track A model-independent robustness / Track B fault-logic injection
- Evidence class (§S1): assumed harmless operating change / measurement corruption / hypothetical degradation; abnormal-derived exploration marker if applicable
- Control role: target / counter / assumed-normal / none (independent of lane and evidence class — `rules/SYNTHETIC.md` §S8)
- Use mode: stress-test only / training eligible / both
- Question answered and model failure targeted (link to failure map):
- Mechanism this scenario favors; paired counter-scenario and assumed-normal card IDs:
- Priority: ESSENTIAL / RECOMMENDED / OPTIONAL; CPU cost:

## Source and split
- Raw hashes; split-manifest version and hash:
- Parent class (normal only for main generator); source bursts and split; donor bursts and split; generated children inherit parent split:
- Proposed real-parent roles (training / development / locked synthetic evaluation), unique-parent IDs/counts, sibling/donor isolation; data-engineer manifest check:
- Parameter-fitting data (train-normal only):
- Minimum burst length; excluded bursts (count):

## Construction
- Channels changed / channels kept exactly:
- Formula or algorithm:
- Severity levels and their train-normal source:
- Severity grid (severity rows × reported-prefix columns; one denominator per cell — §S8):
- Seed rule; siblings per source burst:
- Onset `t0` (first modified sample is t0 or t0+1); fixed-severity post-onset shape; virtual endpoint `t1` if used (§S8, never map severity to n):
- Timestamp and missing-value handling:
- Generated target (hypothetical change / quality flag / assumed normal); generated label meaning; original `Equipment_state` kept separate:
- Model-input whitelist excluding scenario ID, labels, timestamps, split, parent IDs and future samples:

## Validity checks
- Changed/unchanged channel checks; RMS cue; value range; NaN; lengths; pre-onset equality:
- Leakage check (parents, donors, parameters, labels, future information):
- Predeclared kill criterion: fixed severity × prefix cell and matched-budget comparison; assumed-normal false-alarm ceiling and denominator:

## Build record (after approval only)
- Command, config, commit; output path and hashes; unique real-parent and generated-child counts by split/role/family/severity:
- Critic audit link and verdict:

## Claim scope
- Supports (virtual first-alarm timing only at fixed severity):
- Cannot support (physical fault law, real lead time, independent real failures, field value from a synthetic-only gain; supplied real OFF/ON is retrospective):

## Prospective generator contract
- `scenario_manifest.json` path/version; see synthetic skill's `references/generator-contract.md`:
- Candidate-neutral rationale; counter-family/perturbation sensitivity fixed before model ranking:
- Construction-fidelity tests vs physical-validity assumptions (separate):
- Trivial cue audit and how a simple detector could win:
- Independent audit input versions / commands / outputs; handoff path:
