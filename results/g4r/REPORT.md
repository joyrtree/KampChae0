# G4R — independent re-implementation of the registered G4 development run

G3 bridge (EXP-013 re-run): **PASS**, 14/14 checks; max |B score − saved G3 score| = 2.27e-13.

Development verdict recomputed from the registered acceptance rule: **REJECT** → retain original G3 B. G4R is a separate reproducibility track; it does not replace the registered G4 decision or the G3 B submission model. The fixed EXP-016 read is G5R (`notebooks/G5R_RUN_ALL.ipynb`), executed only after `final/freeze_manifest.json` exists.

Development actual-normal loss at n=4, budget 1 (seed mean, sample SD):

| scope | mode | normal_BCE_mean | normal_BCE_sd | alarms_mean | loss_parents | normal_parents |
| --- | --- | --- | --- | --- | --- | --- |
| forward | SYN-HCAP | 0.730789 | 0.0299065 | 20 | 167 | 176 |
| forward | SYN-HINF | 0.685066 | 0.0312581 | 21.6667 | 167 | 176 |
| forward | SYN-HMORE | 0.595731 | 0.0329498 | 21.3333 | 167 | 176 |
| forward | SYN-HSEQ | 0.66804 | 0.0297825 | 21.3333 | 167 | 176 |
| primary | SYN-HCAP | 0.528007 | 0.0225985 | 3.66667 | 59 | 66 |
| primary | SYN-HINF | 0.497356 | 0.0218709 | 3.66667 | 59 | 66 |
| primary | SYN-HMORE | 0.472775 | 0.0145695 | 3 | 59 | 66 |
| primary | SYN-HSEQ | 0.48676 | 0.0217071 | 3.66667 | 59 | 66 |
| reverse | SYN-HCAP | 0.665459 | 0.00563954 | 18.3333 | 167 | 176 |
| reverse | SYN-HINF | 0.625007 | 0.0196499 | 18 | 167 | 176 |
| reverse | SYN-HMORE | 0.559437 | 0.042647 | 18.6667 | 167 | 176 |
| reverse | SYN-HSEQ | 0.611393 | 0.023808 | 16.3333 | 167 | 176 |

Synthetic positives are hypotheses and sigmoids are synthetic-objective outputs, not field probabilities.
