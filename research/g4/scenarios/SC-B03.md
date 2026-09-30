# Scenario Card SC-B03 — train-supported rise to HIGH current, vibration exact (PLAN, not generated)

## Identity
- Generator version / card version: none (no BUILD) / card v1, 2026-09-30.
- Scenario lane: **Track B fault-logic injection** (its control). Evidence class (§S1): **assumed harmless operating change**. Control role: **assumed-normal**.
- Use mode: **stress-test only**.
- Question: the false-alarm precondition for SC-B01/B02. When a normal burst's current amplitude is raised to a level that train-normal
  HIGH-current bursts occupy, does a detector alarm? Failure map: normal false alarms concentrate in HIGH current (map §4, §6, exploratory);
  C-UNION's within-day excess is mostly AI2-led (`research/g4/G4_DX_results.md`). Normality of the change is an **assumption**, not a confirmed load change.
- Paired: target **SC-B01**, counter **SC-B02**. The same channel (AI2) is changed as in SC-B01 but by a different structure (gain vs level offset).
- Priority: BUILD OPTIONAL. CPU: ≤ 3 × 38 = 114 children, < 5 s.

## Source and split
- Raw normal sha256 `f2d61cb3…b0a7`. The abnormal file is **not read**. Manifest sha256 `214cbfe2…de10`.
- Parents: **normal validation 352–471**, ≥ 4 samples, prefix-4 current cell LOW or MID **and** vibration cell MID or HIGH
  (train-derived edges, `results/g3/exp011_grid_boundaries.csv`) = **38 bursts** `[VERIFIED]` (LOW×MID 11, LOW×HIGH 1, MID×MID 12, MID×HIGH 14).
  Why this subset: train supports HIGH current with MID (37) or HIGH (73) vibration, but HIGH×LOW has only 1/334 train bursts.
  Raising current on a LOW-vibration parent would leave train-normal support. Children inherit `validation`. Donors: none.
- Parameter fitting (train 0–351 only): targets T = train RMS₄(AI2) quantiles inside the HIGH-current cell (111 bursts):
  **q25 155.981610, q50 176.781790, q75 199.566541** `[VERIFIED]` (`research/g4/scenarios/out/severity_anchors.csv`).

## Construction
- Changed: AI2, samples 1..L. Kept exactly: AI0, AI1, timestamps, length.
- Formula: g_i(T) = T / RMS₄,i(AI2) (the parent's own prefix-4 RMS; a generator parameter, never a model input); x_AI2[t] ← snap(g_i · x_AI2[t]) on the 1.1920928955 lattice.
- Severity: T ∈ {q25, q50, q75}. Each level is its own run. There is no s = 0 child; the unchanged 38 parents are row 0.
- Support filter (predeclared): a child is kept only if each of its 5 AI2 `v_k` features at k = 2, 3, 4 lies within [min, max] of that feature over
  train-normal evaluable bursts at that k. Excluded children are counted per level. If fewer than 20 are kept at a level, that level is **not assessable**.
- Grid (per model × budget): rows {parents, q25, q50, q75} × columns by k = 2 / 3 / 4; denominator = **N_kept at that level** (stated in every cell).
- Onset: t0 = sample 1; whole burst at fixed gain; t1 = burst end; no ramp (§S8).
- Labels: `Equipment_state` = 0 unchanged; `scenario_label` = assumed-normal operating change (T), separate field.
- Model-input whitelist: 15 `v_k` features from samples 1..k only; g_i, T, RMS₄, cell, parent ID and split are excluded.

## Validity checks
- AI0 and AI1 byte-equal to the parent; the child's RMS₄(AI2) equals T within the lattice rounding; the child falls in the HIGH-current cell; no NaN; lengths and timestamps equal.
- Leakage: targets and support ranges come from train only; the 38-parent selection uses only validation prefix-4 cells (bookkeeping, not fitting).
- **Predeclared precondition (the §S8 assumed-normal ceiling), written before any run.** For model M ∈ {B, C-UNION (only if EXP-012 is approved)}, at each level and budget b ∈ {1/120, 6/120}:
  (a) M's alarms by k = 4 ≤ **max(1, ⌈2·b·N_kept⌉)**, e.g. ≤ 1/38 at 1/120 and ≤ 4/38 at 6/120 if all 38 are kept;
  (b) C-UNION's alarms ≤ B's on the same kept children.
  If (a) fails for M at **any** level, or (b) fails, or a level is not assessable, then M's SC-B01/SC-B02 cells are **not reported as usable evidence**. Frozen now (§S3).

## Build record (after approval only)
- Not built. Needs team APPROVE for card SC-B03, use mode stress-test only, source split validation 352–471 (38-parent subset).

## Claim scope
- **This scenario characterizes sensitivity to a stated injected severity at a fixed prefix and alarm budget. It is not evidence for the intervention;
  the intervention's evidence is the real-data OFF/ON ablation (`rules/CREATIVITY.md` K10).**
- Supports: detector alarm rates under an assumed-harmless, train-range current-amplitude change, with a denominator.
- Cannot support: a confirmed real load change, a field false-alarm rate (§E8), the date/within-day drift explanation, `R_LOW`.

## v1.1 amendment — G4 critique response (2026-09-30, before any BUILD; supersedes v1 where they differ)
- **Joint-range check (G4C-10):** a child is kept only if, in addition to each AI2 feature lying in the train range, its AI2 5-feature marginal distance from B's frozen train fit at k = 4 is ≤ the train maximum of that distance. Children failing it are counted and excluded; the limitation that support is checked only on the current block is stated.
- **B-only read (G4C-08):** precondition (a) is applied to B; (b) runs only if EXP-012 is approved.
- **Why the thresholds:** "< 20 kept children cannot be assessed" follows the §E2 guide of ≥ 20 bursts per regime for exposure; the 2× ceiling follows SC-A01 v1.1.
