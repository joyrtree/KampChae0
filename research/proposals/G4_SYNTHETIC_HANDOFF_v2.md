# G4 Synthetic Track — Revised Handoff (v2)

Status: **MERGED (2026-09-28, `research/DECISIONS.md`)** — the operative rule text now lives in `rules/SYNTHETIC.md` §S0/§S8, `templates/SCENARIO_CARD.md`, and `.claude/skills/kamp-synthetic-data/SKILL.md`. This document is kept as the rationale, measured-evidence justification, and source list; it is not itself read by any agent or command. Supersedes `G4_SYNTHETIC_FAULT_LOGIC_HANDOFF.md` (external draft, never committed to this repo). Written against the actual state of this repository — `STATE.md`,
`rules/SYNTHETIC.md`, `rules/EVALUATION.md`, `rules/CREATIVITY.md`, `templates/SCENARIO_CARD.md`,
`.claude/skills/kamp-synthetic-data/SKILL.md`, `.claude/agents/synthetic-data-engineer.md`, and the
measured burst statistics in `results/g1/`.

Trigger condition for this whole document: **G3 APPROVE at the re-gate, with R2/R3 rows MET.** Until
then this stays a proposal; `STATE.md`'s "Do not start G4" instruction governs.

---

## 0. What changes from the original draft, and why

The external draft (`G4_SYNTHETIC_FAULT_LOGIC_HANDOFF.md`) restated content already owned by
`rules/SYNTHETIC.md`, the `kamp-synthetic-data` skill, and the `synthetic-data-engineer` agent in about
85% of its sections (four evidence tracks, target+counter+assumed-normal, PLAN/BUILD gating, training vs
stress-test separation, the ramp formula, the ten guardrails). Copying that into eleven files would have
violated `CLAUDE.md` §2.3 (surgical changes) and §6 (one rule lives in exactly one file).

Four things in the draft were genuinely new and are kept, upgraded with the sources in §7:

1. Severity as a designed axis, not just a reporting column.
2. A `Use mode` field (stress-test only / training eligible / both) — the one field missing from
   `templates/SCENARIO_CARD.md`.
3. A three-row ablation table (`B_real_only` / `(B+C)_real_only` / `(B+C)_synthetic_assisted`).
4. The CATCH-RG framing — "they extended incomplete-data robustness; we extend it into a
   controlled fault-progression benchmark" — which is a real K5 shape-check candidate.

Four things were wrong and are fixed here, not carried over:

- **Severity was mapped onto prefix index** (`w1..w4` ↔ `n=1..4`). Median normal burst is 37 samples /
  3.6 s (`results/g1/06_bursts_normal.csv`); n=1→4 spans **0.3 s**. Collapsing a within-burst ramp into
  0.3 s does not model degradation, and it confounds "more prefix samples" with "more injected severity" —
  exactly the kind of nuisance-vs-scientific-variable mixing the tuning-playbook source (§7) warns against.
- **Track (evidence class) and control role (target/counter/assumed-normal) were the same axis.**
  "Assumed-normal" appeared as a Track-A family in one section and as a Track-B control in another. They
  are orthogonal and must be separate fields.
