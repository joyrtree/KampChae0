# EXP-020 — B-TRACK: gated slow center tracking on frozen B

## 0. Status and scope
- **Status: PLANNED. Card only.** Post-freeze exploratory parallel path. Not a gate decision. Written 2026-10-05 on branch `kampye-b-improve`, base commit `6386fdabc8b2bbb47903030469a36437bcc6d5fd`. Execution only after the user approves this card's SHA-256 (`card.sha256`); execution approval does not include commit or push.
- **Revision:** this version supersedes the card with SHA-256 `908960858de18ece49fbefd2cce7138d77f327682d8527e6cce419e64f8cc4e6` (2026-10-05T21:38:26+09:00), which is withdrawn from execution approval. Changes: Section 6 V2 (budgets and reference for the real-data values) and V5 (no-injection path reproduction); Section 7 clean/injected pairing rule (common feature path, severity = 0 outside injection); Section 13 references.
- **One line:** we test whether a gated, slow update of B's center reduces within-day normal false alarms and/or adds synthetic detections without losing any B detection; rubric R2 (detection, first alarm, false alarms of a compared model) with R3-style diagnostics; artifact = this card, then after separate approval `src/kamp/exp020_btrack.py`, `results/exp020/`, `research/experiments/EXP-020/report.md`; **excludes** the submission model, Run-All notebooks, `test_predictions.csv`, `rules/EVALUATION.md` §E5, normal test bursts 472-598, lambda sensitivity, P1 accumulation, and any gate-level change.
- B is not modified. No existing file is modified.

## 1. Question, hypothesis, rivals
- **Observation that motivates it:** B's within-day false alarms are asymmetric (forward 8/176 and 22/176 vs backward 2/176 and 5/176 at the 1/120 and 6/120 budgets; EXP-018 A9), consistent with slow normal drift away from a fixed center. This is a hypothesis, not an established cause.
- **H1 `[HYPOTHESIS]`:** moving only the location (center) of B slowly absorbs slow normal drift and lowers normal alarms. Whether a burst updates the center is decided by its score computed with the **current B-TRACK center** compared against a **fixed gate** G_n (Section 3). A fault burst can also pass the gate and move the center; this risk is evaluated with the persistent, ramp and post-window checks (criteria 5, 6, 8; diagnostics 8.6, 8.7). Falsified for adoption by any failed KEEP criterion.
- **lambda:** the scientific candidate uses lambda = 0.02, fixed. lambda = 0 is allowed only as the implementation-reproduction check V1.
- **Difference from earlier failures:** G4 learned new models (REJECT); EXP-017/P3 reshaped the covariance (sensitivity reallocation, KILL). B-TRACK keeps the features, mu_, sd_, covariance and precision fixed; only the center moves.
- **Simplest rival:** B unchanged (reference arm).
- **Diagnostic rival:** B-TRACK-NOGUARD (no gate). It shows what the gate contributes. It is never adoptable and never defines comparison conditions.

## 2. Arms
| Arm | Role | Adoptable |
|---|---|---|
| B | reference, unchanged | (reference) |
| B-TRACK | only candidate | yes, if all KEEP criteria hold |
| B-TRACK-NOGUARD | diagnostic | no |

## 3. Update rule (per check n in {2,3,4}, independently)
- Fixed from B's fit for the relevant fit block (`ModelB`, `src/kamp/exp004_failure_readout.py:61-94`): mu_, sd_ (ddof=1), covariance, precision P_n = pinv(cov, rcond=1e-10, hermitian=True) (line 85), the 15 features.
- State: center c_n in standardized space; c_{n,0} = B's `center_` for that fit block (line 83).
- z_{t,n} = (x_{t,n} - mu_) / sd_.
- Score, computed BEFORE the update, with the current B-TRACK center: s_{t,n} = (z_{t,n} - c_{t-1,n})^T P_n (z_{t,n} - c_{t-1,n}).
- Update: if burst t is evaluable at n and s_{t,n} <= G_n, then c_{t,n} = (1 - lambda) c_{t-1,n} + lambda z_{t,n}; otherwise c_{t,n} = c_{t-1,n}.
- NOGUARD: same, without the gate condition (every evaluable burst updates).
- lambda = 0.02, fixed. No other value is run for the candidate. "About 50" describes the scale of accepted updates, not a fixed time window.
- Gate G_n (fixed): the ceil(0.99 * m_n)-th smallest in-sample B score among the m_n evaluable bursts of the fit block, computed separately per fit block (frozen 0-351, forward 0-131, backward 220-351). G_n does not depend on any policy threshold or budget.
- Alarms do not stop updates; only the gate does. Labels (normal/abnormal, injected/clean) are never used for updating.
- Because the gate is threshold-independent, the state sequence of a replay is the same at every budget; only alarms differ by budget.

## 4. Initialization and processing order
- Every block starts at c_0 and is processed in time order: threshold block, evaluation (report) block, validation 352-471, the abnormal recording, and each synthetic/sequence replay (Section 7).
- **The evaluation block does not inherit the final state of the threshold block**; it starts again at c_0.
- The backward direction is a retrospective sensitivity contrast (time order within its blocks, block placement as in `WITHIN_DAY`, `src/kamp/exp010_robustness.py:117-126`: forward fit 0-131 / threshold 132-175 / evaluation 176-351; backward fit 220-351 / threshold 176-219 / evaluation 0-175).
- Scenario start positions are **0-based** relative positions inside the evaluation block in time order (position 0 = first evaluation burst: burst 176 forward, burst 0 backward).

## 5. Thresholds
- Per arm, using the same `fit_policy_amended` procedure (`src/kamp/exp003b_r2_table_revised.py:198`; N->2, strict >) on that arm's own sequential scores of the threshold block (within-day) or of validation 352-471 (frozen protocol). Budgets 1/120 and 6/120 (within-day: floor(44*b/120) = 0 and 2).
- B's thresholds are recomputed by the same code and must equal the recorded values (Section 6, V2).

## 6. Verification before any reading (all must pass; otherwise stop and report)
- **V1:** B-TRACK with lambda = 0 reproduces B: scores within 1e-12, thresholds, alarms and first-alarm n exactly. (lambda = 0 is used only here.)
- **V2:** B reproduces its reference numbers: within-day FP forward 8/176 and 22/176, backward 2/176 and 5/176; real 18/21 detected, misses {3, 8, 18}, first alarm n2/n3/n4 = 12/4/2, at both 1/120 and 6/120; validation alarms 1 and 6; frozen thresholds 22.176443 / 85.121091 / 82.968981 (1/120) and 20.838233 / 74.357844 / 71.130379 (6/120) at round(6).
  - Reference for the real-data values: `results/exp017/real_frozen_protocol_compare.csv` (per budget: `TP_non_target_B` = 18 of `n_non_target` = 18 with ids 3, 8, 18 excluded as in-sample, `first_k_counts_B` = {2: 12, 3: 4, 4: 2}; the same file also lists `fwd_B` and `bwd_B`). B's miss set {3, 8, 18} at both budgets is additionally recorded in `results/exp018/run1/A10_abnormal_missed.csv`.
- **V2-F (fit-sample identity check for the 8.8 F term; reported with V2):** for each within-day direction's fit block and each n in {2,3,4}:
  - m_n = number of evaluable fit-block samples actually used to fit B at that n.
  - F = mean D² of those same fit samples scored with the fixed B center c_0 and precision P_n.
  - r_n = effective rank retained by the same truncation as `prec_`: the number of eigenvalues lambda_i of the covariance with |lambda_i| > 1e-10 × max_i |lambda_i| (numpy `pinv(..., rcond=1e-10, hermitian=True)` rule). `ModelB.rank_` (line 86, `matrix_rank` with absolute tol 1e-10) is not substituted for r_n without checking; it may be reported alongside.
  - F_ref = r_n × (m_n - 1) / m_n. Require |F - F_ref| <= 1e-8 × max(1, |F_ref|).
  - Report m_n, r_n, F, F_ref and the error. Outside the bound: report as an implementation mismatch and stop. Existing B code is not modified.
- **V3:** single-shot scoring of a synthetic child does not mutate the shared state (state hash before = after).
- **V4:** determinism: two full runs give byte-identical outputs.
- **V5 (no-injection path reproduction):** for every arm and every sequence scenario (persistent and ramp), the clean replay through the no-injection path (Section 7) reproduces the block's base sequential run:
  - the evaluable flags and the set of compared bursts are exactly equal;
  - for evaluable entries, the absolute difference of features, scores and state is <= 1e-12 for each;
  - applicable gate decisions, policy alarms and first-alarm n are exactly equal;
  - values undefined on both sides are treated identically.
  - Any mismatch: report and stop.
- **V6a (generator inputs):** per direction, the own-fit-block scales, the eligible fit parents, the excluded fit parents, the excluded source parents and the source parents equal `results/exp017/generator_params_{forward,backward}.json` (`injection_scales`, `parameter_fit_parent_ids`, `excluded_fit_parent_ids`, `excluded_source_parent_ids`, `source_parent_ids`). Lists must match exactly; scales must be bit-exact. The source parent count must be M = 167 per direction. On any difference: report the difference and stop; no tolerance is introduced.
- **V6b (B single-shot cases):** every B case used in this card (SC-P01 onset 1, SC-P02 onset 1, SC-P04 onset 3, SC-P03 onset 1; both directions; both budgets) has `alarm`, `first_alarm_n` and `detected` equal to the matching B row of `results/exp017/synthetic_case_alarms.csv.gz`, matched on direction, budget, parent_burst, card_id, severity, sign, onset. NA first_alarm_n on both sides counts as equal. Expected B case rows: 5,344 each for SC-P01 o1, SC-P02 o1, SC-P04 o3 and 668 for SC-P03 (16,700 total). The aggregated counts and denominators (`M_parents`, `injections`) and `R` must reproduce the matching B rows of `results/exp017/synthetic_detection_rates.csv` (52 rows: 16 per SC-P01 o1 / SC-P02 o1 / SC-P04 o3, 4 for SC-P03), with R aggregated as in EXP-017 (mean over signs within parent, then mean over parents; `src/kamp/exp017_p3.py:135-139`). A missing case, a missing row or an empty comparison is never a pass.
- **V7:** for the fixed model B, alarms on every burst outside the injection window are identical between the injected replay and the clean replay. Any difference: report as an implementation error and stop.

## 7. Data and scenarios
- **Data:** normal bursts via the EXP-018 restricted loader only: `read_normal_rows` (`src/kamp/exp018_p4_audit.py:83`, first 15,630 data rows, `RAW_ROWS` line 53) followed by the unchanged `canonicalize` → `drop_exact_duplicate_rows` → `assign_bursts` chain as in `load_inputs` (lines 139-145); normal 0-471 only. No 472-598 data, scores, or prediction file are read or produced. The abnormal recording is read for the frozen-protocol regression check.
- **Generator (resolution A):** `generate_for_parents` (`src/kamp/synth/prefix_scenarios.py:253`) and `_normal_parents` (line 155) are **not called**, because `_normal_parents` hashes the full normal file (line 157) and loads all normal bursts with `load_canonical_bursts("normal")` (line 163). Instead the existing `_transform` (line 203) and each card's `frozen_config()["scenarios"]` rules (line 87; `SEVERITIES` line 47) are applied to samples from the restricted loader. The existing transform, canonicalization (`_transform` re-canonicalizes) and `case_features` (line 231) rules are kept. SC-P03 keeps gain 1.02, severity 0.02, sign 0.
- **Own-fit-block scales:** computed with the existing generator formula (line 269): take the direction's fit-block parents with >= 4 samples in sorted order, compute each parent's prefix-4 channel means, then the std (ddof=1) across parents. Verified by V6a.
- **Single-shot synthetic:** parents = evaluation-block parents with >= 4 samples (as EXP-017; M = 167 per direction, checked in V6a); each child uses the parent's first 4 samples. Cards: SC-P01 and SC-P02 onset 1, SC-P04 onset 3, SC-P03 (gain 1.02); severities 0.25 / 0.5 / 1 / 2; signs +/- (SC-P03: sign 0). Each child is scored with a copy of the state just before its parent is processed (no update from the child). R = (TP+ + TP-)/(2M), sign-averaged. SC-P04 counts as a detection only if the first alarm is at n3 or n4.
- **Persistent sequences** (within-day evaluation blocks, each direction): window starts at 0-based relative positions 20, 45, 70, 95, 120, 145; length 20 bursts; SC-P01 and SC-P02 transform with onset 1 applied to every burst in the window; severity 1 and 2; signs +/-. Index k = 0..19 within the window.
- **Ramp sequences:** 0-based starts 20, 45, 70, 95, 120; length 50; severity at window index k = 2*(k+1)/50; SC-P01 and SC-P02; signs +/-.
- Persistent and ramp sequences use the **same direction's own-fit-block scales** as single-shot.
- **Short bursts in a window:** the injection is applied to the samples the burst has. If a burst has fewer than n samples, check n is undefined: no alarm at that n, and the burst stays in the denominator.
- Each sequence scenario is replayed independently from the block start at c_0 with the same gate; there is no label-based freezing after injection.
- **Clean/injected pairing rule:** for each detector, the clean replay and the injected replay share the same initial state, the same thresholds and the same processing order; the only difference is the injection. For the persistent and ramp scenarios of this card (SC-P01, SC-P02):
  - Both replays use the same feature path: restricted-loader samples → the same `_transform` → the same per-burst feature computation.
  - The clean replay uses severity = 0. The injected replay also uses severity = 0 for every burst outside the injection window.
  - Initial state, thresholds, sample order, scales and the feature function are identical; only the injected amount differs.
  - This no-injection definition is not applied to SC-P03. SC-P03 keeps its existing rule: gain 1.02 is applied regardless of severity.
  - The base sequential run on normal bursts (threshold, evaluation and validation blocks) uses the same per-burst feature function as the clean and injected replays. The existing feature formulas and the `ModelB` definition are kept; no existing repository file is modified. The common feature function is implemented in the future approved EXP-020 code. The B reproduction checks V2 and V6b remain unchanged; V5 checks the clean replay against the base run.
