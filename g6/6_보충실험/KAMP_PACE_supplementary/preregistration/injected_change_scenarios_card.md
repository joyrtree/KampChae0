# SC-P01–P04 v1 — paired, weak, prefix-visible and prefix-absent scenarios

Execution authorization: ../EXECUTION_SCOPE_2026-10-01.md. Version and complete machine configuration must be hashed before BUILD. No shape or strength is taken from the abnormal file.

Shared parameters: normal training parents 0–219 only; canonicalized inputs. Use the between-parent standard deviation of prefix-4 channel mean as each channel's injection scale. Severities are separate runs s in {0.25, 0.5, 1, 2}; signed plus/minus shifts. Each offspring inherits its raw parent split and one role; no donors. Preserve all timestamps/lengths. Eligible parents have at least four samples; exclusions are counted. Prediction inputs are original causal v_n (15 features), not metadata. Generate and save the first four samples only because these cards exclusively evaluate the 2/3/4-sample policy; onset landmarks are virtual and no future raw sample is a feature.

### v1.1 pre-BUILD critic correction (2026-10-01)
After EVERY injection, invoke the original canonicalize() on the generated frame. Prefix visibility is any actual nonzero changed-channel delta in finalized samples 1..n, not nominal onset alone. The generator verifies pre-onset/unchanged-channel equality after snapping and records actual delta size; a nominal shift erased by quantization is counted and receives no visible-positive training weight. Per-severity manifest IDs include s explicitly. Configuration is frozen before BUILD; this correction precedes any generation/model outcome.

SC-P01 (Track B hypothetical degradation, target): AI2 current constant level shift after onset 1 or 3 (first modified sample is onset). Both signs. One child per parent/sign/onset/severity. Fixed severity is not a function of prefix. Current offsets are compatible with acquisition differences; this is a statistical test of supervision, not a physical fault law.

SC-P02 (Track B hypothetical degradation, counter): same construction on AI1 vibration, current and AI0 exactly unchanged. The shape and severity use train-normal data, not abnormal id 8.

SC-P03 (Track A measurement corruption, assumed-normal equipment label): all three channels scaled by 1.02, original equipment label 0; a mild calibration-gain perturbation, not a verified harmless operating change. Count alarms separately, no fault-positive relabeling. Real high-current normal parents also remain negatives without transformation.

SC-P04 (Track B hypothetical degradation, structural counter): localized signed level perturbation on AI0 at sample 3 only, fixed amplitude s. Used exclusively for held-family sensitivity, never synthetic training. This is not a physical impulse spectrum claim at 10 Hz. Other channels exact.

Onset 3 is a separately declared virtual-timing sensitivity: at n=2 the P01/P02 prefix is bit-identical to its normal parent, at n=3/4 it contains injected change. At least two pre-onset and two post-onset samples exist. Target labels have separate scenario_label=1 and prefix_visible=(prefix>=onset). An unmodified prefix remains observationally ambiguous under scenario-level labels; it is not proof of a model defect if that prefix cannot be classified. Primary fixed-onset-1 severity grids and onset-3 sensitivity are kept separate.

Parent roles and source ranges are frozen in EXECUTION_SCOPE. Children in development/locked never become training examples. All scales fit exclusively to training normal. Siblings count by unique parent in every table. New seeds of one formula are not new fault families.

Predeclared construction checks: raw hashes; unchanged channels; pre-onset equality; canonicalization idempotence; generated minus parent exact specified shift within snapping tolerance; no NaN; original labels remain separate; deterministic rerun; parent-role disjointness; prefix-2 equality for onset3; configuration hash and provenance for every child. Failed invariants block model use.

Interpretation criterion: any sensitivity gain requires no increase over the comparator's SC-P03 alarms and no material loss on P02/P04 counters at the same measured budget. Report failed conditions too. This scenario characterizes generator-conditional sensitivity to a stated injected severity at a fixed prefix and alarm budget. A matched OFF/ON result here can guide development but is not independent evidence of field value; the supplied real-data read is retrospective and already consumed.
