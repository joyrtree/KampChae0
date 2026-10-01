# Research direction after the completed sequential correction

Status: proposal, not another executed configuration. EXP-015 keeps its registered negative verdict; EXP-016 evaluates already fixed candidates. The original G3 B remains the submission fallback. This note does not start a third development search or select a winner from G5.

## What the recovered experiments actually established

HSEQ uses source-derived failure learning, paired input/latent interpolation, signed actual-normal influence and one final head at each causal prefix. The teacher is removed at inference. These connections executed; their existence is not a novelty result or a reproduction of three complete paper models.

On actual-normal held evaluation, n4 BCE is 0.486760 versus HCAP 0.528007, HINF 0.497356 and HMORE 0.472775 in the primary scope (59 common finite-prefix parents; alarms include all66). Forward values are 0.668040/0.730789/0.685066/0.595731 and reverse values are 0.611393/0.665459/0.625007/0.559437 respectively (167 loss parents; all176 alarm parents per direction). Seed-level and prefix-level results are retained separately. These are synthetic-objective sigmoid diagnostics on real normal inputs, not calibrated physical health probabilities.

The registered alarm-first comparison fails. At the strict budget HSEQ versus HCAP alarms are 3.667/3.667 primary, 21.333/20 forward and 16.333/18.333 reverse, seed means with all-parent exposure. All checked weak/held-family mean detection losses stay within the registered absolute0.02 tolerance, but normal/corruption nonincrease and strict improvement fail. The signed guard is never activated; no benefit can be attributed to a guard that was never exercised.

The simple extra-normal HMORE rival gives lower normal loss than HSEQ. Therefore targeted weighting has a narrow measured benefit over the uniform/shuffled/influence-only comparisons, while its practical advantage over adding relevant normal support remains unproven. Neither this negative result nor the earlier handwritten EXP-014 refutes published LfF, CAPMix or IMPACT.

## Literature checked after the disappointing outcome

