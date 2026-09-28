# Scenario Card SC-### — <name>

## Identity
- Generator version / card version:
- Track: assumed-normal change / measurement corruption / hypothetical degradation / abnormal-derived exploration
- Control role: target / counter / assumed-normal / none (independent of Track — `rules/SYNTHETIC.md` §S8)
- Use mode: stress-test only / training eligible / both
- Question answered and model failure targeted (link to failure map):
- Mechanism this scenario favors; paired counter-scenario and assumed-normal card IDs:
- Priority: ESSENTIAL / RECOMMENDED / OPTIONAL; CPU cost:

## Source and split
- Raw hashes; split-manifest version and hash:
- Source bursts and split; donor bursts and split:
- Parameter-fitting data (train-normal only):
- Minimum burst length; excluded bursts (count):

## Construction
- Channels changed / channels kept exactly:
- Formula or algorithm:
- Severity levels and their train-normal source:
- Severity grid (severity rows × reported-prefix columns; one denominator per cell — §S8):
- Seed rule; siblings per source burst:
- Onset `t0` (first modified sample is t0 or t0+1), ramp, virtual endpoint `t1`:
- Timestamp and missing-value handling:
- Generated label meaning; original `Equipment_state` kept separate:

## Validity checks
- Changed/unchanged channel checks; RMS cue; value range; NaN; lengths; pre-onset equality:
- Leakage check (parents, donors, parameters, labels, future information):

## Build record (after approval only)
- Command, config, commit; output path and hashes; counts:
- Critic audit link and verdict:

## Claim scope
- Supports:
- Cannot support:
