# G5 partial result delivery — 2026-10-02

Base: `bda9df59dea7443dbe8748046c09c6728f1f2d40`, repository `joyrtree/KampChae0`, branch `kampye`.

## Delivered evidence

This checkpoint adds the exact previously uploaded retrospective prediction gzip at `results/g5/final_v3/retrospective/predictions.csv.gz`. The successful upload returned Git blob SHA `ff360281013fb6ff76df8633f2e35e144c381641`, matching a separately computed Git SHA1 of its 498,443 bytes. The user explicitly approved uploading completed G4/G5 results, including actual-data per-case predictions, to this repository and branch.

This is a partial delivery. Other G5 tables, locked predictions and reviewer artifacts are not included in this checkpoint. The complete machine-readable inventory is `research/checkpoints/2026-10-02_G5_DELIVERY_MANIFEST.json`. Adding the prediction blob to a branch does not establish a complete result package or reproducibility PASS.

## Prior connected-session execution record

The following records were completed before the local environment disconnected. Their remaining artifact files cannot currently be reopened; they are not newly rerun or byte-audited by this delivery step.

- Fixed EXP016 G5 scoring and report generation finished for 31 saved detector states, prefixes 2/3/4 and both registered budgets. No model fitting, candidate selection or outcome-driven threshold tuning was introduced; registered normal-only threshold calibration was used.
- All 114 dependencies matched the frozen SHA256 values before and after the fixed read. Freeze manifest SHA256: `2d307bfa7c0a5931963a311d4f6d3cddd284c503383fb0d6cd50187e20da1334`.
- Separate G4 reviewers reconstructed primary, forward and reverse arithmetic and retained the registered REJECT. The original reviewer was preserved; a corrected reviewer copy repaired case-ID padding only.
- The separate G5 reviewer reported arithmetic agreement for all 31 detectors, 124 calibration traces, 461,094 locked and 27,528 retrospective prediction rows, 360 BCE/Brier rows and 186 TP/FP/FN/TN/F1 rows. Integer counts and first-prefixes agreed exactly; floating-point tolerances were explicitly bounded.
- Source-reuse tests passed 5/5, sequential tests 3/3, the complete-grid gate fixture 1/1, and recovered normal-loss boundary checks passed.

Recorded G5 reviewer SHA256 values, for recovery verification rather than proof that these files are in this commit:

| Artifact | SHA256 |
|---|---|
| `research/reviews/EXP016_2026-10-02_review.md` | `d39576fa46313c035644f4884d8f14474196ea6f43a16c8ed941db4187d46d25` |
| `research/reviews/EXP016_2026-10-02_independent_checks.json` | `b9d54aedda8aeeb76e400869fd65f7e7ee12a6827b0115cc7e96c54ea3ea5a7c` |
| `research/reviews/EXP016_2026-10-02_independent_checks.py` | `eaed268e29d7a788ab1bcb61e4116088ef036b55e0b6f5e21696f53e5ef65703` |

## Scientific disposition

The existing registered G4 REJECT in primary/forward/reverse remains unchanged. Original G3 B remains the submission fallback. Post-observation normal-loss priority is separate from the original alarm-first criterion.

Prior-session locked n4 normal BCE means were HCAP 0.537132, HSEQ 0.492219 and HMORE 0.477091 on 59 common finite-prefix parents out of 60 alarm-exposure parents. Strict-budget retrospective HSEQ detected 16/21 bursts in each seed, with mean FP 0.666667 over 127 normal bursts and mean F1 0.850081. These rounded values are prior-session records, not newly computed aggregate CSVs in this checkpoint.

This is already-consumed retrospective evidence from one abnormal recording with date/acquisition confounding. Synthetic-objective sigmoids are uncalibrated generator-objective outputs, not field-health probabilities. Burst-prefix observation times are not physical failure lead time. Matched B is a separate score-only diagnostic, not original G3 B's calibrated layer. No new winner, third configuration, novelty, human scientific acceptance or submission-compliance closure is inferred.

## Remaining verification and delivery

Fresh-copy Run-All reached DEVELOPMENT CLOSE after primary/forward/reverse training in the last observed log. Its final audit/comparison could not be collected after the execution environment disconnected. No byte-identical reproduction PASS or mismatch is established. Notebook kernel startup was blocked by local communication restrictions; notebook/GUI execution, a new installed conda environment and submission ZIP are not certified.

The frozen Run-All comparer enumerates only reference files present in the checkout. A successful comparison against this partial G5 checkout would not certify omitted outputs. Restore and audit the complete 16-file fixed G5 scientific reference set before claiming complete G5 byte reproduction; keep the frozen comparer unchanged.

Recover the existing local artifacts, verify the 114-input freeze and reviewer hashes, restore/verify lossless archives, inspect the actual final reproduction audit, and deliver the omitted files. If prior outputs cannot be recovered, use only the unchanged fixed pipeline; do not retune or silently weaken scientific comparison requirements. No G3, raw, COMPETITION, frozen source/model/configuration or existing archive byte is changed by this delivery.
