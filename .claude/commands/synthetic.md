---
description: G4 synthetic PLAN and approved BUILD with critic AUDIT; never generates from an unapproved card.
argument-hint: plan | build [approved card IDs]
---

Mode and scope: $ARGUMENTS

1. Read STATE.md, the latest research/DECISIONS.md entry, and rules/SYNTHETIC.md §S0–§S9. PLAN needs G4 release and B's completed failure map, not a selected C. BUILD needs explicit team approval for every named card ID, use mode, source split, and any training eligibility. If a prerequisite is absent, stop and name it.
2. PLAN: delegate to synthetic-data-engineer using kamp-synthetic-data. Ask data-engineer to check the existing split manifest and proposed real-parent training/development/locked-evaluation roles without reopening G1. Have critic review scenario assumptions, target/counter/assumed-normal controls, leakage and feasibility. Send the versioned cards and manifest to /gate G4-S; no CSV generation.
3. BUILD: delegate only the approved cards, modes and parent splits to synthetic-data-engineer. Require hashes, per-child provenance, counts of unique real parents and children, changed/unchanged channel checks, deterministic rerun, and a separate critic AUDIT before /experiment can read generated data. Track A retains the equipment label. Stop if a control or split check fails; do not tune a generator after model results.
4. Record mode, exact IDs, versioned artifacts, and audit status in STATE.md. A command does not approve its own cards or advance past a team gate.
