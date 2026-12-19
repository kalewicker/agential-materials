# Agential Materials

[Research plan v1.1](docs/levin_inspired_research_program_v1.1.md) asks whether accumulated abilities make the next heritable solution easier to acquire. The project currently tests this question in a small routing model.

[E2B-030](reports/e2b-030.md) found that neither modeled expansion of the task panel met the precision target at fixed work. Confirmation of the fading trace is paused. See the [E2B-029 acquisition pilot](reports/e2b-029.md) and [progress review through E2B-028](reports/progress-through-e2b-028.md) for the underlying experiments.

[E7-001](reports/e7-001.md) checks experience dependence using hand-built recurrent and plastic controllers. Both produced identical actions at matched update gains.

[E7-002](reports/e7-002.md) tests interference in shared memory. Correcting a prediction improved reversal accuracy while reducing retention of an unchanged association.

[E7-003](reports/e7-003.md) found that partial correction preserved more unchanged answers but failed the safeguard for retaining the newly reversed answer after further learning.

[E7-004](reports/e7-004.md) traced the extra reversal losses under partial correction primarily to weaker starting margins.

[E7-005](reports/e7-005.md) moved five overlaps between cues while keeping their strength fixed. The clustered layout missed the registered improvement threshold.

[E7-006](reports/e7-006.md) tested 4 to 16 associations in eight dimensions. Continuous recall grew beyond eight, but every primary interval missed the earlier-answer retention requirement.

[E7-007](reports/e7-007.md) protected the most similar prior cue during each write. Losses on other associations outweighed that protection in both orders of both cue sets.

[E7-008](reports/e7-008.md) isolated the cost of rescaling a redirected update. Keeping the original step length reduced immediate forgetting but introduced errors on incoming answers.

[E7-009](reports/e7-009.md) found that fixed-length protection improved continuous recall on all four streams but missed the registered gain and retention requirements.

[E7-010](reports/e7-010.md) computed the exact offline ceiling for both E7-009 cue sets. Additional online errors exceeded unavoidable readout errors in all four directional streams.

[E7-011](reports/e7-011.md) improved continuous recall by 0.13–0.32 answers over D. Prediction preservation also blocked recoveries and missed every interval survival gate.

[E7-012](reports/e7-012.md) found 58.9–63.1% of margin-control first losses unavoidable along the current correction segment on frozen D states.

[E7-013](reports/e7-013.md) passed the frozen-state comparison. Adaptive direction selection removed 55–62% of closest-cue first losses. Longitudinal performance remains open.

[E7-014](reports/e7-014.md) found that adaptive direction selection improved continuous and final recall on its own trajectories. All eight interval survival checks failed.

## Run the fixtures

Use CMake 3.24 or later, a C++20 compiler and Python 3.9 or later. Run from this directory.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
python3 fixtures.py runs/my-first-check
```

Each invocation of the Python runner requires a fresh output directory. It reads [the fixture settings](configs/fixtures.json) and records the binary hash, seed, budget, results and a Markdown report. For JSON on stdout use `./build/am_run fixtures 101 20000`. Exit 1 indicates a failed fixture expectation. Exit 2 indicates invalid arguments or a budget failure. An incomplete set emits no scores.

## What the checks establish

- The four-node network passes the pairing screen. Switching which cue predicts the outcome reveals that the change in sensitivity is nonspecific. Only the engineered positive control passes the cue assignment check.
- The fixed setup charges 264 shared ticks plus six histories of 880 ticks with 24 probe ticks each. Each of three discrimination fixtures adds 280 shared ticks plus three histories of 880 ticks with 16 probe ticks each. The total is 14,592. This count measures simulated steps only.
- The C++ tests exercise PCG32 vectors, balanced assignment across 256 seeds, isolated clones, hard limits, inversion accounting, recovery contrasts and direct ancestry with two follow-up intervals. The Python reference checks all six stimulus histories independently and verifies repeatability and rejection of incomplete sets.

## Reproduce the P04 smoke test

```sh
python3 smoke.py runs/reproduction --stop-after 11
python3 smoke.py runs/reproduction --resume
python3 tests/replay.py --audit runs/reproduction/trials.jsonl
```

Omit the stop option and the resume command for an uninterrupted run. A versioned checkpoint is atomically replaced after each complete network. It binds the configuration and executable and runner hashes to the ordered trace prefix and work ledger. The next network is generated from its own seed. There is no within-network restart. The replay test compares restarted and uninterrupted evidence byte for byte on the same build.

The grid crosses four sizes, two indegrees and four gains. SHA-256 of `e04a/SEED/CELL` determines ordering and network seeds. PCG32 samples distinct incoming nodes per target and uniform signed weights scaled by gain over square root of indegree. Ports 0 and 1 receive the two inputs and the last node is read out. The pretest precedes six complete histories in the order paired, separated, backward, cue only, outcome only and sham. Each history records normal cue, weak cue and outcome probes. Each trace starts with the baseline and contains eight output samples. One unit per edge multiply-add, port addition, tanh and node update is a provisional accounting convention. Host orchestration and audit overhead are excluded.

[Seed 101 smoke and audit](reports/e04a-smoke-001.md) identified a timing confound in the only network above the screening threshold. P01–P06 have engineering controls, including an eight-node Boolean adapter. The smoke measures P04 only. No evolutionary optimizer or scientific confirmation has been run.

## Matched timing and cue assignment

[Diagnostic 002](docs/p04-matched-002.md) replays the same networks with early and late cue-only controls, blank clones and two counterbalanced blocks. [The audit](reports/e04a-matched-002.md) found that cue timing explained the only original hit. No network passed either revised diagnostic.

After reproducing the original smoke above, run the following from this directory.

```sh
python3 smoke.py runs/matched --config configs/matched.json
python3 tests/paired.py --audit runs/matched runs/reproduction/trials.jsonl
```

The audit requires the exact archived smoke digest. Platform-dependent floating-point differences may prevent exact reproduction. The runner saves the raw probe traces, summary scores, work totals, versioned checkpoint and report locally. In each matched row the seven timing histories extend the original six with early cue only. Probe order is CS, weak CS, US and blank. Pretests and assignment blocks replace weak CS with the opposite cue. Each assignment block stores A-predictive, B-predictive and balanced histories with their outcome-removed counterparts.

The separate E4 prevalence study remains deferred.

## E2B · first paired evolutionary pilot

[Protocol](docs/e2b-001.md) · [Decision and diagnosis](reports/e2b-001.md) · [Branch scores](reports/e2b-001-branches.csv)

The engineered junction pilot compared reactive feedback with an additional paid slow state at equal modeled work. All 96 forks completed. The feasibility rule stopped advancement because too few early founders jointly failed delayed routing. The result leaves H3 unresolved. The junction is a reduced local test of routing and feedback. No tissue growth simulation is included.

For exact engineering reproduction of the fixed seed blocks, use the Release build above and a fresh output directory. The two commands generate local population records and independently score them. Reproduction provides no additional independent evidence.

```sh
mkdir -p runs
./build/am_e2b runs/e2b-reproduction pilot
python3 e2b_audit.py runs/e2b-reproduction
cmp reports/e2b-001-branches.csv runs/e2b-reproduction/branches.csv
```

## E2B-002 · delayed context

[Protocol](docs/e2b-002.md) · [Audited result](reports/e2b-002.md) · [Branches](reports/e2b-002-branches.csv) · [Winning lineages](reports/e2b-002-lineages.csv)

The second pilot passed its feasibility checks. The later pulse made cue memory alone insufficient. Only two search branches acquired and retained the contextual rule. Both came from the same seed block and used gate feedback. Evidence for a slow-state search advantage remains inconclusive.

To reproduce the fixed pilot with the Release build, use a new output directory. Replaying these blocks adds no independent evidence.

```sh
mkdir -p runs
./build/am_e2b runs/e2b-002-reproduction pilot-002
python3 e2b_audit.py runs/e2b-002-reproduction --002
python3 e2b_lineages.py runs/e2b-002-reproduction
cmp reports/e2b-002-branches.csv runs/e2b-002-reproduction/branches.csv
cmp reports/e2b-002-lineages.csv runs/e2b-002-reproduction/lineages.csv
```

The additional controls file uses the probe key (seed, arm, stream, generation), followed by four counts for keep-left, keep-right, flip-left and flip-right, indexed by the original cue. The next three scores remove the cue, pulse and trace respectively. Search entry rows also record simple delayed routing. The frozen-winner diagnostic follows below.

## E2B-003 · frozen generalization

[Protocol](docs/e2b-003.md) · [Report and timing mechanisms](reports/e2b-003.md) · [48 winners](reports/e2b-003-slots.csv) · [Six blocks](reports/e2b-003-blocks.csv)

The ten training-perfect controllers all remained perfect on new backgrounds at familiar durations. With unseen durations their mean accuracy fell to 66.875%. The assay reuses the published E2B-002 winners without training or selection. It covers every binary background prefix through the last scored tick.

From the project root after building, choose a fresh directory.

```sh
python3 e2b_generalization.py runs/generalization-reproduction
cmp reports/e2b-003-slots.csv runs/generalization-reproduction/slots.csv
cmp reports/e2b-003-blocks.csv runs/generalization-reproduction/blocks.csv
```

The local report contains the generated tables. The published report adds interpretation. CSV accuracies and differences use fractions. F means a training marginal, U an unseen duration, N a new background and S the silenced input. The first letter indicates duration. The replacement columns are accuracies after changing only one training factor. Flip rates count individual outcome changes. Per-slot invariance columns are binary flags over the full binary grid. Block columns average eight assigned winners per seed.

Each local slot file follows the order in the published E2B-002 lineage table. Its first line contains the training and two original test counts. Each remaining probe line lists duration, condition index and a bit string ordered by increasing binary tape ID with silence appended. Condition bits represent positive cue, initial right-facing gate and, for X only, a switch pulse. The last line gives the episode count and modeled work. E2B-004 separates cue length from the time remaining before the switch.

## E2B-004 · cue length and waiting time

[Protocol](docs/e2b-004.md) · [Report](reports/e2b-004.md) · [Groups](reports/e2b-004-groups.csv) · [Winners](reports/e2b-004-slots.csv) · [Timing grid](reports/e2b-004-cells.csv)

For the ten training-perfect slots, the wait after cue offset accounted for 25.47 points of the 33.125-point old-clock accuracy loss. Only two of 48 slots reached 80% at every timing. Reproduce after building in Release mode with a fresh destination.

```sh
python3 e2b_timing.py runs/timing-reproduction
for name in groups slots cells; do
  cmp reports/e2b-004-$name.csv runs/timing-reproduction/$name.csv || exit 1