- **Real data:** frozen protocol, 21 abnormal bursts processed sequentially from c_0. This is a selection-view regression check on already-consumed data, and its use inside KEEP criteria is selection use.

## 8. Metrics and reporting
- **8.1 Normal false alarms:** within-day evaluation-block alarms /176 per direction x budget; achieved threshold-block alarms; validation alarms /120 (frozen protocol).
- **8.2 Real abnormal** (paired per burst, B vs B-TRACK): added / lost / earlier / same / later first alarm; n2/n3/n4 first-alarm distribution.
- **8.3 Single-shot:** R per card x severity x direction x budget; SC-P03 alarm count; n2/n3/n4 distribution.
- **8.4 Sequences** — three separate readouts per detector, per k, per direction x budget x card x severity (persistent) or card (ramp):
  - (a) on the injected replay: detection rate and first alarm (window index k, n);
  - (b) alarms on the clean replay (same bursts, same positions);
  - (c) **additional alarms relative to injection** = alarm in the injected replay and no alarm in the clean replay at the same burst, plus "earlier relative to injection" (injected first n < clean first n at that burst).
  - Readout (c) is never used alone as a fault-detection rate: a lower clean alarm rate can raise it. For tracking arms it also includes alarm changes caused by state moved by earlier injected bursts.
  - Single-shot R and criterion 7(b) are unchanged by this section.
  - Aggregation: the averaged readouts used by criteria 5 and 6b (sign-averaged, averaged over starts) are kept, and results **per start and per sign** are also reported. Directions and budgets are never pooled.
- **8.5 Ramp first alarm** under a **common comparison point** condition (Section 9, criterion 6a), plus the unrestricted first alarm from 8.4(a) so that losses outside the common condition stay visible.
- **8.6 Post-window:** for persistent and ramp replays, alarms in up to 20 bursts after the window end (bounded by the block end), injected vs clean replay, with denominators, for every detector. Purpose: detect false alarms caused by a center that moved during the fault. For B-TRACK this readout is KEEP criterion 8; for B and NOGUARD it is diagnostic.
- **8.7 Gate diagnostics** per n and per block (fit in-sample, threshold block, evaluation block, validation, abnormal recording), reported separately for clean replays and for persistent/ramp replays: evaluable count, pass count, block count, longest consecutive block run, center movement d = sqrt((c - c_0)^T P_n (c - c_0)) at block end and its maximum within the block. In injected replays, pass/block counts are split into injected-window bursts and other bursts. Labels and scenario membership are used only for this classification, never for updating.
- **8.8 Mean-shift contribution diagnostic** (uses future information; descriptive only; never used for the model, the gate or any adoption decision). Per n and per within-day direction, with the same B standardization and precision P_n:
  - E = mean D² of the evaluation block's evaluable features scored with the fixed B center c_0;
  - O = mean D² of the same evaluation features scored with that evaluation block's mean center (mean of z over its evaluable bursts);
  - F = mean D² of the fit block's evaluable features scored with the fixed B center c_0 (checked by V2-F);
  - numerator E - O, denominator E - F, ratio (E - O)/(E - F); if the denominator <= 0 the ratio is marked undefined. Report E, O, F, numerator, denominator and ratio.
