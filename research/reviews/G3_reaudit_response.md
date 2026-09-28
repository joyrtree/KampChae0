# Lead's response to the G3 re-audit — `research/reviews/G3_reaudit.md`

Date: 2026-09-28 · Author: lead · Written separately so the re-audit stays unedited, as
`G3_audit.md` was. Re-auditor's verdict: **REVISE (narrow)** — not BLOCK, not APPROVE-READY.

The re-audit ran in a fresh context, re-implemented the contested checks independently, and executed
Run-All itself. It confirmed the five things that matter — no leakage, no fabricated number, no test-set
tuning, no irreproducible result, **no frozen value changed** — and then broke two of my interpretations.
Both breaks are accepted below.

## 1. Where I was wrong

**RA-04 — the index-only control cannot do the job I claimed for it.** Both recordings are indexed from 0,
so an index-only detector can **never** produce a true positive; TP 0/21 is structural, not evidence. My
framing ("if an arm matches it, that arm is reading time") does not follow, because the control could not
have matched anything regardless. The measurement stands; the inference does not. It remains a legitimate
adversarial control of the *forbidden-input* kind, and it is correctly fenced off from ever becoming a
candidate — but it does **not** license the claim that reading position cannot reach B's 18/21. I have
struck that inference from my reading; a control that answers the question would need a position variable
that is comparable across recordings, which this data does not provide.

**RA-05 — sensitivity split B is not independent confirmation.** Its validation block (400–519) contains
primary-test bursts 472–519, and its test block (520–598) is a subset of the primary test block. It was
pre-registered at G1 under §E2 so running it is legal, but I presented "conclusions do not move against B"
as corroboration when it partly re-reads data the primary split already reported. It is a **pre-registered
sensitivity analysis only** and must not appear in the R2c rationale. `STATE.md` has been corrected.

**RA-10 — my own denominator error.** I wrote "0/40 in `R_LOW`" and "3/39" in `STATE.md`; the correct
figures are 0/120 and 3/117 decisions. Fixed, with the RA-05 caveat attached.

## 2. Where the re-audit backed the revision, and why it matters

**Both disagreements with the original audit were ruled in the revision's favour, and one of them sharpened
the finding.**

- **AI2 channel removal.** The re-auditor reimplemented it independently and found the real axis is not
  "old rule vs new rule" but **degenerate vs non-degenerate operating point**: shared-`q` at 6/120 *already*
  gives 16/21 with 3 FP. So the −4/21 figure is an artifact of the degenerate point, by the original audit's
  own GR-02 logic. Additionally, B-without-AI2's missed set {3, 15, 18, 19, 20} is a **strict subset** of
  A/TS's {2, 3, 8, 15, 18, 19, 20} — so "falls to the amplitude baseline" is an F1 statement only, and the
  R2c framing about the current channel is unaffected either way.
- **Within-day control.** The original audit's backward direction reported on its own fit slice
  (in-sample), a design that **could not detect asymmetry**. The size-matched design is authoritative. Two
  corrections I accept to my own wording: call it **within-day non-stationarity (level and/or spread)**, not
  a "time trend"; and stop comparing the absolute 12.50% to the pipeline's 0/127, since the former comes
  from a 132-burst fit.

**Reproducibility held under a different operator.** The re-auditor's own clean-kernel run reproduced
88 of 91 files, the three differences being the two declared wall-clock files and the manifest that hashes
them. The 86/86 claim is therefore not one person running twice.

## 3. Items I have not acted on, because the team said stop at the gate

| ID | Sev | What | Why not done now |
|---|---|---|---|
| **RA-01** | **BLOCKER (R3 only)** | §E11's **two-variable interaction view with exposure in a 2-D proxy grid** is still not run. It is the sole reason R3 stays BLOCK, and it takes minutes | It was outside the EXP-010 scope the team wrote. I am not expanding scope unasked — but this is the one item I would run first on an APPROVE |
| **RA-02** | MAJOR | Even under the amended rule, B's threshold sits above the whole test block at both operating points, yet the row-level caveat column says only "non-degenerate". The threshold-vs-test-max string is already computed | One-column change; grouped with the rest for the gate |
| **RA-03** | MAJOR | B alarms **22/176 = 12.50%** on a normal block outside its fit region in the within-day control. "0/381" is a statement about *this* test block only, and R2c/T1 say so nowhere | A limitation sentence, and it needs the ruling in §2 to be worded correctly |
| **RA-06** | MAJOR (procedural) | `PIPELINE_v2.md` §6.1 still describes the shared-`q` rule while the headline uses the amended one | The amendment is recorded in `research/DECISIONS.md`; the proposal is a decided artifact and I did not want to edit its design text without the team's word. Ask me and I will annotate it the same way I annotated its gate status |
| RA-07 … RA-15 | MINOR | Hardcoded `calib_prevalence` 7/127 where the measured values are 7/123, 7/123, 6/122; single-seed Brier (re-auditor measured 3 seeds; the argument survives); rank-descent order dependence at TS 6/120; stale README sentences; manifest coverage scope; Z1 comment | Bundled for the gate |

**None of RA-01 … RA-15 changes a headline number.** The re-auditor's compliance table moves **R2b to PASS**
(joining R2a and R6); R3 remains BLOCK on RA-01 alone.

## 4. What the R2c sentence now has to say

Three constraints, all measured, none of them optional:

1. **Not "best F1"** — B_MCD ties B at 0.9231 once the degenerate threshold is removed. B is chosen among
   three zero-false-alarm arms on Brier, determinism, and the absence of rank-deficiency warnings.
2. **Not "detects the fault earlier"** — B obtains additional separation from the current channel, and with
   one normal and one abnormal acquisition on different dates this dataset cannot determine whether that
   separation is fault information or an acquisition/date difference.
3. **Not "zero false alarms", unqualified** — 0/381 describes this test block. On a normal block outside its
   fit region, B alarmed at 12.50% (RA-03).

That is a weaker claim than the one G3 started with, and it is the one the evidence supports.