done
```

The local directory includes a hash manifest and 48 raw files. Each line gives length, wait, physical condition index and prefix count followed by five counts each for intact, inverted gate and cleared trace. The counts follow the timing grid CSV column order.

## E2B-005 · fixed versus crossed training schedules

[Protocol](docs/e2b-005.md) · [Report](reports/e2b-005.md) · [Paired summaries](reports/e2b-005-groups.csv) · [Endpoints](reports/e2b-005-slots.csv) · [Grids](reports/e2b-005-cells.csv)

Both schedules produced 3 robust winners in 48 assigned slots. All 12 block differences were zero. The pilot stopped for diagnosis. For an engineering reproduction after building and testing, use a fresh directory.

```sh
python3 e2b_schedules.py runs/schedule-reproduction
for name in groups slots cells; do
  cmp reports/e2b-005-$name.csv runs/schedule-reproduction/$name.csv || exit 1
done
```

The raw birth columns are seed, arm (0 B or 1 C), branch, generation, population index, parent index, packed genotype and training hits. Branch 0 is R0. Branches 10/11 cover X and 12/13 cover O, fixed then crossed. Grid columns encode length L and wait W. Summary rates are fractions and pass columns are counts.

## E2B-006 · discovery and selection census

[Protocol](docs/e2b-006.md) · [Report](reports/e2b-006.md) · [Groups](reports/e2b-006-groups.csv) · [Forks](reports/e2b-006-forks.csv) · [Robust candidates](reports/e2b-006-robust.csv)

None of the 90 failed E2B-005 searches generated a robust candidate. All six searches that generated one selected a robust winner. The census reads the original birth archive and verifies its hash. For a fresh checkout, first reproduce E2B-005 as above. With the original local archive, omit the `--births` argument.

```sh
python3 e2b_census.py runs/census-reproduction --births runs/schedule-reproduction/births.txt
for name in groups forks robust; do
  cmp reports/e2b-006-$name.csv runs/census-reproduction/$name.csv || exit 1
done
```

Each robust CSV row is one packed genotype in one fork. Copies include all recorded appearances. First and last are generation numbers. Final and winner are indicators. Floor is the lowest held-out cell accuracy. Fork counts refer to distinct genotypes except for the records column. Blank generation or score entries indicate no qualifying candidate.

## E2B-007 · one-call mutation accessibility

[Protocol](docs/e2b-007.md) · [Report](reports/e2b-007.md) · [Parents](reports/e2b-007-parents.csv) · [Groups](reports/e2b-007-groups.csv) · [Robust outcomes](reports/e2b-007-robust.csv)

No founder or failing winner had a robust one-call neighbor. Among the six passing winners, an average of 69.33% of genotype-changing mutations preserved robustness. Build and test as above. For a fresh checkout first reproduce E2B-005. With the original local archive, omit the births argument.

```sh
python3 e2b_neighbors.py runs/neighbors-reproduction --births runs/schedule-reproduction/births.txt
for name in parents groups robust; do
  cmp reports/e2b-007-$name.csv runs/neighbors-reproduction/$name.csv || exit 1