- **8.9** All counts carry a denominator and unit (bursts, checks, scenarios).

## 9. KEEP criteria (B-TRACK only; all must PASS)
Definitions: "loss" = B minus B-TRACK in percentage points (positive = B-TRACK worse). "Both budgets" = 1/120 and 6/120. "Both directions" = forward and backward within-day.
1. **Real:** among the 18 bursts B detects, 0 lost and 0 later first alarms, at both budgets.
2. **Within-day evaluation-block false alarms** <= B, both directions, both budgets.
3. **SC-P03 alarm count** <= B, both directions, both budgets.
4. **Single-shot R loss** <= 2 pp for every SC-P01 / SC-P02 / SC-P04 severity, both directions, both budgets.
5. **Persistent**, readout 8.4(a), per card x severity (sign-averaged, averaged over the 6 starts), both directions, both budgets: loss <= 2 pp at k = 0, for the mean over k = 0-19, and for the mean over k = 10-19.
6. **Ramp:**
   - **6a. First-alarm non-loss under the common comparison point condition.** For each ramp scenario (start, card, sign) x direction x budget:
     - Comparison points C = {(k, n): k in 0..49, n in {2,3,4}, burst k evaluable at n, and in the clean replay of B AND in the clean replay of B-TRACK no check <= n at burst k exceeded its threshold}. NOGUARD does not enter this definition.
     - Order points by (k, then n). f_B = first point in C where B's injected replay has check n exceeding its threshold; f_T likewise for B-TRACK. Both use the same C (same targets and same denominator |C|).
     - MET if f_B does not exist, or f_T exists and f_T <= f_B. NOT MET if f_B exists and (f_T does not exist or f_T > f_B). NOT VERIFIABLE if C is empty.
     - Report counts MET (split into "B detects within C" and "B does not detect within C"), NOT MET, NOT VERIFIABLE, and the sum of |C|, per direction x budget x card.
     - 6a PASSES if NOT MET = 0 and NOT VERIFIABLE = 0. If NOT MET = 0 and NOT VERIFIABLE > 0, 6a is NOT VERIFIABLE (not a pass).
   - **6b. Late ramp:** readout 8.4(a) detection-rate loss <= 2 pp for the mean over k = 25-49, per card (sign-averaged, averaged over the 5 starts), both directions, both budgets.
7. **Gain (at least one of):**
   - (a) Forward within-day false alarms <= 0.75 x B at both budgets, applied only where B > 0 (B = 8 and 22, so <= 6/176 and <= 16/176); or
   - (b) one combination in {SC-P01, SC-P02, SC-P04} x {severity 1, 2} where single-shot R gains >= +10 pp in both directions and at both budgets.
8. **Post-window non-increase (B-TRACK).** Unit cell = scenario (persistent: card x severity; ramp: card) x start x sign x direction x budget.
   - Post-window = from the burst after the window end, up to 20 bursts, truncated at the block end.
   - An alarm is a **burst-level policy alarm**: a burst counts 1 if any evaluable check n in {2,3,4} exceeds its threshold with strict >; several exceeding checks are not double counted.
   - The clean replay and the injected replay are compared on the same post-window burst set and the same denominator.
   - The cell passes if the post-window alarm total of B-TRACK's injected replay <= the post-window alarm total of B-TRACK's clean replay (same scenario, start, sign, direction, budget).
   - No averaging across starts, signs or scenarios to offset a violation; no overall-mean 2 pp allowance.
   - Report per cell: both totals, newly appearing alarms (injected yes, clean no), disappearing alarms (clean yes, injected no), and the actual denominator. The decision uses the total comparison.
   - A cell with 0 post-window bursts is NOT VERIFIABLE.
   - Observable post-window length: the last persistent start (145) has only 11 post-window bursts and the last ramp start (120) only 6; all other starts have 20.
   - Planned cells: persistent 2 cards x 2 severities x 6 starts x 2 signs x 2 directions x 2 budgets = 192; ramp 2 cards x 5 starts x 2 signs x 2 directions x 2 budgets = 80; total 272.
   - Criterion 8 PASSES if every cell passes; it is NOT VERIFIABLE if no cell fails and at least one cell is NOT VERIFIABLE; otherwise it fails.

