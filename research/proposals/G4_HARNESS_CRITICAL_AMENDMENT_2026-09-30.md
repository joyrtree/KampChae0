# G4 critical harness amendment — 2026-09-30

## Purpose and implementation status
Implement the capabilities proposed in `G4_HARNESS_REDESIGN_RESEARCH_2026-09-30.md`, critically adapting both the existing project harness and external evidence. The earlier commit `1d4ea2b` restored the route but did not implement enough of the comparison, isolation and artifact contracts. This amendment corrects that gap.
The research proposal is retained as a dated proposal, not a sacred operating instruction. Historical results are preserved; current agents, commands and skills are revised. This amendment authorizes harness work only. No scenario BUILD, new EXP, training, final model or G5 is approved by it.

## 1. Critique of existing project behavior and the previous amendment

| Existing element | Strength | Failure or gap | Change and why it is preferable |
|---|---|---|---|
| /next, STATE, decision log | Explicit team gates and a known fallback | Stage headings could substitute for exact artifact/version checks; old route drove raw-only search | Artifact handoffs verify inputs, approval scope and exact review versions before dispatch; commands remain orchestrators |
| /design and creativity rules | Independent idea generation, K11, falsifiability | “Independent” lacked an auditable access packet; generic merging can erase different assumptions | Separate frozen input packets/raw sheets, stable original IDs and assumption/prediction-based clustering |
| ideator | Blind lens-based generation | Told to write cards without Write permission; required template absent from allowed reads | Add Write only for assigned output and allow IDEA_CARD; record actual input paths |
| failure-analyst | Exact-run diagnosis, no fixes | “Overlap/oracle” was an instruction without a computation contract; parent-only alignment loses sibling identity | Shared case-key output schema, deterministic paired-error helper, parent-weighted per-cell rates and explicit oracle limits |
| model-engineer | Reproducible approved-card implementation | Detector outputs and tuning budgets could vary; free-form analysis repeated per model | Common adapter/output contract and scientific/nuisance/frozen variable record; creativity remains with design specialists |
| synthetic-data-engineer | PLAN/BUILD separation and deterministic generation | Manifest and audit were mostly prose; failure-targeted scenarios risk planting the solution | Machine-readable card manifest and child provenance; candidate-neutral controls and trivial-cue audit before model ranking |
| critic | Independent review and leakage checks | Review verdict could be mistaken for evidence or reused across changed versions | Recompute decisive checks, record access/version, distinguish construction fidelity from physical validity |
| reporter | Rubric/evidence-tagged writing | R5 story could omit the ensemble's actual regressions or unfavorable real panel | Trace components → simple fusion → ensemble → same-ensemble OFF/ON; separate evidence panels and claim limits |
| assumption pilots | Early feasibility checks save time | A failed convenience estimator or unstable statistic can over-reject an entire mechanism | Classify necessary / convenience / unresolved; restrict KILL scope, permit INCONCLUSIVE without reopening search |

This is a procedural improvement, not proof that agents become scientifically correct or that an ensemble will improve performance.

## 2. Critique of external sources and adoption decisions

The proposal's GitHub star counts were checked on 2026-09-30 and are a dated popularity filter (>=1k), not evidence of quality. Do not import a package or runtime merely because it passes that filter.