done
```

In the CSVs, units give mutation probability numerators out of 4,096 per parent. Rank and edit counts describe robust outcomes only. Group counts and units sum across the indicated assignments. Probability and given_change are means over parents, the latter conditional on a genotype change. Draws and observed_robust count nonelite mutation calls from the exact parent in the original search and their passing offspring. Founder and winner rows can refer to the same draws.

## E2B-008 · ancestry of first robust offspring

[Protocol](docs/e2b-008.md) · [Report](reports/e2b-008.md) · [Path summaries](reports/e2b-008-paths.csv) · [Generation records](reports/e2b-008-steps.csv)

Three of six primary paths first gained access to robust offspring through a fitness-neutral edit. The other three improved. The six searches represent four distinct genotype sequences. Build and test as above. On a fresh checkout reproduce E2B-005 first. With the original local archive omit the births argument.

```sh
python3 e2b_paths.py runs/paths-reproduction --births runs/schedule-reproduction/births.txt
for name in paths steps; do
  cmp reports/e2b-008-$name.csv runs/paths-reproduction/$name.csv || exit 1
done
```

Primary and alternate paths end at the earliest robust generation, with the lowest index designated primary. Failed paths end at the paired schedule's final training winner. Sequence IDs group identical genotype histories including copies. Units are robust mutation draws out of 4,096. The leader is the lowest index with maximum training hits. Rank counts strictly better scores plus one. First-access fields exclude the successful terminal birth. Blank entries mean unavailable or inapplicable.

## E2B-009 · inheritance of neutral changes

[Protocol](docs/e2b-009.md) · [Report](reports/e2b-009.md) · [Groups and blocks](reports/e2b-009-groups.csv) · [Search outcomes](reports/e2b-009-slots.csv)

Standard inheritance produced robust offspring in 42/192 searches versus 14/192 when changed offspring tying their parents were replaced by parent copies. Eight blocks favored standard inheritance and 16 tied. The pilot met its criterion for a separate replication. For deterministic engineering replay after building and testing, use a fresh directory.

```sh
python3 e2b_inheritance.py runs/inheritance-reproduction
for name in slots groups; do
  cmp reports/e2b-009-$name.csv runs/inheritance-reproduction/$name.csv || exit 1
done
```

The local birth log uses the E2B-005 columns with the proposed code and its training hits. Challenge rows append the restriction flag and retained code. R0 rows keep the original eight fields. Discovery counts nonelite proposals before replacement. First gives the first successful generation or is blank. Diversity averages the number of distinct retained genotypes after initialization. Group deltas are standard minus restricted discovery fractions. Hits, distinct and diversity are group means. Other rule-specific group columns are counts.

## E2B-010 · fresh-block replication

[Protocol](docs/e2b-010.md) · [Report](reports/e2b-010.md) · [Groups and blocks](reports/e2b-010-groups.csv) · [Search outcomes](reports/e2b-010-slots.csv)

Standard inheritance produced robust offspring in 21/192 searches versus 12/192 under restriction. The direction replicated across fresh blocks, with a smaller advantage of 4.69 percentage points. Five blocks favored standard inheritance and 19 tied. Reproduce using the same build and CSV definitions as E2B-009, with a fresh output directory.

```sh
python3 e2b_inheritance.py runs/replication-reproduction --replication
for name in slots groups; do
  cmp reports/e2b-010-$name.csv runs/replication-reproduction/$name.csv || exit 1
done
```

The replication flag selects seeds 3001–3024. The local audit manifest records the exact sign-test tail and the range of effects when omitting one block at a time as fractions.

## E2B-011 · neutral changes at fixed diversity

[Protocol](docs/e2b-011.md) · [Report](reports/e2b-011.md) · [Groups](reports/e2b-011-groups.csv) · [Blocks](reports/e2b-011-blocks.csv) · [Pairs](reports/e2b-011-pairs.csv) · [Ledger](reports/e2b-011-ledger.csv)

At equal starting diversity the mean one-call probability rose by 0.0992 percentage points among changes from failing parents. Eight offspring passed directly. Among the 11,653 pairs where both still failed, the result was inconclusive. Reproduce after building and testing, using a fresh directory.

```sh
python3 e2b_neutral.py runs/neutral-reproduction
for name in groups blocks pairs ledger; do
  cmp reports/e2b-011-$name.csv runs/neutral-reproduction/$name.csv || exit 1
done
```

The ledger gives eligible and sampled counts per search. In the pairs file, each member's units are robust draws out of 4,096. Delta is offspring minus parent. Changed delta excludes unchanged copies and uses a denominator of 3,200. Group probabilities are fractions averaged equally across nonempty seed blocks. Blank block probabilities indicate an empty stratum. Each sampled event keeps its original generation and population indices.

## E2B-012 · delayed discovery

[Protocol](docs/e2b-012.md) · [Report](reports/e2b-012.md) · [Pairs](reports/e2b-012-pairs.csv) · [Groups](reports/e2b-012-groups.csv) · [Blocks](reports/e2b-012-blocks.csv) · [Screen](reports/e2b-012-screen.csv) · [Assignments](reports/e2b-012-assignments.csv)

Among 722 matched pairs with zero initial one-step access, 31 offspring starts and 29 parent starts discovered robust descendants within 12 rounds. The block-weighted difference was +0.26 percentage points and fell to zero on removing one block. Reproduce after building and testing using a fresh directory.

```sh
python3 e2b_delayed.py runs/delayed-reproduction
for name in screen assignments pairs groups blocks; do
  cmp reports/e2b-012-$name.csv runs/delayed-reproduction/$name.csv || exit 1
done
```

Join the screen and pair files on sample_hash. The first column for each side ending in _first is its first successful reproduction round, blank if none. Discovery includes nonelite proposals before selection. Group rates give each contributing block equal weight. Raw follow-up logs use the E2B-005 columns in starts.csv order, parent then offspring, 832 records per side.

## E2B-013 · repeatability across optimizer streams

[Protocol](docs/e2b-013.md) · [Report](reports/e2b-013.md) · [Panel](reports/e2b-013-panel.csv) · [Results](reports/e2b-013-results.csv) · [Streams](reports/e2b-013-streams.csv)

Four of six selected E2B-012 differences repeated in the original direction across 128 fresh streams each. Three favored the offspring and one favored the parent. The comparison uses six matched controls and does not estimate the frequency of neutral benefits in unselected pairs.

```sh
python3 e2b_repeatability.py runs/repeatability-reproduction
for name in panel results streams; do
  cmp reports/e2b-013-$name.csv runs/repeatability-reproduction/$name.csv || exit 1
done
```

Build and test first and use a fresh directory. The published E2B-012 CSVs supply the panel. Prediction +1 favors the offspring and −1 favors the parent. Zero denotes an agreeing control. Delta gives the offspring minus parent discovery fraction. Support and against count discordant streams relative to the prediction. Controls have no p-values. Join on sample_hash and stream for individual searches.

## E2B-014 · inactive pulse weight and later discovery

[Protocol](docs/e2b-014.md) · [Report](reports/e2b-014.md) · [Groups](reports/e2b-014-groups.csv) · [Contrasts](reports/e2b-014-contrasts.csv) · [Streams](reports/e2b-014-streams.csv) · [Timing](reports/e2b-014-divergence.csv)

In one selected founder, ordinary searches discovered robust controllers in 93, 57 and 17 of 256 matched streams for starting weights −3, −2 and −1. Re-enabling inherited expression only for offline scoring after blocked evolution yielded 41, 19 and 6 discoveries. Build and test first, then reproduce with a fresh directory.

```sh
python3 e2b_activation.py runs/activation-reproduction
for name in groups contrasts streams divergence; do
  cmp reports/e2b-014-$name.csv runs/activation-reproduction/$name.csv || exit 1
done
```

Mask and nonzero columns describe the inherited connection, including when expression is blocked. Clamp split marks the first training score difference between ordinary and blocked runs at the same weight. Restored rows rescore archived blocked proposals without reranking. Training hits always refer to the actual search. Round 0 is initialization. Missing events are blank. Contrast deltas are left minus right fractions.

## E2B-015 · portability across founders

[Protocol](docs/e2b-015.md) · [Report](reports/e2b-015.md) · [Panel](reports/e2b-015-panel.csv) · [Founders](reports/e2b-015-founders.csv) · [Contrasts](reports/e2b-015-groups.csv) · [Streams](reports/e2b-015-streams.csv) · [Timing](reports/e2b-015-divergence.csv)

Among 32 eligible R0 founders, eight favored the disabled pulse weight −3 over −1 and 24 tied with no discoveries. The mean difference was +4.30 percentage points. Only one founder strictly ordered all three weights. Build and test first, then run from the repository root with a fresh destination.

```sh
python3 e2b_portability.py runs/portability-reproduction
for name in panel founders groups streams divergence; do
  cmp reports/e2b-015-$name.csv runs/portability-reproduction/$name.csv || exit 1
done
```

Seed identifies the founder, while the challenge bank remains fixed at 3212. In the founder table numeral suffixes 3, 2 and 1 represent weights −3, −2 and −1. Units count successful initial mutation draws out of 4,096. Discovery and winner columns count streams out of 16. Group deltas are left minus right fractions. Only the primary contrast has a registered sign test.

## E2B-016 · scoring versus search history

[Protocol](docs/e2b-016.md) · [Report](reports/e2b-016.md) · [Grid](reports/e2b-016-matrix.csv) · [Contrasts](reports/e2b-016-effects.csv) · [Pairs](reports/e2b-016-paired.csv) · [Founders](reports/e2b-016-founders.csv) · [Streams](reports/e2b-016-streams.csv)

Holding the E2B-015 archives fixed, the −3 versus −1 diagonal gap was 5.27 percentage points. Changing the scoring weight contributed 4.49 points and changing the search history contributed 0.78. After reproducing E2B-015 above, run the following from the repository root.

```sh
python3 e2b_rescore.py runs/rescore-reproduction --source runs/portability-reproduction
for name in matrix founders effects paired streams; do
  cmp reports/e2b-016-$name.csv runs/rescore-reproduction/$name.csv || exit 1
done
```

History is the starting weight. Weight is the scoring override, with inherited indicating no override and any counting the union across legal overrides. Restored means expression was blocked during search and the clamp removed for evaluation. Paired left and right are −3 and −1 on the named axis. Deltas and founder contrasts are fractions. First-round and index fields are blank for misses.

## E2B-017 · fixed training weights

[Protocol](docs/e2b-017.md) · [Report](reports/e2b-017.md) · [Contrasts](reports/e2b-017-groups.csv) · [Founders](reports/e2b-017-founders.csv) · [Streams](reports/e2b-017-streams.csv)

After building and testing, reproduce the fixed-weight searches from the published E2B-015 panel in a fresh directory.

```sh
python3 e2b_pinned.py runs/pinned-reproduction
for name in groups founders streams; do
  cmp reports/e2b-017-$name.csv runs/pinned-reproduction/$name.csv || exit 1
done
```

Training identifies the pinned pulse weight. Restored rows use blocked training. All discoveries and winner passes use the common −3 score with the inherited mask. Winner codes and hits describe training. Split columns give the first round of training score or parent disagreement within the pair. Blank event fields mean no event. Deltas are fractions for −3 minus −1. Only ordinary discovery has a registered sign test.

## E2B-018 · final presence and ranking

[Protocol](docs/e2b-018.md) · [Report](reports/e2b-018.md) · [Groups](reports/e2b-018-groups.csv) · [Paired states](reports/e2b-018-pairs.csv) · [Founders](reports/e2b-018-founders.csv) · [Streams](reports/e2b-018-streams.csv)

After reproducing E2B-017, use its raw archives and a fresh destination.

```sh
python3 e2b_retention.py runs/retention-reproduction --source runs/pinned-reproduction
for name in groups founders pairs streams; do
  cmp reports/e2b-018-$name.csv runs/retention-reproduction/$name.csv || exit 1
done
```

Score is the pulse weight used at evaluation. Final includes elites. Best index identifies the highest-ranked passing final member under the original training order. Hits always describe training. Last round refers to nonelite proposals. An absent archive had a discovery and no final pass. Deficit and tie together count all outranked archives. Blank fields indicate missing events.

## E2B-019 · ancestry of passing proposals

[Protocol](docs/e2b-019.md) · [Report](reports/e2b-019.md) · [Groups](reports/e2b-019-groups.csv) · [Founders](reports/e2b-019-founders.csv) · [Pairs](reports/e2b-019-pairs.csv) · [Streams](reports/e2b-019-streams.csv) · [Passing births](reports/e2b-019-roots.csv)

After reproducing E2B-017 and E2B-018 above, run from the repository root with a fresh destination.

```sh
python3 e2b_lineage.py runs/lineage-reproduction --source runs/pinned-reproduction --scores runs/retention-reproduction
for name in groups founders pairs streams roots; do
  cmp reports/e2b-019-$name.csv runs/lineage-reproduction/$name.csv || exit 1
done
```

Each root is a passing nonelite birth identified by round and population index. Descendants include elite copies and the root at birth. Stream counts use the union across roots. In the roots table first_gap is the first round without a passing descendant, extinction the first without any descendant and recovery the first later pass in that lineage. In the streams table first_empty and sustained_empty refer to the entire population. Childless applies only to absent archives and means no passing root produced a direct child. Blank fields indicate inapplicable or unobserved events through round 12.

## E2B-020 · tournament exposure and elite decisions

[Protocol](docs/e2b-020.md) · [Report](reports/e2b-020.md) · [Groups](reports/e2b-020-groups.csv) · [Streams](reports/e2b-020-streams.csv) · [Extinctions](reports/e2b-020-terminal.csv) · [Transitions](reports/e2b-020-transitions.csv) · [Pairs](reports/e2b-020-pairs.csv)

Use the published E2B-019 tables and the birth logs from the E2B-017 reproduction.

```sh
python3 e2b_selection.py runs/selection-reproduction --source runs/pinned-reproduction
for name in groups streams transitions terminal pairs; do
  cmp reports/e2b-020-$name.csv runs/selection-reproduction/$name.csv || exit 1
