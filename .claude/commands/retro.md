---
description: Turn a team correction or a discovered mistake into a lesson and a single rule change, so the harness improves during the competition.
argument-hint: what went wrong (in the team's words)
---

Correction: $ARGUMENTS

1. Restate the mistake in one line: what went wrong → why.
2. Find the one rule file and section that should prevent it (`CLAUDE.md` §6 map). If a rule already exists, decide whether it was unclear, missing a case, or ignored.
3. Propose to the team, in Korean, the exact diff: one new row in `LESSONS.md` (with "Enforced in") and the minimal edit to that one rule section. Do not restate the rule in other files; other files cite the section.
4. If the correction concerns `COMPETITION.md`, only propose the text — the team edits that file.
5. After the team agrees, apply the edit and commit `retro: <short title>`.
