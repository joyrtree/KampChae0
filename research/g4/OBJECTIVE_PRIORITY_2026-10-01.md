# User-directed objective priority, after primary outcome observation

Latest user direction: prioritize normal loss, then false negatives/false positives, within conditions permitting early detection, without excessive focus on a single metric. This supersedes the lead's unconditional proposal to discard HSEQ solely for failure to reduce alarms.

Keep the original EXP015 alarm-first acceptance test and its observed negative result unchanged. The updated preference is an explicitly post-observation assessment, not a prospectively successful registered experiment. Model architecture, source pins, weights, seeds, generator, splits, and calibration remain fixed; no new search is authorized by relabeling.

Assess actual-normal BCE/Brier on evaluation286–351 (all66 parents, loss denominator is explicitly the common finite-score subset), and the separately fitted forward/reverse evaluation scopes. Reference220–285 loss is a training-guidance diagnostic, not independent success evidence. Compare synthetic-objective outputs only on shared observations/targets; do not label their sigmoid outputs calibrated field-health probabilities. Original B's Platt probabilities remain a separate G3 target/calibration record.

Retain existing per-cell weak/held-family detection-loss tolerances as a safeguard against a constant-normal predictor. Expose prefix2/3/4 sensitivity, onset-absent alarms, P03 assumed-normal stress alarms, actual-normal alarm counts and all three seeds. A finalized signal difference is only necessary for observability, not proof of statistical detectability or physical early warning.

Report a loss-first comparison and Pareto tradeoffs. Do not invent numeric utility weights or population alarm guarantees. A candidate cannot be declared a deployable winner merely for lower reference BCE. Preserve the original alarm-first verdict and the new user-priority interpretation as separate outputs. Freeze the complete fixed candidate set before G5; G5 is diagnostic and retrospective, not further model selection.

Numerics/coverage fixed before recovered evaluation: compute y=0 BCE as logaddexp(0, saved-model logits), with no clipping or selective deletion of saturated probabilities. Normal Brier uses the same logits' sigmoid. Require every finite-score case ID to equal the shared raw-prefix evaluable IDs in that scope; save those IDs and include undefined cases in alarm/exposure denominators. Check saved logits reproduce serialized probabilities within rtol1e-10/atol1e-12. Nonfinite logits fail the assessment instead of removing high-loss samples.

Recovery: the execution environment restored an older snapshot. Rerun the identical reviewed source configuration after dependency restoration and another remote checkpoint. Record agreement/disagreement with the observed primary summaries; never silently replace the original failed read.
