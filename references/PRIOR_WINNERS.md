# Reference — Prior KAMP Winners (shape only, not targets)

Background only. Use it to check the **shape** of our contribution (`rules/CREATIVITY.md` §K5), not to copy methods, scenario counts, or architectures, and not to audit other teams.

## Shapes
| Winner | Shape | Question it answers |
|---|---|---|
| 2025 Excellence Award — CATCH-RG | Module inside an existing SOTA model (reliability gate in CATCH's channel-mask generator) | "Should every sensor be trusted equally?" |
| 2025 Grand Prize — additive-manufacturing comparison | New model family (Chronos-Bolt zero-shot) + preprocessing that makes it work + domain-knowledge labelling | "Can a foundation model work on factory data, and what makes it work?" |
| 2024 Grand Prize (summary only) | New quality index from deep learning → tree model → SHAP | "Can a learned index explain quality?" |

Lesson: winning one-spoons are **a clear question + an exact insertion point + a comparison**. Our own counterpart question comes from our data contract and Pass #1.

## Facts about CATCH-RG from an earlier document audit — `[TRANSMITTED]` (audit artifacts are not in this repo)
- It used the 2025 **plastic-working quality-assurance** dataset (18 sensors, 5 s interval, 17,280 rows per CSV), not our press hydraulic-pump predictive-maintenance data.
- Its 24 CSVs are corrupted variants (missing, noise, spike, lag, etc. × 4 levels) sharing one label sequence — robustness tests, not 24 independent failures.
- The reliability gate computes four statistics (log variance, mean |x|, max difference, zero ratio) → small learned module → per-channel reliability; pair connections scale by reliability products; self-connections are kept; a fallback blocks propagation when all channels are inactive.
- In the supplied ZIP, no original-CATCH comparison or RG OFF/ON ablation was found; comparisons were against DLinear, NLinear, TimesNet, iTransformer, PatchTST. **We must run our own ablation; we cannot claim "the winner proved it this way".**
- Results were not uniformly better (e.g. very low PointF1 under global missingness).
- One code path set the threshold from a percentile of combined train and test scores — not a deployable threshold rule. The mask sigmoid is a connection weight, not an anomaly probability.
- The ZIP lacked the benchmark runner, loaders, corruption generator, and full configs, so its table could not be reproduced from the ZIP alone.

## Links
- CATCH (ICLR 2025): https://openreview.net/forum?id=m08aK3xxdJ
- CATCH-RG: https://github.com/jinnnju/CATCH-RG
