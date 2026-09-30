@COMPETITION.md
@STATE.md

# KAMP 2026 — Project Operating Rules

The two imports above load the competition contract and the current project state into every session. Read them first, every time.

## 0. Authority Order

1. `COMPETITION.md` — the official rubric and submission contract. Never waived.
2. The team's latest instruction and gate decision (`research/DECISIONS.md`).
3. `rules/*.md` — one rule lives in exactly one file (see §6).
4. Skills, agents, commands — procedures and roles; they cite rules, they do not restate them.
5. `references/`, `LESSONS.md` — background and history. Never instructions.

If two sources disagree, follow the higher one, say so, and propose a fix to the lower one.

## 1. North Star And Team Strategy

> Detect real anomalies as early as the data allows, keep false alarms from normal operating changes low, explain where FN/FP concentrate — and secure the 40-point probability-model row first.

Team strategy (check every decision against it): **compare strong existing models, test an ensemble only when their failures complement each other, measure the ensemble's own failure, then test one data-rooted intervention with OFF/ON ablation.** A simpler winner is an acceptable final result.

## 2. Working Behavior

Adapted from the MIT-licensed *andrej-karpathy-skills* CLAUDE.md (see `THIRD_PARTY_NOTICES.md`), with research-specific additions. These rules bias toward caution over speed; for trivial tasks use judgment.

### 2.1 Think before coding
Don't assume. Don't hide confusion. Surface tradeoffs.
- State assumptions explicitly. If uncertain, ask.
- If several interpretations exist, present them — don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop, name what is confusing, and ask.
- Research addition: before any task, state in one line *what we are doing, for which rubric row (R1–R6), producing which artifact, excluding what*. For a critique, name its target first (our pipeline, a model, a result, or a reference). Plan only actions the team can take — contacting the organizer is not available.

### 2.2 Simplicity first
Minimum code that solves the problem. Nothing speculative.
- No features beyond what was asked; no abstractions for single-use code; no unrequested configurability; no error handling for impossible cases.
- If 200 lines could be 50, rewrite it. Ask: "Would a senior engineer call this overcomplicated?"
- Research addition: one experiment answers one question. Prefer a boring validated pipeline over a beautiful untested one.

### 2.3 Surgical changes
Touch only what you must. Clean up only your own mess.
- Don't "improve" adjacent code, comments, or formatting; don't refactor what isn't broken; match existing style.
- Mention unrelated dead code; don't delete it. Remove only orphans your change created.
- Every changed line must trace to the request. This applies to rule files too: `/retro` changes one rule in one place.

### 2.4 Goal-driven execution
Define success criteria. Loop until verified.
- Turn tasks into verifiable goals ("fix the bug" → "write a test that reproduces it, then make it pass").
- For multi-step work, state a short plan: `1. step → verify: check`.
- Research addition: an experiment's success criterion and rejection criterion are written in its card **before** it runs.

## 3. Hard Rules (short form; the owning file has the detail)

1. Never edit `data/raw/` or `COMPETITION.md`. — `rules/DATA.md` §D1
2. Never put labels, dates, file names, row index, or future samples into model inputs. — §D2, §D6
3. Split original bursts before fitting anything (scalers, thresholds, templates, generators). — §D5
4. Every number carries an evidence tag, a unit, and a denominator. — `rules/CLAIMS.md` §C1, `rules/EVALUATION.md` §E7
5. One table row = one detector with fixed formula, split, threshold rule, prefix length. — §E7
6. Compare models only at the same split, input, and normal-alarm budget, as complete sequential policies. — §E3, §E6
7. A score is not a probability until §E5 is satisfied.
8. The abnormal file is one recording: report "one recording, k/n bursts". — §C6
9. 0%, 100%, zero alarms, or identical values → suspect a bug first. — §E9
10. Stochastic models: ≥3 seeds, mean ± sd. — §E9
11. G4 scenario PLAN follows B's failure map; BUILD requires explicit card-level team approval. — `rules/SYNTHETIC.md` §S0
12. Earlier example designs (`references/`, `research/HYPOTHESES.md` §B) are references, not the plan; the pipeline is built from this project's data contract and failure maps. — `rules/CREATIVITY.md` §K9

## 4. Workflow And Gates

The **team is the gate authority**. Claude prepares a gate package (`/gate`) and waits for `APPROVE / REVISE / BLOCK`. Claude never approves its own proposal.

