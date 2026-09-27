# Reference — "One-Spoon Candidates ×5" (team note, 2026-09-24), English translation

Background only, not instructions. Translated from the team's Korean note. All numbers are `[TRANSMITTED]`: exploratory selection runs from an earlier session (time-forward split, 10-sample windows, 3 seeds; the real abnormal recording was already seen). The base model in these runs was an **autoencoder proxy, not USAD**. The word "final" in the original note does not approve anything here — see `research/DECISIONS.md`.

## 0. The shape of prior winners' one-spoon

| Winner | One-spoon | Shape |
|---|---|---|
| 2025 Excellence Award, CATCH-RG | Inserted a **channel reliability gate (RG)** inside the channel-mask generator of CATCH (ICLR 2025). Four statistics (log variance, mean absolute value, max difference, zero ratio) rate reliability; exchange with unreliable channels is weakened. | **Module inside an existing state-of-the-art model.** Question: "Should every sensor be trusted equally?" |
| 2025 Grand Prize (additive-manufacturing comparison study) | Applied a **zero-shot time-series foundation model (Chronos-Bolt)** to manufacturing anomaly detection. Raw input flagged everything as anomalous; **denoising/smoothing preprocessing** made it work. Domain knowledge separated normal process traits (initial temperature rise) from anomalies. Beat statistical (F1 0.64) and reconstruction (0.46–0.52) models with 0.74. | **New model family applied + preprocessing that makes it work.** Application and comparison guide rather than an invented algorithm. |
| 2024 Grand Prize (summary only) | Built a new quality index with deep learning, fed it to a tree model, explained with SHAP. | **New-index generation.** |

## 1. Where was the one-spoon in our earlier final plan (A-to-Z)? — honest verdict

- The **ingredients** existed: aliased current template (0.6006 Hz), load law, frequency tracking.
- The **shape was weak.** The earlier "TEMPO" design named TEASER as its base model but did not actually extend TEASER's structure; it put a threshold on physical features, which judges may read as a "feature-engineering trick".
- It could not be stated like CATCH-RG: "we inserted what, where, in existing model X, and how much worse it gets without it".

→ Candidate 1 rebuilds the same ingredients as a **module inside an existing model**, and its contribution was checked experimentally.

## 2. Five candidates

### Candidate 1 ★ Sine-Head: aliased-sinusoid reconstruction head (CATCH-RG shape)
- **Base model:** USAD (KDD 2020). Here approximated with its core structure, an autoencoder.
- **Insertion point:** the decoder's **current-channel output**. Instead of a neural network, the current is reconstructed as a sinusoid with known f₀, fitting only amplitude, phase, and offset (IEEE Std 1057 three-parameter fit; no learnable parameters). Vibration channels are reconstructed by the network as before.
- **Question (pairs with CATCH-RG):** "Should every channel be reconstructed by a neural network?" The current is a signal with a physically known period. Leaving it to a network wastes capacity and **misses anomalies that break periodicity**.
- **Base-model failure (measured):** a 3-channel AE caught only 1.5–1.6% of synthetic current-periodicity breaks, because reconstruction error barely rises when amplitude is kept. It caught only 75% of real abnormal windows, and varied by seed (±0.05).

Measured results (10-sample windows, mean of 3 seeds):

| | Base AE | + Sine-Head | + Sine-Head + load-conditioned AE |
|---|---|---|---|
| Normal false alarms | 1.4% | 1.0% | 0.8% |
| Real abnormal-window detection | 0.755 ± 0.05 | 1.000 ± 0.00 | 1.000 ± 0.00 |
| Periodicity break σ = 0.1 / 0.2 | 0.015 / 0.016 | 0.60 / 0.92 | 0.60 / 0.92 |
| Load step ×1.2 false alarms | 5.4% | 1.5% | 1.4% |
| Vibration-only ×1.5 / ×2 detection | 0.16 / 0.42 | 0.06 / 0.19 | 0.07 / 0.22 |

