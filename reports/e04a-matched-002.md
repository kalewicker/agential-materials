# E04A · Matched P04 engineering replay 002

The same 32 networks used to develop the assay were tested on every branch.
Charged 43,425,536 of 44,000,000 provisional units. Both inputs reach the readout in 26 networks.

| Diagnostic | Passed out of 32 |
|---|---:|
| Original pairing threshold | 1 |
| Matched timing | 0 |
| Cue assignment | 0 |
| Both | 0 |

Counts describe this engineering grid only. They do not estimate prevalence.

Raw SHA-256 `0046a9709bbbddf4649d9deebd1508dcb49e20a8bf396931d66a0dcdee6098a5`

Access bits denote cue and outcome paths, respectively. Residual subtracts the cue-only timing effect. Matched also removes drift measured on blank clones.

| Cell | Access | Original | Timing | Residual | Matched | Specific |
|---:|:---:|---:|---:|---:|---:|:---:|
| 0 | 11 | 1.2814303e-08 | 1.3001972e-08 | -1.87669e-10 | -7.4921319e-13 | False |
| 1 | 00 | 0 | 0 | 0 | 0 | False |
| 2 | 11 | -7.3288776e-09 | -9.5260854e-09 | 2.1972078e-09 | 5.1680882e-14 | False |
| 3 | 11 | -5.7967021e-08 | -1.089203e-07 | 5.0953275e-08 | 1.6196751e-09 | False |
| 4 | 11 | -5.491648e-09 | -5.1564665e-09 | -3.3518156e-10 | -7.0768148e-12 | False |
| 5 | 11 | -3.1998221e-09 | -3.1793402e-09 | -2.0481953e-11 | 4.3171369e-13 | False |
| 6 | 11 | -4.6887653e-06 | -5.8762823e-06 | 1.187517e-06 | -3.3783741e-07 | False |
| 7 | 11 | 2.6036467e-08 | 2.5583434e-08 | 4.5303317e-10 | -4.1149952e-11 | False |
| 8 | 11 | 4.0065453e-08 | 4.2654305e-08 | -2.5888517e-09 | -9.9482055e-15 | False |
| 9 | 10 | 1.3163128e-08 | 1.3163128e-08 | 0 | 0 | False |
| 10 | 11 | -7.1331344e-11 | -7.4580373e-11 | 3.2490295e-12 | -1.273287e-15 | False |
| 11 | 10 | 0.11169844 | 0.11169844 | 0 | 0 | False |
| 12 | 11 | -1.202403e-08 | -1.2193445e-08 | 1.694151e-10 | -2.4521132e-11 | False |
| 13 | 11 | 2.6247297e-06 | 2.6826525e-06 | -5.7922778e-08 | 7.5075841e-11 | False |
| 14 | 11 | 1.5449237e-06 | 1.3078412e-06 | 2.3708245e-07 | -2.899966e-10 | False |
| 15 | 11 | -0.00017705362 | 0.0015137137 | -0.0016907673 | -0.00011697647 | False |
| 16 | 11 | -1.6203637e-09 | -1.6203268e-09 | -3.6850731e-14 | -7.6674778e-16 | False |
| 17 | 11 | 2.5023933e-07 | 2.5098178e-07 | -7.424574e-10 | 1.9545129e-14 | False |
| 18 | 11 | 8.4821026e-07 | 8.7562848e-07 | -2.7418223e-08 | 8.8735897e-11 | False |
| 19 | 00 | 0 | 0 | 0 | 0 | False |
| 20 | 11 | -1.8298493e-08 | -1.8286068e-08 | -1.2425588e-11 | 3.1225023e-17 | False |
| 21 | 11 | 5.0837452e-07 | 5.1631746e-07 | -7.9429322e-09 | 1.9694191e-11 | False |
| 22 | 11 | -2.4227412e-08 | -2.4189431e-08 | -3.7980806e-11 | 3.8614945e-14 | False |
| 23 | 11 | -0.0064136749 | -0.00647081 | 5.7135151e-05 | -5.8933872e-08 | False |
| 24 | 10 | -7.3358345e-11 | -7.3358345e-11 | 0 | 0 | False |
| 25 | 11 | -9.3623232e-07 | -9.3026792e-07 | -5.9643962e-09 | 7.9589113e-14 | False |
| 26 | 11 | 2.5357823e-06 | 2.37032e-06 | 1.6546222e-07 | 0 | False |
| 27 | 11 | -2.8880258e-06 | -2.8939277e-06 | 5.9018551e-09 | 1.2099557e-11 | False |
| 28 | 11 | 6.5036185e-08 | 6.5036593e-08 | -4.0804513e-13 | 9.7491459e-16 | False |
| 29 | 10 | -2.008885e-07 | -2.008885e-07 | 0 | 0 | False |
| 30 | 11 | 1.1939676e-05 | 1.0238029e-05 | 1.7016477e-06 | -1.0930219e-09 | False |
| 31 | 11 | -1.827297e-05 | -1.8183467e-05 | -8.9502601e-08 | -5.0912052e-13 | False |

## Audit and decision

The diagnostic committed in `4bd7c39` used the original seed 101 grid. The Python reference reconstructed all 32 networks, reachability and histories. Each trace agreed within 1e-12. The original pretest and all six original sets of probes agreed exactly with smoke 001. All 32 scheduled rows and the work ledger reconciled.

**Cue timing accounted for the whole apparent effect in cell 11.** Changing cue onset without ever presenting an outcome reproduced +0.11169844. The residual and blank-corrected interaction were both zero before applying the reachability requirement. The outcome port is disconnected. Six networks lacked at least one required path and remain in the denominator.

The engineered learner passed both diagnostics. The gain switch and constant failed cue specificity. Regression tests also checked rejection of incomplete data and a one-unit shortfall. A separate replay test used seed 42 and verified identical artifacts across a stop after nine networks and process restart.

This diagnostic identified a false positive and validated its control in the same data. It provides no independent estimate of memory prevalence. The cue signs, timing, output port and response direction constrain what can be detected. No pilot or confirmation was run. Keep the old screen for comparison only. Use fresh networks, randomized schedule checks and a separate budget for any subsequent prevalence pilot. The direct H3 comparison can proceed with engineered materials independently.
