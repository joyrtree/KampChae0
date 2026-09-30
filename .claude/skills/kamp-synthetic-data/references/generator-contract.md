# Generator contract and independent audit

## PLAN deliverables before model selection
Use the completed real B map as context, not as a recipe for recreating miss IDs. Start from train-normal signal structure and independent competing scenario mechanisms. Write the candidate-neutral target/counter/assumed-normal set before new component/ensemble ranking.
Return a versioned `scenario_manifest.json` with card_id, card_version/hash, lane, evidence_class, control_role, use_mode, generator/config hash (or PLANNED), parameter_fit_parent_ids, source/donor_parent_ids by role, model_input_whitelist, original/generated label meanings, severity levels, prefix grid, seeds, audit checks, gate decision reference and approval status.
Data-engineer validates IDs against frozen raw splits; new synthetic roles can subdivide allowed parents, never reassign G1 raw roles or consume R_LOW. Donor and parameter sources must obey rules/SYNTHETIC.md. State unavailable independent-parent evaluation honestly.

## BUILD and audit deliverables
For each child, save case_id, parent_id, donor_ids, raw_split, role, card/version, family, severity, seed, onset, original_label, generated_label, evidence_class and generated-file hash. Keep metadata outside the model input tensor.
Synthetic-data-engineer implements a deterministic generator and produces validation results. Critic independently reads code/config and recomputes:
- every source/donor/sibling role and train-only parameter fit;
- exact unchanged-channel/pre-onset equality and timestamps/lengths;
- modification present after onset, value range, NaNs and seams;
- labels separated, Track A equipment label unchanged, forbidden metadata excluded;
- target/counter/assumed-normal coverage per fixed severity × prefix, exclusions and unique-parent counts;
- rerun hashes and whether trivial amplitude/RMS/offset cues dominate the intended mechanism.

An audit checks whether the generator implements the card; it cannot certify that invented degradation is a physical fault.
Compare simple cue detectors with the proposed mechanism through approved EXP cards; the audit never tunes scenarios to make a detector win. A failed invariant blocks model use. A weak/unidentifiable physical premise limits claims or requires a prospective card revision, not silent repair.

## Generator overfitting and sensitivity
Keep the selected generator version fixed during component/ensemble development. Predeclare at least one affordable perturbation or counter-family not identical to the favored detector's statistic, with a rationale; if unavailable, report the resulting circularity.
Separate training eligibility from evaluation eligibility. Synthetic-assisted variants target generator labels and are separately named; they do not inherit real-fault probability meaning.
Reserve locked synthetic parents only if the frozen manifest permits an honest role. This remains generator-conditional; the later raw check is retrospective and cannot identify acquisition versus fault.

## Source critique
[K-Dense experimental design](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/experimental-design/SKILL.md) motivates study units and pseudoreplication checks.
[TSGBench](https://arxiv.org/abs/2309.03755) motivates multiple utility/generalization checks; similarity is insufficient.
[TimeGAN](https://papers.nips.cc/paper/2019/hash/c9efe5f26cd17ba6216bbe2a7d26d490-Abstract.html) motivates temporal fidelity; it does not justify fitting a GAN to 21 abnormal bursts. Prefer explicit auditable perturbations under this project's data/time constraints; do not import a generator solely because it is sophisticated.