| Source | Useful evidence/principle | Limitation or rejected transfer | Adopt / adapt in this repository |
|---|---|---|---|
| [revfactory/harness](https://github.com/revfactory/harness) (9,098 stars at proposal check) | Separate agents (who), skills (how), orchestration (when); progressive disclosure; producer-reviewer; artifact passing/resume | Optional Workflow APIs/model tiers may not exist here; author-run software-task results do not validate research; loop-until-dry and judge agreement cannot establish scientific truth | Keep current Claude delegation; add small handoff index and stage contracts; use bounded correction, no runtime migration |
| [K-Dense scientific brainstorming](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/scientific-brainstorming/SKILL.md), repository 47,193 stars | Independent generation, explicit assumptions/predictions, transparent scoring and dissent | Extra brainstorming/reopening steps can consume deadline; broad domain procedures are not task-specific validation | Adapt input isolation, raw score provenance and assumption-class protocol into existing creativity skill; no wholesale install |
| [K-Dense experimental design](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/experimental-design/SKILL.md) | Specify study units, replication and control structure | No split/statistical method can turn siblings into independent faults or separate fault from recording date | Real-parent roles, donor/sibling audit, per-cell parent weighting; explicitly retain confounding limit |
| [Google tuning playbook](https://github.com/google-research/tuning_playbook) (30,345 stars) | Separate scientific, nuisance and fixed choices; answer a question with controlled comparisons | Large deep-learning searches and optimizer recipes are unsuitable defaults for n=4 and this deadline | Predeclare equal nuisance budgets/candidate counts, hold frozen protocol fixed; no architecture mandate |
| [Salesforce Merlion](https://github.com/salesforce/Merlion) (4,485 stars) | Unified detector/ensemble outputs and evaluation paths | Its long-series/default postprocessing cannot silently replace burst policy | Adopt a project-specific common output contract, not Merlion installation or metrics |
| [Si et al., ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/ea94957d81b1c1caf87ef5319fa6b467-Abstract-Conference.html) | Human blind evaluation found promising LLM novelty with feasibility/self-evaluation concerns | NLP idea study does not prove this multi-agent team or idea score predicts pump-detection gain | Independent assessor packets, feasibility pilots and dissent; scores stay decision aids |
| [Kuncheva & Whitaker, 2003](https://lucykuncheva.co.uk/ensemble_diversity.html) | Pairwise error/diversity measures diagnose ensemble relationships | Diversity need not yield accuracy; label-aware oracle routing is not deployable or budget-feasible | Paired miss/FP cells, fixes/regressions, then actual matched-budget fusion vs best component/simple rival |
| [Kim et al., AAAI 2022](https://ojs.aaai.org/index.php/AAAI/article/view/20680) | Permissive point adjustment can inflate anomaly scores | Does not prescribe our burst split, threshold or probabilities | Preserve exact burst/parent counts, no point adjustment, full-policy achieved normal rates |
| [TimeGAN, NeurIPS 2019](https://papers.nips.cc/paper/2019/hash/c9efe5f26cd17ba6216bbe2a7d26d490-Abstract.html), [TSGBench](https://arxiv.org/abs/2309.03755) | Temporal fidelity and multiple downstream/generalization checks matter | Realism/similarity is not physical fault validity; tiny abnormal set cannot justify a learned fault generator by citation | Prefer transparent approved perturbations, invariants, counter-families and separate transfer check; do not mandate GANs |

These are design inferences for this dataset, not performance claims in the cited papers.

## 3. Who owns the improved capabilities

| Owner / entry | Procedure | Required evidence returned |
|---|---|---|
| Lead /next | Artifact-driven routing; G4_HANDOFF | Input/approval/output/review versions, status, stop and next eligibility |
| synthetic-data-engineer /synthetic | kamp-synthetic-data + generator-contract reference | Scenario manifest, child provenance, invariant results; critic independent audit |
| model-engineer /experiment | kamp-evaluation + reproducibility | Exact approved adapters/configs, canonical predictions, achieved budgets, checks |
| failure-analyst /failure-map | kamp-evaluation + paired-comparison reference + script | Child and parent-weighted cells, overlap, oracle limit, fixes/regressions, residuals |
| ideators + Lead + critic /design | kamp-pipeline-design + prospective-design reference | Independent cards and raw sheets, variants/dissent, necessary vs convenience assumptions, bounded EXP |
| critic /critique; team /gate | Relevant procedure and immutable target | Recomputed checks, objections, limits; only team approves |
| reporter | Reviewed evidence and claim trace | Separate synthetic/real panels, R2 tradeoffs, earned R5 contribution |

Model-engineer does not need a generic creativity skill to invent undocumented changes during implementation. Its implemented architecture can be an ensemble plus original intervention; “freeze model” freezes the complete configuration and policy, not necessarily one estimator.

## 4. Scientific direction and boundaries

The prospective route is **approved Track A/B synthesis → at least two existing models → measured complementarity → tested ensemble → exact ensemble residual → original intervention OFF/ON → frozen synthetic and retrospective raw read**.
The synthetic generator is fixed before ranking new components. Its target, counter, assumed-normal and Track A panels test the mechanism's scope; it does not reproduce exposed miss IDs. Simple cues and fusion rivals prevent a planted answer from masquerading as originality.
Raw evidence is scarce and already explored. Synthetic children increase controlled perturbation coverage, not independent real-fault evidence. The final raw check measures retrospective consistency and regressions; it cannot prove field transfer or resolve date/fault confounding.
A failed raw consistency criterion cannot be repaired by tuning after readout. Select the supported fallback under the predeclared rule and document the result.

## 5. Bounded stopping and verification

Historical real-only five-iteration results remain untouched. Prospective defaults: one ensemble design round, one intervention design round and one focused correction per gate package, bounded by approved EXP/CPU counts and the 10-02 freeze. Further research needs a concrete team decision; no automatic five-more or loop-until-dry.
The paired helper is tested on deliberate fixture cases: uneven siblings, complementary mistakes, missing detector coverage, inconsistent labels, duplicates, budget mismatch and cross-role parents. Fixtures are harness QA, not competition synthetic data.
Static checks verify direct reference resolution, ideator output permission/template access and command-to-procedure links. This does not test real Claude routing or model performance; a fresh-session /next trace and actual stage outputs remain future execution evidence.
