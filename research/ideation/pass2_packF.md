# Pass #2 — Ideator, Lens pack F (failure & tension)

> Saved by the lead from the ideator's hand-back (the ideator session had no write tool); content as returned,
> lightly condensed in layout. Inputs read by the ideator: `research/ideation/brief_v2_pass2.md`, `COMPETITION.md`,
> `rules/CREATIVITY.md` §K2/§K3/§K5/§K6, `rules/CLAIMS.md` §C1. `[VERIFIED]` facts are copied from the brief.

## 0. Structural observation behind several cards (failure analysis)
B is a full-covariance Mahalanobis distance, **invariant under any invertible affine transformation of its
feature vector** `[LITERATURE]`. So linearly residualizing vibration on current, or adding linear
ratios/differences of existing features, changes nothing. A module that changes B's decisions must add a
**nonlinearity** (log geometry, gating, min over sets), **heteroscedasticity**, **information B's features discard**
(order within the prefix, sign, shape), or a **change in which samples count**. Pilots should first confirm ON
is not an affine re-parametrization of B.

## Lens coverage
| Lens | Candidate(s) | Notes |
|---|---|---|
| Failure analysis | Card 1, Card 2 | Extra diagnostic (not a card): the high-current alarms may come from small-eigenvalue "contrast" directions of the collinear current level features (max−mean, mean−min = within-prefix oscillation amplitude). Test: split forward alarms' D² into eigen-directions of the train covariance. A rival in Cards 1–2. |
| Tension hunting | Card 3 | Current is both the strongest abnormal evidence and the main false-alarm source; keep only the part normal load changes cannot move. "Adaptation vs absorption": **nothing here** (frozen protocol allows no online adaptation). |
| Inversion / negation | Card 3, Card 1 | "Longer windows are better" → **nothing here** (n frozen ≤ 4). |
| Stakeholder rotation | Card 4 | Sensor engineer (single-sample glitches, trigger transients); operator (one spike should not stop a press). |

---

# Idea Card 1 — Heteroscedastic load-conditional vibration term
- **Mechanism family:** conditional density with load-dependent scale (physics-law conditioning).
- **Observation:** log–log slope 0.687 (r 0.62), current = load proxy `[VERIFIED §2]`; forward alarms 17/54 vs 4/113 `[VERIFIED §4.2]`; 6 validation alarms high×high `[VERIFIED §4.3, exploratory]`; affine invariance → a load failure must come from nonlinearity/heteroscedasticity `[HYPOTHESIS]`.
- **Hypothesis:** under a sub-linear power law with multiplicative scatter, vibration spread grows with load; B's single homoscedastic ellipsoid puts ordinary high-load bursts in its tail. Log-residuals from a train-fitted power law with train-fitted σ(load) remove the high-current excess without loosening the metric at low load `[HYPOTHESIS]`.
- **Tension:** fewer high-load false alarms; tighter conditional spread at low/mid load → same or earlier alarms; validation threshold may drop.
- **Insertion point:** B's feature layer and metric, per k: log positive scale features (sd, mad1, RMS; floor ε_k from train); w = log prefix-RMS AI2; fit u = a_k + b_k·w + e and log σ_e(w) = c_k + d_k·w on train; score = D²(current block) + e_vibᵀΣ_e⁻¹e_vib / s(w)², s(w) = exp(d_k·w). Thresholds unchanged. Prefix-fitted parameters 0.
- **Pitch:** "Existing Mahalanobis-on-prefix-features struggles with high-load normal bursts later in the day (31.5% vs 3.5%) because its one fixed ellipsoid assumes vibration scatter does not depend on load, while pump vibration follows a sub-linear load law with multiplicative scatter. We replace B's vibration block with a log-scale power-law residual whose allowed spread is a fitted function of prefix current, which works because a normal load change moves the burst along the law while a fault moves it off, shown by the forward-protocol ablation B → B-log → B-log+heteroscedastic."
- **R5:** manufacturing-knowledge integration. **Rows:** R2, R3, R4, R5.
- **Experiment:** A0 = B; A1 = B with log scale features (plain log-geometry rival); A2 = A1 + chain-rule split with d_k = 0 (≈ A1, sanity); A3 = d_k free (ON). Validation, forward/reverse, by current level, aggregate abnormal by k.
- **Falsified if:** d_k CI includes 0 at every k; A3 forward high-current rate not lower than A1; high-current share of forward alarms still ≥ 17/21; aggregate abnormal by k = 4 below B.
- **Rivals:** slow sensor-gain drift; precision artefact in log of small values; mode rather than continuum (Card 2); k = 2 heavy lower tails; A1; thin-direction rival.
- **Riskiest assumption / pilot:** burst-level law survives at n = 2–4 (sample-level correlation ≈ 0). Train-only: b_k, d_k with bootstrap CIs; chain-rule split of D² for the 22 forward alarms — if the current block dominates, this is the wrong fix.
- **Related work:** conditional anomaly detection (Song et al., TKDE 2007); heteroscedastic regression residual charts `[LITERATURE]`.
- **Risks:** k = 2 rank; current is a proxy; a fault along the law is absorbed (report as FN condition).
- **CPU:** minutes; < 0.5 day.

