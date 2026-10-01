Review target: recovered EXP-015 v3 at commit `bc5550ca67f7f1424fc95b823798e955b8dad6b9`, card SHA256 `9ad876572d2a63d861cd7f198e0e8df9cb6984622ee71ebfe9bfafd201edcee8`, and the exact code/assessment snapshot below.

Independent critic, recovery review performed 2026-10-01. **ACCEPT for readiness of the identical authorized source-configuration rerun. No remaining decisive execution blocker.** This is a fresh code/design assessment after restoration, not scientific acceptance, a certified primary result, or permission to select a G5 winner. The lead will preserve this corrected snapshot remotely before execution. No producer code, card, configuration or result was edited by this critic.

## Scope and recovery honesty

I read the restored implementation, source manifests, EXP-015 v3 amendments, EXP-016 prospective card, post-observation objective amendment, owning competition/evaluation/data/synthetic/claims rules and paired contract. I executed only artificial-array unit checks; mocks prevented real signal retrieval in the independent construction and loss fixtures. I also recomputed byte hashes of the 13 cached official files, eight generator-input dependencies and eleven generated payload files. Hashing the locked payload verifies construction integrity without decoding its values or scoring a candidate.

At review time the recovered primary `models.json`, `results.csv`, `predictions.csv.gz`, `development_verdict.json` and EXP-016 `freeze_manifest.json` did not exist. This critic never reached a primary-output read before the outage. The earlier lead-reported negative primary findings remain **[TRANSMITTED]**, recorded in `EXP015_v3_recovery_note.md`; this review does not reconstruct or certify them. The original alarm-first gate remains distinct from the user's later normal-loss priority. Agreement or disagreement on rerun must be recorded explicitly, without erasing the original failed read.

## Decisive checks and dispositions

- **REC-1 — restored official-source execution and numerical boundary, previous BLOCKER, CLOSED at this snapshot.** All 13 cached originals match pinned Git blob SHA and byte count by an independent calculation. Restored `paper_code.py` and `source_training.py` match the historical reviewed SHA256. The unchanged source GCE, EMA and class-normalization block execute; the float64 CE to original float32 EMA boundary fixture passes. The declaration remains an implementation-derived adaptation, not full LfF/CAPMix/IMPACT reproduction.
- **REC-2 — restored scientific gate completeness, previous BLOCKER, CLOSED.** The independent complete-grid fixture passes and rejects missing weak/P04 evidence, missing source seed, normal-only evidence, unequal exposure and a held `.25` detection loss exceeding `.02`. The gate still requires all ten source/head modes, three seeds, prefixes2/3/4, both budgets, complete positive/counter cells, finite rates and equal positive exposure. It retains strict normal-alarm benefit against every nominated rival at both budgets for primary acceptance; the loss amendment does not rewrite this registered test.
- **REC-3 — loss assessment silently deleting an all-undefined source group, BLOCKER, CLOSED.** The earlier artificial all-NaN fixture reproduced a disappearing model group. Restored `normal_loss_readout.py` now skips only `B-MATCHED.s0`, requires all180 source-mode/seed/prefix/budget groups and matching fixed model states, and rejects an all-undefined source group. A model with no valid loss cannot disappear from the comparison.
- **REC-4 — clipped or selectively reduced high normal loss, BLOCKER if present, CHECK PASSES.** My complete artificial cohort has three total parents, two shared finite-prefix parents, and logits `+1000/-1000` for every group. The implementation returns BCE500 and Brier.5 for all180 groups, retains all three parents in alarm/exposure counts, and saves exactly the two common loss IDs at each prefix. It rejects a missing prediction group, missing fixed state, missing/duplicate/wrong-label case, selective deletion of a finite case, nonfinite logit and probability mismatch. Stable logit BCE preserves saturated high-loss predictions.

The independent source fixture spies on the pinned original IMPACT `hvp`: exactly17 identity-basis calls assemble the actual head Hessian. It agrees with the analytic Hessian, and signed influence agrees with infinitesimal upweight/refit changes in artificial normal-reference BCE. Canonical child/parent input mixing, zero positive mass before onset or after quantization erasure, P03/P04 training exclusion, teacher-own latent values and removal of the teacher from final head inference all pass. The restored teacher latent now calls the paired CAPMix mixing body; equality to its own averaged logit is independently checked. No foreign encoder enters that calculation.

Commands completed successfully in Python3.12.14, Torch2.14.1+cpu, NumPy2.3.5, pandas2.2.3:

```sh
PYTHONPATH=src python scripts/test_paper_code.py
PYTHONPATH=src python scripts/test_prefix_sequential.py
PYTHONPATH=src python scripts/test_g4_g5_gate.py
PYTHONPATH=src python research/reviews/EXP015_v3_independent_checks.py
PYTHONPATH=src python research/reviews/EXP015_recovery_loss_checks.py
```