done
```

Score identifies the evaluation weight. Group counts describe first reproduction per passing birth unless prefixed terminal, which counts whole archives. Transitions include all descendants of each root. Elite counts copies and exclusion compares the best member with the second elite when no copy was made. Exposed counts tournaments sampling at least one member. Child round identifies the new generation. In pairs, split compares the first differing parent slot with the first discovery slot. Shared birth requires matching round, index, parent index and genome. Blank fields indicate missing or inapplicable events.

## E2B-021 · random versus index tie-breaking

[Protocol](docs/e2b-021.md) · [Report](reports/e2b-021.md) · [Contrasts](reports/e2b-021-groups.csv) · [Founders](reports/e2b-021-founders.csv) · [State pairs](reports/e2b-021-pairs.csv) · [Streams](reports/e2b-021-streams.csv)

Build and test first, then run with a fresh destination. This experiment uses the published E2B-015 founder panel.

```sh
python3 e2b_ties.py runs/ties-reproduction
for name in groups founders pairs streams; do
  cmp reports/e2b-021-$name.csv runs/ties-reproduction/$name.csv || exit 1
done
```

The ties mode of am_activation expects stream, blocked flag, founder code and shuffled flag per line. Priority is shuffled once per parent generation using a separate random generator. Evaluation fixes the pulse weight at −3 after training at −1. Restored means expression was blocked during training. Present means at least one passing final member. Extinct means no descendant of a passing birth remained. Loss means descendants remained but none passed. Gains and losses compare final passage on paired streams. Deltas are randomized minus index fractions. Only ordinary final presence has a registered sign test.

## E2B-022 · reproduction and exploration

[Protocol](docs/e2b-022.md) · [Report](reports/e2b-022.md) · [All rounds](reports/e2b-022-rounds.csv) · [Founders](reports/e2b-022-founders.csv) · [Streams](reports/e2b-022-streams.csv)

After reproducing E2B-021 above, run the census in a fresh directory.

```sh
python3 e2b_exploration.py runs/exploration-reproduction --source runs/ties-reproduction
for name in rounds founders streams; do
  cmp reports/e2b-022-$name.csv runs/exploration-reproduction/$name.csv || exit 1
done
```

The rounds table gives paired contrasts for each generation. Founders and streams show round 12. Cumulative counts include all earlier nonelite proposals in the same archive. Restored denotes blocked training with the block removed at the common −3 readout. Early and elite give parent shares from indices 0–15 and 0–1. Concentration sums squared parent shares. Depth counts mutation calls along ancestry. Deltas are random minus index. Gains, losses and ties refer to streams, while positive, negative and tied refer to founders.

## E2B-023 · elite and tournament tie rules

[Protocol](docs/e2b-023.md) · [Report](reports/e2b-023.md) · [Cell means](reports/e2b-023-groups.csv) · [Contrasts](reports/e2b-023-effects.csv) · [Founders](reports/e2b-023-founders.csv) · [Streams](reports/e2b-023-streams.csv)

Build and test first. The four search batches use disjoint streams and are merged in assignment order. Run from the project root with a fresh destination.

```sh
python3 e2b_factorial.py runs/factorial-reproduction
for name in groups effects founders streams; do
  cmp reports/e2b-023-$name.csv runs/factorial-reproduction/$name.csv || exit 1
done
```

Rule codes give elite then tournament priorities. I uses the lower index and R uses a shuffled order shared by all randomized decisions in a round. Restored denotes blocked training. Behaviors count distinct gate trajectories through round 12, depth counts mean ancestral mutation calls for final nonelite children, and discovery and final means are fractions. Single difference is RI minus IR. The suffix on a simple effect identifies the other rule held fixed. Only the blocked behavioral single difference has a registered sign test.

## E2B-024 · timing of elite copies

[Protocol](docs/e2b-024.md) · [Report](reports/e2b-024.md) · [Means](reports/e2b-024-groups.csv) · [Prefix lengths](reports/e2b-024-prefixes.csv) · [Contrasts](reports/e2b-024-effects.csv) · [Founders](reports/e2b-024-founders.csv) · [Streams](reports/e2b-024-streams.csv)

After reproducing E2B-023, run the census in a fresh directory.

```sh
python3 e2b_copying.py runs/copying-reproduction --source runs/factorial-reproduction
for name in groups prefixes effects founders streams; do
  cmp reports/e2b-024-$name.csv runs/copying-reproduction/$name.csv || exit 1
done
```

Rule codes use elite then tournament order, I for index and R for random. Restored denotes blocked training. Initial counts uninterrupted elite copies before the first mutation call. Later copies are split into before_change (after a call but before any genotype change), reverted (back at founder code) and other (different code). Changes counts calls changing genotype. Long rounds counts initial copies on paths with at least six initial copies, averaged over all paths. Combined contrasts are RR minus II, single differences RI minus IR. Gains and losses count streams with positive or negative contrasts. Positive and negative count founders.

## E2B-025 · inheritance under shuffled challenge ties

[Protocol](docs/e2b-025.md) · [Report](reports/e2b-025.md) · [Effects](reports/e2b-025-effects.csv) · [Blocks](reports/e2b-025-blocks.csv) · [Groups](reports/e2b-025-groups.csv) · [Searches](reports/e2b-025-slots.csv)

Build and test first. Four batches of 12 fresh seed blocks run in parallel. Use a new output directory and check the raw results before comparing the published summaries.

```sh
python3 e2b_inheritance_ties.py runs/inheritance-ties-reproduction
python3 e2b_recount_025.py runs/inheritance-ties-reproduction
for name in effects blocks groups slots; do
  cmp reports/e2b-025-$name.csv runs/inheritance-ties-reproduction/$name.csv || exit 1
done
```

Policy identifies the challenge tie order. Both policies share the original index-ranked R0 founder per arm. Discovery includes nonelite proposals before replacement. Retained passage counts any passing inherited member after initialization. Effects are standard minus restricted fractions. Interaction is the shuffled effect minus the index effect. Only the shuffled inheritance contrast has a registered sign test.

## E2B-026 · prior selection and later acquisition

[Protocol](docs/e2b-026.md) · [Report](reports/e2b-026.md) · [Decision](reports/e2b-026-decision.csv) · [Groups](reports/e2b-026-groups.csv) · [Founders](reports/e2b-026-founders.csv) · [Challenges](reports/e2b-026-slots.csv)

After building and testing, run in a fresh directory. The four batches use disjoint sets of 12 seeds each.

```sh
python3 e2b_prior_selection.py runs/prior-selection-reproduction
python3 e2b_recount_026.py runs/prior-selection-reproduction
for name in decision groups founders slots; do
  cmp reports/e2b-026-$name.csv runs/prior-selection-reproduction/$name.csv || exit 1
