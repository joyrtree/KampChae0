# LESSONS — Why The Rules Exist

History, not instructions. Each lesson records what actually went wrong, why, and which rule now enforces it. Sources: the team's lesson log (2026-09-27, covering 09-21 dataset selection → 09-24 one-spoon decision), the earlier retrospective, and the harness v1 review. New lessons are appended with `/retro`.

Format: **what went wrong → cause → rule now** (enforced in).

## 1. Data and analysis

| # | What went wrong | Cause | Rule now | Enforced in |
|---|---|---|---|---|
| 1 | Dataset ① (injection molding) scored 80 from report md alone, dropped to 70 after running the raw data (RG3 had no signal; CN7 was "early-interval detection") | Judged from report numbers only | Score/rank only after at least one run on the raw data; report numbers are `[SOURCE-CLAIM]` | CLAIMS §C1 |
| 2 | Unlabeled duplicate rate stated as 18%, actually 37% | Read a pair count as a row ratio | Every ratio names numerator, denominator, and unit (row/pair/burst) | EVALUATION §E7, DATA §D3 |
| 3 | A table's AUC column used "best of four features" while its detection column used "current change"; two detectors in one row | Features not fixed per row | One row = one detector with formula, threshold rule, slice | EVALUATION §E7 |
| 4 | "64% of false alarms in the low-load period" stated without exposure; with exposure the claim got stronger (36% exposure → 80% of alarms, 7.2×) | Share without exposure | Concentration claims need count/exposure in and out, rate ratio, detector, threshold | EVALUATION §E7 |
| 5 | Autocorrelation-derived frequencies (0.6/1.8 Hz) interpreted as speed changes | Over-interpretation | Unknown-cause values are fingerprints; causes are `[HYPOTHESIS]` | CLAIMS §C4 |
| 6 | "Real data is at ceiling everywhere (AUC 0.999)" — false at 2–5 samples | Generalized from 10-sample results | Sweep condition axes (prefix length, operating slice) before concluding | EVALUATION §E1, §E11 |
| 7 | Predicted USAD would false-alarm in low load; reconstruction models had 0 there and failed on normal high-vibration windows instead | Transferred a hand-feature detector's failure to another family | Measure the base model's own failures | CREATIVITY §K1, failure-analyst |
| 8 | Gradient-boosting current→vibration residual did not reduce low-load alarms (11.3%) | Trees do not extrapolate outside the training range | Use extrapolating forms (e.g. power law) when operation can leave the training range | CREATIVITY §K3 (first principles) |
| 9 | Larger EWMA adaptation λ worsened false alarms (18%, 35%) | Adaptation speed chosen without validation | Choose adaptation speed on validation; always test anomaly absorption | EVALUATION §E10 |
| 10 | Refitting template frequency per window dropped 5-sample detection 0.94 → 0.61 | Flexible model fit the anomaly on few samples | Fewer parameters on short windows; track frequency on past normal data, fix it in the current window | EVALUATION §E1, DATA §D6 |
| 11 | Combining two channels with one max threshold dropped vibration sensitivity 0.75 → 0.43 | Multiple comparison raised the shared threshold | Per-channel thresholds with allocated budget, chosen on validation | EVALUATION §E3 |
| 12 | Nearly assumed last year's CATCH-RG used our dataset; it used 2025 "plastic-working quality assurance" data | Judged by the word in a file name | Check a reference's dataset name, rows, columns, sampling first | references/PRIOR_WINNERS |

## 2. Evaluation and statistics

| # | What went wrong | Rule now | Enforced in |
|---|---|---|---|
| 13 | Claimed adaptive conformal (ACI) "guarantees" the false-alarm rate | Without label feedback it controls alarm frequency, not false-alarm rate; "guarantee" only after checking assumptions | CLAIMS §C5 |
| 14 | Proposed bootstrap CIs by resampling the 21 abnormal bursts | Bursts of one event are not independent; report "one recording, k/n" | EVALUATION §E8, CLAIMS §C6 |
| 15 | Proposed Clopper-Pearson on one day's normal bursts | Same-day bursts are not independent trials; call it within-day variability | EVALUATION §E8 |
| 16 | Proposed 10-minute block CV as the main analysis | Training on the future differs from deployment; time-forward is main, block CV is sensitivity | EVALUATION §E2 |
| 17 | Called a test on already-seen data a "blind pre-registration" | After looking: "rules frozen after exploration"; only new tests made after freezing may be called blind | CLAIMS §C5 |
| 18 | Proposed matching controls on the strongest feature (current autocorrelation) | Matching on the strongest discriminator erases the fault signal | DATA §D8 |
| 19 | Reported big gains on the synthetic axis the module targets | That test favors the module; lead with real data and non-target scenarios | SYNTHETIC §S4, EVALUATION §E10 |
| 20 | Planned separate thresholds per compared model | Same split, same false-alarm budget, same metric | EVALUATION §E6 |
| 21 | 5-sample autocorrelation AUC differed by person (0.869 vs 0.912) | Short-window statistics depend on the formula; write formulas explicitly | EVALUATION §E1 |

## 3. Research direction