The producer checks pass5+3+1 tests. The two separate critic scripts also pass. Hash checks were recomputed directly from bytes rather than calling the producer's source/generator audit routine. The generator formula audit remains the earlier independent review; its eight recorded input dependencies and all eleven output payload byte hashes match after recovery.

## Split, save-order and interpretation checks

Primary code uses fit0–219, reference220–285, evaluation286–351 and threshold352–411. Both chronological directions regenerate scales and fit source encoders on their own fit parents before reference guidance and held evaluation. Evaluation subsets raw frames before any candidate score and derives full-policy caps from all normal threshold parents, including undefined current prefixes. Paired analysis still invokes the shared helper, now reading only its required columns plus seed/onset. It does not intersect away missing cases.

Saving completed training before evaluation changes checkpoint order only. Training states, weights, scalers and head objectives are computed first; subsequent evaluation fits thresholds but does not retrain those states. Fresh official teachers/encoders remain required. The restored reference-BCE convergence fields measure realized reference risk without changing optimization or weights.

Normal influence is a local derivative of **reference-normal BCE**, not causal false-positive evidence or a guarantee about a finite refit or thresholded alarms. Cell mass normalization may upweight an individually harmful point. The signed post-normalization cell guard and shuffle control retain their declared narrower meanings. Actual-normal evaluation loss, actual alarms, weak/held-family detection and P03 stress must be assessed separately from reference diagnostics. No claim about guard activation or achieved loss is certified here.

The new objective document is explicitly post-observation. It preserves the old alarm-first verdict and the fixed training configuration, measures actual-normal BCE/Brier on shared causal-prefix IDs, and keeps detection safeguards, both budgets, three seeds and early-prefix sensitivity. Lower reference loss alone cannot establish improvement. Synthetic sigmoid targets remain uncalibrated synthetic objectives; original B's G3 probability target stays separate. R2's target/calibration evidence remains a separate requirement; readiness does not establish field-health calibration or new-failure generalization.

EXP-016 freezes all fixed candidates before a new locked/retrospective read. Its runner hashes every `src/kamp` Python dependency and raw input, the exact saved models/verdict, source/training configurations, shared helper, generator configuration/manifest and both assessment cards. Generated payload hashes are additionally checked by the loader against that frozen manifest. The prospective card records fixed thresholds, all-parent denominators, retrospective one-recording limitations and no further selection. This review does not execute the freeze or final read; the completed primary/control audit remains outstanding.

## Exact recovered snapshot

| Artifact | SHA256 |
|---|---|
| `src/kamp/paper_code.py` | `fe1b2860839400c7538f1a80290391eeb374f3e76ba22e3ddd09eae9773777f9` |
| `src/kamp/source_training.py` | `f745b56ee48dfd6a08fb8a5119626c57364aa0500baf746314c8e65d11634f5d` |
| `src/kamp/prefix_sequential.py` | `3144bc1a26abe476deed7e148d627e324ee41471227f25fabf0013807cd5ec6b` |
| `src/kamp/g4_g5_run.py` | `ebccb2301159b7b5be564747c589c13c775d7ee224e4e53650ca6866a8a2c4a1` |
| `src/kamp/prefix_study.py` | `e2aeeb2f710e87e6c8eb7386182250af18a76f59259cf75497871eab4ee75989` |
| `src/kamp/normal_loss_readout.py` | `56a38d02abf6a414afb2e1ef861ba8a8dede6fef9d14edec8884876b6f9e8b7d` |
| `configs/paper_sources.json` | `b1adafe67aadd2af86f932c9440bfcafc5b1a8abc9636e2f311c2aa9234e73c2` |
| `configs/prefix_sequential_v2.json` | `b6baa780bf58a86f571bf19e76bcdb7158cac61b70ca1b3769270312412fa574` |
| `research/experiments/EXP-015/card.md` | `9ad876572d2a63d861cd7f198e0e8df9cb6984622ee71ebfe9bfafd201edcee8` |
| `research/experiments/EXP-016/card.md` | `beac00974953c8e613055692062c7ac52f02d52c09f8acdb42938f78513189cc` |
| `research/g4/OBJECTIVE_PRIORITY_2026-10-01.md` | `ebbbdeaaff8a74d9602ced42eefe91250e62215dda0f6e48aa967b6e7cf5d83a` |
| `research/reviews/EXP015_v3_independent_checks.py` | `2bef052ea965fa374c43f09cd8c54bcdfb905a7bd3c2a78930a3e6ecf5db21ad` |
| `research/reviews/EXP015_recovery_loss_checks.py` | `6f56541543026f0421790aa7e450fd12c6166eda37646c1cd6d4747c14c5496a` |

Handoff: preserve this snapshot, rerun the unchanged configuration, complete primary/chronological result auditing and record both registered and post-observation interpretations. Execution readiness supplies no favorable scientific verdict and does not close the interrupted result audit.
