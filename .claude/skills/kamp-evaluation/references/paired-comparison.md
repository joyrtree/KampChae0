# Paired comparison contract

## Input
Use one common long-form `predictions.csv` for every exact detector/config/seed. Required columns:
`detector,parent_id,case_id,evidence,family,severity,role,prefix,budget,policy,label,alarm,score,probability,probability_target,abstain,threshold,threshold_source,config_hash`.
Use globally unique parent IDs including recording ID. A case is one real burst or generated child; siblings share parent_id. Role is training / development / locked / retrospective. Preserve generated label meaning; Track A equipment labels remain unchanged.
`policy` distinguishes decision-prefix alarms from full-sequential alarms. Prefix, budget and policy must match; a stated budget is not proof of an achieved normal rate. Store achieved alarms/exposure and the §E3 threshold trace separately. Define whether abstention counts as a miss in the approved card; never remove abstentions from exposure. No point adjustment or label-driven alarm filling.

## Compute before design
1. Reject missing/duplicate cases, mismatched labels, roles, evidence, budgets or policies across detectors. Do not intersect away missing cases or align only by parent when a parent has several children.
2. Run `python scripts/g4_paired_errors.py predictions.csv --role development --out paired_errors.csv`. The helper reads label/alarm only; first check abstention encoding, threshold eligibility and achieved normal rates with §E9.
3. Per evidence × family × severity × prefix × budget × policy × label cell, count both-wrong, left-only-wrong, right-only-wrong, neither-wrong. For label=1 these are miss relationships; label=0 false-alarm relationships.
4. Report raw child counts AND equal-parent means: compute each parent's within-cell rate, then average parents. Never pool all severities or over-weight a parent because it has more children. The oracle-error rate is both-wrong; it is an unattainable label-aware diagnostic, not a deployable ensemble and not necessarily achievable at the same alarm budget.
5. For proposed or tested ensembles, list fixes AND regressions against the best component and simple fusion. Error diversity alone cannot approve fusion. Test the actual rule at the full-policy budget; selection weights/gates come only from allowed development data.
6. Explain errors with paired score traces and counterexamples. A variance ratio, modality classifier, or prefix pilot fails only its named assumption. It cannot kill all variants of a broader mechanism without showing why they require that assumption.

## Selection and uncertainty
Freeze the approved success/rejection criterion, nuisance-tuning budget and candidate count before candidate runs. Hold scientific factor, nuisance choices and frozen protocol variables distinct. A synthetic target gain must survive counter/assumed-normal and Track A ceilings, the best component/simple rival, and the card's complexity/latency limits.
For any interval or resampling, resample real parents within the declared cell/block, keeping siblings together; record blocks and seeds. Such intervals describe generator/parent sensitivity, not uncertainty across independent field faults. One abnormal recording is still one recording.
Do not use locked results to pick families, fusion weights or pilots. If results are inadequate, label INCONCLUSIVE rather than increasing the budget or reopening locked data.

## Sources and limitations
Adapted from [Kuncheva & Whitaker](https://lucykuncheva.co.uk/ensemble_diversity.html) (diversity is diagnostic, not sufficient), [Merlion](https://github.com/salesforce/Merlion) (common interfaces, not its default benchmark), [tuning playbook](https://github.com/google-research/tuning_playbook) (controlled scientific/nuisance choices), and [Kim et al.](https://ojs.aaai.org/index.php/AAAI/article/view/20680) (avoid inflated anomaly scoring). The particular CSV contract and parent weights are project design choices.
