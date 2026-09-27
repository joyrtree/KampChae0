---
name: kamp-data-contract
description: Procedure for the KAMP raw-data audit and versioned data contract — hash check, schema, timestamps and gaps, burst IDs, units, prefix feature availability, and the chronological split manifest. Use via /data-contract at G1 or when a data premise changes.
---

# KAMP Data Contract Procedure

Requirements: `rules/DATA.md` (D1–D9), `rules/EVALUATION.md` §E1–§E2. Produces the evidence for rubric R1.

1. **Integrity.** Compute SHA-256 of `data/raw/*.csv` and compare with `data/raw/README.md`. Stop and report on an empty placeholder or a mismatch.
2. **Inventory.** Rows, columns, dtypes, label values, time span per file; missing, duplicate (full-row and timestamp), non-monotonic timestamps, impossible values — each with counts and denominators.
3. **Timing.** Distribution of positive time differences; choose a gap rule candidate; report burst counts for 0.15 / 0.2 / 0.3 s; burst-length distribution per file.
4. **Units.** Define row, prefix, window, burst, recording, event for this data; state that the abnormal file is one recording.
5. **Variables.** Meaning of each channel with evidence; relations between channels (e.g. vibration–current scaling) tagged `[VERIFIED]` or `[HYPOTHESIS]`; confounding of date, acquisition, and fault state.
6. **Imbalance.** Positive fraction at row and burst level.
7. **Outliers.** Classify per D7 before any removal.
8. **Features.** For each candidate feature: exact formula, minimum prefix length, undefined-case rule, score direction.
9. **Operating regimes.** From label-free signal summaries over time (current and vibration level per burst, burst length, apparent frequency), identify operating regimes and tag each burst. Check the transmitted low-amplitude period rather than assuming it.
10. **Split decision.** Place the normal split boundaries and abnormal blocks yourself using the §E2 criteria in priority order, starting from the defaults. Use only the data contract (no model output). Write `data/processed/split_manifest_v#.csv`; report counts per split, role, and regime. Record the chosen option, the rejected alternative with its reason, and the sensitivity split to run later.
11. **Leakage checklist.** D2 forbidden inputs; D5 fitting order; D6 causal prefixes.
12. **Write** `research/data_contract_v#.md` with the D9 contents, evidence tags, and the "Decisions for G1 approval" table (item, chosen value, evidence, alternative and why not) covering the gap rule, splits, abnormal blocks, and recommended §E1 values. The team approves the package once at G1; then the values are FROZEN.
