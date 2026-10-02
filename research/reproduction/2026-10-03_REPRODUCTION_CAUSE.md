# Strict reproduction failure: located causes / 재현 실패 원인

Date: 2026-10-03 KST. Registered comparison and scientific references remain unchanged.

**확인된 사실:** 실패는 운영체제 정보 차이, 수치 계산 차이, 그 결과의 해시 전파로 구분된다. 데이터·설정 변경이나 판정 변경은 발견되지 않았다. 고정 입력 통제 실험에서 BLAS 커널 종류를 바꾸면 값이 달라짐을 확인했다. 같은 커널의 스레드 1↔2 변경에서는 차이가 없었다. 새 Run-All은 별도 결과로 기록하며, 과거 학습 차이 전체의 단일 원인이 입증됐다고 주장하지 않는다.

## Keep the runs separate

| Execution | Strict result | G5 scientific files |
|---|---:|---:|
| Original notebook, run 37013874728 | MISMATCH: 87/104 pass | 16/16 byte-identical |
| Preserved diagnostic, run 37036546775 | MISMATCH: 64/104 pass | 11/16 byte-identical; five differ numerically |
| Controlled probe, run 37044246152 | COMPLETED: fixed-input backend sensitivity measured | No training or G5 outcome read |
| New original notebook, run 37044246152 | MISMATCH: 87/104 pass; 17 fail | 16/16 byte-identical |

Diagnostic capture/publication succeeded; its scientific comparison failed. Neither earlier run certifies complete portable byte reproduction.

The diagnostic's 40 failed files comprise **one environment-metadata file, 37 files containing numerical differences, and two files containing downstream hashes**. These are file categories, not 40 independent causes.

## 1. A direct environment-metadata failure

After the original comparer's declared exclusions for `wall_seconds`, `utc` and `repository_head`, EXP013 `summary.json` differs only in `runtime.platform`:

- Reference: `Linux-6.18.44-x86_64-with-glibc2.39`.
- Diagnostic: `Linux-6.17.0-1022-azure-x86_64-with-glibc2.39`.

The comparer includes this field, so the OS/kernel string alone forces this semantic comparison to fail. That fact does not establish a changed detection result. No additional exclusion has been introduced.

## 2. Locate the numerical paths before attributing hardware causation

### Reconstructed B-MATCHED covariance and scores

`prefix_study.save_models` omits B-MATCHED. `prefix_sequential.load_models` reconstructs it from the frozen normal fit range. Its path is:

`standardized features → np.cov → np.linalg.pinv(hermitian=True) → np.einsum quadratic score`.

Thus unchanged serialized neural weights do not preserve B-MATCHED's newly calculated precision matrix. B-MATCHED is a score-only diagnostic; original G3 B's calibrated layer remains separate.

For SYN detectors, `long_predictions` writes identical `score` and `probability` values. Subtracting probability-difference counts from score-difference counts therefore isolates B-MATCHED:

| Prediction table | Changed B-MATCHED score cells | Changed SYN probability cells |
|---|---:|---:|
| G4 primary | 2,234 | 144 |
| G4 forward | 5,352 | 3,866 |
| G4 reverse | 3,784 | 24,006 |
| G5 locked | 2,676 | 106 |
| G5 retrospective | 156 | 6 |

The diagnostic's large G5 score difference, approximately **3.00e-8**, belongs to B-MATCHED. Its maximum SYN probability difference is **1.00e-12**. They must not be reported as one neural-probability error.

### Primary: the persisted divergence starts at the final head

The primary model comparison has **1,043 changed coefficient fields**, all in the seven H* modes' final `weights[2]`/`weights[3]`, across seeds 0/1/2 and prefixes 2/3/4. Maximum absolute difference: **3.74e-14**.

Source OCE/OVCE/OLFF models, teacher weights, encoders and scalers remain byte-identical. The first *persisted* divergence is therefore downstream of source training, in the convex-head numerical path. The source uses NumPy matrix products, `np.linalg.solve`, eigenvalue calculations and an original-code Hessian bridge. A full transient-operation trace was not captured.