done
```

Selected and flat differ only in whether R0 training hits influence selection, including the choice of founder. R0 hits are out of eight. Probe scores are out of 32. Entry and final minima are worst-cell success fractions. Gained and lost track transitions between the founder and final training winner. Shared final counts are restricted to paired cases where both founders failed. The primary delta is selected minus flat final passage across all assigned challenges.

## E2B-027 · reproduction versus founder choice

[Protocol](docs/e2b-027.md) · [Report](reports/e2b-027.md) · [Groups](reports/e2b-027-groups.csv) · [Contrasts](reports/e2b-027-effects.csv) · [Pairs](reports/e2b-027-pairs.csv) · [Blocks](reports/e2b-027-blocks.csv) · [Founders](reports/e2b-027-founders.csv) · [Challenges](reports/e2b-027-slots.csv)

After building and testing, run from the project root with a fresh destination. Each R0 population supplies both founder choices. The four parallel batches use independent seed ranges.

```sh
python3 e2b_founder_choice.py runs/founder-choice-reproduction
python3 e2b_recount_027.py runs/founder-choice-reproduction
for name in groups effects pairs blocks founders slots; do
  cmp reports/e2b-027-$name.csv runs/founder-choice-reproduction/$name.csv || exit 1
done
```

The first letter controls selection during R0 reproduction and the second controls selection of the founder. S uses actual hits and F uses only shuffled priority. Same-slot and same-founder counts compare the two choices within a population. Probe scores are out of 32. Pair outcomes use final winner passage. Shared counts cover only pairs where both founders failed at entry. Contrasts are left minus right fractions. Only SS minus FS has a registered sign test.

## E2B-028 · additional evolution after an initial solution

[Protocol](docs/e2b-028.md) · [Report](reports/e2b-028.md) · [Screen](reports/e2b-028-screen.csv) · [Decision](reports/e2b-028-decision.csv) · [Groups](reports/e2b-028-groups.csv) · [Founders](reports/e2b-028-founders.csv) · [Challenges](reports/e2b-028-slots.csv)

Build and test first. Use a fresh destination. The runner freezes the eligibility ledger before launching any histories.

```sh
python3 e2b_ceiling.py runs/ceiling-reproduction
python3 e2b_recount_028.py runs/ceiling-reproduction
for name in screen decision groups founders slots; do
  cmp reports/e2b-028-$name.csv runs/ceiling-reproduction/$name.csv || exit 1
done
```

Initial and late refer to the shuffled training winners at the first and last R0 generations. Source slot identifies the generation-one ancestor. Perfect counts starting members scoring 8/8. Probe scores are out of 32. Gained requires an entry failure and a genetically changed final winner that passes. The paired counts and primary delta compare gains, late minus initial. Shared final counts cover pairs where both founders failed at entry.

## E2B-029 · acquisition and retention across two routing rules

[Protocol](docs/e2b-029.md) · [Report](reports/e2b-029.md) · [Decision](reports/e2b-029-decision.csv) · [Contrasts](reports/e2b-029-contrasts.csv) · [Blocks](reports/e2b-029-blocks.csv) · [Groups](reports/e2b-029-groups.csv) · [Forks](reports/e2b-029-slots.csv) · [Ancestry](reports/e2b-029-checkpoints.csv)

Check the published outcome without a build using `python3 e2b_recount_029.py reports`. For a deterministic reproduction, build and test first and use a fresh directory.

```sh
python3 e2b_acquisition.py runs/acquisition-reproduction
python3 e2b_recount_029.py runs/acquisition-reproduction
for name in slots checkpoints groups blocks contrasts decision; do
  cmp reports/e2b-029-$name.csv runs/acquisition-reproduction/$name.csv || exit 1
done
```

V avoids the signed blockage and P follows pulse parity. Both require a correct first delivery from memory. Forks with frozen = 1 suppress mutation. Each checkpoint row refers to the final training winner's direct ancestry. Generation one holds copies of the entry founder. Cells 0–5 cross cue lengths 1, 4, 5 with blank waits 0, 3 in length-major order. Each cell scores 32 whole episodes. The clamp suppresses the trace at evaluation only.

## E2B-030 · task diversity and precision at fixed work

[Protocol](docs/e2b-030.md) · [Report](reports/e2b-030.md) · [Paired outcomes](reports/e2b-030-pairs.csv) · [Variance and covariance](reports/e2b-030-moments.csv) · [Panel projections](reports/e2b-030-panels.csv) · [Decision](reports/e2b-030-decision.csv)

This retrospective analysis uses the published E2B-029 records. It requires Python only. Run the independent check directly with `python3 e2b_recount_030.py reports` or reproduce the tables in a fresh directory.

```sh
python3 e2b_precision.py runs/precision-reproduction
python3 e2b_recount_030.py runs/precision-reproduction
for name in pairs moments panels decision; do
  cmp reports/e2b-030-$name.csv runs/precision-reproduction/$name.csv || exit 1
done
```

Each pair contains the late C minus B retained outcome on V and P for one seed. Both projections retain that pair. Shared and independent refer to the assumed covariance of pairs involving new tasks. Widths are fractions of the scheduled panel. Multiply by 100 for percentage points.

## E7-001 · engineered experience controls

[Protocol](docs/e7-001.md) · [Report](reports/e7-001.md) · [Scores](reports/e7-001-groups.csv) · [Ledger](reports/e7-001-manifest.json)

Build and test first. Run the fixed engineering census into a fresh directory.

```sh
python3 e7_experience.py runs/experience-reproduction
cmp reports/e7-001-groups.csv runs/experience-reproduction/groups.csv
```

L0 stores an association as recurrent activity. L2 stores it as a local weight. The suffix gives the update gain. Reversal changes the map between rounds. Opposite is a control that inverts the entire history while retaining the original test target. The irrelevant condition averages all four maps equally. These are hand-built fixtures.

## E7-002 · shared memory and interference

[Protocol](docs/e7-002.md) · [Report](reports/e7-002.md) · [Probe scores](reports/e7-002-groups.csv) · [Joint outcomes](reports/e7-002-endpoints.csv) · [Contrasts](reports/e7-002-contrasts.csv) · [Ledger](reports/e7-002-manifest.json)

Reproduce this finite Python census in a fresh directory.

```sh
python3 e7_interference.py runs/interference-reproduction
for name in groups endpoints contrasts; do
  cmp reports/e7-002-$name.csv runs/interference-reproduction/$name.csv || exit 1
done
cmp reports/e7-002-manifest.json runs/interference-reproduction/manifest.json
```

Load 1 inserts associations C and D in place of two blank ticks. Reverse 1 switches A at tick five. Each endpoint row counts 384 informative schedules. The columns ab4 and ab5 require both A and B correct at that tick. The column lost_b counts B correct at tick two and wrong at tick five. The all5 column requires all four correct and applies only with load. Contrast values are fractions. Inverted histories change the outcomes during exposure and leave test targets unchanged.

## E7-003 · partial correction after a fifth association

[Protocol](docs/e7-003.md) · [Report](reports/e7-003.md) · [Outcomes](reports/e7-003-groups.csv) · [Decision](reports/e7-003-decision.csv) · [Ledger](reports/e7-003-manifest.json)

Run the fixed Python census and independent overlap replay in a fresh directory.

```sh
python3 e7_partial.py runs/partial-reproduction
for name in groups decision; do
  cmp reports/e7-003-$name.csv runs/partial-reproduction/$name.csv || exit 1
done
cmp reports/e7-003-manifest.json runs/partial-reproduction/manifest.json
```

Reverse switches A at tick five. Load presents E at tick six. In the groups table, four, five and six count all A–D correct at the named tick. Joint requires all three checkpoints. Corrected counts A correct at five and six. Preserved requires B–D correct at all three. New_e is accuracy on E as a count, including chance checks on blank histories. Joint_e adds E to joint. Lost counts joint successes on the blank schedule that fail after E. The decision table contains differences in proportions, with partial minus full for each safeguard.

## E7-004 · separating memory strength from interference

[Protocol](docs/e7-004.md) · [Report](reports/e7-004.md) · [Margins and shifts](reports/e7-004-summary.csv) · [Crossed loss counts](reports/e7-004-contrasts.csv) · [Joint distribution](reports/e7-004-distribution.csv)

Use the original local E7-003 archive or its deterministic reproduction above. The analysis verifies the raw hash and published E7-003 results. Use a fresh destination.

```sh
python3 e7_margins.py runs/margins-reproduction --source runs/partial-reproduction/scores.txt
for name in summary contrasts distribution; do
  cmp reports/e7-004-$name.csv runs/margins-reproduction/$name.csv || exit 1
done
```

The distribution uses 4,096 units per score point. Overlap 1 denotes a cue inner product of 1/2. The ring summary includes the complete panel and two subsets. In the crossed counts the first letter selects the starting margin and the second selects the shift caused by E. The letters p and f mean partial and full correction. Each schedule counts once across the matched implementations.

## E7-005 · geometry of shared memory

[Protocol](docs/e7-005.md) · [Report](reports/e7-005.md) · [Groups](reports/e7-005-groups.csv) · [A by neighbor count](reports/e7-005-degree.csv) · [Paired decision](reports/e7-005-decision.csv) · [Ledger](reports/e7-005-manifest.json)

Run the Python census with a fresh destination. The local primary.csv holds all 13 intact scores per code for each matched full-correction reversal schedule with E present. The file's SHA-256 is in the published ledger.

```sh
python3 e7_organization.py runs/organization-reproduction
for name in groups degree decision; do
  cmp reports/e7-005-$name.csv runs/organization-reproduction/$name.csv || exit 1
done
cmp reports/e7-005-manifest.json runs/organization-reproduction/manifest.json
```

The groups table follows E7-003 with all five choices of A's row. It counts matched L0 and L2 once. Divide margin_units by n × 4096 to recover the mean signed A score at tick five. Erased counts A correct at five and wrong at six. The kept columns require passage at all three checkpoints. The degree table restricts to full correction with reversal and E present. In the decision table each outcome difference is clustered minus ring in counts.

## E7-006 · continuous recall across eight dimensions

[Protocol](docs/e7-006.md) · [Report](reports/e7-006.md) · [Checkpoints](reports/e7-006-groups.csv) · [Intervals](reports/e7-006-intervals.csv) · [Same-map comparison](reports/e7-006-orders.csv) · [Ledger](reports/e7-006-manifest.json)

Build and test first. Reproduce in a fresh directory.

```sh
python3 e7_load.py runs/load-reproduction
for name in groups intervals orders; do
  cmp reports/e7-006-$name.csv runs/load-reproduction/$name.csv || exit 1
done
```

Each checkpoint covers 65,536 complete maps with identical prefixes equally weighted. Sustained counts only answers correct after every write from introduction onward. Final includes recovered answers. Immediate counts the first probe of each association, summed through that checkpoint. First_four counts continuously correct answers among the first four positions. Each interval partitions the current sustained total into survivors from the previous checkpoint and additions from the four newest associations. Qualifies applies the gain and retention thresholds to that row. Only full correction determines the decision.

## E7-007 · protecting a prior cue during learning

[Protocol](docs/e7-007.md) · [Report](reports/e7-007.md) · [Cues](reports/e7-007-cues.csv) · [Selected cues](reports/e7-007-selection.csv) · [Checkpoints](reports/e7-007-groups.csv) · [Intervals](reports/e7-007-intervals.csv) · [Erasures](reports/e7-007-losses.csv) · [Decision](reports/e7-007-decision.csv) · [Ledger](reports/e7-007-manifest.json)

Reproduce the fixed Python comparison into a fresh directory.

```sh
python3 e7_protection.py runs/protection-reproduction
for name in cues selection groups intervals losses decision; do
  cmp reports/e7-007-$name.csv runs/protection-reproduction/$name.csv || exit 1
done
cmp reports/e7-007-manifest.json runs/protection-reproduction/manifest.json
```

Divide the coordinates in the cue table by two for unit vectors. Selected ticks are one-based with zero for no previous cue. The checkpoint and interval columns follow E7-006. The losses table counts earlier answers still continuously correct before each write and first losses on that write. Better and worse compare the protected count with the full count on the same outcome map at load 16. The manifest hashes local checkpoint masks in depth-first order.

## E7-008 · direction and write strength

[Protocol](docs/e7-008.md) · [Report](reports/e7-008.md) · [Matched writes](reports/e7-008-matched.csv) · [By overlap](reports/e7-008-overlap.csv) · [History accounting](reports/e7-008-history.csv) · [Decision](reports/e7-008-decision.csv)

Reproduce the Python diagnostic in a fresh directory. The runner reconstructs E7-007 from the pinned records and verifies all eight checkpoint hashes. No local E7-007 run is required.

```sh
python3 e7_redirect.py runs/redirect-reproduction
for name in matched overlap history decision; do
  cmp reports/e7-008-$name.csv runs/redirect-reproduction/$name.csv || exit 1
done
```

Source identifies the rule that produced the pre-write state. F is full correction, D redirects without changing step length and P also rescales for exact learning. Others counts first failures outside the selected cue. Total includes the selected cue. Current counts losses among all currently correct nonselected cues, including recovered answers. Errors counts wrong incoming answers. F and P have unit incoming signed margin throughout. Direction and rescale columns give D minus F and P minus D. Caused and avoided counts compare the same earlier answer on the same write. Overlap is absolute.

## E7-009 · learning through complete directional histories

[Protocol](docs/e7-009.md) · [Report](reports/e7-009.md) · [Cues](reports/e7-009-cues.csv) · [Checkpoints](reports/e7-009-groups.csv) · [Intervals](reports/e7-009-intervals.csv) · [Overlap](reports/e7-009-overlap.csv) · [Losses](reports/e7-009-losses.csv) · [Paired maps](reports/e7-009-pairs.csv) · [Decision](reports/e7-009-decision.csv) · [Ledger](reports/e7-009-manifest.json)

Run the Python census in a fresh directory.

```sh
python3 e7_longitudinal.py runs/longitudinal-reproduction
for name in cues groups intervals overlap losses pairs decision; do
  cmp reports/e7-009-$name.csv runs/longitudinal-reproduction/$name.csv || exit 1
done
python3 e7_recount_009.py runs/longitudinal-reproduction
```

F uses full correction. D redirects the step while keeping its length. P redirects and rescales to learn the incoming answer exactly. Each rule writes to its own memory throughout. The checkpoint and interval columns follow E7-006. Overlap is absolute and includes the first write at zero. Exact prefixes counts the distinct D prefixes requiring the radical sign check. Paired differences and wins use D as the reference against the named comparator, with a positive gain favoring D.

The original E7-009 runner stopped during ledger generation after writing the results. The [closeout record](docs/e7-009-closeout.md) describes the independent verification. To check a run directory against the original pinned artifacts, use `python3 e7_recount_009.py runs/longitudinal-reproduction`.

## E7-010 · exact offline readout capacity

[Protocol](docs/e7-010.md) · [Report](reports/e7-010.md) · [Capacity](reports/e7-010-capacity.csv) · [Score distribution](reports/e7-010-distribution.csv) · [Online comparison](reports/e7-010-comparison.csv) · [Decision and hashes](reports/e7-010-decision.json)

Verify both static certificates using Python alone with `python3 e7_verify_010.py`. In [book 1](reports/e7-010-patterns1.hex) and [book 2](reports/e7-010-patterns2.hex), bit i of byte j (least significant first) indicates whether the readout can produce physical label pattern 8j+i. Each label bit selects the sign of the corresponding cue. The verifier reconstructs integer witnesses and independently minimizes the error count one bit at a time.

For the full matched analysis use the E7-009 reproduction above as input.

```sh
python3 e7_capacity.py runs/capacity-reproduction --source runs/longitudinal-reproduction
for name in capacity distribution comparison; do
  cmp reports/e7-010-$name.csv runs/capacity-reproduction/$name.csv || exit 1
done
cmp reports/e7-010-decision.json runs/capacity-reproduction/decision.json
```

Local weights files contain a decimal pattern followed by eight signed weights. Entry m in each local book file is the optimal feasible pattern for map m, stored as a little-endian unsigned 16-bit integer. The comparison partitions all maps by whether a perfect solution exists. Interrupted counts answers currently correct that failed at least one earlier probe.

## E7-011 · bounded online correction

[Protocol](docs/e7-011.md) · [Report](reports/e7-011.md) · [Checkpoints](reports/e7-011-groups.csv) · [Intervals](reports/e7-011-intervals.csv) · [Transitions](reports/e7-011-events.csv) · [Paired subsets](reports/e7-011-pairs.csv) · [Decisions](reports/e7-011-decision.csv) · [Hashes](reports/e7-011-manifest.json)

Run the public summary checks with `python3 e7_verify_011.py`. For a full reproduction from the repository root use a fresh destination under runs.

```sh
python3 e7_verify_010.py
mkdir -p runs
python3 e7_correction.py runs/correction-reproduction
for name in groups intervals events pairs decision; do
  cmp reports/e7-011-$name.csv runs/correction-reproduction/$name.csv || exit 1
done
cmp reports/e7-011-manifest.json runs/correction-reproduction/manifest.json
```

The local checkpoint files use the E7-009 mask format. In the events table D, half and P count selected proposals. The last four columns compare each rule with M's proposal on that rule's own states. In the paired table fit and partial refer to the E7-010 perfect-fit and remaining maps.

## E7-012 · frozen-state correction segments

[Protocol](docs/e7-012.md) · [Report](reports/e7-012.md) · [Counts](reports/e7-012-counts.csv) · [Decision and hashes](reports/e7-012-decision.json)

Check published totals with `python3 e7_verify_012.py`. To reproduce and recount all masks use a new directory.

```sh
python3 e7_verify_010.py
mkdir -p runs
python3 e7_segment.py runs/segment-reproduction
python3 e7_verify_012.py runs/segment-reproduction
cmp reports/e7-012-counts.csv runs/segment-reproduction/counts.csv
cmp reports/e7-012-decision.json runs/segment-reproduction/decision.json
```

Each local stream trace contains depth-first nonempty prefixes in little-endian format `<B7HBB`. Fields are depth, stream-order label bits, sustained risk mask, D/M/R/grid/segment loss masks, number of distinct eligible sign patterns and D margin failure flag. D checkpoint files retain the E7-009 format. Counts weight prefixes by completions. The grid is the best eligible E7-011 proposal. R_saved counts R losses preventable on the continuous segment.

## E7-013 · adaptive direction selection

[Protocol](docs/e7-013.md) · [Report](reports/e7-013.md) · [Counts](reports/e7-013-counts.csv) · [Decision and hashes](reports/e7-013-decision.json)

Check the published results with `python3 e7_verify_013.py`. For full reproduction use the E7-012 reproduction directory above.

```sh
python3 e7_directions.py runs/directions-reproduction --source runs/segment-reproduction
python3 e7_verify_013.py runs/directions-reproduction
cmp reports/e7-013-counts.csv runs/directions-reproduction/counts.csv
cmp reports/e7-013-decision.json runs/directions-reproduction/decision.json
```

Local traces store nonempty prefixes in depth-first order. Each little-endian header `<BHHHd6B` gives depth k, label bits, sustained risk mask, wrong mask, descriptive floating-point margin deficit and six chosen direction IDs in C, U, A, O, A_equal, O_equal order. The next k unsigned 16-bit masks give prediction flips for U followed by projections protecting earlier cues in order. ID zero denotes U. All selection and decision comparisons use integers.

## E7-014 · longitudinal adaptive direction

[Protocol](docs/e7-014.md) · [Report](reports/e7-014.md) · [Checkpoints](reports/e7-014-groups.csv) · [Intervals](reports/e7-014-intervals.csv) · [Transitions and work](reports/e7-014-events.csv) · [Pairs](reports/e7-014-pairs.csv) · [Decisions](reports/e7-014-decision.csv) · [Hashes](reports/e7-014-manifest.json)

Check public totals with `python3 e7_verify_014.py`. For a full run use the E7-013 reproduction above.

```sh
python3 e7_adaptive.py runs/adaptive-reproduction --source runs/directions-reproduction
python3 e7_verify_014.py runs/adaptive-reproduction
for name in groups intervals events pairs decision; do
  cmp reports/e7-014-$name.csv runs/adaptive-reproduction/$name.csv || exit 1
done
cmp reports/e7-014-manifest.json runs/adaptive-reproduction/manifest.json
```

Each local trace contains depth-first nonempty prefixes. Little-endian records `<BBHHd` contain incoming pre-write sign bit, chosen direction ID (zero for unprojected), post-write correct mask, sustained mask and squared movement. The checkpoint files use the E7-009 format. Events through moves are counts over all maps, mean_squared is per write and the remaining work columns are per history.
