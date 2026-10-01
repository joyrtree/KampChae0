Review target: recovered **EXP-015 v3-source**, original registered card SHA256 `9ad876572d2a63d861cd7f198e0e8df9cb6984622ee71ebfe9bfafd201edcee8`, recovery-metadata amendment SHA256 `cdb737771926afbcd77fc1f578e6220e4eba42533934fae1787dc2b288699593`, config SHA256 `b6baa780bf58a86f571bf19e76bcdb7158cac61b70ca1b3769270312412fa574`.

Independent critic result audit, 2026-10-01 UTC / 2026-10-02 KST. **PARTIALLY SUPPORTED** for the narrow, post-observation actual-normal loss finding; **NOT SUPPORTED** for the registered alarm-first success claim. This review does not select a candidate, certify a new R2 probability target, or audit any EXP-016 outcomes. No producer source, configuration, card, waveform or result was edited by this critic.

**Audit completion status at this saved draft:** all three numerical scopes, logit losses, thresholds, influence/weights and head states have passed independent reconstruction. Primary paired cells pass. Corrected control predictions/results pass numerical reconstruction, but their paired tables still carry the old P03 evidence class. The final all-artifact script and final-read readiness disposition remain pending that correction. This draft does not certify the incomplete paired package.

## Independent evidence and boundaries

[VERIFIED] I read AGENTS/critic instructions, COMPETITION, STATE/CLAUDE/current decisions, EVALUATION/CLAIMS/DATA/SYNTHETIC, evaluation/reproducibility/generator skills and contracts, EXP-015 v1/v2/v3 registration, execution scope, objective-priority amendment and recovered readiness review. I inspected the current runner, loss readout, feature/threshold/inference/training modules, storage adapter, report/reproduction modules and notebook. I read the preserved primary/control observations only to check recovery agreement after independently computing the saved-artifact results. No design scoring or model choice was performed.

[VERIFIED] `EXP015_recovered_result_checks.py` imports only the mandatory common canonicalizer. It independently constructs the 15 causal features, reads JSON MLP coefficients directly, reconstructs matched B, regenerates chronological scenarios/scales from own-fit parents, implements shared-q then N→2 calibration, and checks all sequential alarms/first prefixes/abstentions. It separately computes parent-then-seed acceptance, convex-head gradients, analytic influence, teacher-own losses, ranks/factors/cell mass, and stable BCE/Brier. Actual signal decoding stops at normal burst411. Only train/dev generated payloads are decoded; locked synthetic and supplied-real new-candidate outcomes are not accessed. Hashing a whole immutable input is not candidate scoring.

```sh
PYTHONPATH=src:/workspace/scratch/de4bfffd41a6/runtime_deps OPENBLAS_NUM_THREADS=1 \
  python research/reviews/EXP015_recovered_result_checks.py
```

[VERIFIED] Completed independent numeric tables are `EXP015_recovered_independent_normal_loss.csv`, `EXP015_recovered_independent_acceptance.csv` and `EXP015_recovered_independent_caps.csv`. The complete script writes an input-hash manifest only after all scope/paired/storage checks pass. Full Run-All was not executed by this critic. The earlier readiness review's artificial fixtures and producer tests are not substituted for this result audit.

## Recomputed critical results

[VERIFIED] Primary predictions have **462,210 rows**, 31 detector/seed identities, both budgets and prefixes2/3/4. Exposure is all66 actual-normal parents plus2,419 generated children from59 eligible parents. Each control has **1,306,278 rows**, all176 actual-normal parents plus6,847 generated children from167 eligible parents. Every detector uses the complete same cases, unique identities, labels, parent IDs and available inputs. Synthetic training includes P01/P02 only; P03/P04 do not enter the heads. Own-fit eligible generator parents are211 primary,108 forward and103 reverse; normal encoder/scaler fitting additionally retains every appropriate evaluable shorter parent.

