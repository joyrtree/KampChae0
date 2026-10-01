Review target: SC-P01–P04 v1 and EXP-014 v1, execution scope 2026-10-01; independent pre-outcome design review.

**Recommendation: REVISE before model training.** [VERIFIED: inspected artifacts below] The bounded run has execution authorization through the latest direct user instruction; the earlier PLAN hold in STATE.md is superseded for this scope. This review is not a team gate approval or a performance verdict. It protects R2/R3/R5 and the existing B fallback.

## Exact inputs and independence

Parent upstream: `017ca1743e4b1f71c2bf49919a682aadcba4cc31`; isolated snapshot HEAD at review: `9961ff417096653c999993cc8a4f79b424296361`.

| Artifact | SHA-256 at initial review |
|---|---|
| `research/g4/EXECUTION_SCOPE_2026-10-01.md` | `bdce7f195b9d4522268d92f539d5c4dd57035da5a751374a7cacc1e2f64245e3` |
| `research/g4/scenarios/SC-P_v1.md` | `e20c07b690c41f0a8e998f8019a8ed8942fdf9ab525780fd21ec3dfc45659119` |
| `research/experiments/EXP-014/card.md` | `899a86141f1e04a4f8d593d2947965e66ed010da570d5eb6031ca933bb86f342` |
| `data/processed/split_manifest_v1.csv` | `214cbfe2b5f3d5c57af318797749f27f8cfe25af1ad1c913966effa021cbde10` |

Accessed: target files; `.claude/agents/critic.md`; COMPETITION.md, CLAUDE.md, STATE.md; DATA/EVALUATION/CLAIMS/SYNTHETIC/CREATIVITY rules; synthetic/evaluation skills and generator/paired contracts; G4_HANDOFF template; EXP-013 card; existing features/data-audit/loading and paired-error code; frozen manifest; raw hash checks and normal training-prefix data. Historical results quoted by STATE.md were visible as context. No Lead scores or new candidate outcomes were accessed; none existed at initial review. Producer code/cards were not edited.

## Decisive objections

| ID | Affected claim | Severity | Smallest decisive check / correction |
|---|---|---|---|
| DP-01 | Causal, value-grid-safe synthetic inputs | BLOCKER | Specify and hash `canonicalize(parent) -> inject -> canonicalize(child)` using the shared function. Compare finalized channel arrays: unchanged channels/pre-onset prefixes exact; modified values on the same lattice; realized delta within the snapping bound. Define training visibility from actual finalized prefix equality, separately from nominal `n >= onset`. Keep all metadata outside X. |
| DP-02 | Reproducible fair loss comparison | BLOCKER | Freeze the machine manifest before training: each card/use mode, eligible IDs and exclusions, training negatives, P01/P02 severity/sign/onset mixture and class/parent weights, P03 use, and P04 evaluation-only status. Specify the SYN-LR distance, reference, normalization, quantile and tie rule; LfF CE timing/epsilon; VLFF floor and reduction denominator. Architecture/epochs alone do not define the experiment. |
| DP-03 | Complete denominators and sequential abstention | BLOCKER | Declare the synthetic estimand conditional on parent length >=4 and retain counts of excluded parents separately. For real controls/reporting and normal threshold fitting, retain every original parent: undefined checks make no new alarm; an earlier alarm persists if a later prefix is undefined. Emit the common case schema, explicit abstain/score/probability missingness, and reject missing/duplicate/mismatched cases before pairing. Do not silently intersect coverage. |
| DP-04 | Probability/likelihood meaning, R2 | MAJOR | CE with hard labels targets the synthetic sampling posterior; soft-label BCE targets the conditional mean of the revised label. For fixed detached weights, weighted BCE targets `E[wY|X]/E[w|X]`; adaptive LfF weights give an evolving training objective, not a demonstrated hard-label posterior. Name outputs accordingly and check Brier/reliability on a common hard-label development distribution with its prevalence and parent weighting. Keep the frozen real B/Platt target and synthetic track distinct. “Uncalibrated” alone does not resolve target mismatch. |
| DP-05 | Success/rejection and prefix-absent errors | BLOCKER | An onset3 n2 child has scenario_label=1; its alarm is not a false positive under that label. Report its pre-onset alarm rate separately, plus true normal-parent false alarms and observed-prefix detections. Freeze the exact grid cells, per-seed aggregation, minimum improvement and counter-loss tolerance; “no material loss” is undefined. Test P03 ceiling and P02/P04 regressions at both declared budget caps with achieved alarms/exposure. No pooled severity win or post-outcome criterion choice. |
| DP-06 | “Original LfF”, bias removal, intervention contribution | MAJOR | Name SYN-LFF a binary MLP implementation of the paper-equation loss unless official implementation parity is verified. Specify independent bias/main initialization and detached weights; check the GCE gradient factor `p_y**q` and BCE numerically. Log bias/main loss and weights separately for normal, observed-positive and identical-prefix-positive cases. A bias learner failing on contradictory identical labels establishes supervision difficulty, not a spurious physical attribute. VLFF changes both visibility suppression and a .25 floor: attribute a gain only to the bundled objective unless a simple visibility-masked CE/floor ablation separates them. No extra branch is required if claims stay bundled. |

## Checks already recomputed

[VERIFIED: read-only Python check using `kamp.data_audit.check_integrity`, `kamp.features.load_manifest`, `load_canonical_bursts`, `v_n_for_recording`] Both raw hashes match. Parent IDs inherit the frozen raw splits; these ranges are disjoint subdivisions, not independent recordings.

| Role | Original parents | n4 eligible | n4 excluded | n2 / n3 eligible |
|---|---:|---:|---:|---:|
| Training 0–219 | 220 | 211 | 9 | 218 / 214 |
| Development 220–351 | 132 | 123 | 9 | 130 / 127 |
| Development-budget 352–411 | 60 | 57 | 3 | 57 / 57 |
| Locked 412–471 | 60 | 59 | 1 | 59 / 59 |

The 60-parent development budget remains **0/60 and <=3/60**, with resolution 1/60, not 0/57 or 3/57. Fit full checks 2/3/4 in N-to-2 order using strict `>` and save threshold traces. The final real policy may refit thresholds on all original 120 validation normals only after model/config selection freezes; that is a distinct operating point and must be labelled. It does not make the already-consumed real report blind.

[VERIFIED: same read-only check, training parents only] Prefix4 channel-mean sample SDs are AI0 `0.03814213143815449`, AI1 `0.04182556028522629`, AI2 `117.14730193151017`. The smallest nominal s=.25 offsets exceed their canonical grids, so complete snap erasure is not expected for P01/P02 on this exact grid. DP-01 remains necessary to prevent a new off-grid cue and to test realized visibility rather than assuming it.

Recompute commands: `sha256sum research/g4/EXECUTION_SCOPE_2026-10-01.md research/g4/scenarios/SC-P_v1.md research/experiments/EXP-014/card.md data/processed/split_manifest_v1.csv`; read-only Python via `PYTHONPATH=src` and the functions named above. No training, generator BUILD audit or paired outcome calculation was run by this reviewer.

## Literature and allowed interpretation

