# E04A · P04 engineering smoke

One network per parameter combination. This checks the assay and budget only.

All 32 control sets completed. Charged 14,034,944 of 15,000,000 provisional work units.
Pairing contrasts at or above 0.10 occurred in 1 of 32 cases.
Cue specificity and population prevalence remain untested.

Raw SHA-256 `0e213a946cd0dd4f6f3a0e651b1dbeb8ace50b4f5f46b568bde14f3f6977bb2b`

| Cell | Nodes | Indegree | Gain | Pairing contrast |
|---:|---:|---:|---:|---:|
| 0 | 4 | 2 | 0.5 | 1.2814303e-08 |
| 1 | 4 | 2 | 1 | 0 |
| 2 | 4 | 2 | 2 | -7.3288776e-09 |
| 3 | 4 | 2 | 4 | -5.7967021e-08 |
| 4 | 4 | 4 | 0.5 | -5.491648e-09 |
| 5 | 4 | 4 | 1 | -3.1998221e-09 |
| 6 | 4 | 4 | 2 | -4.6887653e-06 |
| 7 | 4 | 4 | 4 | 2.6036467e-08 |
| 8 | 8 | 2 | 0.5 | 4.0065453e-08 |
| 9 | 8 | 2 | 1 | 1.3163128e-08 |
| 10 | 8 | 2 | 2 | -7.1331344e-11 |
| 11 | 8 | 2 | 4 | 0.11169844 |
| 12 | 8 | 4 | 0.5 | -1.202403e-08 |
| 13 | 8 | 4 | 1 | 2.6247297e-06 |
| 14 | 8 | 4 | 2 | 1.5449237e-06 |
| 15 | 8 | 4 | 4 | -0.00017705362 |
| 16 | 16 | 2 | 0.5 | -1.6203637e-09 |
| 17 | 16 | 2 | 1 | 2.5023933e-07 |
| 18 | 16 | 2 | 2 | 8.4821026e-07 |
| 19 | 16 | 2 | 4 | 0 |
| 20 | 16 | 4 | 0.5 | -1.8298493e-08 |
| 21 | 16 | 4 | 1 | 5.0837452e-07 |
| 22 | 16 | 4 | 2 | -2.4227412e-08 |
| 23 | 16 | 4 | 4 | -0.0064136749 |
| 24 | 32 | 2 | 0.5 | -7.3358345e-11 |
| 25 | 32 | 2 | 1 | -9.3623232e-07 |
| 26 | 32 | 2 | 2 | 2.5357823e-06 |
| 27 | 32 | 2 | 4 | -2.8880258e-06 |
| 28 | 32 | 4 | 0.5 | 6.5036185e-08 |
| 29 | 32 | 4 | 1 | -2.008885e-07 |
| 30 | 32 | 4 | 2 | 1.1939676e-05 |
| 31 | 32 | 4 | 4 | -1.827297e-05 |

## Audit and decision

The reference reconstruction matched all 32 networks' recorded output traces within 1e-12. Directed paths from both input nodes to the readout exist in 26 networks. All 32 remain in the denominator.

Cell 11 scored +0.11169844. Its paired response was −0.004331 and its separated response was −0.116029. Its paired and cue-only traces were identical. Outcome input node 1 feeds no other node. The output at node 7 cannot depend on this stimulus. The paired schedule shifts cue onset from tick 0 to tick 16 compared with the separated schedule, so this contrast can detect sensitivity to cue timing alone.

**Decision** — Preserve this as a screen hit with an identified confound. No association is established. Before any pilot, add a negative fixture using cell 11 and match a cue-only baseline to each cue timing. Require outcome access, report structurally disconnected draws and test counterbalanced cue identity. Keep this observation separate from future confirmation.

Source commit `892845e`, seed 101, AppleClang 17 Release. Reproduction instructions are in the README. The independent audit was added after observing the screen result. The original diagnostic and threshold are unchanged.

The engineering reversal test initially exceeded the path cap at long gaps. The corrected fixture stops after seven rewarded reversal trials, with an equally timed sham. Both builds passed before the seed-101 smoke.