[VERIFIED] All **186** reconstructed full-policy calibration rows satisfy their caps: primary0/60 and3/60; controls0/44 and2/44. Caps include undefined parents in exposure. These are calibration-slice counts, not achieved held-evaluation false-alarm rates. Resolution is1/60 or1/44; budget columns1/6 identify the frozen1/120 and6/120 nominal policies. Full-policy decisions use strict `>` and N→2 threshold descent. Normal loss denominators at prefixes2/3/4 are64/62/59 primary,174/171/167 forward and174/170/167 reverse, while alarm exposures remain66/176/176.

[VERIFIED] All **189** saved convex heads satisfy the registered `<1e-8` gradient norm under the independently reconstructed objective; all preserve the OVCE scaler/encoder and have `bias_weights:null`. The teacher/reference/influence state is absent from final-head inference. All364,608 training audit rows across the scopes match independently computed visibility, targets, teacher-own loss, relative difficulty and analytic influence. All2,160 scenario/depth cells preserve their registered mass and factors. The signed guard activates **0/2,160 cells**. Its absence is not evidence of successful guard interventions. Reference BCE is a local guidance diagnostic; primary n4 HSEQ reference-BCE change is−0.052959 on average and negative for all three seeds.

[VERIFIED] The registered gate fails in every scope. At n4, none of the per-cell detection losses exceeds the0.02 tolerance: worst differences are−0.016949 primary,−0.013972 forward and−0.015968 reverse. But actual-normal/P03 nonincrease checks fail7/7 primary,9/9 forward and5/6 reverse (counts over nominated rival/budget comparisons). Strict primary normal-alarm benefit fails. These reproduce `development_verdict.json: REJECT`, and preserve original G3 B as the fallback.

[VERIFIED] Actual-normal n4 BCE below is mean ± sample SD over the three fixed seeds. The displayed loss comparisons have the same finite causal-prefix IDs and y=0; both alarm budgets share the same probabilities/losses. Alarm counts are seed means at the two frozen nominal policies and use all raw-normal parents.

| Scope | Loss/all-normal parents | Detector | BCE mean ± SD | Alarms at primary / secondary policy |
|---|---:|---|---:|---:|
| Primary |59/66| HCAP |0.528007 ±0.022599|3.667 /6.333|
| Primary |59/66| HSEQ |0.486760 ±0.021707|3.667 /7.667|
| Primary |59/66| HMORE |0.472775 ±0.014570|3.000 /7.333|
| Forward |167/176| HCAP |0.730789 ±0.029906|20.000 /25.667|
| Forward |167/176| HSEQ |0.668040 ±0.029782|21.333 /28.667|
| Forward |167/176| HMORE |0.595731 ±0.032950|21.333 /27.000|
| Reverse |167/176| HCAP |0.665459 ±0.005640|18.333 /24.333|
| Reverse |167/176| HSEQ |0.611393 ±0.023808|16.333 /26.667|
| Reverse |167/176| HMORE |0.559437 ±0.042647|18.667 /27.000|

[VERIFIED] HSEQ has lower actual-normal BCE than HCAP, HINF and HSHUFF in **all27 scope×prefix×seed groups**. The simpler HMORE has lower BCE than HSEQ in **all27 groups**. This supports a narrow benefit of targeted weighting relative to these component/shuffle ablations under the unchanged synthetic objective. It does not establish superiority to the simpler extra-normal-information rival. Lower loss does not imply lower alarms: against HCAP, HSEQ's P03 rate rises at the secondary policy by0.016949 primary,0.015968 forward and0.013972 reverse; forward's primary P03 rate also rises0.015968.

[VERIFIED] All540 actual-normal loss rows reproduce published values from serialized logits using `logaddexp(0,z)` and sigmoid-squared Brier, without clipping or deleting saturated cases. Saved probabilities match those logits at `rtol1e-10/atol1e-12`; finite-score IDs equal the raw-prefix eligibility set in every scope. BCE/Brier are normal-class diagnostics for synthetic-objective outputs, not E5 calibration of the real abnormal-recording target.

## Objections, disposition and smallest fixes

