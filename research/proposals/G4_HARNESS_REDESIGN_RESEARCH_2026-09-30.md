# G4 harness redesign: research-backed amendment proposal

**Status:** Review draft, 2026-09-30 (Asia/Seoul). This document proposes changes; it does not change the repository, authorize synthetic BUILD, reopen the completed real-only experiments, or record a gate decision. Target repository: [joyrtree/KampChae0, branch kampye](https://github.com/joyrtree/KampChae0/tree/kampye).

## 1. Decision the harness must implement

The KAMP 2026 task is to predict manufacturing-anomaly probability, compare at least two models including a baseline (R2, 40 points), and justify a differentiated method (R5, 10 points). The intended research sequence is:

1. Specify, approve, generate, and audit **Track A** measurement-robustness and **Track B** hypothetical fault-logic scenarios.
2. Run at least two **existing implemented models** under the same inputs, prefix policy, and full-policy normal-alarm budget; map their distinct errors.
3. Design and test a defensible **ensemble** against its components and a simple fusion rival.
4. Map the **ensemble's own** remaining failure. Use the creativity workflow to propose an original, minimal mechanism that addresses that failure.
5. Test the unchanged ensemble with that mechanism OFF and ON, plus a simple alternative. Select a final submission configuration, which may be an ensemble plus the intervention.
6. Apply frozen configurations to the supplied real recordings, report probability quality, F1 counts, latency, and false alarms, and disclose that the abnormal recording was already used in research and is date-confounded.

The original abnormal recording provides only 21 evaluable bursts in the project's current analysis. Synthetic siblings increase controlled *conditions*, not independent observed faults. Track A sensor damage is not an equipment-fault positive. Track B measures sensitivity under a specified generator, not a validated physical degradation law or real maintenance lead time. A four-sample decision prefix spans about 0.3 seconds, so severity must vary independently of prefix.

This is a **prospective change of research order**, not a revision of G3, the five killed real-only G4 attempts, or B's fallback status. The prior 2026-09-30 D3b deferral of Track B BUILD and D4 prohibition of synthetic-assisted work would need an append-only superseding team decision. Named scenario IDs, use modes, and parent splits still require the card-level approval in rules/SYNTHETIC.md §S0. Do not infer that the strategy decision approves unknown cards.

## 2. What the current harness actually does

| Current component | Observed behavior on kampye | Needed adjustment |
| --- | --- | --- |
| [CLAUDE.md §4](https://github.com/joyrtree/KampChae0/blob/kampye/CLAUDE.md) | G4 ends with one proposed C and scenario PLAN; G5 evaluates real-only B vs B+C before synthetic scenarios. | State the revised research order and gate boundaries; preserve the existing competition, data, and claim rules. |
| [.claude/commands/next.md](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/commands/next.md) | G3 release routes to B failure map, /design pass2, synthetic PLAN, G4 gate; G4 approval routes to C implementation and real-only comparison. | Make a fresh /next invocation route to synthetic card review, approved BUILD/audit, existing-model comparisons, ensemble diagnosis, creativity-led intervention, and final evaluation in that order. |
| [.claude/commands/design.md](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/commands/design.md) and [kamp-pipeline-design](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/skills/kamp-pipeline-design/SKILL.md) | pass2 requires B's failure map, selects an intervention first, and attaches synthetic PLAN afterward. | Preserve historical pass1/pass2 meaning; add explicit **ensemble** and **ensemble-intervention** design modes. Do not call model-engineer a creativity agent. |
| [.claude/agents/synthetic-data-engineer.md](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/agents/synthetic-data-engineer.md) | PLAN reads a draft C proposal and supported G4 hypothesis; BUILD requires approved cards. | Let PLAN use the existing failure map and competing structural hypotheses before C exists. Keep BUILD restricted to approved card IDs, modes, and splits. |
| [.claude/commands/failure-map.md](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/commands/failure-map.md) and [failure-analyst](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/agents/failure-analyst.md) | Exact-model FP/FN/latency map; no fixes proposed. | Reuse for the *exact ensemble run* and add a paired component-versus-ensemble disagreement table; preserve unit, denominator, and evidence-status labels. |
| [.claude/commands/experiment.md](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/commands/experiment.md) and [model-engineer](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/agents/model-engineer.md) | Implement only approved EXP cards, using evaluation and reproducibility skills. | Preserve this boundary. Add card examples/fields for component, ensemble, intervention OFF/ON, simple fusion rival, and separately named synthetic-trained variant. |
| [.claude/commands/gate.md](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/commands/gate.md) and [critic](https://github.com/joyrtree/KampChae0/blob/kampye/.claude/agents/critic.md) | G4 primarily decides C concept and per-card synthetic approval. | Add one concrete G4 synthetic-card approval package and a later ensemble/intervention experiment decision, without auto-approval or serial approval of routine substeps. |
| [rules/SYNTHETIC.md §S0/§S8/§S9](https://github.com/joyrtree/KampChae0/blob/kampye/rules/SYNTHETIC.md) | PLAN follows real failure analysis; §S9 assumes real-only B versus B+C first; synthetic training is separate. | Keep approval, provenance, controls, and claims. Allow an approved **synthetic-first development route**, explicitly separating generator-conditional model selection from the subsequent retrospective real check. |
| [rules/CREATIVITY.md §K10/§K11](https://github.com/joyrtree/KampChae0/blob/kampye/rules/CREATIVITY.md) | Synthetic-only improvement cannot establish a field contribution; independent Lead/critic scores are required. | Retain both. Require prospective raw score sheets for the ensemble and intervention rounds; do not manufacture them for completed G4 attempts. |

**Critical integration finding:** Editing only DECISIONS.md or writing another team prompt cannot fix /next and /design, because their current command text actively re-enters the old workflow. Editing only agent descriptions cannot fix the orchestrator either.

### Role-level capability changes

| Role | Existing strength to retain | Specific G4 capability to add | Source in §3 |
| --- | --- | --- | --- |
| Lead / /next | State-driven orchestration and team gate discipline | Resume from committed artifacts; route each stage only when its prerequisites and authorizations exist | Harness |
| data-engineer | Frozen raw-data contract and split manifest | Define/check parent-level training, development, threshold, and synthetic evaluation partitions; never assign synthetic offspring independently | Experimental design; TSGBench |
| synthetic-data-engineer | PLAN/BUILD separation and reproducible provenance | PLAN before C exists; output machine-readable card/provenance manifest; audit target, counter, assumed-normal and unchanged-channel checks | Harness producer-reviewer; experimental design |
| ideator | Independent blind cards under distinct lenses | One round to challenge existing-model fusion and a later round to solve a measured ensemble failure; do not see locked synthetic/real outcomes | Si et al.; scientific-brainstorming |
| failure-analyst | Exact-run diagnosis without implementing fixes | Pair component errors on identical parents, compute shared misses/false alarms and ensemble residuals, state rival explanations | Kuncheva & Whitaker; rigorous anomaly evaluation |
| model-engineer | Approved-card implementation, probability and reproducibility | Run multiple approved components, fusion rivals, ensemble OFF/ON and synthetic-trained variants using one common output schema; no unsanctioned design choice | Merlion interface; tuning playbook |
| critic | Independent proposal/result review | Score candidate cards before seeing Lead scores; inspect generator source splits and causal claims; review the exact OFF/ON comparator and gate artifact | Si et al.; Harness producer-reviewer |
| reporter | Evidence-tagged submission narrative | Keep real, Track A and Track B tables separate and identify the generator-conditional versus retrospective claim scope | Kim et al.; TSGBench |

The existing kamp-data-contract skill owns split facts, kamp-synthetic-data owns scenario design and generator audit, kamp-pipeline-design owns idea generation and experimental proposals, kamp-evaluation owns matched comparisons/error analysis, and kamp-reproducibility owns deterministic reruns. Extend only the skills whose input/output contracts change; no new general-purpose creativity skill belongs on model-engineer.

## 3. Research and open-source evidence translated into capabilities

These are **design inspirations**, not evidence that a particular model will work on this press dataset. GitHub star counts were checked from repository metadata on 2026-09-30; only the repositories in this table meet the requested 1,000-star threshold. Stars measure adoption/attention, not scientific validity.

| Primary source | What it supports | G4 harness change | Boundary |
| --- | --- | --- | --- |
| [revfactory/harness](https://github.com/revfactory/harness), **9,098 stars**, especially its [README](https://github.com/revfactory/harness/blob/main/README.md) and [harness skill](https://github.com/revfactory/harness/blob/main/skills/harness/SKILL.md) | Separate **who** (agent), **how** (skill), and **when** (orchestrator); select pipeline, independent fan-out, and producer-reviewer patterns by control flow; test a fresh entry route. | Keep /next as the project orchestrator; use independent ideators and critic in /design, producer-reviewer for generator BUILD/audit, and deterministic scripts for repeatable measurement. Add command trigger and resume tests. | Do not copy its generated team wholesale or require its optional Workflow runtime. Its author-run 15-task A/B is not a KAMP validation result. |
| [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills), **47,193 stars**, [scientific-brainstorming](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/scientific-brainstorming/SKILL.md), [experimental-design](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/experimental-design/SKILL.md) | Independent idea generation; label proposal/assumption/evidence/decision separately; predefine study units and controls; avoid pseudoreplication. | Extend the existing kamp-pipeline-design and kamp-synthetic-data skills; keep two-stage ideation (ensemble, then intervention after ensemble results) and parent-level synthetic partitions. | Adapt principles only. Do not install external skills or import unrelated domain instructions into this repository. |
| [google-research/tuning_playbook](https://github.com/google-research/tuning_playbook), **30,345 stars** | Identify the factor being tested and hold or fairly tune nuisance choices. | Separate scientific variables (Track B mechanism/severity, ensemble/intervention OFF/ON) from frozen protocol variables (prefix, split, alarm budget); use matched comparisons. | Its deep-learning hyperparameter recipes do not mandate a deep network or large search here. |
| [salesforce/Merlion](https://github.com/salesforce/Merlion), **4,485 stars** | Unified interfaces for anomaly detectors, ensembles, and evaluation help keep model comparisons aligned. | Define a common experiment-card/output contract: per-parent score, estimated probability with target, sequential alarm, threshold provenance, abstention, and runtime. | Do not substitute Merlion defaults or long contiguous-series assumptions for the project's four-sample burst contract. |
| [Si et al., ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/ea94957d81b1c1caf87ef5319fa6b467-Abstract-Conference.html), “Can LLMs Generate Novel Research Ideas?” | Blind review exposed weaknesses in LLM self-evaluation and diversity despite promising novelty. | Ideators receive a controlled brief; Lead and critic score independently before seeing each other's sheets; retain dissent and feasibility checks. | A high creativity score is not experimental validation. |
| [Kuncheva & Whitaker, Machine Learning 2003](https://lucykuncheva.co.uk/ensemble_diversity.html), “Measures of Diversity in Classifier Ensembles…” | Pairwise disagreement and double fault describe different ensemble error relationships. | Measure paired component errors and ensemble residuals on identical parent bursts; compare against best component and simple fusion at matched budget. | Diversity by itself does not imply improved accuracy; synthetic siblings are not independent samples. |
| [Yoon et al., NeurIPS 2019](https://papers.nips.cc/paper/2019/hash/c9efe5f26cd17ba6216bbe2a7d26d490-Abstract.html), “Time-series Generative Adversarial Networks”; [Ang et al., TSGBench](https://arxiv.org/abs/2309.03755) | Time-series generators require checks of temporal structure, downstream behavior, and generalization beyond surface similarity. | Audit channel invariants, parent split, scenario controls, and transfer to real recordings; report per-family/severity cells. | These works do **not** justify training TimeGAN on 21 abnormal bursts or claiming invented faults are physical events. |
| [Kim et al., AAAI 2022](https://ojs.aaai.org/index.php/AAAI/article/view/20680), “Towards a Rigorous Evaluation of Time-Series Anomaly Detection” | A permissive event-scoring rule can inflate apparent gains, even for weak scores. | Preserve burst-level counts, the complete sequential alarm policy, exact denominators, and matched alarm budgets. | The paper critiques point adjustment; the project need not adopt the paper's entire benchmark. |

**Excluded from the >=1,000-star GitHub evidence list:** TheDatumOrg/TSB-AD (335 stars) and decisionintelligence/TAB (144 stars) at this check. Their papers may still be useful as papers, but they do not satisfy the user's GitHub-star criterion. SDV is tabular-first and is not a recommended generator for these bursts.

## 4. Proposed orchestration contract

The names below are *proposed modes or gate labels*, not claims that they already exist.

| Transition | Owner and reusable entry point | Required artifact before moving on | Stop condition |
| --- | --- | --- | --- |
| Existing G4 state → synthetic PLAN | /next → synthetic-data-engineer using kamp-synthetic-data; data-engineer confirms parent split manifest; critic reviews | Versioned Track A card and Track B target/counter/assumed-normal cards; explicit use modes, source split, formula, controls, costs | /gate returns a **single named-card BUILD decision**; no generation before it |
| Approved cards → BUILD/audit | Synthetic-data-engineer BUILD → critic; deterministic scripts rather than an LLM-generated CSV | Generator version, command/config/hashes, parent provenance, split inheritance, changed/unchanged channel checks, labels, per-family counts | Failed controls/leakage/invariant ⇒ stop or revise card at a new gate; never silently tune |
| Audited scenarios → existing models | /experiment approved cards → model-engineer using kamp-evaluation and kamp-reproducibility | At least two implemented-model outputs at matched inputs, splits, prefix, budgets; calibrated/qualified probability output | Sanity check or unfair comparison ⇒ fix before interpreting |
| Existing outputs → ensemble proposal | /failure-map on exact runs → /design **ensemble** (Lead, ideators, independent critic) | Error overlap, double faults, simple fusion rival, bounded ensemble proposal and experiment cards | No credible complementarity ⇒ record result; do not force fusion |
| Approved ensemble → ensemble failure map | /experiment ensemble card → /failure-map **exact ensemble run** | Component/ensemble paired errors, Track A alarms, Track B target/counter/assumed-normal behavior, rival explanations | No defensible residual mechanism ⇒ simpler model remains eligible |
| Residual failure → original intervention | /design **ensemble-intervention** using kamp-pipeline-design/CREATIVITY; /gate approves concrete EXP cards; /experiment executes them | Prospective independent K11 sheets, falsifiable mechanism, ensemble OFF/ON, simple fix rival, non-target check, critic verdict | Stop at fixed budget or freeze date; preserve negative results |
| Frozen candidates → final read | G5 critic/gate → reporter and /submit-check | Real retrospective comparisons, synthetic controlled results in separate tables, R2/R5 claim limits, Run-All | If predeclared selection/fallback criterion fails, use supported fallback and disclose the selection path |

Do not name a new mechanism, model family, number of branches, fusion weights, or synthetic formula in /next. The specialist agents and approved experiment cards own those choices. A fallback to B is a scientifically valid result; an ensemble contribution must be earned by matched-budget gains and an OFF/ON intervention.

## 5. Surgical file-level amendment plan

**Phase A — restore the route before any new experiment.**

1. Append the team decision to research/DECISIONS.md; update STATE.md and CLAUDE.md §4 to identify the current synthetic card gate and the eventual ensemble/intervention route. Preserve previous G4 and G3 entries.
2. Change /next so it chooses the new route from current state and approved card IDs. Keep its stop-at-gate behavior and Korean progress updates. Add an explicit resume check: after a fresh session, it must not invoke the historical pass2 as if it were a new raw-data search.
3. Add a narrow /synthetic command for PLAN versus approved BUILD/audit **if** the existing /next cannot delegate this reliably. Do not duplicate §S0's rules in the command. The new command should call the existing synthetic-data-engineer and skill.
4. Extend /gate to package the named A/B cards, use modes, source splits, and the bounded initial EXP cards into one reviewable decision. A later experiment gate may approve the ensemble intervention after its failure is actually observed.

**Phase B — connect skills and agent handoffs.**

5. In synthetic-data-engineer.md and kamp-synthetic-data/SKILL.md, remove the dependency on a preselected C for PLAN; use existing real-data failure analysis as a hypothesis source without tuning to the 21 abnormal outcomes. Define a returned card manifest readable by /gate and /next.
6. Add modes to /design and kamp-pipeline-design/SKILL.md: **ensemble** begins from paired existing-model errors; **ensemble-intervention** begins only from a measured ensemble failure. Each invokes blind ideators, Lead/critic independent K11 tables, then a precise EXP card. Preserve old pass1/pass2 for historical replay.
7. Extend failure-map.md and failure-analyst.md for exact ensemble runs and paired error overlap. The analyst still diagnoses; it never invents the fix. Extend the experiment-card template or evaluation skill for component IDs, parent IDs, scenario/evidence class, OFF/ON, simple rival, and identical full-policy budgets. Model-engineer remains an implementer, not the creativity owner.
8. Make the smallest necessary amendment to rules/SYNTHETIC.md §S9 so synthetic-first **development** is allowed by approved cards. Retain §S0 authorization, §S2/S3 split/freeze, §S4 controls, §S6 audit, §S8 severity/prefix, and §S9 real-only reporting. Keep rules/CREATIVITY.md K10's warning that a gain confined to a bespoke synthetic generator does not establish field value.

**Phase C — verify the harness before trusting it.** Inspect /critique and /submit-check for broken references. Avoid editing them if they already work. Put reproducible validators in scripts only when the same mechanical check would otherwise be repeated. Do not clone external skill packages or introduce unverified Workflow/SendMessage dependencies merely because revfactory/harness documents them.

## 6. Scientific controls the command path must enforce

- **Selection unit:** a real parent burst, not a generated child or an overlapping prefix. Count per parent and report the number of unique parents; do not turn 116 parents × several severities into hundreds of independent failures.
- **Generator:** train-normal fitted parameters, frozen formula and seeds, parent-level split inheritance, target/counter/assumed-normal controls, no scenario metadata in model features. A targeted scenario cannot by itself validate the model designed for it.
- **Track A:** equipment label unchanged; alarms, quality flags, and abstentions reported separately. No sensor-corruption child becomes a fault-positive.
- **Model comparison:** same prefix policy and normal full-policy alarm budget; include best component and a simple combination rival. An ensemble only matters if residual errors differ meaningfully at the same budget.
- **Probability:** generated-positive probability, if fitted, targets the generator's label process. Retain the real-data probability target and state calibration limits separately; do not call a score a field fault probability.
- **Real recordings:** the abnormal recording was already read during design, and its date is confounded with condition. A final real OFF/ON table is an honest retrospective consistency check, not a fresh external validation set. No post-read retuning.
- **Timing:** compare severity at fixed prefix; report first-alarm prefix at fixed severity. Do not convert virtual onset or the 0.3-second prefix into a real maintenance lead-time claim.
- **Stops:** freeze on October 2; reserve October 3–4 for Run-All, report, prediction file, ZIP, and submit-check. If an authorized experiment cannot be audited in time, keep the strongest supported fallback and record what was not run.

## 7. Acceptance tests for the proposed harness amendment

These are dry-run checks of *routing and handoffs*, not demands for new model-performance tests.

1. From the current STATE.md, a fresh /next identifies the synthetic PLAN/card-review gate. It does not run another five real-abnormal design iterations or generate data.
2. /synthetic BUILD with an unapproved ID, training use mode, or parent split stops. An approved set produces a manifest that critic can audit without reconstructing context from chat.
3. /experiment rejects an unapproved or unregistered EXP card. The model-engineer does not invent ensemble weights or a fix absent from the card.
4. /design ensemble requires outputs from at least two existing exact runs and records a paired error table plus an independent critic score sheet. /design ensemble-intervention rejects a request lacking an exact ensemble failure artifact.
5. A synthetic child with fault-positive label on Track A, a child assigned to a different parent split, or a model input containing scenario ID is rejected before scoring.
6. A complete resumed /next trace shows scenario approval → BUILD/audit → existing models → ensemble → ensemble failure → intervention OFF/ON → critic/gate → freeze/report. Each gate resumes from committed artifacts; no command skips the team decision.
7. Report tables keep real, Track A, and Track B outcomes separate; an apparent gain at a higher false-alarm budget does not satisfy the OFF/ON test.

## 8. Recommended next decision, not yet executed

Approve this **harness-redesign direction** first. Then apply the Phase A/B minimal diffs, verify the seven route checks, commit the repository changes only on an explicit subsequent instruction, and let the repaired /next prepare **one concrete scenario-card approval package**. This document itself is the requested review artifact; it has not modified the GitHub repository.

### Source and verification notes

- Repository files were read from the current kampye branch on 2026-09-30. Source links in §2 identify the exact paths; check for later commits before implementation.
- The GitHub star counts in §3 are a point-in-time metadata check, not a quality score or a promise that each external skill is suitable.
- Paper results are used to motivate blind ideation, paired ensemble diagnosis, generator validity checks, and fair anomaly evaluation. The specific G4 route and guardrails are **our design inference** for this dataset and competition, not an empirical claim made by those papers.
