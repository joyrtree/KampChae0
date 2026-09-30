# Pass 2 — Lens pack P (physics): first principles, constraint manipulation, scale/abstraction ladder, simplification cascade

> Saved by the lead from the ideator's hand-back (the ideator session had no write tool). Content as returned.
> The ideator read only `research/ideation/brief_v2_pass2.md`, `COMPETITION.md`, `rules/CREATIVITY.md` §K2/§K3/§K5/§K6,
> `rules/CLAIMS.md` §C1 and `templates/IDEA_CARD.md`. `[VERIFIED: brief §x]` repeats a number the brief marked VERIFIED.

## Lens coverage
| Lens | Result |
|---|---|
| First principles | **A. Load-Law Residual.** The vibration–current relation is a power law, but B models it as linear on the raw scale. It also feeds B's ratio features. |
| Constraint manipulation | **B. Load-Free Ratio Features.** The hard constraint "no process variables; current is only a proxy for load" becomes an asset: use features that cancel any unknown load scaling. The soft constraint "one covariance for all loads" is handled by A and D. The hidden constraint "summary features ignore sample order" is handled by C. |
| Scale / abstraction ladder | **C. Step-by-Step Prediction-Error Distance.** Down the ladder: at k = 2 the 15 features are a re-encoding of 6 raw numbers, so work at the sample scale. Up the ladder (across bursts, the burst-to-burst alternation): **nothing here**. Using earlier test bursts or row order breaks the frozen protocol (only earlier *training* bursts; no time or row index). |
| Simplification cascade | **D. One Load Axis, Softer Penalty Outside Range.** Collapse the collinear current-level block into one coordinate and cap how fast its penalty grows. It is also the cheapest version of A: a fixed exponent of 0.687 with no fitting. |

---

# Idea Card — Load-Law Residual

- **Title:** Replace B's implicit linear vibration–current relation with a power-law load residual.
- **Lens(es):** First principles (also simplification cascade, for the no-fit variant).
- **Mechanism family:** Physics residual / conditioning features on operating condition.
- **Observation it rests on:** burst-level log–log slope of RMS AI0 on RMS AI2 = 0.687 (r 0.62) `[VERIFIED: brief §2]`; forward-split alarms concentrated in high prefix current 17/54 vs 4/113 `[VERIFIED: brief §4.2]`; all 6 validation alarms high current × high vibration `[VERIFIED: brief §4.3, exploratory slice]`. Addresses §4.2, §4.3, indirectly §4.1.
- **Short hypothesis:** B standardizes raw-scale features and measures distance with a Gaussian model, so the vibration it expects for a given current follows a straight line on the raw scale. The true law is concave (exponent < 1). At high current, normal bursts therefore sit off that line and look extreme. A log-scale residual along the power law removes this and leaves only departures from the law `[HYPOTHESIS]`.
- **Effect on the central tension:** a normal operating change moves the burst *along* the law (fewer false alarms); a fault that breaks the coupling moves it *off* the law. With load variation removed, the residual has lower normal variance, so the same budget can be tighter and alarms earlier `[HYPOTHESIS]`.
- **Base model and exact insertion point:** feature layer of B, between prefix-feature extraction and standardization. For each vibration channel c (AI0, AI1), each amplitude-type feature f (sd, mad1, an RMS-type level) and each check k: replace f with `r = log f − (a_c,k + b_c,k · log L_k)`, `L_k` = RMS of AI2 over the prefix; a, b fitted on normal train only, per k. Keep one log-L coordinate in the distance; drop the raw vibration levels. Downstream unchanged. Parameters fitted on the prefix: 0. No-fit variant: `b = 0.687` fixed, a = train median.
- **Two-sentence pitch:** "Existing Mahalanobis backbone B raises its false alarms on high-current normal bursts because its Gaussian distance, measured on the raw scale, cannot represent the concave (exponent ≈ 0.69) vibration–current law, so normal high-load bursts look extreme. We replace vibration levels with their residual from that power law before the distance, which works because a normal load change moves along the law while a fault breaks it, shown by the high-current share of forward-split alarms (OFF/ON)."
- **R5 category:** manufacturing-knowledge integration (measured exponent at a named insertion point, with ablation).
- **Rubric rows:** R2, R3, R5.
- **Minimal experiment and OFF/ON:** forward and reverse within-day splits, alarms overall and by high/low prefix-current slice, OFF vs ON vs no-fit; then the frozen protocol (validation budget ≤ 1/120, aggregate abnormal detection at 0.3 s).
- **What would falsify it:** mechanism check on normal train — regress B's standardized vibration features on the standardized current features; no high-current bias or variance growth in the residuals → mechanism absent. Outcome — ON does not drop the forward high-current alarm rate clearly below 17/54 (e.g. still > 25%). The prefix exponent at k = 4 unstable across forward/reverse halves (b differs by > ~0.2).
- **Rivals:** date/acquisition (normal-only split is the mechanism evidence); short-sample log sd/mad1 noise (floor at train 1st percentile); simpler feature — "B on log features" as a middle arm; operating condition — the current's own dynamics.
- **Riskiest assumption / pilot:** the 0.687 law holds on 2–4 sample prefixes; fit b per k on train and plot residuals vs log L by current slice (~1 h).
- **Closest related work:** "Normalized RMS" and cointegration residuals for varying load [LITERATURE]; here the exponent is measured in this data, the load proxy is the same causal prefix, and the residual feeds an existing Mahalanobis backbone at matched budget.
- **Risks:** a fault that raises current and vibration consistently with the law is hidden (keeping log L in the distance partly guards); current is only a proxy and periodic within the burst.
- **CPU / time:** minutes; ~half a day with the ablation table.

---

# Idea Card — Load-Free Ratio Features

- **Title:** Add a small block of dimensionless features (ratios) that do not change when load rescales the signals.
- **Lens(es):** constraint manipulation; first principles (dimensional analysis).
- **Mechanism family:** invariant features (dimensional analysis).
- **Observation:** no process variables; current is a load proxy `[VERIFIED: brief §2]`; current within-burst period ≈ 16.6 samples, r1 0.90, r8 −0.78 `[VERIFIED: brief §2]`; current level features collinear `[VERIFIED: brief §4.4]`. Addresses §4.2, §4.3, §4.1.
- **Short hypothesis:** a normal operating change mostly rescales the amplitude of every channel; ratios of same-unit quantities cancel that scale, while a mechanical fault changes transmission path or frequency content `[HYPOTHESIS]`.
- **Effect on tension:** load/amplitude changes barely move the features (fewer false alarms); an apparent-frequency or upper/lower balance shift shows as soon as the ratio is defined (k = 2 for the upper/lower ratio, k = 3 for shape ratios) `[HYPOTHESIS]`.
- **Insertion point:** B's feature vector. Append π1 = log(sd_AI0/sd_AI1); π2,c = log(mad1_c/sd_c) per channel (scale-free apparent-frequency proxy); π3,c = log((max − min)/sd). Remove two of the three near-duplicate current level features. Covariance and thresholds refitted as in B. Prefix-fitted parameters: 0.
- **Pitch:** "Existing backbone B alarms on normal high-load bursts because every feature it uses scales with load, which is only known through a proxy. We add ratio features that cancel any common amplitude scale, which works because a normal operating change rescales signals while a fault changes their shape and path, shown by forward-split alarms with ratio features OFF/ON at the same budget."
- **R5 category:** manufacturing-knowledge integration.
- **Rubric rows:** R2, R3, R4, R5.
- **Minimal experiment:** (1) Spearman ρ of each ratio with log prefix-current on train; (2) forward/reverse alarms for B, B + ratios, ratios only; (3) frozen protocol.
- **Falsified if:** ratios correlate with log current as strongly as raw vibration features; ratios-only distance shows the same ≥ 3× asymmetry and high-current concentration; adding them does not lower forward high-current alarms.
- **Rivals:** acquisition confound (major for π1: relative gain/mounting of the two sensors); short-sample algebra — at n = 2 with ddof 1, mad1/sd = √2 and range/sd = √2 exactly, so π2, π3 only from k = 3 `[HYPOTHESIS: algebraic identity]`; simpler feature — a log-B arm.
- **Riskiest assumption / pilot:** normal operating change is mainly a common amplitude scale; invariance table and ratio variance at k = 3, 4 on train (~1 h).
- **Closest related work:** crest factor, kurtosis, clearance factor; here chosen for invariance to a measured load proxy, defined on 3–4 samples with degeneracy stated, plus a cross-sensor ratio.
- **Risks:** heavy-tailed ratios at n = 3–4 (floor the denominator); vibration shape ratios at 10 Hz may be aliasing noise — the current-channel π2 is best grounded.
- **CPU / time:** minutes; < half a day.

---

# Idea Card — Step-by-Step Prediction-Error Distance

- **Title:** Compute B's distance on the raw prefix samples as a running sum of standardized one-step prediction errors (innovation form).
- **Lens(es):** scale / abstraction ladder; constraint manipulation (summary features ignore sample order).
- **Mechanism family:** sequential whitening of prediction errors (Gaussian state-space / Cholesky).
- **Observation:** k = 2 covariance rank 6 `[VERIFIED: brief §4.4]` = 3 channels × 2 samples `[HYPOTHESIS: check]`; current r1 0.90, r8 −0.78 `[VERIFIED]`; B alarms some abnormal bursts only at samples 3–4 `[VERIFIED: brief §4.1]`; each threshold set by one extreme burst `[VERIFIED: §4.5]`.
- **Short hypothesis:** mean/sd/min/max ignore sample order, so B discards the predictable within-burst current dynamics; a Gaussian model of the ordered raw prefix, written as standardized one-step errors, uses that structure and separates load level (first sample) from evolution `[HYPOTHESIS]`.
- **Effect on tension:** earlier — each new sample judged against a tight predictive variance (≈ 0.19 of marginal at r1 0.90); fewer normal-change alarms — a load shift enters mostly through the first-sample term `[HYPOTHESIS]`.
- **Insertion point:** replaces B's feature map and distance per check k; thresholds unchanged. z_k = (AI2_1..k, g(AI0)_1..k, g(AI1)_1..k); g = log amplitude or log square depending on sign convention (check first); μ_k and a shrinkage Σ_k on normal train (≤ 12 dims); D_k = ||L_k⁻¹(z_k − μ_k)||² with time-then-current-first ordering (= sum of squared standardized one-step errors). Prefix-fitted parameters: 0.
- **Pitch:** "Existing backbone B compresses 2–4 samples into 15 summaries that are rank-deficient at k = 2 and blind to sample order, so it wastes the current's strong within-burst rhythm and some abnormal bursts are caught only at samples 3–4. We compute the distance as a running sum of standardized one-step prediction errors on the raw prefix, which works because normal current is highly predictable from sample to sample while load level sits mainly in the first term, shown by OFF/ON detection at k = 2 and forward-split false alarms at the same budget."
- **R5 category:** manufacturing-knowledge integration; supporting probability calibration (χ² with 3k dof reference, deviation reported, not a guarantee).
- **Rubric rows:** R2, R3, R4, R5.
- **Minimal experiment:** (1) rank/conditioning of Σ_k; unit variance of standardized errors in high- and low-current slices; (2) forward/reverse alarms: B vs this vs first-term-separate; (3) frozen protocol.
- **Falsified if:** standardized errors strongly heteroscedastic (high-current variance > 2× low-current); no reduction of forward high-current alarms and no change at k = 2.
- **Rivals:** trigger-phase mixture (a modelling-fit issue; check normality of errors); vibration almost white at 10 Hz (gain only from current); shrinkage strength; rounding sensitivity.
- **Riskiest assumption / pilot:** ordered raw prefix close to Gaussian after g and homoscedastic across load; tabulate error variance by current slice (~2 h).
- **Closest related work:** normalized innovation squared test (Kalman-filter fault detection) [LITERATURE: Chang 2014, J Geodesy 88:391]; here no dynamic model, a Gaussian over triggered-burst prefixes, replacing summary-feature Mahalanobis inside a fixed sequential policy.
- **Risks:** vibration sign/g choice unknown until inspected; small gain if prefixes are not phase-aligned; changes more of B than an add-on.
- **CPU / time:** minutes; ~1 day with checks.

---

# Idea Card — One Load Axis, Softer Penalty Outside Range

- **Title:** Collapse the collinear current-level block into one load coordinate and let its penalty grow gently (Huber-type) outside the training load range.
- **Lens(es):** simplification cascade; constraint manipulation.
- **Mechanism family:** splitting the score into a load part and a remainder, with bounded influence for the operating coordinate (score shaping, not threshold change).
- **Observation:** current mean/min/max r 0.86–0.995 `[VERIFIED: §4.4]`; forward 12.5% vs reverse 2.8%, high-current concentration `[VERIFIED: §4.2]`; "larger later-day spread" not supported `[VERIFIED: §4 tested list]`; interpretation — later-day bursts reach loads the early fit did not cover and the squared distance grows quadratically there `[HYPOTHESIS]`.
- **Short hypothesis:** three near-duplicate current levels triple the weight of one load direction and the quadratic penalty grows fastest where normal days drift; D = D_⊥(x | load) + ψ(load), ψ quadratic inside the train load range and linear outside, stops normal load excursions from dominating `[HYPOTHESIS]`.
- **Effect on tension:** fewer normal-change alarms (linear penalty for load drift); earlier — budget no longer spent on high-load normals `[HYPOTHESIS]`.
- **Insertion point:** B's distance. ℓ = log(prefix RMS AI2) replaces current mean/min/max; D_⊥ = Mahalanobis of the remaining 12 features after linear regression on ℓ (train); ψ quadratic within train quantiles [q0.5, q99.5], linear beyond (standard Huber slope). Current sd and mad1 stay in D_⊥. Prefix-fitted parameters: 0.
- **Pitch:** "Existing backbone B spends its false-alarm budget on normal high-current bursts because three near-duplicate current levels and a quadratic penalty over-weight the one direction along which normal operation drifts during the day. We collapse them into one load axis whose penalty grows only linearly outside the training range, and score everything else relative to load, which works because a normal operating change is a move along load while a fault changes the relations given load, shown by the cascade B → collapsed → split → capped at the same budget."
- **R5 category:** manufacturing-knowledge integration (uncertainty-estimation flavour).
- **Rubric rows:** R2, R3, R4, R5.
- **Minimal experiment (cascade):** (i) B; (ii) current levels collapsed to ℓ; (iii) (ii) + conditional split D_⊥ + ℓ²; (iv) (iii) with Huber cap — forward/reverse splits then frozen protocol; keep the simplest arm that keeps the behaviour.
- **Falsified if:** among forward high-current false alarms the ℓ term is not dominant (e.g. < half of D); arm (iv) not better than arm (ii).
- **Rivals:** a real anomaly that raises current is also damped (report detection per arm, blind spot); arm (ii) alone may do it; short-sample noise in ℓ (arm-independent); date confound does not affect normal-only evidence.
- **Riskiest assumption / pilot:** forward high-current false alarms are driven by the load direction; project B's whitened forward alarms onto the load direction (~1 h).
- **Closest related work:** Huber / bounded-influence statistics; PCA T² + Q split in SPC; here the split is along a physically named operating coordinate and bounded only there.
- **Risks:** cut-off choice adds freedom (fix at train quantiles); overlaps with A.
- **CPU / time:** minutes; ~half a day.

---

Sources (structure-mapping and related-work searches only):
- Normalized RMS for Rotating Machinery Condition Monitoring (Springer) — https://link.springer.com/chapter/10.1007/978-3-032-01363-7_6
- Cointegration Approach for Vibration-Based Misalignment Detection Under Varying Load (PMC) — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12610835/
- Normalization of vibration signals generated under highly varying conditions (MSSP) — https://www.sciencedirect.com/science/article/abs/pii/S0888327016300565
- Robust Kalman filtering based on Mahalanobis distance as outlier judging criterion (J Geodesy) — https://ui.adsabs.harvard.edu/abs/2014JGeod..88..391C/abstract
- Statistics Mahalanobis distance for incipient sensor fault detection (Chem Eng Sci) — https://www.sciencedirect.com/science/article/abs/pii/S000925092030765X
