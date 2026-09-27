---
description: G1 — run the raw-data audit and write the versioned data contract and split manifest.
argument-hint: [optional focus or change request]
---

Goal: produce the evidence for rubric R1 and the values the team must freeze in `rules/EVALUATION.md` §E1–§E2.

1. One-line request lock (CLAUDE.md §2.1). Extra focus from the team: $ARGUMENTS
2. Delegate to the `data-engineer` agent with `.claude/skills/kamp-data-contract/SKILL.md`.
3. Check its output against `rules/DATA.md` §D9. Missing items → send back once with the list.
4. Summarize for the team in Korean: key facts with evidence tags, the recommended §E1–§E2 values (gap rule, splits, abnormal-burst roles, decision prefix, budget), and what each choice trades off.
5. Prepare the G1 gate package with `/gate` so the team can freeze the protocol. Commit the contract files.
