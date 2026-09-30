# G4 critique response — lead, 2026-09-30

Review: `research/reviews/G4_critique.md` (critic, REVISE-light, no BLOCKER; unedited). Revised proposal:
`research/proposals/PIPELINE_v4.md` (v3 kept). A critique changes the design only if it breaks a named premise,
result or feasibility constraint (skill Step 7); otherwise it becomes a limitation.

| ID | Sev. | Response | Premise it breaks | Change | Remaining uncertainty |
|---|---|---|---|---|---|
| G4C-01 | MAJOR | **ACCEPT** — recount reproduced by the lead: 0/44 → 18 union-only, 13 involve AI2, 0 B-only; 2/44 → 16 union-only, 6 involve AI2, 4 B-only | the "same channel for gain and cost" statement | `G4_DX_results.md` corrected in place (tagged); v4 §3 limits the claim to the 1/120-equivalent; multiplicity rival added to v4 §4c | how much of the excess is multiplicity vs current-specific |
| G4C-02 | MAJOR | **ACCEPT** | a stated fact about DX-0 | v4 §2 item 2: id 8 has 3/21; read rule was for 3 and 18 only; in-sample label kept | none |
| G4C-03 | MAJOR | **ACCEPT** | R3 wording ("not explained by") | DX verdict rows now say what each check tests and that DX-2 met the bar within-day (3.02×) on 6-alarm validation evidence | FP concentration mechanism stays open |
| G4C-04 | MINOR | **ACCEPT** | label only | H1 → "ALONG THE CURVE — not SUPPORTED" | — |
| G4C-05 | MAJOR | **ACCEPT** | EXP-012 as a test | EXP-012 reframed as a record run that cannot replace B; criterion 4 names the EXP-011 ladder and computes counters on the 18 non-in-sample bursts; the no-AI2 row is a removal ablation, not a date probe | — |
| G4C-06 | MAJOR | **ACCEPT** | R5 credit claim; recommendation | ensemble credit withdrawn (§K8 fails); R5 projection per option added; recommendation changed from "run EXP-012" to **option 1** (no G5 run; DX-1 is the negative record) | **R5 is at risk** under every option — team decision |
| G4C-07 | MAJOR | **ACCEPT** (critic ruling adopted) | card read validity | SC-A01/B01/B02 v1.1: new alarms counted only among parents that neither alarm nor tie at s = 0; tied parents in a separate row | — |
| G4C-08 | MAJOR | **ACCEPT** (option: drop C-UNION reads) | SC-B02 as a counter for C-UNION | Track B reads **B only**; SC-B02 = counter for B's channel specificity; C-UNION Track B read would need EXP-012 + a new coherent-shift card | coherent all-channel counter not planned |
| G4C-09 | MINOR | **ACCEPT** | disclosure | SC-B01 v1.1 disclosure line; fixed sign stated as a limitation | — |
| G4C-10 | MINOR | **ACCEPT** | SC-B03 support check | SC-B03 v1.1 adds a joint (5-feature marginal distance) range check | support checked on the current block only |

**Rulings on the card author's ambiguities** (the author listed six in the hand-back, not in the files; they are
recorded here and in the gate package): (1) validation parents — kept with the G4C-07 rule; (2) SC-B02 not neutral
for C-UNION — resolved by G4C-08; (3) validation = threshold set — as (1); (4) kill criteria with C = EMPTY — B-only
reads; (5) AI1 for the counter — kept, AI0 counter optional; (6) self-chosen thresholds (≥ 6 of 116, 2× ceiling,
< 20 kept) — frozen now with one-line reasons on the cards; the team may override them at the gate.

**Scores:** lead 65/100, critic 57/100 for C-UNION; both disagreements accepted (v4 §4b).
**Decision impact:** none on the rule outcome — C = EMPTY, B kept. The recommendation moved to option 1.
