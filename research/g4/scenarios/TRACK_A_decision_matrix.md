# Track A decision matrix — G4 PLAN (no BUILD)

- Mode: **PLAN**. 2026-09-30, `synthetic-data-engineer`, branch `kampye`. A card is not a generated result.
- Goal: choose ONE model-independent Track A family (`rules/SYNTHETIC.md` §S1) for T1/R4. It must be predeclared
  without tailoring to C (C = EMPTY; C-UNION is only a pre-registered candidate, `research/proposals/PIPELINE_v3.md`).
- Data facts used: 10 Hz; decision prefix n = 4 (0.3 s), checks k = 2..4; validation has 116/120 bursts with ≥ 4
  samples, 4 with 1 sample; median validation length 34.5 samples. Anchors: `research/g4/scenarios/out/severity_anchors.csv`
  (train 0–351 only, `severity_anchors.py`, rerun md5-identical) `[VERIFIED]`.

| Family (evidence class) | Relevance to 10 Hz / n = 4 | Train-normal severity scale | Model-independence | CPU | Serves | Verdict |
|---|---|---|---|---|---|---|
| **A-SPIKE** single-sample additive spike on one channel (measurement corruption) | High. In a 4-sample prefix, one bad sample moves 4 of 5 features per channel (mean, sd, max or min, mad1). This is the most common DAQ glitch, and a spike looks like an early departure | q99 of train within-burst \|first difference\| per channel (AI0 0.2619, AI1 0.3707, AI2 90.60) | Applied to every channel in turn; not aimed at the current-first or HIGH-current classes | ~1 k children, seconds | T1 (normal-change false alarms), R4 (sensor-check vs equipment-check routing, recheck rule) | **CHOSEN** |
| A-NOISE additive white noise on one channel (measurement corruption) | Medium. Normal \|Δ\| is already large (AI2 median 42.9 per step), so moderate noise is hard to separate from the signal in 4 samples. Adds seeds and siblings without a new question | train within-burst sd per channel | Yes | seeds × siblings, still seconds | T1 | Not chosen: at n = 4 it asks much the same as A-SPIKE, needs RNG, and a field reader cannot recognise it |
| A-STUCK/MISSING flat-line or dropped samples (measurement corruption) | Medium. sd = mad1 = 0 is an extreme z. Missing samples meet B's no-NaN path | none natural: the only scale is duration, and duration collides with prefix (§S8). A missing sample needs an imputation or abstention rule = protocol change (like A005) | Yes | seconds | T1, R4 | Not chosen: no train-derived severity, and it would force a §E5/§E4 protocol decision before freeze |
| A-GAIN train-normal-supported current level change (assumed harmless operating change) | High for the HIGH-current false-alarm class | train HIGH-cell RMS₄(AI2) quantiles | **No.** It is aimed at B's measured FP cluster and at C-UNION's AI2-led excess | seconds | T1 | Not chosen for Track A; it is used as the Track B assumed-normal control **SC-B03** |

## Why A-SPIKE
1. It is the only family with a train-derived, prefix-independent severity axis and no new protocol decision.
2. It is channel-symmetric (AI0, AI1, AI2 each corrupted in a separate run), so it does not favour the current channel or C-UNION.
3. It gives R4 a measured answer to a field question: *how often does a single-sample glitch of normal size trigger a pre-alarm?*
   That answer shapes the recheck rule (confirm at the next check or the next burst before a process check).
Selected card: `SC-A01.md`. Its equipment label stays normal (0). The quality flag and abstention are reported apart from the alarms.