**Outcome:**
- **KEEP** only if criteria 1-8 all PASS.
- **KILL** if any criterion fails.
- **NOT VERIFIABLE** if no criterion fails but at least one is NOT VERIFIABLE. NOT VERIFIABLE is never treated as KEEP.
- NOGUARD gets no outcome; it is reported for diagnosis only.

## 10. Wording rules
- KEEP through 7(a) only: "false-alarm improvement candidate".
- KEEP through 7(b): "synthetic additional-detection improvement".
- "Earlier detection" may be claimed only if, on the real record, paired earlier > later and criterion 1 holds; and it is worded "observed in this record".
- Real-data results are "observed in this record (one recording, k/21 bursts)", never a field rate.
- Synthetic results are generator-conditional.
- Readout 8.4(c) is never reported as a detection rate.

## 11. Pre-registered predictions (written before running)
- Forward false alarms may decrease; uncertain.
- The gate may block tracking under real drift (diagnosed against NOGUARD with 8.7 and 8.8).
- Single-shot R changes stay within +/-2 pp.
- NOGUARD loses more than B-TRACK on sequences.
- Real bursts 20 and 4 are the most at risk of loss or delay.

## 12. Stop conditions
- Any V1-V7 failure (including V2-F, V6a, V6b): stop, report, do not read results.
- Any need to change scope, data use, criteria, lambda, gate level, or the submission path: stop and propose.
- Ordinary implementation choices and bug fixes in new code are handled autonomously and logged in `research/experiments/EXP-020/run_record.md` (new file, written only during the approved run).

## 13. Reference files (read-only; SHA-256 at base commit unless noted)
| File | SHA-256 |
|---|---|
| `src/kamp/exp004_failure_readout.py` | `0be0906b105fa7fc380d05f0ba45ad29d0ca230292e81352c1566387b0355553` |
| `src/kamp/exp003b_r2_table_revised.py` | `ee4fc57ac614f8acbe330731dfe8a7368ee02ccf896c1cc0923f8275595b534e` |
| `src/kamp/exp010_robustness.py` | `013454b77e40fa78960ea24605e5b50305ce77b66c53cc3bc1f13e002a3f708f` |
| `src/kamp/synth/prefix_scenarios.py` | `cfea0add3f35a5263a1abd8f756e9d11b2b899ed25567c5bab9e247a728f7ac9` |
| `src/kamp/exp017_p3.py` | `57e50f0c248173856c6d3049b7d774a2f7a95825ea1316cf42aa988bd46e1240` |
| `src/kamp/exp018_p4_audit.py` (untracked, EXP-018) | `47fe90e7dbd573555a630c4d83dde8a62c373b318ad54316761bb730939201e3` |
| `results/exp017/generator_params_forward.json` | `728f7ec2229883c3921ba3407c68c5634000a0c7deaf0a4c405e3ab0aa8467d0` |
| `results/exp017/generator_params_backward.json` | `348241a42de46e79a129621bbfbe1bd3ca32b8d7fb2ae51fbc8c7eb0411bd10f` |
| `results/exp017/synthetic_case_alarms.csv.gz` | `a354eddeddc60411ddbc172cfb7c38370519614944d356e796d1f961d8918e21` |
| `results/exp017/synthetic_detection_rates.csv` | `781b37646690dfeba336229b5509adfd58e382a2efe3a443a53481efba9a38e9` |
| `results/exp017/real_frozen_protocol_compare.csv` | `e0fd0072a6fe12301a287023bbca72d5f60dd0cc3a601c26bfabf1f326f79c27` |
| `results/exp018/run1/A10_abnormal_missed.csv` (untracked, EXP-018) | `db0e93e28adf5d28581ce64ce5b6276aac701c826154c0a0e55131feec8f32dc` |