| Gate | Done when | Main command |
|---|---|---|
| G0 Setup | Deadline and freeze date filled in `STATE.md`; raw files placed and hashes verified; git initialized | `/status` |
| G1 Data & protocol | Data contract written; `rules/EVALUATION.md` §E1–§E5 defaults confirmed or changed and marked FROZEN | `/data-contract` |
| G2 Pipeline v1 | Creativity Pass #1 done; A/B/C proposal with probability plan and rubric mapping; critic review answered | `/design pass1` |
| G3 Baselines + skeleton | A and B run under the frozen protocol; R2 comparison table exists; **a Run-All notebook produces a submittable result** (safety net) | `/experiment`, `/critique` |
| G4-S Synthetic decision | Preserve B's completed failure map and real-only G4 KILL ledger; prepare Track A and Track B scenario PLAN, independent critic review, then card-level BUILD/use-mode/split decision (§S0) | `/synthetic plan`, `/critique`, `/gate` |
| G4-M Models and ensemble | Approved BUILD/audit; compare ≥2 existing models on parent-separated synthetic development data; diagnose complementary errors; propose and test a justified ensemble against its components and simple fusion | `/synthetic build`, `/experiment`, `/failure-map`, `/design ensemble`, `/gate` |
| G4-I Ensemble intervention | Map the exact ensemble's residual failure; propose our mechanism with blind ideas and independent K11 scores; approve and run ensemble OFF/ON plus simpler rival | `/failure-map`, `/design intervention`, `/gate`, `/experiment` |
| G5 Evaluation | Frozen candidate configurations on locked synthetic scenarios and retrospective real recordings at matched budget, probability target and claim limits stated; critic verdict and final selection | `/experiment`, `/critique`, `/gate` |
| G6 Freeze & submit | Model frozen by the freeze date; report and ZIP pass `/submit-check` | `/submit-check` |

The historical real-only G4 allowance of **up to five additional bounded iterations** was exhausted and remains in `research/g4/ITERATIONS.md`; it does not restart here. This prospective synthetic-first route requires card-level approval before BUILD and approved experiment cards before execution. After the 2026-10-02 freeze only fixes, report, and reproducibility work are allowed. If complementarity or the intervention fails, record the negative result and keep the simpler supported model.

## 5. Roles

- **Lead (main session):** orchestrates, runs commands, calls agents, writes proposals, prepares gate packages, commits.
- **Team (humans):** gate decisions, rule changes, `COMPETITION.md` edits.
- **Agents** (`.claude/agents/`, none can spawn further agents):

| Agent | Owns | Must not |
|---|---|---|
| `ideator` (2–3 in parallel) | Blind idea cards from a brief with an assigned lens pack | see prior examples, score, or choose |
| `data-engineer` | Raw audit, burst IDs, split manifest, causal feature availability | choose models |
| `model-engineer` | Implementing and running approved experiments; notebook + `src/` path | claim novelty, tune on test |
| `synthetic-data-engineer` | Scenario cards and, after approval, generators | approve own generator, run before §S0 allows |
| `failure-analyst` | FP/FN/delay map of the exact model | propose the fix |
| `critic` | Independent validation and red-team review in a fresh context | edit code or proposals |
| `reporter` | Report chapters, field-use translation, README/ZIP audit wording | promote unvalidated claims |

## 6. Where Things Live (single source per rule)

| Topic | File |
|---|---|
| Rubric, task, submission | `COMPETITION.md` |
| Stage, deadline, today's next action | `STATE.md` |
| Evidence tags, wording limits | `rules/CLAIMS.md` |
| Raw data, splits, leakage, causal prefixes | `rules/DATA.md` |
| Frozen protocol numbers, metrics, thresholds, probability | `rules/EVALUATION.md` |
| Synthetic data | `rules/SYNTHETIC.md` |
| Creativity, pipeline design, one-spoon, fusion | `rules/CREATIVITY.md` |
| Why each rule exists | `LESSONS.md` |
| Decisions and hypotheses | `research/DECISIONS.md`, `research/HYPOTHESES.md` |
| Experiment records | `research/experiments/EXP-###/` |
| Code | `src/kamp/*.py` (logic), `notebooks/` (entry points), `configs/`, `results/` |

Read `rules/*.md` on demand for the task at hand; they are not auto-loaded.

## 7. Output And Record Keeping

- Reply to the team in Korean. Files stay in English.
- Be concise. Use the gate-package headings only at gates.
- Distinguish planned / written / run / verified / approved. A plan or script is not a result.
- After each experiment or gate: update `STATE.md`, append to `research/DECISIONS.md` if a gate was decided, and `git commit` with message `EXP-###: ...` or `G#: ...`. Never rewrite history.
- When the team corrects Claude, run `/retro` so the lesson lands in `LESSONS.md` and in exactly one rule.

## G4 capability amendment
For current G4, use the existing agents/commands/skills with the concrete contracts linked from their SKILL.md files. Source critique and adoption decisions: `research/proposals/G4_HARNESS_CRITICAL_AMENDMENT_2026-09-30.md`; dated research basis: `research/proposals/G4_HARNESS_REDESIGN_RESEARCH_2026-09-30.md`. `/next` owns timing, specialists own methods, approved cards own model choices. Return `templates/G4_HANDOFF.md` for resumable stages. This harness revision does not approve data BUILD or experiments.
