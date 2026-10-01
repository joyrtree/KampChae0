Review target: EXP-015 v3 plus pre-execution EMA/coverage/gain-route amendments, card SHA256 `9ad876572d2a63d861cd7f198e0e8df9cb6984622ee71ebfe9bfafd201edcee8`.

Independent critic, 2026-10-01. **ACCEPT for the authorized corrective scientific run at this snapshot. No remaining decisive blocker.** This is technical/design readiness, not evidence that the correction works. v1/v2 corrective designs were not executed. I inspected source/code/configuration and ran artificial fixtures only; no KAMP corrective model was trained and no corrective, locked, or retrospective candidate outcome was read. Producer files were not edited. The two defects found independently below were corrected by the producer before scientific execution.

## Executed official-source path

Independently re-fetched all **13 pinned files** from the official repositories' exact commit URLs, compared remote bytes to the cache, recomputed Git blob SHA and byte counts, and confirmed the cache is ignored. Pins: LfF `e66796ec117ea52d2e44176055b7ef7959680a1b`; CAPMix `5bac9060042ca35bdef5427267deeaea127ded38`; IMPACT `6379f43e9719a79ac982b7b31363e75bfbcae340`. These are implementation-derived adaptations; the original image/time-series architectures, source environment and full framework parity are not claimed.

`paper_code.py` executes unchanged original LfF GCE and EMA definitions, the original EMA/class-normalization/relative-weight statement block, and original MLP forward with the declared float-input/layer changes. The fresh source teacher has independent GCE updates. Source-based OCE/OVCE/OLFF share inputs, initializer seeds, optimizer, batches and fit IDs; historical EXP-014 models are not presented as optimizer/architecture-matched source baselines. The official CAPMix mixup body executes after its two declared sampling substitutions, including waveform, frozen final-encoder latent and teacher-own-latent mixtures. IMPACT's unchanged `hvp` is called for each basis direction of the actual 17-coefficient head Hessian used for influence. The exact inverse, BCE objective, normal-only reference, frozen encoder and final one-head inference are explicit substitutions.

## Independently found blockers and disposition

- **SC-1 — actual source runtime, BLOCKER, CLOSED.** Float64 CE losses assigned into original float32 EMA buffers failed with `RuntimeError: Index put requires the source and destination dtypes match`. The original producer test used float32 losses and missed it. Producer now casts detached CE at the EMA boundary, retains the unchanged EMA class and converts weights back to network dtype. The new float64-to-original-EMA fixture passes; the card declares the boundary.
- **SC-2 — incomplete evidence acceptance, BLOCKER, CLOSED.** The first gate accepted my artificial normal-only table with no target, weak, P04 or P03 evidence. Producer now requires the full three-prefix/two-budget/three-seed grid, all ten source/head modes, unique cells, finite bounded rates and positive/equal exposures. My independent fixtures reject missing weak/held cells, missing OLFF seed, normal-only data, unequal exposure and a held `.25` detection regression exceeding `.02`.
- **SC-3 — acceptance route mismatch, BLOCKER for a faithful verdict, CLOSED.** Code originally used only strict normal benefit while the card retained an alternative minimum-strength route. v3 now prospectively narrows acceptance to fewer evaluation-normal alarms at both budgets against every nominated rival, with all counter/target constraints and both chronological directions. Strength curves remain diagnostic; no post-outcome route choice is authorized.

## Independent decisive verification

Commands run successfully:

```sh
PYTHONPATH=src python scripts/test_paper_code.py
PYTHONPATH=src python scripts/test_prefix_sequential.py
PYTHONPATH=src python scripts/test_g4_g5_gate.py
PYTHONPATH=src python research/reviews/EXP015_v3_independent_checks.py
```

The producer's 5 source, 3 sequential and 1 gate unit checks pass. The separate critic fixtures spy on the real pinned IMPACT function, require **exactly 17 identity-basis HVP calls**, compare its Hessian to the analytic objective and check signed influence by infinitesimal upweight/refit on artificial soft-target rows. No training waveform is used.

The independent construction fixture mocks parent retrieval to avoid all real signal access. It verifies an onset-3 child has zero n2 positive mass, a finalized `.0001` child change whose half-mix rounds back to its parent receives zero input-mixture mass, a surviving mixture retains mass, all channels before onset remain identical, and P03/P04 are excluded from training preparation. Latent teacher CE equals the teacher's own averaged logit, not a foreign encoder's latent. Final head construction removes the teacher. The final score path uses only the frozen feature encoder, head and train scaler; no metadata/reference/teacher enters inference.

The runner supplies train `0–219`, reference `220–285`, report `286–351`, threshold `352–411`; both chronological directions regenerate from their own fit parents and retrain the entire source representation. Threshold/report raw frames are subset before scoring. Full normal denominators include undefined prefixes/abstentions, and shared policy fitting uses the registered budgets. P01/P02 onset-1 `.25/.5/1/2`, held P04 and P03 guards are enforced per cell against each nominated rival. Onset-3 sensitivity remains separate. Prediction configuration hashes are bound explicitly to the new configuration.

The signed post-normalization cell guard, exact target/depth-cell mass conservation and shuffle distribution remain in code. This is a local first-order normal-BCE redistribution guard; individual harmful points can gain weight, finite refits can increase reference BCE, and thresholded alarms are not certified. Realized reference BCE and its difference from the uniform head are saved as diagnostics without changing optimization. Teacher difficulty does not establish a generator artifact. Soft synthetic targets/probabilities and mixed representations do not establish physical-fault realism or field-health calibration.

## Reviewed snapshot

| File | SHA256 |
|---|---|
| `src/kamp/paper_code.py` | `fe1b2860839400c7538f1a80290391eeb374f3e76ba22e3ddd09eae9773777f9` |
| `src/kamp/source_training.py` | `f745b56ee48dfd6a08fb8a5119626c57364aa0500baf746314c8e65d11634f5d` |
| `src/kamp/prefix_sequential.py` | `562d023f52e2b26bafc93ce9e53f4490a0937eccd9566b45a0f21cc5ed91790d` |
| `src/kamp/g4_g5_run.py` | `1550f625426ea2295794ae224e664482e3ce8ba3513f574ee4bbbeed6f8c0502` |
| `src/kamp/prefix_study.py` | `e2aeeb2f710e87e6c8eb7386182250af18a76f59259cf75497871eab4ee75989` |
| `configs/paper_sources.json` | `b1adafe67aadd2af86f932c9440bfcafc5b1a8abc9636e2f311c2aa9234e73c2` |
| `configs/prefix_sequential_v2.json` | `b6baa780bf58a86f571bf19e76bcdb7158cac61b70ca1b3769270312412fa574` |
| `scripts/test_paper_code.py` | `740f770481891febdeb5bacc3ace0aae21c79f431cdb116446b508a458b88cdc` |
| `scripts/test_prefix_sequential.py` | `1a865929a18e4b7793c7d86df98cb3d36eaf4261722a263799f1cd50497df3f8` |
| `scripts/test_g4_g5_gate.py` | `fc7801599d52d9fd17caf45dfe115a5db725c6c843489e7280329527550f68e5` |
| Independent fixture script | `2bef052ea965fa374c43f09cd8c54bcdfb905a7bd3c2a78930a3e6ecf5db21ad` |

Handoff: execute the fixed correction and chronological controls, preserve failures, then obtain result/gate review before interpreting scientific support. Final-read artifacts remain governed by the freeze and retrospective limitations; this pre-run source/code audit does not declare a G4 success or close G5.