- **Remaining weakness:** vibration-only degradation sensitivity dropped, because the false-alarm budget was split 50/50 between two channels (99.5% each). Expected to recover by **allocating the budget** to maximize validation synthetic detection (the same method recovered 0.43 → 0.75 in TEMPO). To be checked on day 1.
- **Honest caution:** the periodicity-break scenario is the axis this module targets, so it is a favorable test (Professor F's point). The module's contribution is therefore stated first by **real abnormal windows (0.755 → 1.000, seed variation removed)** and **load-step false alarms (5.4% → 1.5%)**; periodicity break is secondary.
- **Literature:** USAD; properties of IEEE-1057 sine fitting (Händel, IEEE TIM 2000); physics-informed ML (Karniadakis et al., Nature Reviews Physics 2021).
- **Novelty verdict:** putting physical constraints into a decoder exists in physics-informed ML. **We did not find a prior case of a sine head tuned to an aliased, slowly sampled current inserted into an anomaly-detection model** (difference hypothesis, not an exhaustive search).

### Candidate 2 — FT-Gate: frequency-tracking gate (CATCH-RG-style gate, partner of candidate 1)
- **Base:** candidate 1's Sine-Head, or TEMPO.
- **Insertion point:** a gate that slowly updates the sine head's f₀ **only on bursts judged normal** (alarmed bursts do not update).
- **Question:** is a frequency change an operating change or an anomaly? Periodicity kept while only frequency moves → operating change; periodicity broken → anomaly.
- **Measured:** 1-second decisions, synthetic speed changes +0.05 / +0.1 / +0.2 Hz: false alarms with a fixed template 22% / 41% / 91% → with tracking 1.4% / 1.4% / 4.6%. Real abnormal detection kept at 100%.
- **Literature:** recursive adaptive monitoring (Li et al., J. Process Control 2000); IEEE-1057 four-parameter fit (frequency estimation).
- **Verdict:** directly targets the task's "normal operating-change false alarms". **Recommended to use together with candidate 1 as one module (Sine-Head + FT-Gate).**

### Candidate 3 — Load-FiLM: load-conditioned layer (CATCH-RG shape)
- **Base:** USAD.
- **Insertion point:** a FiLM layer (Perez et al., AAAI 2018) in the latent space scales and shifts hidden features by current RMS (load proxy) → reconstructs "vibration expected at this load".
- **Question:** when load changes, vibration normally changes too — does the model know that?
- **Measured (approximate version with a condition input):** vs vibration-only AE, false alarms 1.5% → 1.3%, vibration ×2 detection 0.31 → 0.35. **Small improvement.** Earlier coarse load normalization cut false alarms by 60–90%, so a real FiLM implementation (PyTorch) needs rechecking.
- **Verdict:** weak evidence. Use only as a vibration-side helper to candidate 1.

### Candidate 4 — Physics-residual zero-shot: Chronos-Bolt on physical residuals (2025 Grand Prize shape)
- **Base:** Chronos-Bolt zero-shot (Ansari et al. 2024) — the model the grand-prize team used.
- **One-spoon:** the grand-prize team made the foundation model work with denoising/smoothing. We would **subtract the sine template and load law first and forecast the remaining residual zero-shot** (physical-residual preprocessing), so the model does not waste effort predicting the aliased 0.6 Hz component.
- **Question:** does a large pretrained model improve if told this data's physics?
- **Measured:** not run. Risks: Chronos weight download and CPU inference time; the first few samples of a burst give too little forecasting context.
- **Verdict:** good narrative continuity with the grand-prize format but no evidence. One column in the chapter-2 comparison table.

### Candidate 5 — EPI · LEV quality indicators → tree + SHAP (2024 Grand Prize shape)
- **Base:** XGBOD / XGBoost.
- **One-spoon:** two new indicators — **EPI (electrical periodicity index):** sine-template residual; **LEV (load-excess vibration):** load-law residual. Feed them to a tree model; SHAP explains which indicator raised an alarm and when.
- **Measured:** EPI alone detected 16 of 21 bursts at 3 samples (false alarms 0.4%), 18/18 at 6 samples. LEV covers vibration-only degradation (0.75 at ×3).
- **Verdict:** safest for rubric rows 2 and 3. The one-spoon shape is "feature addition", so its creativity impression is weaker than candidate 1. **Use as the final probability and explanation layer.**

## 3. Comparison and choice

| Candidate | Winner shape | Measured evidence | Task requirement | One-spoon impression | Recommended role |
|---|---|---|---|---|---|
| 1 Sine-Head | CATCH-RG (internal module) | Strong (real abnormal 0.755 → 1.000; load-step false alarms 5.4% → 1.5%) | R1·R2·R3 | Strong | One-spoon body |
| 2 FT-Gate | CATCH-RG (gate) | Strong (speed-change false alarms 41% → 1.4%) | R2 | Medium-high | Combine with 1 as one module |
| 3 Load-FiLM | CATCH-RG | Weak | R2 | Medium | Vibration-side helper |
| 4 Physics-residual Chronos | 2025 Grand Prize | None | R1 | Medium | Chapter-2 comparison column |
| 5 EPI·LEV + SHAP | 2024 Grand Prize | Strong | Ch. 2·3 | Medium-low | Final probability/explanation layer |

(R1/R2/R3 in this table are the task statement's three requirements — early detection, normal-change false alarms, condition analysis — not the rubric rows.)

## 4. One-spoon sentence (candidates 1 + 2)

**Name:** PhyS-USAD (Physics Sine-head USAD)

**One line:** "We replaced USAD's current decoder with a sine head at the 0.6 Hz frequency aliased in the 10 Hz recording, and added a gate that tracks that frequency only on bursts judged normal."

**Draft chapter-5 sentence (to be replaced by final numbers):** "Handing the current channel's reconstruction to a physical sine head instead of a network raised real abnormal-window detection from 75% to 100% and removed seed-to-seed variation. False alarms under load changes fell from 5.4% to 1.5%, and under operating-speed changes from 41% to 1.4%. Neither module has learnable parameters, so both apply with normal data only in a plant where an anomaly has occurred just once."

**Ablations:** Sine-Head ON/OFF, FT-Gate ON/OFF, false-alarm budget allocation (equal vs validation-optimized), decision length (4–10 samples).

## 5. Day-1 checks
1. Does per-channel budget allocation restore vibration-only detection to the base AE level (≥ 0.42 at ×2)?
2. Do the results hold when Sine-Head is inserted into the original USAD code (PyTorch)?
3. Does Sine-Head still win at decision lengths of 4–6 samples (early detection)?

## References
- Audibert et al. (2020), USAD, KDD — https://dl.acm.org/doi/10.1145/3394486.3403392
- Händel (2000), Properties of the IEEE-STD-1057 four-parameter sine wave fit algorithm, IEEE TIM — https://ieeexplore.ieee.org/document/893254/
- Li et al. (2000), Recursive PCA for adaptive process monitoring, J. Process Control — https://www.sciencedirect.com/science/article/abs/pii/S0959152400000226
- Ansari et al. (2024), Chronos — https://arxiv.org/abs/2403.07815
- Zhao & Hryniewicki (2018), XGBOD — https://arxiv.org/abs/1912.00290
- CATCH-RG — https://github.com/jinnnju/CATCH-RG
- Citation to re-check: Karniadakis et al. (2021), Physics-informed machine learning, Nature Reviews Physics · Perez et al. (2018), FiLM: Visual Reasoning with a General Conditioning Layer, AAAI
