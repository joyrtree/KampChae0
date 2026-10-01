# EXP-013 — unchanged G3 B reproduction in the current runtime

Execution authorization: research/g4/EXECUTION_SCOPE_2026-10-01.md.

Question: do unchanged G3 loading, features, B scores, and amended policy reproduce before synthetic development?

Use original ModelB, original parent 0–351 fit, original validation 352–471, checks 2/3/4, budgets 1 and 6, fit_policy_amended default N-to-2. Read original EXP-004 score artifact only for numerical reproduction; no model change or new tuning. Record runtime versions and immutable raw hashes. Save exclusively in results/g4/exp013 and this experiment folder.

PASS: 620 cases, 599 normal and 21 abnormal; saved score agreement atol 1e-7/rtol 1e-8; 18/21 abnormal policy alarms, misses 3/8/18, first alarms 12/4/2/3, retrospective normal 0/127 at both budgets. FAIL: any discrepancy unresolved. Recompute forward 8/176 and 22/176, reverse 2/176 and 5/176 with the original recipes if affordable; report discrepancies, never silently change original data/code.

Historical G3 outputs are read-only. Reproduction in a different runtime does not certify the pinned G3 environment. Every reported number is derived from saved outputs.
