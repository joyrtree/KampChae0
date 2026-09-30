# Scenario Card SC-A01 — single-sample spike on one channel (PLAN, not generated)

## Identity
- Generator version / card version: none (no BUILD) / card v1, 2026-09-30.
- Scenario lane: **Track A model-independent robustness**. Evidence class (§S1): **measurement corruption**. Control role: **none**.
- Use mode: **stress-test only** (no training eligibility requested).
- Question: how often does B (and C-UNION if EXP-012 is approved) raise a pre-alarm on a *normal* burst whose prefix holds
  one corrupted sample of normal-to-large size? It serves T1 and R4 (the recheck rule). It does not target a failure-map class.
- Mechanism favoured: none. Every channel is corrupted in a separate run. Paired IDs: none (Track A). Priority: BUILD RECOMMENDED (`PIPELINE_v3.md` §9).
- CPU cost: 3 channels × 3 levels × 116 parents = 1,044 children. Feature and score time < 10 s. Critic audit ≈ 30 min.

## Source and split
- Raw: `press_data_normal.csv` sha256 `f2d61cb3…b0a7`. `outlier_data.csv` is **not read**. Manifest `split_manifest_v1.csv` sha256 `214cbfe2…de10`.
- Parents: **normal validation 352–471**, the 116 bursts with ≥ 4 samples. The 4 one-sample bursts (370, 382, 394, 416) are excluded and counted.
  Why validation: train parents are inside B's fit, so their scores would be optimistic. Test 472–598 is consumed and holds `R_LOW`, which is kept out.
  Validation sets the thresholds, so the unmodified-parent row equals the budget **by construction**. Children inherit `validation`. Donors: none.
- Parameter fitting: train 0–351 only. Anchor q99|Δ|_c = the 99th percentile of within-burst |x_t − x_{t−1}| over train bursts (11,400 differences):
  AI0 0.261900, AI1 0.370701, AI2 90.599060 `[VERIFIED]` (`research/g4/scenarios/out/severity_anchors.csv`). BUILD recomputes these and asserts equality.

## Construction
- Changed: sample 1 of one channel c ∈ {AI0, AI1, AI2} per run. Kept exactly: the other two channels, all other samples, timestamps, length.
- Formula: x_c[1] ← x_c[1] + a_c(s), with a_c(s) = s × q99|Δ|_c. The amplitude is snapped before adding (AI0/AI1 `round(a, 4)`; AI2 `round(a/1.1920928955)×1.1920928955`),
  so the child stays on the canonical lattice (§D2.1) and `canonicalize()` leaves it unchanged. The sign is fixed at +. Deterministic: no seed, 1 child per parent per (c, s).
- Severity levels: s ∈ {1, 2, 4}. s = 1 adds a q99-sized amplitude at sample 1 **[CORRECTED 2026-09-30, team D3a: the added amplitude combines with the original step, so the resulting jump is not guaranteed to be one that exactly 1 % of unperturbed normal steps reach; no replacement figure is claimed]**; s = 4 is clearly outside the training range (train max |Δ|: AI0 0.40, AI1 0.47, AI2 96.6).
- Grid (one per channel × budget × model): rows s ∈ {0 (parents), 1, 2, 4}; columns = cumulative first alarm **by k = 2, by k = 3, by k = 4** under the frozen policy;
  denominator **116 in every cell**. Exposure = 116 bursts × 0.3 s prefix.
- Onset: t0 = sample 1 is the only modified sample (t1 = t0). No within-burst ramp and no severity-to-prefix mapping (§S8).
- Labels: `Equipment_state` = 0 unchanged; `quality_flag` = 1 (channel c, level s) as a separate field; generated target = measurement corruption, never a fault label.
- Model-input whitelist: only the 15 `v_k` features from the child's samples 1..k (the `kamp.features` path). Excluded: scenario ID, s, c, parent ID, split, labels, flags, timestamps, samples > k.

## Validity checks
- Unchanged channels byte-equal to the parent; the changed channel differs **only** at sample 1, by exactly the snapped a_c(s); lengths and timestamps equal; no NaN; child on the lattice.
- Abstentions must be 0 (evaluability is unchanged); any abstention is a bug.
- Leakage: no validation-derived or abnormal-derived parameter; there is no pre-onset sample inside the burst, so earlier bursts serve as the unchanged reference.
- Report per cell: alarms, abstentions and quality-flag counts in **separate** columns (§S1). Never pooled with real or Track B results.
- **Predeclared read (written before any run):**
  1. At s = 1, B's alarms by k = 4 must not exceed max(1, ⌈2·b·116⌉) = **2/116 at 1/120** and **12/116 at 6/120**.
     If they do, the report says "B pre-alarms on single-sample glitches of normal size", and R4 must use a confirm-before-action recheck rule.
  2. If C-UNION is run (only with EXP-012 approval), C-UNION's alarms ≤ B's alarms on the same 116 children in **every** (c, s, k, budget) cell.
     Any cell where C-UNION exceeds B is recorded as a robustness loss of C-UNION.
  No level or amplitude is changed after results are seen (§S3).

## Build record (after approval only)
- Not built. Needs team APPROVE for card SC-A01, use mode stress-test only, source split validation 352–471.

## Claim scope
- Supports: false-alarm and abstention rates of the stated detectors under a stated, generator-defined sensor glitch, per channel and level, with denominators.
- Cannot support: an equipment-fault label for a damaged sensor; a field false-alarm rate (§E8); anything about `R_LOW`; any evidence for or against C.

## v1.1 amendment — G4 critique response (2026-09-30, before any BUILD; supersedes v1 where they differ)
- **Eligible parents (G4C-07).** Validation parents set the thresholds (each threshold equals one validation burst's score). Criterion 1 counts **new** alarms only among parents that at s = 0 neither alarm nor tie any threshold (`N_elig`); tied and already-alarming parents are shown in a separate row. Ceiling = max(1, ⌈2·b·N_elig⌉).
- **Why 2× the nominal budget, floor 1:** a corruption that at its lowest severity at least doubles the normal alarm rate is action-relevant for R4 (it needs a confirm-before-action recheck); floor 1 because one alarm is the resolution.
- **C-UNION reads** (criterion 2) run only if the team approves EXP-012; otherwise SC-A01 reads B alone.
