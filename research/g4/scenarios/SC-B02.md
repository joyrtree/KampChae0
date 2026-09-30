# Scenario Card SC-B02 — vibration-only (AI1) prefix level departure, current exact (PLAN, not generated)

## Identity
- Generator version / card version: none (no BUILD) / card v1, 2026-09-30.
- Scenario lane: **Track B fault-logic injection**. Evidence class (§S1): **hypothetical degradation**. Control role: **counter**.
- Use mode: **stress-test only**.
- Question: with `AI2_Current` kept **exactly**, does a same-size departure in a single vibration channel give the same B vs C-UNION ordering as SC-B01?
  If it does, any SC-B01 difference is channel-general detector geometry, not something specific to the current channel.
- Channel choice: AI1, because in the failure map AI1 leads **no** detection at k ≤ 4 (map §7). Only the channel identity is used.
  Nothing (shape, strength, timing) is taken from in-sample id 8 or any abnormal burst.
- Paired: target **SC-B01**, assumed-normal **SC-B03**. Priority: BUILD OPTIONAL. CPU: 348 children, < 10 s. Critic audit shared with SC-B01.

## Source and split
- Raw normal sha256 `f2d61cb3…b0a7`. The abnormal file is **not read**. Manifest sha256 `214cbfe2…de10`.
- Parents: **the same 116 normal validation bursts (352–471, ≥ 4 samples)** as SC-B01 (paired); 4 one-sample bursts excluded.
  Children inherit `validation`. Donors: none. Same reasons as SC-B01 (train is in-fit; test is consumed and holds `R_LOW`).
- Parameter fitting (train 0–351 only): σ_AI1 = between-burst sd (ddof 1) of the prefix-4 mean of AI1 over 334 train bursts = **0.043744** `[VERIFIED]`
  (`research/g4/scenarios/out/severity_anchors.csv`).

## Construction
- Changed: AI1, samples 1..L. Kept exactly: **AI2** and AI0, timestamps, length.
- Formula: x_AI1[t] ← x_AI1[t] + δ(s), δ(s) = round(s × σ_AI1, 4). Same structure as SC-B01: a level shift with sd and mad1 unchanged.
  The sign is fixed at +. Deterministic: no seed, 1 child per parent per level.
- Severity: s ∈ {1, 2, 4}, **the same train-z units** as SC-B01 (δ ≈ 0.0437, 0.0875, 0.1750). Each level is its own run.
- Grid (per model × budget): rows s ∈ {0, 1, 2, 4} × columns by k = 2 / 3 / 4; denominator **116 per cell**.
- Onset: t0 = sample 1 (whole prefix at fixed severity); t1 = burst end; no ramp (§S8).
- Labels: `Equipment_state` = 0 unchanged; `scenario_label` = hypothetical departure (s), separate field.
- Model-input whitelist: 15 `v_k` features from samples 1..k only; no scenario/parent/split/label/timestamp field.

## Validity checks
- **AI2 byte-equal to the parent** (the defining check) and AI0 byte-equal; AI1 child − parent = δ(s) everywhere; lengths and timestamps equal; no NaN; 4-dp lattice.
- Leakage: as SC-B01; no abnormal-derived or validation-derived parameter.
- **Predeclared kill criterion:** read together with SC-B01 condition 3.
  At **s = 2, by k = 4**, at both budgets, C-UNION's alarms ≥ B's on the same 116 children. Otherwise SC-B01's target result is not usable evidence.
  Reported descriptively alongside: the SC-B01 − SC-B02 difference in by-k = 2 counts per model at s = 2, 1/120.
  SC-B03's precondition applies unchanged. Frozen now (§S3).

## Build record (after approval only)
- Not built. Needs team APPROVE for card SC-B02, use mode stress-test only, source split validation 352–471.

## Claim scope
- **This scenario characterizes sensitivity to a stated injected severity at a fixed prefix and alarm budget. It is not evidence for the intervention;
  the intervention's evidence is the real-data OFF/ON ablation (`rules/CREATIVITY.md` K10).**
- Supports: whether detector behaviour on a one-channel level shift depends on which channel moves (virtual timing only).
- Cannot support: a vibration fault law, id 8's cause, a real lead time, `R_LOW`, C's value.

## v1.1 amendment — G4 critique response (2026-09-30, before any BUILD; supersedes the v1 kill criterion)
- **Role clarified (G4C-08):** SC-B02 is the counter **for B's channel specificity** ("is B's dilution specific to current?"), not a counter for C-UNION. The C-UNION read is dropped. Its kill criterion is condition (2) of SC-B01 v1.1, with the same eligible-parent rule (G4C-07).
- The AI1 choice rests only on "AI1 leads no detection" (failure map §7); nothing is taken from id 8. Running AI0 as a second counter would remove the residual doubt and is left to the team (not planned).