- **No pre-registered kill criterion for C**, and no claim-scope boundary preventing Track B from being
  read as support for C (`rules/CREATIVITY.md` K10 already forbids "gains only on a synthetic scenario
  designed for the method").
- **The only worked example (AI0–AI1 relation) was invented**, not drawn from this project's own failure
  map. `STATE.md` already has four measured findings (§4 below); mechanism candidates must come from those,
  not from an unrelated illustrative pair.

---

## 1. Tier: synthetic PLAN promoted from OPTIONAL to REQUIRED

Current text, `STATE.md`: *"synthetic data is OPTIONAL unless G4 shows a question real data cannot
answer."* Current text, `rules/SYNTHETIC.md` §S0: *"Synthetic work never displaces R2 work. If R2 rows
are OPEN, synthetic work is OPTIONAL."*

Replacement (three-tier, so promotion doesn't create an unfunded mandate against the freeze date):

| Condition | Synthetic status |
|---|---|
| R2 or R3 rows still OPEN/BLOCK | Synthetic stays OPTIONAL — §S0 unchanged, this proposal does not apply |
| G3 APPROVE and R2/R3 rows MET | **Track B PLAN (one target + one counter + one assumed-normal card) is ESSENTIAL.** Track A PLAN is RECOMMENDED. |
| BUILD, any track | Always gated by team APPROVE at `/gate`, scoped to named card IDs, and never assumed from the PLAN being ESSENTIAL |

This is the promotion the team asked for — synthetic-data-engineer moves from "may act if a question
needs it" to "must produce a Track B plan once the backbone is settled" — without overriding the R2-first
rule that is currently the reason `synthetic` is not running at all (R3 is BLOCKED today).

`STATE.md` line to replace once G3 APPROVE lands:
> synthetic scenario **PLAN** is REQUIRED at G4 once R2/R3 rows are MET; BUILD remains gate-controlled and R2 work is never displaced.

---

## 2. Fix: separate the scientific axis (severity) from the nuisance axis (prefix)

Source: `google-research/tuning_playbook` (30.3k★) — scientific vs. nuisance vs. fixed hyperparameters;
a scientific variable's effect must be measured while nuisance variables are held to a fair, matched
condition, never conflated with it.

- **Severity `s`** is the scientific variable: fixed per scenario card, independent of prefix.
- **Prefix `n`** is the existing, already-frozen decision-latency axis (`rules/EVALUATION.md`
  "Decision latency": first prefix length at which the policy alarms). It is not touched or redefined.
- Report as a **grid**, severity (rows) × prefix (columns), first-alarm rate per cell with its own
  denominator — not a single ramp collapsed into one burst.

```
Severity s=0.25   | n=2  n=3  n=4
Severity s=0.50   | n=2  n=3  n=4
Severity s=1.00   | n=2  n=3  n=4
```

Each severity level is its own generated scenario (own scenario card, own hash), not a time-varying
ramp inside one burst — median burst length (37 samples) makes a within-burst ramp to n=4 (0.3 s)
physically meaningless for "weak → strong degradation."

Source: `K-Dense-AI/scientific-agent-skills` (46.9k★), `experimental-design` skill — factorial design
guidance: vary one factor (severity) across levels while the other (prefix, already a frozen evaluation
axis) is read off the same fixed policy; structural design decisions (the grid, the levels, the seed
rule) are fixed **before** data collection, matching `rules/SYNTHETIC.md` §S3 (freeze before comparison).

This also resolves the A005 interaction flagged in `STATE.md`: the severity×prefix grid does not touch
or require resolving the §E3/§E5 prefix-definition mismatch, because prefix here is only ever read from
the existing frozen Decision-latency metric — nothing new is being defined at n=2/3.

---

## 3. Fix: track (evidence class) and control role are separate fields

`rules/SYNTHETIC.md` §S1 already has four evidence tracks; keep that table exactly as-is. Add two
**orthogonal** fields to `templates/SCENARIO_CARD.md` rather than replacing the track table with a two-way
Track A/B split:

- `Evidence track:` one of the four §S1 rows (unchanged)
- `Control role:` target / counter / assumed-normal / none
- `Use mode:` stress-test only / training eligible / both  *(the one genuinely new field from the draft)*

A Track-B target scenario and its assumed-normal control both cite `Evidence track: hypothetical
degradation` and `Evidence track: assumed harmless operating change` respectively — the track stays the
evidence-class answer; `Control role` stays the experiment-design answer. This keeps §S1's forbidden-
inference column meaningful for every card, including controls, instead of losing "abnormal-derived
exploration" as a track the way the draft's two-bucket A/B split did.

---

## 4. Fix: mechanism candidates come from the measured failure map, not an invented example

`STATE.md` (Last Gate Decision entry, EXP-004/EXP-010 findings) gives four real candidates. Track B PLAN
must be written against these, not against an illustrative AI0–AI1 pair that appears nowhere in the
project's own results:

| Measured finding | Source | Candidate mechanism for Track B |
|---|---|---|
| B misses ids 3, 8, 18 | STATE.md, "C slot stays EMPTY" | Whatever structural change characterizes these three bursts specifically (failure-analyst's job at G4, not assumed here) |
| Quiet-side false-alarm concentration, 6.43x (29/88 vs 2/39) | EXP-004 | Low-amplitude/quiet-regime degradation, mis-signed H1 |
| AI2 (current) dependency: −AI2 → 16/21, 3 FP | EXP-010 | Current-channel structural mechanism — **but flagged**: this is exactly the finding with an unresolved date/acquisition rival (K7), so any Track B card built on it needs the discriminating check from `rules/CREATIVITY.md` K7 run first, not assumed away |
| Within-day non-stationarity, 12.50% outside fit region | RA-03 | Assumed-normal / operating-drift control, not a fault mechanism |

This table replaces the draft's §4/§8 candidate-mechanism lists. The actual choice of which failure map
entry to target is `failure-analyst`'s and the team's, at `/failure-map` and `/design pass2` — this
document only fixes where candidates must come from.

---

## 5. Fix: pre-registered kill criterion, and Track B cannot be C's evidence

Source: `chaos-mesh/chaos-mesh` (7.9k★) and `chaostoolkit/chaostoolkit` (2.0k★) — a chaos experiment
declares a steady-state hypothesis and tolerance **before** the fault is injected; if the pre-condition
does not hold, the method is not applied and the experiment bails rather than reporting a result anyway.
Applied here: the assumed-normal control's pass condition is written into the scenario card before any
severity level is run, and if it fails, the target scenario's result for that severity is not reported as
usable evidence — the same bail-out discipline, applied to a false-alarm precondition instead of a live
system's health check.

Required additions to `rules/SYNTHETIC.md` (new §S8, see §6 below):

- **Kill criterion, written before any severity is run:** e.g. "if at s≥0.50 the target scenario's first-
  alarm prefix is not earlier than B's on the same grid cell, or the counter/assumed-normal false-alarm
  rate increases over B's baseline, C is not supported by this evidence and the negative result is
  recorded per `CLAUDE.md` §4."
- **Claim-scope sentence, mandatory on every Track B card:** *"Track B characterizes C's sensitivity to a
  stated injected severity at a fixed prefix and alarm budget. It is not evidence for C; C's evidence is
  the real-data OFF/ON ablation."* This closes the gap in the draft's §8, where counter/assumed-normal
  controls only bounded overclaiming rather than closing it, and gives `rules/CREATIVITY.md` K10's existing
  rule ("gains only on a synthetic scenario designed for the method" does not count) a concrete artifact to
  point to.

---

## 6. Fix: wording — "earlier" is a real-time claim `rules/CLAIMS.md` does not support here

Draft §16: "how early does the detector respond" / "detects weaker fault-like progression earlier."
`STATE.md`'s carried-over limitation list already includes "virtual endpoints only." A synthetic severity
grid measures sensitivity to an injected magnitude, not lead time on a real degrading burst.

Replace throughout: **"detects earlier"** → **"reaches alarm at a lower injected severity, at the same
prefix and the same normal-alarm budget."** This is the accurate claim the grid in §2 actually supports.

---

## 7. Sources actually checked (verified 2026-09-28; ideas adapted, not copied)

Star counts confirmed live on each repository's GitHub page. Anything found under 1k★ during this search
(e.g. `sdv-dev/SDMetrics`, 260★) was discarded and does not appear below or anywhere in this proposal.

- **google-research/tuning_playbook** (30.3k★) — scientific / nuisance / fixed hyperparameter
  classification and sequential single-scientific-variable studies. Used in §2 to separate severity
  (scientific) from prefix (existing frozen axis) instead of conflating them, as the original draft did.
- **K-Dense-AI/scientific-agent-skills** (46.9k★, previously cited in `rules/CREATIVITY.md` for a
  different skill; here the `experimental-design` skill specifically) — factorial design, Fisher's
  randomization/replication/blocking, and "the design and analysis are fixed before data collection."
  Used in §2 to justify the severity × prefix grid as a small factorial design, and to reinforce
  `rules/SYNTHETIC.md` §S3 (freeze before comparison).
- **chaos-mesh/chaos-mesh** (7.9k★) and **chaostoolkit/chaostoolkit** (2.0k★) — steady-state hypothesis
  checked before fault injection; the method does not run and the experiment reports no result if the
  precondition fails. Used in §5 for the pre-registered kill criterion and to make the assumed-normal
  control a gate on reporting, not just a caveat added after the fact.
- **sdv-dev/SDV** (3.6k★) — synthetic-data quality reported as separate per-property scores, never one
  pooled score. Consistent with, and cited in support of, the already-existing rule in
  `rules/SYNTHETIC.md` §S7 ("a pooled synthetic F1 is insufficient"); no change needed there, cited here
  only as independent confirmation that the existing rule matches common practice outside this project.

Domain check carried over unchanged from `rules/CREATIVITY.md`: `TheDatumOrg/TSB-AD` — a strong simple
baseline stays mandatory; nothing in this proposal weakens that.

---

## 8. Scope of file edits (once this proposal is APPROVEd at a gate)

Three files only, each with the smallest possible diff; every other file the original draft wanted to
touch gets a one-line pointer at most, per `CLAUDE.md` §6 (one rule lives in exactly one file).

| File | Change |
|---|---|
| `rules/SYNTHETIC.md` | New **§S8** (the tier promotion in §1, the severity/prefix separation in §2, the kill criterion and claim-scope sentence in §5) + the Sources block in §7, appended in the same format as `rules/CREATIVITY.md`'s existing Sources section |
| `templates/SCENARIO_CARD.md` | Add `Control role:` and `Use mode:` fields under Identity; add a `Severity grid:` field under Construction |
| `.claude/skills/kamp-synthetic-data/SKILL.md` | Replace the single ramp-candidate line with the severity-grid construction from §2; note the mandatory kill criterion and claim-scope sentence from §5 |

No change proposed to `STATE.md`, `CLAUDE.md`, `.claude/agents/synthetic-data-engineer.md`, `.claude/
commands/*.md`, or `data/generated/README.md` — the draft's edits to those either duplicated existing
text or are already covered once §S8 exists; they'd only need a pointer, and pointers aren't worth a
diff until §S8 is actually approved and someone is editing that file anyway for another reason.

---

## 9. What still needs the team, not this document

- Which of the four §4 candidates `failure-analyst` selects for the one minimal C is a G4 `/failure-map`
  and `/design pass2` decision, not fixed here.
- The exact severity levels and seed rule must be derived from train-normal data at PLAN time (§S2),
  not stated in advance in this document.
- This whole document activates only on G3 APPROVE with R2/R3 MET — it is filed under `research/
  proposals/` and not merged into any gated rule file until that happens.
