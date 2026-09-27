# rules/DATA.md — Raw Data, Units, Splits, Leakage

Owner of: raw-data handling, unit definitions, split rules, causal availability. The procedure is in `.claude/skills/kamp-data-contract/SKILL.md`.

## D1. Raw data is immutable
- `data/raw/` holds the two supplied CSVs unchanged (`press_data_normal.csv`, `outlier_data.csv`); hashes are in `data/raw/README.md`. Verify them before use; an empty placeholder means the real file has not been placed yet.
- Derived data goes to `data/processed/` or `data/generated/`, reproducible from code.
- Claude cannot edit `data/raw/` (settings deny rule). Do not work around it with shell commands.

## D2. Inputs (X) and labels (y)
- X may contain only signals available at decision time: `AI0_Vibration`, `AI1_Vibration`, `AI2_Current`, and features computed causally from them.
- Never in X: `Equipment_state`, the unnamed index, file name, date/timestamp absolute value, split ID, scenario ID, generator metadata.
- The date differs between normal and abnormal files; anything that encodes absolute time leaks the label.

### D2.1 Acquisition precision / value lattice is a forbidden input class
FROZEN 2026-09-28 (G1 row 4, `research/data_contract_v1.md` §7 `[VERIFIED]`).

The two supplied files were written with **different numeric precision on all three channels**, and that
difference alone identifies the source file from a **single sample**: "is `AI2_Current` an integer multiple of
`1e7 / 2²³ = 1.1920928955`?" holds for 100.00% of the 600 abnormal rows and 0.18% of the 20,000 normal rows.
It is a storage-format artefact with zero physical content, and any model that can read a value lattice — a
tree on raw samples, a k-NN, anything using `x mod q`, a reconstruction model that memorises the grid — can
reach F1 = 1.00 at prefix length n = 1 from it.

- **Mandatory canonicalization.** Before any feature is computed, for every model, every split, and every
  synthetic generator, snap both files to the same grids:

  ```
  AI0_Vibration, AI1_Vibration := round(x, 4)
  AI2_Current                  := round(x / 1.1920928955) * 1.1920928955
  ```

  Implemented once in `src/kamp/data_audit.py::canonicalize()` and applied before burst assignment. Any new
  loading path calls that same function; it is never reimplemented inline.
- **Never in X:** raw (pre-canonicalization) channel values, the residual of a value against any grid or
  modulus, decimal-place counts, string representations of the numbers, or any other quantity that reflects
  how the file was written rather than what the sensor measured.
- **Cost, accepted at the gate:** maximum absolute change is 5 × 10⁻⁵ on vibration and 0.596 on current, i.e.
  ≤ 0.49% of one channel standard deviation — negligible against any real effect.
- **Residual risk to keep in the limitations:** canonicalization removes the *grid* fingerprint only. It does
  not prove the two acquisitions shared gain or anti-alias filtering, so the current channel's absolute
  *scale* may still differ between files (`research/data_contract_v1.md` §15 item 2). Prefer shape and
  relative features over absolute current level.
- **Check that stays on:** the three probes in `results/g1/03_leakage_probe.csv` must read ~100% for both
  files at stage `canonicalized`. A detector reaching near-perfect separation at very short prefixes is
  treated as a leak until this check is re-run (`CLAUDE.md` hard rule 9).

## D3. Units are different things
Row (sample) ≠ prefix (first n samples of a burst) ≠ window ≠ burst ≠ recording ≠ physical event. Every count and ratio names its unit (see `rules/EVALUATION.md` §E7).

## D4. Bursts
- A burst is a run of samples separated from the next by a timestamp gap above the gap rule (provisional `dt > 0.2 s`).
- The data engineer reports the gap distribution and how burst counts change for nearby thresholds before freezing the rule.
- Never build a window or prefix across a burst boundary. Never interpolate or concatenate across gaps to fake continuity.

## D5. Split before fitting anything
- Split by original burst ID, chronologically, before fitting any scaler, imputer, PCA, template, frequency reference, feature selector, threshold, calibrator, or generator.
- Fit on train only; validation is for model/threshold/calibration choice; test is touched once for reporting.
- Every derived sample (prefix, window, synthetic offspring, donor) stays in its parent burst's split.
- Default split proportions and abnormal-burst roles: `rules/EVALUATION.md` §E2.

## D6. Causal prefix availability
- A decision at prefix length n uses only samples 1..n of that burst plus information from earlier bursts.
- Final burst length, the next gap, later samples, and whole-burst statistics are future information.
- For each prefix length, list which features are computable; undefined cases (too short, zero variance) are an explicit "undefined/abstain" state and stay in the denominator.
- Frequency or templates used at decision time come from earlier accepted-normal data, not fitted freely on the current short prefix.

## D7. Outliers
Do not delete rare values because they are rare. Classify first: impossible measurement / legitimate operating change / suspicious but plausible / candidate anomaly. Any deletion is documented with counts.

## D8. Matching and condition variables
Never match or condition comparisons on the most discriminative feature (it can erase the fault signal). Use weak or external operating proxies and label them as proxies.

## D9. Required data-contract output (serves R1)
Answer every phrase of the R1 wording explicitly, including what the data does **not** contain:
- **Production unit:** what one row, one burst, and one recording plausibly represent (e.g. whether a burst corresponds to one press cycle), with the evidence (burst duration, internal periodicity, gap pattern) and a `[HYPOTHESIS]` tag where unconfirmed.
- **Time–equipment–product relationships:** time structure (within-day drift, regimes over time, the date gap between files); equipment (one press/pump, no equipment ID); product (no product or lot ID) — state absences plainly and what they prevent.

Then: source inventory and hashes; column schema and variable meaning with evidence; time coverage and sampling behavior; gap distribution and burst counts; burst-length distribution; missing/duplicate/invalid counts; label distribution and imbalance at row and burst level; outlier classification; unit definitions; feature formulas with minimum prefix length; split manifest (burst ID → split); leakage checklist; date/acquisition/fault confounding statement; unresolved ambiguities.