[LITERATURE] [LfF, NeurIPS 2020 §3](https://proceedings.neurips.cc/paper/2020/file/eddc3427c5d77843c2253f1e799fe933-Paper.pdf) specifies GCE and relative CE difficulty for two jointly trained classifiers. The proposed binary feature MLP can adapt that loss; it does not reproduce the original datasets, architectures or establish the original bias premise. Original official train.py/config fetches were unavailable during this review; EMA/class-normalization parity was not independently verified.

[LITERATURE] [CAPMix v1 §III-D](https://arxiv.org/html/2509.06419v1) combines DTW label revision, CutAddPaste and TCN dual-space mixup; its text/Eq.6 and Eq.7 disagree on the distance boundary sign. An explicitly frozen feature-distance quantile comparator is defensible as CAPMix-inspired only. No full CAPMix or IMPACT reproduction claim is supported. Constant offsets and single-sample pulses are statistical perturbations; no 10 Hz physical spectrum, fault law, real progression or field lead time follows. P03 equipment-negative status is an assumption to stress, not verified harmless calibration.

## G4 handoff

Status: WRITTEN, design REVISE; generator/model outcomes unreviewed. Next eligible work: producer clarifies DP-01/02/03/05, freezes revised card/config hashes, then produces the deterministic generator/provenance audit for independent recomputation before model use. DP-04/06 must be reflected in metrics and claim wording. Latest execution authorization already covers these bounded revisions; no redundant permission request is needed. Any changed card/config invalidates review only for the changed portions. Retain generator-conditional, parent-separated evidence and retrospective real evidence in separate tables; no performance or team acceptance conclusion exists yet.

## v1.1 pre-outcome re-review

[VERIFIED: artifacts inspected and test executed, 2026-10-01] Revised scenario hash `f77ae453420d52920bb129587ba37d59e7aed8b2f82849f2a244393362d44353`; EXP-014 hash `95a4ae9128517a9ccf21533027401ed0174483eec1bc5d3040156fda5207d1ed`; `src/kamp/prefix_models.py` hash `1a93731dac52a54d3b24a8d3af22f70135e0238fc8f722dc6cedba21049df80a`; `scripts/test_prefix_models.py` hash `951db8f4d0645a056c878faba28595a1790972107873db75ae70ec3f3a3a5391`.

Command independently run: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python scripts/test_prefix_models.py` — **3 tests passed**, covering BCE/GCE finite-difference gradients, seed identity, zero masked-positive weight mass and identical-input predictions. Code inspection confirms the instantaneous detached CE ratio uses pre-update predictions, bias/main seeds differ, the GCE gradient is `p_y**.7 * BCE_gradient`, reductions remain `/128`, and SYN-VLFF floors weights before masking invisible positives. Inference receives only standardized feature arrays. Training RNG and balanced batch construction are identical across modes for a common seed. These checks validate loss primitives, not end-to-end feature/manifest isolation or performance.

Disposition: DP-01/02/04/06 addressed at the design/loss level by finalized canonicalization/visibility, frozen mixture and explicit distance/loss rules, separate objective estimands and the essential SYN-VCE rival. Generator/integration audit is still required. DP-03 remains open until all-parent budget/real abstention and matched per-prefix fit IDs are explicit. DP-05 remains open: the unchanged original success text still calls alarms on positive-but-absent prefixes false positives, and the P04 loss tolerance/grid/seed aggregation remains unspecified. Recommendation remains **REVISE before training** for those two bounded clarifications; no new permission or model branch is requested.

## v1.2 pre-outcome disposition

[VERIFIED: revised card/config inspected, 2026-10-01] EXP-014 card hash `3b69ad5ebc500b9dc1fc305aa29bc62354f7a2692f4e1af0af40ef197a3975e9`; scenario hash remains `f77ae453420d52920bb129587ba37d59e7aed8b2f82849f2a244393362d44353`; `configs/prefix_study_v1.json` hash `048f7c5764b11d4de124646fccf2cb9a00b22009220ae6bf45cbe525271a3874`.

Recommendation: **ACCEPT the revised design for this bounded diagnostic run**, conditional on independent generator/provenance and end-to-end integration invariants before model use. This supersedes the initial REVISE recommendation for the recorded versions; it remains a critic recommendation, not a human gate decision or scientific outcome. The appended v1.1/v1.2 contracts govern where they conflict with the original v1 text.

DP-03/05 now close at design level: all real/budget parents remain exposed, only absence of every evaluable check gives full-policy abstention, comparator fit IDs match at each prefix, absent-positive alarms have separate terminology, and numerical cellwise tolerances/parent-and-seed averaging are frozen at both budgets. Chronological checks refit scaler and generator scales on their own fit block and retain all 176 report parents. Preserve prior alarms if a later check is undefined in the actual sequential implementation. When claiming a benefit against CE/VCE, apply the same P01/P02/P04 detection and P03 alarm constraints against those comparators too; a benefit accompanied by an unacceptable counter regression is not added utility.

No candidate training/selection outputs were read for this disposition. Next: generate the frozen scenarios, validate hashes/provenance/value-grid and exact prefix2 equality, verify whitelist/all-parent score coverage and threshold traces, then run the authorized EXP-014 configuration. A later audit must name actual commands/results; these design dispositions do not substitute for executed invariants.