### Chronological controls: divergence is already upstream of the head

Forward/reverse scalers remain exact, while saved source and teacher weights differ across all seeds and prefixes. The OVCE encoder changes are copied identically into all seven H* arms: **15,785 forward and 15,792 reverse changed encoder fields** agree exactly with their OVCE counterparts. These copies are not seven separate training failures.

| Scope | Changed model fields | Maximum coefficient difference |
|---|---:|---:|
| Primary | 1,043 | 3.74e-14 |
| Forward | 26,436 | 1.26e-12 |
| Reverse | 26,429 | 6.66e-12 |

Forward's maximum occurs in OLFF seed 1, prefix 2; reverse's maximum in HFAIL seed 0, prefix 2. Control-generated feature matrices were transient and were not preserved; exact scalers and generator parameters do not prove those complete matrices were byte-identical.

### Serialization and hash propagation

CSV output uses `%.12g`; model JSON retains more floating-point digits. Small arithmetic changes can therefore alter serialized bytes. Gzip timestamp is fixed at zero and its filename is empty; the observed gzip differences contain actual CSV numerical changes.

The regenerated freeze manifest contains **25 changed output-hash fields**. EXP013 provenance contains **13 changed output-hash fields**, including hashes of declared metadata exceptions. These propagate earlier differences. The original committed freeze and provenance references are preserved.

## 3. What remained stable

Across all 33 differing CSV comparisons, row counts and columns align. No changed case identity, label, detector, seed, prefix, budget, alarm, abstention, first-alarm prefix or contingency/F1 field was found. Calibration descent/order/counts and rank-based correction factors/guard decisions remain unchanged.

All 15 persisted primary generator outputs reproduce exactly. All **114 frozen reference inputs**, **16 saved G5 outputs**, and prior notebook/diagnostic evidence remain unchanged. Arithmetic review PASS does not reverse registered **G4 REJECT**, select a new model, or replace original **G3 B**.

## 4. Controlled probe: kernel sensitivity confirmed

Actual report: `research/reproduction/cause_probe/report.json`, workflow **37044246152**, publication `9ae50a9487b315edfd2ef71f5db314f8e8cb500b`. Five fixed-input variants completed in **12.06 seconds**; each produced 1,215 compared arrays. Actual loaded kernel/thread contexts were verified.

| Controlled contrast | Changed arrays |
|---|---:|
| Haswell, 2 threads: same-condition repeat | 0/1,215 |
| Haswell, 2 versus 1 thread | 0/1,215 |
| Sandybridge, 2 versus 1 thread | 0/1,215 |
| Haswell versus Sandybridge, 2 threads | 890/1,215 |
| Haswell versus Sandybridge, 1 thread | 890/1,215 |

IDs, scalers and standardized inputs remain exact. Changing kernel dispatch while holding thread count and input bytes fixed changes the following numerical paths:

| Fixed-input calculation | Maximum absolute kernel difference |
|---|---:|
| Reconstructed B covariance | 3.33e-16 |
| Reconstructed B precision matrix | 8.62e-8 |
| B scores on evaluation normals | 5.25e-10 |
| Precision from an identical precomputed covariance | 1.91e-7 |
| Scores using that fixed-covariance inverse path | 5.95e-10 |
| Frozen-network hidden activations | 2.05e-15 |
| Frozen-network logits | 8.44e-15 |
| Frozen-network probabilities | 1.33e-15 |
| Identical fixed normal 17×17 linear solve | 2.00e-14 |

The fixed-covariance test isolates backend sensitivity in the pseudoinverse/eigenvalue path from covariance formation. All 270 hidden/logit/probability arrays differ by kernel despite identical standardized inputs and saved network weights. Nine fixed linear-solve arrays differ without optimization.

**Causal finding:** BLAS kernel dispatch alone can change these fixed computations; thread count 1 versus 2 did not cause differences for the tested shapes. This is stronger than calling an unexplained difference “rounding.” Package/version pins and a Torch single-thread setting do not fix the NumPy/SciPy BLAS backend path.

