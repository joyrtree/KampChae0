# EXP-021 — review note (aggregation explanation check before preservation)

Written 2026-10-07 for the preservation commit of EXP-021. It adds checks of already stored outputs only; no raw data, no normal-test (472-598) score or prediction, no model re-run. `card.md`, `card.sha256`, code, results, `report.md` and `run_record.md` are unchanged. Preserving these files is not model adoption, not review approval and not a gate decision; B and the submission path are unchanged.

## 1. Synthetic aggregation check

**Scope (card §5, `card.md` line 58):** decision cells SC-P01 onset 1, SC-P02 onset 1, SC-P04 onset 3; severities 0.25/0.5/1/2; signs ±1; M = 167 parents per direction. Per arm × direction × budget: 3 families × 4 severities × 2 signs × 167 = **4,008 cases** (1,336 per family). SC-P03 and SC-P01/P02 onset 3 are excluded. All four scope dimensions were asserted complete for every group.

**Sources:** `results/exp021/run1/single_shot_cases.csv` (per case; run2 byte-identical, `results/exp021/determinism.json`) and `results/exp021/run1/single_shot_rates.csv` (decision rows; sums agree with the case file). References for B: `results/exp017/synthetic_case_alarms.csv.gz`, `results/exp017/synthetic_detection_rates.csv`, `results/exp020/run1/single_shot_rates.csv`, `results/exp020/run1/single_shot_cases.csv`. CSVs read with `float_precision="round_trip"`.

**Definitions (stored columns):**
- a. policy alarms = `alarm` (first alarming check among n2/n3/n4, strict `>`).
- b. SC-P04 first-alarm-n2 cases. SC-P04 changes only sample 3, so the n2 prefix is the unmodified parent prefix: these are alarms **before injection**. EXP-017 stores the same quantity as `pre_injection_alarm`; in its B rows that column equals (SC-P04 and first alarm n2) in all 4 direction × budget groups and is 0 for every SC-P01/P02 decision case.
- c. valid detections = `detected` (SC-P01/P02: any alarm; SC-P04: first alarm n3 or n4; `src/kamp/exp021_bseq.py` line 241, card line 57).

| Arm | Dir | Budget | a. policy alarms /4,008 | b. SC-P04 pre-injection (n2) /1,336 | parents × 8 | c. valid detections /4,008 | a = b + c | ≤n2 / ≤n3 / ≤n4 alarms |
|---|---|---|---|---|---|---|---|---|
| B | forward | 1/120 | 248 | 0 | 0 × 8 | 248 | yes | 4 / 93 / 248 |
| B | forward | 6/120 | **658** | **72** | 9 × 8 | **586** | yes | 268 / 601 / 658 |
| B | backward | 1/120 | 73 | 0 | 0 × 8 | 73 | yes | 12 / 17 / 73 |
| B | backward | 6/120 | **214** | **16** | 2 × 8 | **198** | yes | 78 / 81 / 214 |
| B-SEQ | forward | 1/120 | 63 | 0 | 0 × 8 | 63 | yes | 4 / 40 / 63 |
| B-SEQ | forward | 6/120 | 669 | 128 | 16 × 8 | 541 | yes | 488 / 632 / 669 |
| B-SEQ | backward | 1/120 | 22 | 0 | 0 × 8 | 22 | yes | 12 / 19 / 22 |
| B-SEQ | backward | 6/120 | 277 | 24 | 3 × 8 | 253 | yes | 124 / 190 / 277 |

Per family (alarms / valid detections, each /1,336):

| Arm | Dir | Budget | SC-P01 | SC-P02 | SC-P04 |
|---|---|---|---|---|---|
| B | forward | 1/120 | 112 / 112 | 73 / 73 | 63 / 63 |
| B | forward | 6/120 | 259 / 259 | 197 / 197 | 202 / 130 |
| B | backward | 1/120 | 34 / 34 | 24 / 24 | 15 / 15 |
| B | backward | 6/120 | 111 / 111 | 60 / 60 | 43 / 27 |
| B-SEQ | forward | 1/120 | 28 / 28 | 16 / 16 | 19 / 19 |
| B-SEQ | forward | 6/120 | 267 / 267 | 202 / 202 | 200 / 72 |
| B-SEQ | backward | 1/120 | 15 / 15 | 4 / 4 | 3 / 3 |
| B-SEQ | backward | 6/120 | 133 / 133 | 75 / 75 | 69 / 45 |

**Multiple-of-8 structural check — PASS, no definition mismatch.** In all 8 arm × direction × budget groups the stored `score_n2` is identical across the 8 SC-P04 cases of each parent (4 severities × 2 signs) and equal to that parent's SC-P01/P02 onset-3 `score_n2`; every parent with an n2 alarm contributes exactly 8 cases, so b = (parents alarming at n2) × 8 for both B and B-SEQ.

**Statements to confirm — both CONFIRMED by stored records:**
- "forward 6/120: valid detections 586 + SC-P04 pre-injection alarms 72 = policy alarms 658" — EXP-021 `run1/single_shot_rates.csv` B decision rows, lines 65, 67, 69, 71, 73, 75, 77, 79, 82-85 (alarms 658, TP 586; SC-P04 rows 82-85 `first_n2` 4 × 18 = 72); EXP-017 `synthetic_case_alarms.csv.gz` B forward 6/120 (alarm 658, detected 586, `pre_injection_alarm` 72) and `synthetic_detection_rates.csv` lines 23-37 odd, 40-43 (Σ R × injections = 586, SC-P04 Σ `pre_injection_alarm_rate` × injections = 72); EXP-020 `run1/single_shot_rates.csv` lines 41-48, 50-53 (alarms 658, TP 586, SC-P04 `first_n2` 72).
- "backward 6/120: valid detections 198 + SC-P04 pre-injection alarms 16 = policy alarms 214" — EXP-021 `run1/single_shot_rates.csv` lines 23, 25, 27, 29, 31, 33, 35, 37, 40-43 (214, 198, `first_n2` 4 × 4 = 16); EXP-017 case file (214, 198, 16) and rates lines 65-79 odd, 82-85 (198, 16); EXP-020 `run1/single_shot_rates.csv` lines 15-22, 24-27 (214, 198, 16).
- The 1/120 groups also agree across EXP-017, EXP-020 and EXP-021 for B (forward 248/248/0, backward 73/73/0). The EXP-020 B case file holds the same 4,008 decision cases per group with the same totals.
- B-SEQ (same definitions): `run1/single_shot_rates.csv` lines 233-247 odd, 250-253 (forward 6/120: 669 = 541 + 128); lines 191-205 odd, 208-211 (backward 6/120: 277 = 253 + 24); lines 212-226 odd, 229-232 and 170-184 odd, 187-190 (1/120: b = 0). No earlier record exists for B-SEQ.

**What the cumulative counts are:** the ≤n2 / ≤n3 / ≤n4 columns (`report.md` lines 38-43, and the table above) count **policy alarms** with first alarm at n ≤ k, not valid detections. They include the SC-P04 pre-injection alarms: every SC-P04 ≤n2 count is pre-injection, and ≤n3 / ≤n4 contain them. Only the parenthesised TP is a valid-detection count. At forward 6/120 the B-SEQ ≤n2 rise 268 → 488 (+220) includes 72 → 128 (+56) SC-P04 alarms on unmodified two-sample prefixes (9 vs 16 of 167 parents, × 8); those 56 are alarms before any injection, not earlier detections.

## 2. Report-wording problems (no effect on the registered verdict)
- **W1 — chat completion report.** The EXP-021 completion message called the pooled ≤n2/≤n3/≤n4 counts "합성 누적 탐지" (cumulative synthetic detections). They are cumulative policy alarms including SC-P04 pre-injection alarms (§1). `report.md` labels them "alarms" (line 36) and separates TP (line 45) but does not say that alarms − TP equals the SC-P04 pre-injection alarms; §1 above supplies that. `report.md` is not modified.
- **W2 — `cum_n3` in SC-P04 rows.** In `run1/single_shot_rates.csv` the `cum_n3` column counts first alarm n2 or n3 (code line 242), so for SC-P04 rows it includes pre-injection n2 alarms (B forward 6/120 SC-P04 s2, line 85: `cum_n3` 58 = 18 pre-injection + 40 at n3, TP 44; B-SEQ line 253: 49 = 32 + 17, TP 21). Card line 88 asks for a per-cell "n3까지 누적 탐지율"; for SC-P04 this column is not a detection rate under the card's SC-P04 rule and must not be read as one. It is not used by any criterion: gain path A uses `cum_n3` only for SC-P01/P02 onset 1 (card line 71; code line 583), where EXP-017 records no pre-injection alarm; `budget_curve.csv` stores only TP for SC-P04 (card line 94); `report.md` cites no SC-P04 `cum_n3` value.
- **W3 — report draft.** A draft of `report.md` stated "14/48 cells fail" for criterion 3; it was corrected to 17/48 before the review bundle and manifest were made. The 17 failing cells were re-listed from `run1/single_shot_rates.csv` for this note (12 forward 1/120 SC-P01/P02/P04 cells, backward 1/120 SC-P01 s2, 4 forward 6/120 SC-P04 cells), and the cited figures (53 → 12, 18 → 11, 44 → 21, 7 → 25 of 334; ranges 2.7-12.3 pp and 3.0-6.9 pp) match the stored rows.

## 3. Registered-criterion verdict problems
None found. Criteria 3 and gain path B use `detected` (SC-P04 rule applied); gain path A uses `cum_n3` only for SC-P01/P02 onset 1; same case-ID pairs (`synth_pairs.csv`) use `detected` (code lines 491-495). The SC-P04 pre-injection alarms therefore enter no criterion. **Unresolved verdict-affecting items: none.** The registered outcome stays **KILL** (`run1/verdict.json`; independent recomputation `recompute_run1.json`, `recompute_run2.json` agrees).

## 4. Preservation checks for this commit
- Card SHA-256 `9d16fa0228cde768a9f52fa15107f5096125ebc88dd854b9379c56d5944b70ba` = `card.sha256` line 1 (`sha256sum -c` OK); `card.sha256` line 2 records 2026-10-06T23:59:23+09:00.
- Recorded execution times (process-local clock, not externally attested): preverify 00:29:00-00:29:12 (`results/exp021/logs/preverify_meta.json`), comparison list 00:29:27 (`results/exp021/compared_files.txt` line 1), run1 00:29:31-00:29:44 and run2 00:29:45-00:29:59 (`results/exp021/logs/run1_meta.json`, `run2_meta.json`), all 2026-10-07 KST.
- All 71 entries of `results/exp021/EXP021_review_manifest.tsv` match the current files (SHA-256). The review ZIP is not committed.
- Every `kamp` module imported by `src/kamp/exp021_bseq.py`, directly or transitively, is tracked at HEAD `090cee7`; `recompute_verdict.py` imports no `kamp` module. Largest committed file 9,891,889 bytes.
- The commit time is not evidence that the card was frozen before execution.