# Idea Card 2 — Operating-mode-gated reference
- **Mechanism family:** discrete regime gating / mixture of references (min over components; not affine-equivalent to B).
- **Observation:** RMS AI2 bimodal (81–94 vs 100–190), alternating burst-to-burst `[VERIFIED §2]`; validation and forward alarms high-current `[VERIFIED §4.2–4.3]`.
- **Hypothesis:** one Gaussian on a bimodal load proxy centres between modes, inflating and tilting its covariance: the shoulder's far side lands in the tail (false alarms) and within-mode deviations are masked (late detection). Mode-specific references fix both `[HYPOTHESIS]`.
- **Insertion point:** per k, 2-component 1-D Gaussian mixture on the prefix mean of AI2 (train); per mode μ_m,k, Σ_m,k (pinv) of B's 15 features; score min_m[D²_m + log|Σ_m|₊ − 2 log π_m] (hard) or −2 log Σ π_m N_m (soft). Thresholds unchanged; prefix-fitted parameters 0.
- **Pitch:** "Existing Mahalanobis-on-prefix-features struggles with normal bursts in the high-current shoulder mode because it fits one ellipsoid to a load proxy that alternates between two operating modes; the between-mode spread inflates its tail in one place and hides within-mode deviations in another. We insert an operating-mode gate before the distance so each prefix is judged against its own mode's reference, which works because this pump alternates burst-to-burst between two load modes, shown by forward-protocol and validation alarms with the gate OFF vs ON."
- **R5:** manufacturing-knowledge integration (gated ensemble reading possible). **Rows:** R2, R3, R4, R5.
- **Falsified if:** at k = 2 the prefix gate misassigns > ~10% of train bursts vs their full-burst mode; high-mode forward alarm rate not lower; within-mode covariance of current level not tighter; aggregate abnormal by k = 4 drops.
- **Rivals:** prevalence shift of modes early vs late; shoulder is a continuum (Card 1 better); acquisition; 2-sample prefix mean ambiguous under the 16.6-sample oscillation; single mode-indicator feature (≈ no-op by affine invariance); thin-direction rival.
- **Riskiest assumption / pilot:** mode identifiable from 2–4 samples — confusion rate of the prefix mixture vs full-burst RMS mode at k = 2, 3, 4 on train.
- **Risks:** fewer bursts per mode worsen rank at k = 2; log-det can favour the broad mode; a fault pushing a burst into the other mode's envelope is absorbed.
- **CPU:** minutes; < 0.5 day.

# Idea Card 3 — Load-invariant oscillation annihilator on current
- **Mechanism family:** shape/dynamics invariance via an annihilating filter (Prony-type linear prediction), train-fitted coefficients.
- **Observation:** current period ≈ 16.6 samples, r1 0.90, r8 −0.78 `[VERIFIED §2]`; removing current lowers detection `[VERIFIED §4.1]`; normal-change alarms are high-current `[VERIFIED §4.2–4.3]`; B's features are nearly order-free `[HYPOTHESIS]`.
- **Hypothesis:** for x_t = μ + A cos(ωt + φ), r = x₄ − (1+2c)x₃ + (1+2c)x₂ − x₁ with c = cos ω is identically 0 for every μ, A, φ ((z−1)(z² − 2cz + 1)) `[LITERATURE: Prony]`; ω = 2π/16.6 → c ≈ 0.929. Normal level/amplitude change leaves r at its noise floor; a waveform-shape fault makes r non-zero at n = 4 `[HYPOTHESIS]`.
- **Tension:** current evidence in a form load changes cannot move; a 5% frequency mismatch leaks ≈ 0.005·A `[HYPOTHESIS, derivation]`.
- **Insertion point:** at k = 4 only, append z = r/σ_r (σ_r from normal train) as a 16th feature before Mahalanobis (variant: separate additive z²); c fitted on train by grid over ω minimizing E[r²]. k = 2, 3 unchanged. Thresholds unchanged.
- **Pitch:** "Existing Mahalanobis-on-prefix-features cannot use the current signal without also reacting to normal load changes, because its current features are level and spread statistics that move whenever load moves. We add, at the 4-sample check, a Prony annihilating-filter residual that is zero for any offset, amplitude and phase of the pump current's 16.6-sample oscillation, which works because a load change rescales the oscillation while a fault breaks its shape, shown by an OFF/ON comparison of normal-change alarms and aggregate abnormal detection at k = 4."
- **R5:** manufacturing-knowledge integration. **Rows:** R1, R2, R3, R5.
- **Experiment:** B; B + z; order-destroyed control (fixed permutation); B + raw 4 current samples (spans r linearly — the "just give it the samples" rival).
- **Falsified if:** corr(|r|, prefix current level) on normal train not near 0; σ_r differs between first 132 and last 176 train bursts by more than B's own drift; aggregate abnormal detection at k = 4 unchanged ON vs OFF; raw-4-samples arm matches ON.
- **Rivals:** raw ordered samples; sampling-clock/trigger differences between files; filter noise gain ≈ 4.28× amplifies quantization; ω depends on load; single spike (Card 4).
- **Riskiest assumption / pilot:** normal current ≈ offset + one sinusoid so r is small relative to shape sensitivity — train-only: fit ω, r/σ_r distribution, correlation with current level and burst position (diagnostic only), E[r²] vs 4-sample current variance.
- **Related work:** Prony / linear prediction for DC-offset and frequency estimation in motor currents; finite-rate-of-innovation annihilating filters `[SOURCE-CLAIM, search 2026-09-30]`; here the filter output is a load-invariant anomaly statistic on a 4-sample causal prefix.
- **Risks:** active only at k = 4; physical cause of the period unknown; level/amplitude-only faults invisible to this term.
- **CPU:** seconds–minutes; < 0.5 day.

# Idea Card 4 — Single-sample leverage guard (jackknife-min score)
- **Mechanism family:** robust within-prefix aggregation / influence (jackknife) — changes which samples count.
- **Observation:** each per-check threshold is set by one extreme validation burst `[VERIFIED §4.5]`; bursts are triggered `[VERIFIED §2]`; with 2–4 samples one sample drives max, min, sd, mad1 together `[HYPOTHESIS]`; k = 2 rank 6 `[VERIFIED §4.4]`.
- **Hypothesis:** threshold-setting extreme normal bursts are mostly single-sample events; a leave-one-out minimum removes them from the normal tail so thresholds fall, while persistent anomalies keep their score `[HYPOTHESIS]`.
- **Tension:** fewer single-glitch false alarms, lower thresholds spread earliness; cost — a one-sample fault needs a second sample; k = 2 unchanged.
- **Insertion point:** B's score at k ∈ {3, 4}: s_k = min_i D²_LOO,i with a train-fitted leave-one-out reference of identical construction; thresholds unchanged; prefix-fitted parameters 0.
- **Pitch:** "Existing Mahalanobis-on-prefix-features has each alarm threshold set by a single extreme normal burst, because with 3–4 samples one stray sample moves max, min, sd and mad1 together. We replace the prefix distance at checks 3–4 with the minimum over leave-one-sample-out distances, which works because real faults persist across samples while normal glitches do not, shown by validation and forward-protocol alarms plus aggregate abnormal detection by k, OFF vs ON."
- **R5:** uncertainty estimation (secondary: ensemble of sub-prefix detectors). **Rows:** R2, R3, R4, R5.
- **Experiment:** B; B + guard; guard at k = 4 only; fixed-sample-1 removal control.
- **Falsified if:** for the top 5 validation normal scores at k = 3, 4 the leverage fraction L = 1 − s_k/D²_B is not clearly higher than the train median L; per-k thresholds do not fall; aggregate abnormal by k = 4 lower ON.
- **Rivals:** precision/trigger artefacts (sample-1 control); inrush transients at high load; acquisition glitch rates; k = 3 LOO subsets back in the rank-6 regime; median-based features.
- **Riskiest assumption / pilot:** the extreme normal tail is single-sample driven — L vs D²_B for all normal train+val bursts at k = 3, 4.
- **Related work:** jackknife influence, Cook's distance; Western Electric run rules `[LITERATURE]`; here corroboration is inside one burst's prefix.
- **Risks:** tiny LOO sets at k = 3; no help at k = 2; single-sample faults delayed.
- **CPU:** seconds–minutes; < 0.5 day.

Sources: A Dynamic Filter For Removal DC-Offset In Current and Voltage Waveforms (ResearchGate, https://www.researchgate.net/publication/241279386); US 9308618, linear prediction for in-situ monitoring (https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9308618).