**Limits:** the linear-solve probe uses the normal-fit Hessian contribution plus ridge, not the complete historical training Hessian. The probe does not execute network/head optimization or threshold alarms and does not identify every historical first differing training operation. It demonstrates an active mechanism, not a sole historical hardware cause. It verifies 358 protected files and all 114 frozen inputs unchanged. Prior full-replay evidence supplies the discrete-decision comparison; the probe supplies controlled numerical causation.

## 5. New original Run-All: completed, strict MISMATCH

The user explicitly requested Run-All. The unchanged original notebook was executed through default nbconvert, using Python 3.12.14 and the original exact package pins. Actual workflow [37044246152](https://github.com/joyrtree/KampChae0/actions/runs/37044246152) completed. The cause job succeeded; the notebook job retains failure because the original strict comparison fails.

- Actual notebook exit code: **1**.
- Time: **748.20 seconds**, approximately **12 minutes 28 seconds**.
- Compared **104** files: **87 pass, 17 fail**.
- All **16 G5 scientific files are byte-identical** to their committed references in this run.
- All **114 frozen inputs** and **169 explicitly guarded reference paths** are unchanged.
- The three earlier notebook audit/comparison/stdout files were restored exactly.
- Default nbconvert stops on the strict mismatch, so it does not write a completed executed-notebook file. The new audit, comparison, actual worker stdout and nbconvert error stdout are retained.

The 17 failures are exactly the initial original notebook's failure set: EXP013 summary, seven forward-control files, seven reverse-control files, normal-loss priority summary, and the regenerated freeze manifest. This is separate from the earlier diagnostic's 40 failures.

A cross-run comparison gives stronger repeatability evidence: **all 99 byte-comparison targets have identical regenerated SHA256s in the first and new original notebook executions**. The only five regenerated hashes that differ across those runs are the two EXP013 metadata/provenance JSON files and three runtime JSON files. All 104 expected reference hashes are unchanged. Those 99 identical replay outputs can still differ from the older committed references; repeatability is not a strict reference PASS.

The new machine reports AMD EPYC **9V74** with AVX512, whereas the earlier 40-failure diagnostic reports AMD EPYC **7763** without AVX512. The new default BLAS dispatch was not recorded, so it is not asserted to be a particular kernel. The hardware difference is supporting context, while the five-variant fixed-input probe is the controlled proof of backend sensitivity. The first historical reference-generation environment and every transient control-training input were not preserved, so sole historical causation for all remaining numerical mismatches is not established.

New evidence is committed at `e1b33a970bb82cc9916bec0b99d539fb844ac217`:

- `research/reproduction/run_all_2026_10_03/report.json`
- `research/reproduction/run_all_2026_10_03/audit.json`
- `research/reproduction/run_all_2026_10_03/comparison.csv`
- `research/reproduction/run_all_2026_10_03/stdout.txt`
- `research/reproduction/run_all_2026_10_03/notebook_stdout.txt`

Git tree comparison before/after both executions independently confirms **all 613 pre-existing tracked files unchanged**, including original source, notebook, scientific references and prior failure evidence. No tolerance was changed and no reference was replaced.

Evidence: `results/g5/reproduction/audit.json`; `research/reproduction/G5_NOTEBOOK_REPRODUCTION.json`; `research/reproduction/strict_mismatch_diagnostic/report.json`; `research/reproduction/STRICT_MISMATCH_SUMMARY_2026-10-03.json`. Frozen source paths: `src/kamp/exp004_failure_readout.py`, `prefix_study.py`, `prefix_sequential.py`, `source_training.py`, `paper_code.py` and `g4_g5_reproduce.py`.

Primary numerical implementation references: [NumPy 2.3 solve](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.solve.html), [NumPy 2.3.5 linalg source](https://raw.githubusercontent.com/numpy/numpy/v2.3.5/numpy/linalg/_linalg.py), [OpenBLAS 0.3.30 CPU targets and thread controls](https://raw.githubusercontent.com/OpenMathLib/OpenBLAS/v0.3.30/README.md).
