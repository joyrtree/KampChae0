# Decision Log (append-only)

Only the team decides. Claude records decisions verbatim after `/gate`. Never edit or delete past entries; a reversal is a new entry that links the old one.

## 2026-09-27 — Harness v2 adopted

- Decision: team replaced harness v1 with v2 (competition contract on top, team as gate authority, single-source rules, git instead of snapshot scripts, baselines before synthetic data).
- Research decisions: none yet. All earlier findings are `[TRANSMITTED]` (see `STATE.md`).
- Earlier example designs (PhyS-USAD etc.) are reference only (`research/HYPOTHESES.md` §B); the pipeline is designed fresh from the data contract.
- Next: G0 setup, then G1 `/data-contract`.

## 2026-09-28 — G1 Data contract & protocol — APPROVED with one override

- **Decision (team's words): `APPROVE`**, with the primary decision prefix overridden from `n = 5` to
  **`n = 4`**, and row 4 (mandatory value-lattice canonicalization) explicitly approved for addition to
  `rules/DATA.md`. Rows 1, 2, 3, 6, 7, 8, 9 approved as written.
- **Artifact decided on:** `research/data_contract_v1.md` (commit `ca9f8ce`), §16 "Decisions for G1 approval",
  9 rows; `data/processed/split_manifest_v1.csv`; `results/g1/`.
- **Evidence considered:** `research/data_contract_v1.md` §4, §7, §9, §10, §11, §16;
  `results/g1/03_leakage_probe.csv`; `data/processed/split_manifest_v1.csv`.
- **Critique IDs accepted / rejected:** none — no `/critique` pass was run on the data contract.
- **What changed (protocol, pipeline, scope):**
  - `rules/EVALUATION.md` §E1 — all rows FROZEN 2026-09-28; primary prefix **n = 4 (0.3 s)**; reported
    prefixes n ∈ {3, 4, 5, 10}; burst gap rule `dt > 0.2 s` → 599/21; normal-alarm budget ≤ 1/120 = 0.83%
    with a secondary 6/120 = 5% operating point; new row for mandatory canonicalization.
  - `rules/EVALUATION.md` §E2 — normal split FROZEN at train 0–351 / val 352–471 / test 472–598
    (352/120/127), sensitivity split B pre-registered; abnormal bursts FROZEN at 3-fold rotation over
    blocks A = 0–6, B = 7–13, C = 14–20, headline pooled k/21 plus per-fold results.
  - `rules/EVALUATION.md` §E5 — probability plan FROZEN; calibration on the fold's selection block.
  - `rules/DATA.md` §D2.1 — **new rule**: acquisition precision / value lattice is a forbidden input class,
    with the mandatory canonicalization formulas and the standing leakage probe check.
- **Correction recorded at the gate (row 5 wording).** §16 row 5 states that moving to n = 4 costs 0.8 pp on
  normal bursts. The sign is wrong. §10 `[VERIFIED]` gives normal evaluable 575/599 (96.0%) at n = 4 versus
  570/599 (95.2%) at n = 5, so n = 4 **gains** 0.8 pp on normal bursts and 9.5 pp on abnormal bursts
  (20/21 vs 18/21): it dominates n = 5 on both evaluable fractions. The genuine cost of n = 4 is less signal
  per decision (0.3 s instead of 0.4 s), whose effect on discriminative power is a model result and was not
  known at G1. The override to n = 4 was made with this correction on the table. During the gate the team
  briefly directed n = 5 and then reconfirmed n = 4 after the correction was restated; n = 4 is final.
  `research/data_contract_v1.md` §16 is kept verbatim as proposed; the corrected numbers live in
  `rules/EVALUATION.md` §E1.
- **Consequence to carry into the report:** at n = 4 the maximum attainable recall is 20/21 = 95.2% by
  abstention alone (one abnormal burst is shorter than 4 samples). This is a data fact fixed before any model
  ran, not a model result.
- **Next experiment(s) approved:** none yet — G2 `/design pass1` is authorised to produce the A/B/C pipeline
  proposal with the probability plan and rubric mapping. Experiments start at G3, after the G2 gate.
- **Result that would reverse this decision:** evidence that the canonicalization grids are wrong (a probe
  reading materially below 100% for either file at stage `canonicalized`), or a demonstration that the
  R_LOW-edge split boundary leaves a regime with fewer than ~20 bursts in its block. A model result cannot
  reverse a G1 value; changing one needs a new gate decision and invalidates comparisons made under the old
  value (`rules/EVALUATION.md` §E0).
- **Compliance rows still OPEN:** R1 (evidence exists, report chapter not written), R2a, R2b, R2c, R3, R4,
  R5, R6, T1, Z1 — all OPEN. No row moves to MET at G1.

## 2026-09-28 — G2 Pipeline v1 (Design Pass #1) — APPROVED to proceed

- **Decision (team's words, verbatim):** "critic independent scoring 하던거 이어서 진행해서 G2 마무리해.
  그리고 G3까지만 진행하고 멈춰." — i.e. finish G2 and proceed through G3, then stop. Recorded as
  **APPROVE to proceed**, with the two open questions below carried forward rather than decided.
- **Artifact decided on:** `research/proposals/PIPELINE_v2.md` (supersedes `PIPELINE_v1.md`, kept).
  Diverge record: `research/ideation/brief_v1.md`, `pass1_packP.md`, `pass1_packF.md`.
- **Evidence considered:** `research/data_contract_v1.md` §§2–11; the two ideator card files; the critic's
  independent card scoring (CR-01…CR-14) and its review of the proposal (PR-01…PR-14), both reproduced in
  the proposal's §10.
- **Critique IDs accepted / rejected:** CR-01…CR-14 all ACCEPT except CR-14 (PARTIAL, escalated).
  PR-01…PR-14 all ACCEPT. **Nothing rejected.**
- **What changed (protocol, pipeline, scope):**
  - **R2 candidates fixed:** A = one-sided upper `ln RMS4(AI0)`; B = normal-only Mahalanobis on a frozen
    15-feature `v4` (+ `MinCovDet`); B2 = IsolationForest on `v4`; LR = balanced logistic regression;
    GB = HistGradientBoosting (ESSENTIAL-if-time, caveated). Plus TS = an unconditioned two-sided rival.
  - **C / one-spoon slot: EMPTY.** Per §K1 no final mechanism is selected at Pass #1, and its front-runner
    (the one-sided load-conditioned residual) is **suspended** because its premise is contradicted.
  - **Six protocol gaps closed** inside the frozen values: sequential-policy prefix set and shared-`q`
    per-`n` thresholds with direction/tie rule/effective resolution 1/116; Platt calibration set =
    selection block + 120 validation normals, prevalence 7/127 = 5.5%; pooled contingency =
    21 abnormal + 3 x 127 = 381 normal = 402 decisions; `v4` frozen for the R2 table; determinism declared
    per arm instead of three identical seeds; recall reported at policy level with the n = 4 ceiling footnoted.
  - **No legal slice reproduces `R_LOW`** — stated plainly; thresholds are set on validation only, and every
    `R_LOW` number is a one-shot test readout at G5.
- **The finding that drove the revision `[VERIFIED-critic]`:** a critic prototype of A and B raises
  **zero false alarms in `R_LOW` (0/86), at budgets up to 48%**. The mechanism is structural — on
  zero-centred channels a quieter regime moves sd/max/mad down and min up, i.e. *toward* the training mean
  (B median score: train 12.3, validation 14.9, `R_LOW` 7.0). The low-amplitude false-alarm problem that
  four of the eight idea cards targeted **may not exist in the candidates we chose**; `STATE.md`'s 7.2x
  figure was `[TRANSMITTED]` and had never been reproduced here. Also found: the power-law slope is 0.687
  over all 599 bursts but **≈0.483 on the train block alone** — the anchor was inflated by the test regime.
- **Next experiments approved:** EXP-001 (pipeline + legal-slice definition + E3a reproduction),
  **EXP-004 first** (B's failure readout — the experiment that decides whether the C slot is refilled),
  EXP-003 (A/TS/B/B2/LR under the full protocol), EXP-005 (Run-All skeleton). EXP-002 runs only if EXP-004
  refills the slot. Success/rejection criteria are written per card in `PIPELINE_v2.md` §9.
- **Result that would reverse this decision:** EXP-004 confirming that B does not concentrate false alarms
  in low-amplitude conditions. Pass #2 then re-opens from B's *misses* (prototype: ids 3, 5, 8, 18) and the
  C slot stays vacant.
- **Still open for the team (carried into G3):**
  1. Confirm the §6.6 recall convention — §E1's 20/21 = 95.2% read as the single-check-at-n=4 abstention
     ceiling, headline reported at policy level as k/21 with that footnote. Both numbers are printed until
     confirmed. This is a wording clarification to §E1, not a re-freeze (§E0).
  2. §K9 — add a prior example (`research/HYPOTHESES.md` §B) to the registry as an ordinary candidate?
     Default: no.
- **Compliance rows still OPEN:** R1 (evidence exists, chapter unwritten), R2a, R2b, R2c, R3, R4, R5, R6,
  T1, Z1 — all OPEN. No row moves to MET at G2.

## 2026-09-28 — G3 (first submission) — **REVISE**, and the revision performed under it

- **Decision (team's words):** `REVISE`. Written instruction archived as the gate input: preserve and
  strengthen the G2 record; turn the accepted critic findings into formal reproducible artifacts rather than
  prose corrections; do not start G4, do not perform Pass #2, do not propose or implement the final C
  intervention; stop again at the G3 gate.
- **Artifact decided on:** the G3 package at commit `3aaeb3b` — EXP-001, EXP-004, EXP-003, EXP-005 — with
  `research/reviews/G3_audit.md` (critic, verdict REVISE) and `research/reviews/G3_critique_response.md`
  (lead).
- **Critique IDs:** GR-01 … GR-07, all ACCEPT. This entry does not rewrite that response; it records what was
  built under the REVISE, in `research/reviews/G3_revision_response.md`.

### Amendment authorized by this decision — threshold construction

The G2 implementation (`PIPELINE_v2.md` §6.1) used one shared quantile level `q` across checked prefixes.
GR-02 verified this places every per-`n` threshold exactly on the **validation maximum** for all 7 arms, so
the frozen 1/120 operating point was degenerate (0/120 validation alarms spent) and `precision = 1.0000` was
a threshold artifact. That construction was **already non-compliant with `rules/EVALUATION.md` §E3's own
wording** ("the most sensitive threshold whose full-policy alarm fraction stays within the budget").

**Amended rule (`fit_policy_amended`), authorized here as a G3 revision:** after the shared-`q` search,
descend the empirical validation score grid one distinct value at a time while the full-policy validation
alarm count still meets the budget; take the most sensitive admissible configuration. Upper tail; strict `>`
so ties do not alarm. It preserves the G1-frozen split, prefix set, alarm budget, causal-input rules and
test-blind selection; uses validation normal bursts only; is applied identically to every arm; and every
affected comparison was re-run under it. **No value in §E1–§E5 was changed.** Historical EXP-003 is preserved
and EXP-003b reproduces its numbers 104/104 on TP/FP/FN/TN under the old rule before reporting the new ones.

Effect: degenerate arm-seed rows at 1/120 go from **11/13 to 0/13**.

### What changed in the reading

- **B's F1 lead at the primary operating point was an artifact of the degenerate threshold.** Under the
  amended rule B_MCD rises 17/21 → 18/21 and ties B at F1 0.9231. Three arms have zero test false alarms at
  both operating points (B, B_MCD, B2_IF), which also corrects GR-03.
- **R2c selection rationale is therefore rewritten:** B is chosen among three zero-false-alarm arms on Brier
  (0.0084 vs 0.0119 vs 0.0200), determinism and the absence of rank-deficiency warnings — **not** on F1, and
  **not** on "detects the fault earlier".
- **Model B's channel dependence, reproduced formally (EXP-010, amended rule, n = 4):** all three channels
  18/21 F1 0.9231; −AI0 18/21; −AI1 18/21; **−AI2_Current 16/21, 3 FP, F1 0.8000**. Required framing, which
  must not be softened: *B obtains additional separation from the current channel, but with one normal
  acquisition and one abnormal acquisition on different dates, this dataset cannot determine whether that
  separation is true fault information or an acquisition/date difference.* A rival explanation and a
  limitation — not proof of leakage, not proof of a fault mechanism. The dependence is **specific to B**:
  B2_IF loses nothing without AI2, LR's largest loss is AI1.
- **§E5 was protected.** The lead's earlier GR-07 response ("every arm through the same Platt path") would
  have silently changed a frozen protocol. Corrected: supervised arms keep `predict_proba`, normal-only arms
  keep Platt, and only the evaluation code path was unified, with a `probability_source` column per arm.

### Two reproductions that disagree with the audit — for the team to rule on

1. **The AI2 effect is −2/21 under the amended rule, not −4/21.** The audit's figures reproduce exactly
   under the historical shared-`q` rule. Under the amended rule B-without-AI2 catches 16/21 and its missed
   set is a strict subset of A/TS's, so "falls to the amplitude baseline" is an F1 statement only.
2. **The within-day control is one-sided, not symmetric.** Size-matched (fit 132 / threshold 44 / report
   176, all inside train 0–351) gives 10 of 12 arm-seed-budget cells one-sided — B 22/176 = 12.50% forward
   vs 5/176 = 2.84% backward (4.4×). By the card's own rule that indicates a within-day time trend, which
   would be a new limitation sentence. The audit's unequal-report-region design read it as noise.

### Reproducibility

EXP-003b and EXP-010 wired into `notebooks/RUN_ALL.ipynb` in dependency order. The old 47/47 claim is
discarded. From an emptied output tree, two clean-kernel runs produce **88 output files, 86 required
identical, 86/86 match**; the two exceptions are wall-clock timing files declared with reasons. The manifest
carries `revision_status` so historical (21), current post-revision (38) and shared unrevised (29) outputs
are distinguishable.

### Also produced under this decision

`research/reviews/G2_gate_summary.md` — the G2 reasoning chain reconstructed using only artifacts that
existed at `f8d2a59`, with the critic's diagnostic prototype numbers kept as `[VERIFIED-critic/provisional]`
and the later formal reproduction confined to a separated retrospective provenance note.
`research/proposals/PIPELINE_v2.md` received a gate-status annotation only; its design content is unchanged.

### Open at the G3 re-gate

1. **R3 not yet cleared** — §E11's two-variable interaction view with exposure was outside the EXP-010 scope
   the team wrote and was not run. It is the remaining gap to PASS, and it is cheap.
2. The within-day design ruling (above).
3. `results/g3/test_predictions.csv` is still written by the pre-revision path; verified identical for B at
   n = 4 across all 804 rows, but the submission file should be commissioned post-revision before G6.
4. A005's blank probability (14/804 rows; 2 carry `alarm = True`) — reported, not patched, because changing
   it is a protocol change needing a gate decision.
5. Carried from G2 and still unanswered: the §E1 recall-convention wording clarification, and §K9.

Housekeeping kept separate, as instructed: `research/reviews/HOUSEKEEPING.md`.

**Compliance:** PASS R2a, R6 · REVISE R1, R2b, R2c, T1, Z1 · **R3 still BLOCK** pending the §E11 interaction
view · NOT YET DUE R4, R5.

## 2026-09-28 — Synthetic-track rule amendment (team decision, not a G-numbered gate)

- Decision: team instructed promoting synthetic-data-engineer's PLAN from OPTIONAL to a conditional
  REQUIRED tier, and upgrading the synthetic-track rule content, using ideas adapted (not copied) from
  1k★+ open-source references — given directly in conversation, not via a `/gate` package, since it is a
  procedural rule change (the CLAUDE.md §7 `/retro` path: team instruction → one rule file → recorded →
  applied), not a data/model conclusion requiring the G0–G6 gate sequence.
- Artifact and version decided on: `research/proposals/G4_SYNTHETIC_HANDOFF_v2.md` (rationale, source list,
  file-by-file diff), merged into the three owning files below; the proposal itself is not the operative
  rule text going forward.
- What changed (protocol, pipeline, scope):
  - `rules/SYNTHETIC.md` §S0: three-tier condition replacing the flat OPTIONAL — OPTIONAL while R2/R3 are
    OPEN/BLOCKED; Track B PLAN ESSENTIAL and Track A PLAN RECOMMENDED once **G3 is APPROVEd and R2/R3 are
    MET**; BUILD stays gated exactly as before, no change to that bullet.
  - `rules/SYNTHETIC.md` new §S8: severity (`s`) and prefix (`n`) kept as independent axes reported as a
    severity × prefix grid, instead of mapping severity onto prefix index inside one burst (median normal
    burst is 37 samples / 3.6 s at 10 Hz — too short for a within-burst ramp to carry "weak→strong"
    meaning); `Control role` (target/counter/assumed-normal) made a field independent of `Track` (§S1),
    which they were not in the external draft; a pre-registered kill criterion and a mandatory Track-B
    claim-scope sentence ("not evidence for the intervention; not a lead-time claim").
  - `templates/SCENARIO_CARD.md`: added `Control role`, `Use mode`, `Severity grid` fields.
  - `.claude/skills/kamp-synthetic-data/SKILL.md`: replaced the single within-burst ramp formula with the
    severity-grid construction and a pointer to the §S8 kill criterion.
  - `STATE.md`: one line (Schedule consequences) updated to state the new tier.
  - No change to `COMPETITION.md`, `.claude/agents/synthetic-data-engineer.md`, or any `.claude/commands/`
    file — the agent already reads `rules/SYNTHETIC.md` in full, so no separate pointer was needed there;
    this is why the amendment lives in the rule file and not only in the proposal doc.
- Evidence considered: `results/g1/06_bursts_normal.csv` (burst length), `results/g1/07_bursts_abnormal.csv`,
  `results/g1/08_prefix_availability.csv`; `STATE.md`'s four measured B failures (misses on ids 3/8/18,
  EXP-004 quiet-side 6.43x, EXP-010 AI2 dependency with the unresolved date/acquisition rival, RA-03
  within-day 12.50%) — these, not an invented example, are the only allowed source of Track B mechanism
  candidates once Pass #2 selects one.
- Sources checked 2026-09-28, star counts verified live on GitHub, anything under 1k★ discarded (e.g.
  `sdv-dev/SDMetrics`, 260★, not used): `google-research/tuning_playbook` (30.3k★), `K-Dense-AI/
  scientific-agent-skills` `experimental-design` skill (46.9k★), `chaos-mesh/chaos-mesh` (7.9k★),
  `chaostoolkit/chaostoolkit` (2.0k★), `sdv-dev/SDV` (3.6k★).
- Next experiment(s) approved: none — this is a rule amendment, not an experiment card. The next synthetic
  action is still gated on G3 APPROVE and remains a Track B PLAN (scenario cards), per §S0/§S8.
- Result that would reverse this decision: if the G3 re-gate does not clear R2/R3, the tier stays OPTIONAL
  and nothing here takes effect — the amendment changes the rule text now, not the current gate status.
- Compliance rows still OPEN: unchanged by this entry — see the 2026-09-28 G3 entry above; R3 is still
  BLOCK pending the §E11 interaction view.

## Entry template

### YYYY-MM-DD — G# <title>
- Decision: APPROVE / REVISE / BLOCK (team's words):
- Artifact and version decided on:
- Evidence considered (paths):
- Critique IDs accepted / rejected:
- What changed (protocol, pipeline, scope):
- Next experiment(s) approved, with success / rejection criteria:
- Result that would reverse this decision:
- Compliance rows still OPEN:
