# Scenario Card SC-B01 — current-only prefix level departure (PLAN, not generated)

## Identity
- Generator version / card version: none (no BUILD) / card v1, 2026-09-30.
- Scenario lane: **Track B fault-logic injection**. Evidence class (§S1): **hypothetical degradation**. Control role: **target**.
- Use mode: **stress-test only**.
- Question: at a fixed injected severity, how early does B alarm on a departure confined to `AI2_Current`, with vibration exactly normal?
  Failure map: the late "current-first" class, 5/5 AI2-led detections late (`research/experiments/EXP-003b/failure_map.md` §4, §8 H3).
  The channel choice comes from the map. Shape and strength do **not** come from the abnormal recording (§S2).
- Favours: channel-marginal reading (C-UNION, DX-1) over B's joint 15-feature distance.
  Paired: counter **SC-B02**, assumed-normal **SC-B03**. G4-H1 was NOT SUPPORTED on real data; this card cannot revive it (K10).
- Priority: BUILD OPTIONAL (`PIPELINE_v3.md` §9). CPU: 3 levels × 116 = 348 children, < 10 s. Critic audit ≈ 30 min.

## Source and split
- Raw normal sha256 `f2d61cb3…b0a7`. The abnormal file is **not read**. Manifest sha256 `214cbfe2…de10`.
- Parents: **normal validation 352–471**, 116 bursts with ≥ 4 samples; 4 one-sample bursts excluded (counted).
  Same parents as SC-A01/SC-B02 for a paired design. Train parents would be in-fit; test is consumed and holds `R_LOW` (kept out).
  The s = 0 row equals the budget by construction. Children inherit `validation`. Donors: none.
- Parameter fitting (train 0–351 only): σ_AI2 = between-burst sd (ddof 1) of the prefix-4 mean of AI2 over 334 train bursts = **116.565031** `[VERIFIED]`
  (`research/g4/scenarios/out/severity_anchors.csv`). This is the scale B uses to standardize `AI2__mean` at k = 4.

## Construction
- Changed: AI2, samples 1..L (the whole burst). Kept exactly: AI0, AI1, timestamps, length.
- Formula: x_AI2[t] ← x_AI2[t] + δ(s) for t = 1..L, with δ(s) = snap(s × σ_AI2), snap = `round(·/1.1920928955)×1.1920928955` (lattice kept, §D2.1).
  This shifts AI2 mean/min/max by δ and leaves AI2 sd and mad1 unchanged: a pure level departure. The sign is fixed at +. Deterministic: no seed, 1 child per parent per level.
- Severity: s ∈ {1, 2, 4} train-z units of `AI2__mean` at k = 4 (δ ≈ 116.6, 233.1, 466.3). Each level is its own run.
- Grid (per model × budget 1/120, 6/120): rows s ∈ {0 (parents), 1, 2, 4} × columns cumulative first alarm **by k = 2 / 3 / 4**; denominator **116 per cell**.
- Onset: first modified sample = **t0 = sample 1**, so every checked prefix is at fixed severity. Virtual endpoint t1 = burst end. No ramp; severity is never mapped to k (§S8).
- Labels: `Equipment_state` = 0 unchanged; `scenario_label` = hypothetical departure (s) in a separate field.
- Model-input whitelist: the 15 `v_k` features of the child's samples 1..k only. Excluded: scenario ID, s, parent ID, split, labels, timestamps, samples > k.

## Validity checks
- AI0 and AI1 byte-equal to the parent; AI2 child − parent = δ(s) at every sample; lengths and timestamps equal; no NaN; child on the lattice (`canonicalize` = identity).
- RMS cue: whole-burst RMS changes with δ, but RMS is not a model input. Leakage: no validation-derived or abnormal-derived parameter.
- **Predeclared kill criterion (written before any level runs):** C-UNION is read only if EXP-012 is approved. Otherwise B's grid is reported descriptively.
  The result counts as "C-UNION alarms at a lower injected severity at the same prefix and budget" only if **all** hold:
  1. Primary cell **s = 2, by k = 2, budget 1/120**: C-UNION alarms on ≥ 6 more of the 116 children than B (≥ 5.2 pp), and the discordant pairs are C-only > B-only.
  2. No loss: at s = 2, by k = 4, C-UNION ≥ B at both budgets.
  3. Counter SC-B02 at s = 2, by k = 4: C-UNION ≥ B at both budgets.
  4. Assumed-normal precondition (SC-B03) holds for **both** models at **every** SC-B03 level.
     Ceiling = max(1, ⌈2·b·N_kept⌉) alarms by k = 4, and C-UNION ≤ B on the same children.
  If 4 fails for a model, none of that model's SC-B01 cells is reported as usable evidence (chaos-style precondition, §S8).
  Levels, δ, parents and cells are frozen now (§S3).

## Build record (after approval only)
- Not built. Needs team APPROVE for card SC-B01, use mode stress-test only, source split validation 352–471.

## Claim scope
- **This scenario characterizes sensitivity to a stated injected severity at a fixed prefix and alarm budget. It is not evidence for the intervention;
  the intervention's evidence is the real-data OFF/ON ablation (`rules/CREATIVITY.md` K10).**
- Supports: the first-alarm k within a fixed-severity scenario (virtual timing only); whether B's joint distance dilutes a one-channel level shift.
- Cannot support: a physical fault law, a real lead time, independent real failures, date/acquisition vs fault (H4), anything about `R_LOW`, C's value.

## v1.1 amendment — G4 critique response (2026-09-30, before any BUILD; supersedes the v1 kill criterion)
- **B-only read (G4C-08, C = EMPTY).** The card reads **B alone**. C-UNION is not read in Track B: its per-channel reading favours any single-channel shift, so SC-B02 cannot act as its counter. A C-UNION read would need EXP-012 approval **and** a new all-channel coherent-shift counter card (not planned).
- **Eligible parents (G4C-07):** counts use parents that at s = 0 neither alarm nor tie any threshold (`N_elig`); tied/alarming parents in a separate row.
- **Kill / usability criterion (B-only), frozen now:** (1) SC-B01 cells are reportable only if SC-B03's precondition (a) holds for B at every SC-B03 level. (2) The reading "B's joint distance dilutes a current-only level shift more than a same-z vibration-only shift" counts only if, at **s = 2, by k = 2, budget 1/120**, B alarms on ≥ 6 fewer of the same eligible parents in SC-B01 than in SC-B02 (≥ 6 ≈ 5% of 116, above the ≤ 3 threshold-setting parents that tie). Otherwise the grid is descriptive only.
- **Disclosure (G4C-09):** a constant current offset has the same form as the date/acquisition rival (block C carries a whole-burst current offset); the choice of channel was informed by the failure map, not by any abnormal-recording shape or strength. The fixed positive sign is a limitation.
