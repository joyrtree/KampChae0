# G5 execution and delivery complete — strict byte reproduction remains unresolved

Recorded 2026-10-03 (Asia/Seoul). Scientific reference delivery: `859a52da7b20fd995cfe0d27577dc228369d2de2`. Preserved original notebook audit: `f760b23337655b3d136a21bc037e2849cb238cfa`. Actual diagnostic artifacts: `91a1f7e969777644e1ed6275402cd688bea2312d`.

[VERIFIED] EXP-016 fixed-candidate execution and delivery are complete. All 16 scientific reference outputs are committed, with the two large locked files stored through verified lossless archives. The exact recovered G5 independent reviewer was executed and all checks passed. Its generated JSON matches the original SHA256 `b9d54aedda8aeeb76e400869fd65f7e7ee12a6827b0115cc7e96c54ea3ea5a7c`. All 114 frozen reference inputs remain unchanged.

| Execution | Strict comparison | G5 scientific output SHA matches |
| --- | --- | --- |
| Original headless Run-All, run 37013874728 | MISMATCH;87/104 pass,17 fail |16/16 |
| Observed strict diagnostic, run 37036546775 | MISMATCH;64/104 pass,40 fail |11/16;five outputs have measured numerical differences |

The second job succeeded at capturing and publishing the diagnostic; its scientific comparison remains MISMATCH. Neither comparison rule nor scientific source was changed. Original audit.json, comparison.csv and stdout.txt were restored and their committed bytes remain identical.

[VERIFIED] Actual regenerated failing files are preserved under `research/reproduction/strict_mismatch_diagnostic/regenerated/`, using lossless archives when large. Across all 8 differing prediction tables,3,566,840 rows preserve row counts, headers, case alignment and every field other than numerical score/threshold/probability. Alarms, first-alarm fields and abstention therefore remain unchanged. Differing result tables change only Brier columns; TP/FP/FN/TN remain unchanged. G5 probability max absolute difference is1.000088900582341e-12; across baseline/G4/G5 prediction tables the maximum is3.294808870180077e-12. Maximum prediction-score difference is3.0000137485330924e-8. Model-parameter max absolute differences are3.7414515929867775e-14 (primary),1.258437798412615e-12 (forward),6.6606442583605485e-12 (reverse).

[VERIFIED] After the original predeclared wall_seconds/utc/repository_head exclusions, the EXP013 summary failure is solely runtime.platform: original Linux 6.18.44 versus runner Linux 6.17.0-1022-azure, both glibc2.39. The diagnostic runner records AMD EPYC 7763, OpenBLAS 0.3.30 Haswell dispatch and two BLAS threads. Hardware/BLAS effects are a plausible explanation for floating differences, not a causally isolated finding. Package pins alone do not certify portable byte identity. No tolerance relaxation or new selection was performed.

Evidence: `research/reproduction/STRICT_MISMATCH_SUMMARY_2026-10-03.json`; full field differences and execution context in `research/reproduction/strict_mismatch_diagnostic/report.json`; original notebook evidence in `results/g5/reproduction/`.

[VERIFIED] Original G4 REJECT and original G3 B submission fallback remain. G5 characterizes fixed candidates. The later normal-loss preference is post-observation. B-MATCHED fit 0–219 and its diagnostic score remain distinct from original G3 B and its Platt probability layer. Only declared pinned source functions are reused; no reproduction of three complete published models or established novelty is claimed.

[VERIFIED] The three exact G4 reviewer source/Markdown files are delivered after explicit user approval on 2026-10-03, with matching recorded hashes. The unchanged corrected reviewer was executed for all 3 scopes with full prediction counts 462210/1306278/1306278, producing an actual audit JSON at research/reviews/EXP015_2026_10_02_independent_audit.json. Its SHA256 is f080b0ced47afa403be94cae7d7406414607b5e42e6cc29cd3f0eac04260f450; known original-audit hash match: False. This is actual execution evidence; original-byte identity is claimed only if that recorded hash matches. Arithmetic verification PASS preserves scientific G4 REJECT, original G3 B and both strict reproduction MISMATCH records. Provenance: research/reproduction/G4_REVIEW_EXECUTION.json.

Supplied-real evidence remains retrospective, date-confounded and limited to one abnormal recording with 21 bursts. Synthetic findings are generator-conditional. Synthetic-objective sigmoids are not calibrated field-health probabilities;0.1/0.2/0.3-second prefix observations do not establish physical failure lead time. No desktop GUI verification, submission ZIP completion, human scientific acceptance or compliance closure is inferred.


## Latest requested Run-All and cause investigation — 2026-10-03

Workflow 37044246152 executed the unchanged original notebook again: actual strict MISMATCH,87/104 pass, 17 fail,exit1,748.20seconds. All 16G5scientific files match the frozen reference in this run. The original notebook's default stop on scientific mismatch leaves no completed executed-notebook artifact; actual audit/comparison/workerstdout/nbconvertstdout are stored in research/reproduction/run_all_2026_10_03/. The prior three replay files were restored exactly.

All 99 byte-comparison target regenerated hashes agree with the first original notebook run; the 64/104 diagnostic remains separate. CPU-kernel controls with fixed input/model bytes change 890/1215 arrays, while same-kernel repeat and1/2-thread contrasts change 0. The CPU test confirms backend sensitivity, not a sole historical training cause. Runtime.platform metadata and downstream hash propagation explain distinct failure categories. Read research/reproduction/2026-10-03_REPRODUCTION_CAUSE.md and research/reproduction/REPRODUCTION_CAUSE_2026-10-03.json for measurements, scope and limitations.

All 114frozen inputs,169 requested-Run-All reference paths and613 pre-existing tracked files are unchanged. Registered G4 REJECT and original G3 B fallback remain. No comparer, tolerance, reference, candidate selection or tuning was changed.