| # | What went wrong | Cause | Rule now | Enforced in |
|---|---|---|---|---|
| 22 | Absorbing every critique turned the project into an evaluation-design study (3 generators, role separation, absorption maps) | Chased rigor, forgot the rubric | Ask of every design decision: which rubric row, how many points; most critiques become limitation sentences | CLAUDE §2.1, CREATIVITY §K12 |
| 23 | The 40-point row (probability, ≥2 models, F1, rationale) vanished from the design | Forgot the weights | Rubric order = report order = work priority; R2 is always central | COMPETITION §2, EVALUATION §E5 |
| 24 | "Build on an existing model" strategy disappeared; base model became CUSUM (1954) | Initial agreement not tracked | Team strategy line at the top; check each decision against it | CLAUDE §1 |
| 25 | The "one spoon" was an assembly of known parts (load normalization, CUSUM, XGBOD) | Built from paper parts | One-spoon = data-rooted + module-shaped + measured OFF/ON | CREATIVITY §K5 |
| 26 | Found the aliasing-template ingredient but packaged it as "feature + threshold", not a module inside an existing model | Shape not checked | Pair the one-spoon question with the winner's question in one line | CREATIVITY §K5 |
| 27 | Left early detection to virtual endpoints of synthetic degradation | Missed what real data can measure | Find the measurable form on real data first (samples-to-decision within a burst) | SYNTHETIC §S0, CLAIMS §C2 |
| 28 | The dataset's most distinctive fact (current aliasing, fixed 0.600 Hz) was used only for diagnosis | Separated diagnosis from creativity | The most unusual diagnostic fact is the first one-spoon candidate | CREATIVITY §K5 |

## 4. Communication and working style

| # | What went wrong | Rule now | Enforced in |
|---|---|---|---|
| 29 | "Judge our preparation using the winner" was misread as "judge the winner" | Name the evaluation target in the first line | CLAUDE §2.1 |
| 30 | Proposed contacting the organizer as a key fix though that is impossible | Plan only actions the team can take | CLAUDE §2.1 |
| 31 | Judged a winner from a summary without reading the original | Read originals when available; otherwise say "summary only" | CLAIMS §C1 |
| 32 | Gave a beginner team a 15-day plan with 7 comparators × ablations × 3 generators | Split into essential/recommended/optional with a schedule | CREATIVITY §K12, STATE calendar |
| 33 | Recommended components as "the answer" before the base model's errors were known (relation-feature gate, reliability, conditional normalization) | Everything is a candidate until the base model's failure is measured | CREATIVITY §K9 |
| 34 | Each new critique flipped the whole direction (normal-only → supervised → synthetic degradation → cumulative alarms) | First identify which premise a critique actually breaks; change only that | kamp-pipeline-design skill (revision step) |
| 35 | Long limitation debates felt like progress while the comparison table stayed empty | Every task names the result table or decision it produces | CLAUDE §2.4 |

## 5. Code and tools

| # | What went wrong | Rule now | Enforced in |
|---|---|---|---|
| 36 | α below the empirical p-value floor 1/(n+1) produced zero alarms; almost trusted it | 0 / 100% / identical → suspect a bug; check threshold resolution | EVALUATION §E9 |
| 37 | Threshold search stopped at the first value satisfying the condition (too conservative) | State search direction and objective | EVALUATION §E3, §E9 |
| 38 | 3-parameter template on 3 samples was not computable; max() of an empty list crashed | Only computable features per prefix; handle empty sets | DATA §D6, EVALUATION §E1 |
| 39 | Korean file names from a macOS ZIP (NFD) did not open | Open Korean names by glob partial match | (tooling note) |
| 40 | Saved "placeholder" instead of content to project docs twice | Verify a saved file's content once; prefer uploading from a local path | CLAUDE §2.4 |
| 41 | Deep-learning detection varied 0.72–0.85 across seeds | ≥3 seeds, mean ± sd | EVALUATION §E1 |
| 42 | Common preprocessing (prefix-length handling) was given only to the proposed model | Shared preprocessing goes to all models | EVALUATION §E6 |
| 43 | Abstained/uncomputable cases vanished from denominators | Keep them in n and list them | EVALUATION §E4 |

## 6. Harness design (v1 review, 2026-09-27)

| # | What went wrong | Rule now | Enforced in |
|---|---|---|---|
| 44 | v1 harness placed synthetic scenario generation before the first baseline | Real baselines and failure map first | SYNTHETIC §S0, CLAUDE §4 |
| 45 | v1 had 12 agents, 11 rule files, and repeated each rule in 5–8 places; edits would drift | One rule, one file; agents cite sections | CLAUDE §6 |
| 46 | v1 kept retracted directions (relation-feature gate, OA-USAD) in files Claude reads | Retracted material lives outside the repo; `references/` is background only | CLAUDE §0 |
| 47 | v1 had no deadline or freeze date, so the loop had no stopping condition | Calendar in STATE; freeze date ends new mechanisms | STATE, CREATIVITY §K12 |
| 48 | v1 let a Claude "director" approve Claude's own proposals | The team is the gate authority | CLAUDE §4 |