| ID | Affected claim | Severity / status | Smallest decisive action |
|---|---|---|---|
| RR-01 | Registered HSEQ alarm-first success | BLOCKER for that claim; negative result preserved | Keep REJECT, explicit failed normal/P03 constraints and original B fallback; no tuning or alternate gain-route rescue. |
| RR-02 | Loss-first preference establishes a winner or unique teacher utility | MAJOR limitation | State the objective was changed after observations, report actual-normal loss, and keep HMORE's uniformly lower BCE and alarm tradeoffs visible. No new search is needed. |
| RR-03 | Chronological P03 is hypothetical degradation | MAJOR; partially corrected | Frozen-card metadata correction is valid. Re-export/repair control paired tables and their archives, then repeat independent paired checks. |
| RR-04 | Storage parts losslessly represent current scientific outputs | BLOCKER if mismatched; current part/main byte checks pass | After a metadata export, update both prediction and paired archives. Independent concatenation and each-part/whole-file hashes must equal the main file. |
| RR-05 | R6 or full G4/G5 Run-All is already verified | MAJOR; OPEN | Execute the fresh-copy full path and notebook at the final frozen snapshot. `posthoc_normal_alarm_fixes.csv` currently has no worker generator despite being in a mandatory comparison root; move this one-off note outside that root or implement its deterministic generation before freeze. |
| RR-06 | New sigmoids are calibrated field/anomaly-recording probabilities | MAJOR claim limit | Keep exact weighted synthetic/interpolation target semantics; keep original B's G3 probability/calibration evidence separate. B-MATCHED is an uncalibrated diagnostic score. |
| RR-07 | This proves physical early warning, spurious-bias removal or guard benefit | MAJOR claim limit | Report0.1/0.2/0.3 s burst-prefix latency and generator-conditional sensitivity. No actual onset/failure time or proven shortcut exists, and the guard never activated. |
| RR-08 | Rerun recovered the lost model bytes | MINOR limitation | State only numerical agreement with preserved rounded observations; the original lost run remains TRANSMITTED and this executed replay has its own hashes. |

[VERIFIED] The control metadata correction in `normalize_metadata` obtains evidence_class/lane/control_role from the frozen scenario card and rejects conflicts; it changes no waveform, model objective or selection rule. I independently compared forward's original checkpoint (`e0e3764`) with its corrected predictions: every non-evidence column is exactly equal. `EXP015_recovered_metadata_numeric_digests.json` records this calculation. Reverse's original bytes were no longer available at that comparison; its pre-fix numeric audit and corrected saved-state reconstruction agree, but an exact reverse pre/post byte comparison is not claimed by this critic.

[VERIFIED] The storage adapter does not deserialize/change scientific values. An independent multi-part byte fixture passes reconstruction, equality of an existing file and corruption rejection. Runner amendments add one-control checkpoint execution, restored archive reads, exact threshold trace, complete locked-normal exposure, duplicate final identity rejection and broader freeze dependency hashes. Source-training, sequential-head and paper-code hashes remain the readiness snapshot. These changes do not introduce a third scientific development configuration. The report is read-only characterization; the fresh-copy/notebook execution remains a future verification step.

## Scientific scope and handoff

[VERIFIED] Synthetic families are hypothetical constant shifts/localized shifts; the P03 gain corruption keeps equipment labels normal. Siblings/seeds are not independent real failures, reverse chronology is a sensitivity control, and neither chronological direction establishes field robustness. The supplied real recordings remain retrospective and date/acquisition-confounded. No new supplied-real outcome is part of this review. Three prefix heads implement one sequential policy; source functions are explicit adapters of the pinned LfF/CAPMix/IMPACT implementations, not complete original-model reproductions or an established novel contribution.

[VERIFIED] This experiment protects the unchanged G3 probability/F1 fallback and provides an R5 ablation record with negative alarm-first findings and limited loss-first evidence. It does not by itself close new-model R2 target/calibration, field-use or R6 packaging claims. **Final-read execution readiness remains conditional on RR-03/RR-04 and the reproducibility-root correction in RR-05.** Freeze all fixed candidates before EXP-016, read every named candidate only for diagnostics, and retain the no-selection/no-tuning boundary. A diagnostic G5 read is not human gate acceptance or independent evidence from new failures.
