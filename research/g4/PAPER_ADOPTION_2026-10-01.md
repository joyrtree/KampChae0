# Primary-source adoption and rejection

Read against the G3 failure map and G4 five-family ledger; source popularity is not performance evidence. This is a bounded mechanism study, not reproduction of three complete published architectures.

| Primary source | Checked method | Adopted question | Rejected shortcut |
|---|---|---|---|
| CAPMix v2, https://arxiv.org/abs/2509.06419 (2026-08-03 revision) | Section3.3.2 sequence normal center, DTW threshold mu+gamma*sigma, ambiguous soft label1/gamma; Section3.3.3 input/latent mixup and TCN | Can hard synthetic labels near normal distort short-prefix decisions? | Distance from mean is not health truth; we do not copy a pooled TCN into n2–4 or claim that Euclidean v_n confidence is DTW/CAPMix reproduction. Mixup is not automatically physically realistic. |
| Nam et al., Learning from Failure, NeurIPS2020, https://proceedings.neurips.cc/paper/2020/file/eddc3427c5d77843c2253f1e799fe933-Paper.pdf | Section3 GCE gradient p_y^q*CE gradient; simultaneous bias/main networks; detached relative CE difficulty | Does failure reweighting emphasize valid counterexamples or observationally identical positives? | Biased-network difficulty is not evidence of fault visibility or real false-alarm risk. Instantaneous paper-equation MLP adaptation is explicitly different from official image architecture/trainer parity. |
| Zhou et al., IMPACT, ICML2026, https://proceedings.mlr.press/v306/zhou26as.html and https://arxiv.org/html/2603.29183v3 | Section3 influence -grad_val^T H^-1 grad_train; normal label flipping; latent feature perturbation; AppendixI rare normal group failure | Which training samples push a detector toward errors on separate actual-normal parents? | Influence is not per-sample loss, a label oracle, a real waveform generator or proof of physical fault realism. We do not flip rare normal labels to anomaly merely because they are influential. Full IMPACT not reproduced. |

The candidate contribution is not adding these names together. EXP-014 asks a narrower falsifiable question: are short-prefix failures attributable to synthetic supervision before any signal change, and is two-model LfF needed after that mismatch is corrected? SYN-VCE is essential to avoid assigning label-mask utility to the bias network. A negative result on the common protocol is useful evidence and keeps B as fallback.

All supplied real report blocks are already consumed. A final frozen read remains retrospective. No observational fault onset, actual maintenance lead time, multiple independent field failures or confirmed acquisition invariance is claimed.

## Source-first correction after user feedback

EXP014 is an unsuccessful NumPy paper-equation interpretation, not a reproduction of LfF. User clarified sequential failure learning/correction/final single detector and required official implementation reuse. Unexecuted EXP015 v1/v2 were superseded prospectively by v3; see its append-only card.

Official runtime pins are in `configs/paper_sources.json`. LfF GCE/EMA/MLP forward and the training weight block execute from original files; CAPMix's original mixup body executes with fixed paired sampling; IMPACT's original HVP executes to form a small exact head Hessian. Every architecture/loss/split/device substitution is declared. The unchanged source GCE has q*p_y^q and the original trainer has EMA/class maximum normalization, absent from EXP014. Source/code disagreements in CAPMix LR and IMPACT's single-step approximate influence are recorded, not concealed.

The final research candidate has one inference head per causal check, with teacher states used only to construct training weights. The component-off rows test whether correction beats direct visibility-masked CE, influence alone, failure alone, shuffled targeting and extra normal data. No automatic mutual complementarity or novelty follows from combining three sources.

Harness foundation inspected in full: `revfactory/harness` commit92d9f1b29e7af81acebf51a9fcd1832e739a1414, `skills/harness/SKILL.md`, Gitblob b65b956030f0dcf5fc2947e178e026a386b03855. Retain specialized producer/independent critic and resumable artifacts; extend existing roles/skills rather than create duplicated roles. Existing project commands are retained for compatibility; no new commands are introduced. The user's already explicit run/push authorization governs this task without a redundant confirmation.
