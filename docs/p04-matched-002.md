# P04 matched timing diagnostic 002

## Scope

This is an engineering replay of all 32 seed-101 networks in smoke 001. Cell 11 informed the design. Retain every row, including disconnected networks. No pilot sampling, new prevalence estimate, confirmation, resampling or tuning on the replay. Preserve the six original histories, four-node gain switch and original reports. Require exact raw trace agreement with the earlier smoke in the original build environment.

## Timing and drift

Keep 12 slots, 32-tick gaps and the original washout plus 128 ticks. In the separated history the cue starts at tick 0. In the paired history it starts at tick 16. The outcome starts at 20 in both. Add an early cue-only history alongside the existing late cue-only history. For each history record the usual CS, weak CS and US tests plus a blank clone. Use the eight-tick mean divided by the output range of two.

Report the old baseline-subtracted contrast and its decomposition into cue-only timing and the residual interaction. For the new screen, subtract the **blank clone at each probe tick** to remove ongoing dynamics. Let L and E be these evoked responses after late and early cues, with subscripts 1 and 0 denoting outcome present and absent. The corrected contrast is (L1 − L0) − (E1 − E0). Require a contrast of at least 0.10, a positive L1 − L0, and both input paths to the readout. Track all components even if disconnected. An inhibitory effect in the separated arm alone is insufficient.

## Cue-specific diagnostic

Apply to every network regardless of screen status. Use two complementary 12-slot blocks, each with A-predictive, B-predictive and balanced histories. Shuffle with PCG stream 54 from the network seed XOR 0x50404. Complement all outcome slots and cue signs together in block two. Six outcomes per block and six presentations of each sign. The balanced arm has three outcomes per sign. For each history also replay the identical cue sequence with outcomes removed. Probe A (+0.8), B (−0.8), blank and US from isolated clones of the pretest and each trained state.

For each arm let d be the post-minus-pre change in A minus B response. Also measure d minus the corresponding cue-only d. Require both measures to exceed +0.10 for A, fall below −0.10 for B, and stay within ±0.05 for balanced in **each** block. Apply the two-path requirement. Count screen and specificity passes separately and jointly. These are diagnostic tolerances only. Reversing cue and outcome assignments addresses recency. It cannot establish general learning or transfer.

## Acceptance

Reproduce cell 11's original positive contrast and verify absence of the outcome path and zero corrected interaction. Require engineered cue learner success and failure of constant and gain-switch fixtures on specificity. Reconstruct all measurements and connectivity independently. Reject malformed, over-budget, or incomplete runs. If any invariant fails, preserve the failed diagnostic and investigate before any pilot.

The per-network path prefix costs 264 ticks plus four eight-tick pretests. Seven timing histories and twelve cue histories cost 880 training plus 32 probe ticks each. Total 17,624 ticks per network. For n nodes and k incoming edges per node, charge n(k + 2) + 2 units per tick. The full grid requires 43,425,536 units under a 44,000,000 cap. Stop after this grid and its audit.