| Primary source | Relevant result/method | Inference for this project |
|---|---|---|
| [Ren et al., ICML2018](https://proceedings.mlr.press/v80/ren18a.html) | Weights are guided by gradients on a clean reference set rather than loss magnitude alone. | The reference objective and its coverage are essential. An all-normal mean-loss reference cannot certify unknown-anomaly preservation or thresholded alarm improvement. |
| [JTT, ICML2021](https://proceedings.mlr.press/v139/liu21f/liu21f.pdf), Sections4/5 | Identify a static error set, then train a final learner; the study distinguishes this from interleaved LfF and dynamic high-loss reweighting. | The requested failure-learning → correction → final-model sequence is scientifically coherent, but detecting errors is insufficient: the error set must contain the groups we need to protect. Its image/text results do not prove short-prefix synthetic transfer. |
| [IMPACT](https://arxiv.org/html/2603.29183v3), Eq5 and AppendixI | Influence is a local loss derivative; the authors acknowledge rare-normal group failure and suggest group-aware reference construction. | A mean reference-normal influence can miss tails or different normal regions. Our finite refit and sequential alarms must be checked separately from its local prediction. |
| [CAPMix](https://arxiv.org/abs/2509.06419), and the pinned source in configs/paper_sources.json | Synthetic boundary distortion motivates label correction and input/latent interpolation. | Interpolation can soften the objective without establishing waveform realism or a special geometric benefit. The existing soft-target/mixing and added-normal rivals must remain. |

The final column is our reasoning, not a claim that these papers validate the proposed extension.

## Smallest broken premise

The implemented weighting improves a smooth *mean normal-reference loss*. Our required behavior is a *complete sequential alarm policy on normal changes*, plus retained sensitivity to weak and held-family injections. Those are different objectives. A lower sigmoid on average can coexist with a worse ordering of the normal tail or a changed first-alarm prefix. The paired normal-error diagnostic records both fixes and regressions, not merely the net count.

Failure-teacher difficulty also does not establish reliance on a generator shortcut. The teacher was encouraged to fit easy examples, but no counterfactual experiment yet proves which shortcut it learned. A sample can be difficult because its prefix is observationally identical, because its weak change overlaps normal variability, because its representation lost information, or because of a shortcut. These causes should not share one upweighting rule.

## Proposed next bounded question

**Does failure-guided correction add value after both competitors receive the same additional normal support, and after reference risk is checked across normal groups rather than only in aggregate?**

Retain the three-paper foundation, with this narrower sequence:

1. Split real parents/time blocks before every teacher or correction fit. Obtain held-parent failure responses, instead of relying only on the teacher's own training losses. Before calling the teacher biased, test a predefined nuisance counterfactual that changes its response while preserving the scenario's stipulated label. Do not use consumed real abnormal IDs as a new independent error set.
2. Separate exact unchanged-prefix cases from changed-but-weak cases. The exact visibility gate is necessary; it is not a statistical detectability oracle. Keep weak injected changes in the sensitivity checks instead of converting small distances into normal health labels.
3. Give the proposed correction and its simpler rival the identical extra-normal examples. Estimate signed influence against separate chronological or train-derived normal groups; expose each group's risk. Retain the original prefix policy and budgets. Check the realized finite refit, not just the infinitesimal gradient estimate.
4. Train the final detector once; remove the teacher from inference. Compare extra-normal uniform training, extra-normal influence only, extra-normal targeted failure+influence, shuffled targeting, and a label-softening rival on the same parent roles. A teacher-specific claim requires an incremental benefit against these controls, not just against a poorly covered uniform head.
5. Freeze an explicit joint success rule before execution: held actual-normal loss benefit, normal-tail/first-alarm nonregression, and weak/held-family protection at both budgets and both directions. Choose no utility weights after seeing outcomes. Use a new locked parent/family reservation only if it genuinely remains unconsumed; otherwise label the comparison exploratory.

This is a proposed information/coverage correction, not a guaranteed breakthrough. If the matched extra-normal rival still wins, retain the simpler detector and report that failure-conditioned weighting did not earn its complexity. A next experiment needs a new prospective card and a bounded scope; the current fixed G5 read cannot be reopened for tuning.

Physical fault progression and maintenance lead time still require external evidence. The current controllable shifts characterize generator-conditional detectability within a burst. Twenty-one bursts from one abnormal recording are not twenty-one independent failures.

## Calibration movement: an explicit, falsifiable extension

Current signed influence differentiates mean normal BCE through the fitted convex head. It omits the threshold policy's response to the changed scores. For a locally unchanged order statistic and scalar logit threshold T, the detection margin derivative is

    dm(x)/dw_i = -(grad_theta s(x) - grad_theta T)^T H^{-1} grad_theta loss_i.

This is our derivation, not an equation claimed from IMPACT. The current reference-loss influence lacks the threshold-gradient term. With the actual three-prefix N-to-2 policy, rank switches, strict ties and prefix substitutions make that derivative only piecewise meaningful. Use exact small-head refits and complete threshold replay to check any proposed local guide. Retain frozen-threshold and recalibrated-threshold controls, matched extra-normal support and shuffled targeting. Optimizing mean BCE alone does not prove improvement in tail ranking. A strictly increasing transformation such as p -> p^2 lowers normal BCE while preserving score ranks and recalibrated alarms; this is a mathematical counterexample, not a fitted correction adopted here.

The next research question is therefore whether **calibration-aware influence**, beyond matched normal support and ordinary normal-BCE influence, improves attainable weak-prefix detection at a protected normal-loss/tail risk. It must not be advertised as novel until prior art is checked, and it must not be selected from the already-read G5 results. Reserve training-only calibration/reference roles prospectively in a new card before using threshold information to guide fitting.

[Tong, Feng and Li, NP classification (2018), Proposition1 / Algorithm1](https://arxiv.org/pdf/1608.03109) also separates an empirical alarm cap from a population false-positive guarantee. Its order-statistic construction requires at least ceil(log(delta)/log(1-alpha)) held-out normal observations: alpha=1/120 and delta=.05 require358; alpha=6/120 and delta=.05 require59. These are illustrations under the paper's sampling assumptions, not guarantees for our dependent, quantized bursts or adaptive three-prefix thresholds. More synthetic siblings cannot increase the independent normal calibration sample size.
