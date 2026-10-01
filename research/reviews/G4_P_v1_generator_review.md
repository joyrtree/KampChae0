Review target: `prefix_scenarios_v1`, SC-P01–P04 v1.1, EXP-014 v1.2; independent construction and pre-model integration audit, 2026-10-01.

**Verdict: ACCEPT for model use within the authorized bounded diagnostic run.** [VERIFIED: independent assertions below] Construction conforms to the reviewed cards; no remaining construction/integration blocker was found after the development-score boundary correction. This validates implementation and isolation, not detector utility, physical fault meaning or a human gate decision.

## Exact inputs and access

| Artifact | SHA-256 |
|---|---|
| `src/kamp/synth/prefix_scenarios.py` | `cfea0add3f35a5263a1abd8f756e9d11b2b899ed25567c5bab9e247a728f7ac9` |
| Final inspected `src/kamp/prefix_study.py` | `fa102ac5c26af2ebda366e081097d42d376ecdb563ce9c1b32eed45734791736` |
| Generator `config.json` | `73232f2a46c31ac21f16435d8cda12f44bf16823fa3be866c30084ca5f9a6872` |
| `data/generated/prefix_v1/scenario_manifest.json` | `9635cd2eec46b431dfc6bddee89b0902f7d872a70890b51feeb754c9ed7609dd` |
| Study `configs/prefix_study_v1.json` | `048f7c5764b11d4de124646fccf2cb9a00b22009220ae6bf45cbe525271a3874` |
| Scenario card | `f77ae453420d52920bb129587ba37d59e7aed8b2f82849f2a244393362d44353` |
| EXP-014 card | `3b69ad5ebc500b9dc1fc305aa29bc62354f7a2692f4e1af0af40ef197a3975e9` |

Accessed the generator/study source, generated config/manifest/metadata/payloads/exclusions, shared canonicalizer/features, original B/policy/threshold source, immutable raw-file hashes and normal parent signals, plus the rules/contracts and design review recorded in `G4_P_v1_design_review.md`. **Locked payloads were explicitly read only to verify construction invariants. No trained candidate predictions, candidate outcomes or model-selection scores were accessed.** Abnormal raw content was not used; its immutable file hash was checked. This reviewer did not produce or edit generator/model code or cards.

## Independent recomputation

Checks ran as assertion-based inline Python commands using `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -`. The producer's `audit()` was not called as the basis of the verdict. The reviewer independently reconstructed each formula from the original canonical normal parent, fitted scales from the permitted training parents, and called the shared canonicalizer only after constructing the nominal change. `build()` was used solely for a temporary-directory byte regeneration.

[VERIFIED: first independent command]

- `check_integrity()` passed both immutable raw hashes; the G1 manifest hash remains `214cbfe2b5f3d5c57af318797749f27f8cfe25af1ad1c913966effa021cbde10`. Every saved input/output hash and the manifest sidecar match current files.
- Scales use exactly 211 eligible original normal parents in 0–219, with ddof=1 on their prefix4 channel means: AI0 `0.0381421314381545`, AI1 `0.04182556028522628`, AI2 `117.14730193151019`. Exact saved scale/parent-ID equality passes. No abnormal-derived parameter or donor exists.
- Every child exactly matches the independent nominal formula followed by `kamp.data_audit.canonicalize()`. Re-canonicalizing every saved sample is idempotent. This simultaneously verifies unchanged channels, pre-onset equality and the P04 sample3-only modification. Per-child signal/timestamp hashes and all retained first-four timestamps match the parent. Original full length is metadata; only the declared four samples are saved.
- All finalized tensors are finite. Actual equality-derived changed/visible flags and maximum deltas match metadata at n=2/3/4. All **9,112 onset3 children** have bit-identical prefix2 to their normal parent, including held P04 cases. No positive injection is wholly erased by quantization.
- Case IDs are unique; every eligible real parent has exactly one role; sibling/donor separation and frozen G1 raw-split inheritance pass. Original equipment labels remain 0. P03 is negative/stress-only; P03/P04 are absent from training and have `training_eligible=False` in held roles. Family/severity/sign/onset coverage is complete.
- Synthetic features at every prefix exactly match the original `v_n_for_recording()` 15-column order, with maximum absolute difference **0**. Replacing samples after n=2/3 with arbitrary values leaves that prefix's features unchanged. Metadata/timestamps remain outside the signal feature tensor.
- Default `load_cases()` exposes training/development/budget cases and **zero locked cases**. Regeneration in an independent temporary directory yields **13/13 byte-identical tracked files**, including the manifest and sidecar.

| Role | Planned real parents | Eligible | Excluded short | Generated children |
|---|---:|---:|---:|---:|
| Training 0–219 | 220 | 211 | 9 | 6,752 |
| Development 220–351 | 132 | 123 | 9 | 5,043 |
| Budget 352–411 | 60 | 57 | 3 | 2,337 |
| Locked 412–471 | 60 | 59 | 1 | 2,419 |
| Total | 472 | 450 | 22 | 16,551 |

[VERIFIED: same independent command] Own-fit chronological generation also passes. Forward scales derive only from 129 eligible parents in 0–131; reverse scales only from 123 eligible parents in 220–351. Both constructed sensitivity source ranges contain 167 n4-eligible parents and use P01/P02 only by default. Their scale vectors differ from the primary fit and independently match the own-block calculation. This does not make the resulting recordings independent field observations.

## Integration objections and resolution

| ID | Affected claim | Severity | Decisive check and disposition |
|---|---|---|---|
| GI-01 | No locked/retrospective candidate scoring during development | BLOCKER, RESOLVED | Initial study scored all 599 normals before slicing. Final inspected code subsets raw frames to 0–411 before `score_raw()`. An independent infrastructure fixture intercepted that call and asserted each input frame has exactly 412 parents with maximum ID 411. No real candidate model was fitted or scored by this fixture. |
| GI-02 | Full-policy budget and trace reproducibility | MAJOR, RESOLVED | Initial export omitted amendment trace fields. Final export retains descent order, shared q/thresholds/count and per-prefix ranks lowered. The fixture retained all **60** budget parents, reached its artificial caps 0/60 and 3/60, and saved those fields. These are fixture checks, not detector performance results. |

[VERIFIED: second independent inline Python command] The fixture also verified all 132 real development parents remain in every prefix/budget cell, common output fields are present, no prediction identity duplicates exist, and generator `dev` becomes evaluation `development`. Original raw feature frames contain all 599 parents; actual fit-eligible IDs in 0–219 number **218/214/211** at n=2/3/4 for both B and MLP. An artificial policy case alarming at n2 but undefined at n4 retains its n2 alarm and does not become fully abstained. This checks the required causal abstention convention without inspecting candidate outcomes.

## Handoff and claim boundary

Status: VERIFIED construction and infrastructure; eligible next action is the frozen EXP-014 model run. Record this independent review in the handoff; the generated manifest's historical `PENDING_CRITIC` text is a producer-status snapshot and must not be promoted to scientific acceptance. Do not mutate the frozen generated payload just to change that label.

Before interpreting outcomes, complete the predeclared per-family/severity/onset reports, seed summaries, probability-target/reliability diagnostics, paired-error checks and own-fit chronological control runs. The paired helper's standard cell omits onset, so run it on onset1 and onset3 separately (or explicitly separate those families) to preserve the approved primary/sensitivity distinction. Fixed offsets can supply easy level cues; any utility remains conditional on this generator, with P03/P04 regressions and the SYN-VCE rival reported. No physical law, full CAPMix/IMPACT reproduction, fresh real validation, independent failures or real lead time is established by this audit.
