# Lead's response to the G3 audit — `research/reviews/G3_audit.md`

Date: 2026-09-28 · Author: lead · Target of the critique: EXP-001, EXP-003, EXP-004, EXP-005 and the code
and outputs behind them. The critic's verdict was **REVISE** (not BLOCK). Written separately from the audit
so the review stays unedited (`/critique` step 2).

**Headline: I accept GR-01 in full, and it changes what the team is being asked to approve.** The G3
recommendation is no longer "put B forward"; it is "put B forward **with its dependence on the current
channel stated as an open confound**". Details below.

| ID | Sev | Verdict | Premise it breaks (or "limitation only") | Change | Remaining uncertainty |
|---|---|---|---|---|---|
| **GR-01** | BLOCKER | **ACCEPT** | B's margin over the amplitude baselines is carried by `AI2_Current`: dropping AI0 or AI1 leaves 18/21, dropping AI2 gives **14/21, F1 0.9231 → 0.8000** — exactly the A/TS baseline. And AI2's prefix-mean median moves monotonically in the label direction (train −7.90 / val −0.15 / test +23.54 / abnormal +60.65). We applied the date-confound caveat to GB and LR and never to B | (a) `rules/EVALUATION.md` §E11 channel-removal becomes an **ESSENTIAL** experiment (**EXP-010**) and its three rows go into the R2 table, reproducibly generated rather than quoted from an audit; (b) B's row carries the same date-confound caveat GB and LR carry; (c) the R2c selection rationale is rewritten to say the margin is current-driven; (d) `rules/DATA.md` §D2.1's residual-scale risk is promoted from a limitation sentence to a named open question for G4 | **This is not evidence of leakage and I am not claiming it is.** Canonicalization removed the *grid* fingerprint; it cannot prove the two acquisitions shared gain. With one abnormal recording, "the current channel carries real fault information" and "the current channel carries an acquisition difference" are **not separable from this data**. That sentence goes in the report whatever G4 finds |
| **GR-02** | BLOCKER | **ACCEPT** | The primary 1/120 operating point is degenerate: the shared-`q` threshold equals the validation maximum at every checked prefix for all 7 arms, so `precision = 1.0000` appears in 5 rows of a CSV a judge may read without the README. The diagnosis in §6.1 ("coarse grid, 1/116") was also wrong — the cause is the **shared-`q` coupling**, and a legal validation-only rule (drop the n = 4 threshold one rank) reaches exactly 1 alarm and still gives B 18/21 with 0 FP | (a) the per-`n` threshold rule is corrected: after the shared-`q` search, the **last check's threshold is lowered one rank while the policy still meets the budget** — validation-only, no test statistic involved; (b) every results CSV gains a `degenerate_operating_point` flag column, so the warning travels with the number; (c) §6.1's wording in the proposal is corrected from "coarse grid" to "shared-`q` coupling"; (d) the 6/120 column leads in any false-alarm discussion | Whether the corrected rule changes any arm's ranking. Expected not to (B was 18/21 either way), but it must be re-run, not assumed |
| **GR-03** | MAJOR | **ACCEPT** | "B is the only arm with 0 test FP at both operating points" is false — B_MCD and B2_IF are also 0/0 | Sentence corrected in `EXP-003/README.md` and in the selection rationale | none |
| **GR-04** | MAJOR | **ACCEPT** | Pooled F1 triples a normal-only arm's FP: A/TS's "3/381" is **burst 569 counted three times**, while LR's 9 are 6 distinct bursts | The pooled table gains a **`distinct_fp_bursts`** column beside `FP`, and the README states that for a normal-only arm whose fit is fold-invariant the 381 denominator replicates the same 127 bursts three times. The convention itself stays (it is `data_contract_v1.md` §8's and it is what makes the rotation honest for the positives) | The pooled F1 remains slightly pessimistic for fold-invariant arms and slightly optimistic for fold-varying ones. Stated, not silently corrected |
| **GR-05** | MAJOR | **ACCEPT** | §E1 requires the n = 2…10 sweep; it was not run, and the critic's own run found **B at F1 = 1.0000, FP 0 at n = 7 and n = 8** — a Hard-Rule-9 result absent from every artifact | The sweep becomes part of **EXP-003** output (all n = 2…10, both operating points), and the n = 7/8 rows get an explicit §E9 treatment in the README: what was checked and why it is a threshold artifact rather than a result | Until the sweep is regenerated, the n = 7/8 numbers are `[VERIFIED-critic]`, not ours |
| **GR-06** | MAJOR | **ACCEPT** | The three §7 counter-tests were promised and not run | All three become part of **EXP-010**: the **index-only rival** (critic: TP 0/21, FP 378/381, F1 0.0000 — a clean negative that belongs in the table), the **within-day control** (forward 8.5% / backward 6.1% / later-fit 10.2%, symmetric, so small-sample noise on a 44-burst threshold slice rather than a time trend), and **sensitivity split B**, which is registered in the manifest and read by nothing | The within-day control's symmetry is reassuring but it is a weak test on 44 bursts |
| **GR-07** | MAJOR | **ACCEPT** | Brier is not computed on one code path: normal-only arms go through fold Platt, supervised arms through raw `predict_proba`. Unified: LR 0.0391 → 0.0302, GB 0.0358 → 0.0247 | Every arm's probability goes through the same Platt path in EXP-003; the `calib_prevalence` column stops printing `7/127` on supervised rows | Ranking and conclusion are unchanged (critic verified), so this is a fairness-and-labelling defect, not a result change |

**Nothing rejected, nothing partial.**

## What this does to the G3 recommendation

Before the audit: *"Put B forward — best F1 (0.9231), earliest latency (median n = 2), 0 test false alarms,
most stable across folds."* Those numbers stand and the critic verified the two that looked too good
(precision 1.0 = the threshold sits above the whole test block, for all 7 arms; 21/21 at n = 10 = a 9-check
policy, single-check-at-n = 10 is 17/21).

After the audit: **the same recommendation, with the margin's source named.** Without `AI2_Current`, B is the
baseline. So what G3 has actually established is:

1. A normal-only novelty detector beats both amplitude baselines and both supervised arms **on this data**,
   and is far more fold-stable (6/7, 6/7, 6/7) than LR and GB (which swing 2/7 → 7/7).
2. **That advantage is a current-channel advantage**, and the current channel is the one `rules/DATA.md`
   §D2.1 explicitly warns may still differ in absolute scale between the two acquisitions.
3. Therefore the honest R2c sentence is not "B detects the fault earlier" but *"B extracts more from the
   current channel than the amplitude baselines do — and with one abnormal recording we cannot separate
   fault information in that channel from an acquisition difference."*

## The two things G3 did settle, and they are not small

- **EXP-004 (verified by the critic to 3 decimals):** B does **not** concentrate false alarms in the
  low-amplitude regime — 0/88 at every budget to 58/120, first R_LOW alarm only at 54.2%. The effect is real
  and strong but sits on the **quiet** side (lower-tail 29/88 = 33.0% vs 2/39 = 5.13%, **6.426×**, against
  `STATE.md`'s transmitted 7.2×). `[TRANSMITTED]` H1 was right about the regime and **mis-signed for this
  detector**. This is a genuine R3 finding that needs no new mechanism.
- **The `pinv` fix was load-bearing.** The critic reverted it and the spurious R_LOW alarms (3/88, 8/88,
  14/88) reappeared exactly, all from the rank-6 `v_2` check. Had that bug survived, it would have looked
  like weak support for the C candidate's premise — i.e. the bug pointed the same way as our prior.

## Queue (for the team to approve or re-order at the gate)

| ID | What | Class | CPU | Clears |
|---|---|---|---|---|
| **EXP-010** | §E11 channel removal (−AI0 / −AI1 / −AI2) + index-only rival + within-day control + sensitivity split B, all reproducibly generated into `results/g3/` | **ESSENTIAL** | < 10 min | GR-01, GR-06 |
| **EXP-003b** | Re-run with the corrected per-`n` threshold rule, the full n = 2…10 sweep, unified Platt, and the new `distinct_fp_bursts` and `degenerate_operating_point` columns | **ESSENTIAL** | < 5 min | GR-02, GR-04, GR-05, GR-07 |
| README + ZIP | Root `README.md` is one line; no ZIP is built yet | ESSENTIAL before G6 | — | Z1 |

## Compliance (from the audit; `COMPETITION.md` §5 is write-protected, so the table lives here)

**PASS:** R2a, R6 · **REVISE:** R1, R2b, R2c, T1, Z1 · **BLOCK:** R3 (no §E11 channel removal — EXP-010
clears it) · **NOT VERIFIED:** R4, R5 (both not yet due).
