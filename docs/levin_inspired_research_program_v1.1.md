# AGENTIAL MATERIALS
## A Levin-inspired experimental research program for adaptive scaling and open-ended evolution

**Research and implementation specification v1.1 | December 2026**
**Target:** C++20, macOS arm64 (Apple M1 Pro), Linux-compatible, headless CPU-first; optional raylib visualization.
**Scope:** Entirely computational artificial life. No wet-lab work, claims of consciousness, or assumptions of nonphysical causal influence.
**Status** — Proposed program. Software checks, screening, pilot estimates and confirmation are separate evidence classes.

This standalone revision supersedes v1.0 for future work. Source SHA-256 is `0d499ff61ec924f54b9edcd746b25a9303d7c9ba685b4896b810f06cf556653c`. The December methodology review motivates the changes. Original E and M identifiers remain stable.

**Critical path** — Build the measurement fixtures first. Check the sorting identity and the cost of the memory assay. Then prioritize a small B versus C experiment using engineered materials if necessary. Full E4 discovery, E7 optimization, E1B and the ecology are separate branches. Stage numbers below group topics. Section 14 governs execution order.

---

## 0. Executive summary

The central hypothesis is that evolution can search more effectively when its constituent materials are themselves adaptive problem-solvers. Rather than attempting to discover ever more elaborate structures in an indifferent substrate, evolve components that can interpret imperfect instructions, repair damaged organizations, learn during their lifetimes, and form new levels of collective agency. Then test whether the resulting improvement in evolvability can be recursively compounded.

The program is inspired by Michael Levin's work on developmental bioelectricity, morphological memory, basal cognition, multiscale competency, stress sharing, and the evolutionary implications of competent cellular materials. It extends those ideas into computational substrates. In particular, the proposed open-ended experiments are not reproductions of Levin's published findings and must not be presented as such.

The primary question is whether accumulated abilities reduce the work needed for new, inherited solutions. Measure starting competence, acquisition and causal reuse separately. A material may be useful even if its entire advantage is immediate transfer.

| Stage | Experiments | Main deliverable | Principal question |
|---|---|---|---|
| 0 | Infrastructure | Reproducible common harness and fixtures | Can we trust the measurements? |
| 1 | E4, E7 | Competency atlas and non-neural learners | What can primitive dynamics already do? |
| 2 | E1 | Regenerative bioelectric automata | Can distributed tissue remember and revise its own organization? |
| 3 | E2 | Matched-budget evolutionary competency ratchet | Does adaptive development repeatedly improve evolvability? |
| 4 | E6, E3, E5 | Stress ecology, collective agency, recontextualization | Can competent materials form novel, nested agents? |
| 5 | E8 | Morphogenetic hypergraph substrate | Can adaptive systems preserve function while rewriting their own structure? |
| 6 | E9 + integration | Cross-substrate competency library and bounded OEE trials | Can new competencies continue to become building blocks for higher competencies? |

E2B is the minimum direct test of H3. E4 and E7 supply candidate materials and can independently test H1. E6 may proceed independently if E2 fails. E9 can begin with small transfer tests during Stage 1. Full integration comes last.

**The central scientific outcome is not a visually complex organism. It is a reproducible, causal improvement in the rate at which a system acquires new, reusable competencies, including after organizational changes.** A negative result is useful if it identifies which mechanism fails and under what budget.

### 0.1 Explicit non-goals

- Do not simulate real ion chemistry, protein kinetics or cell mechanics unless a simpler model demonstrably fails for a relevant reason.
- Do not optimize a single scalar labeled intelligence, complexity or agency.
- Do not impose global anatomical templates or predeclared agent hierarchies in experiments that claim endogenous organization.
- Do not claim that larger networks, extra attractors, synchronized agents, or longer genomes imply cognition.
- Do not claim mathematical proof of open-ended evolution from a finite run.
- Do not build a new general-purpose hypergraph engine, distributed compute service, programming language, or GPU backend before the small experiments produce evidence that warrants it.

## 1. Scientific framework and hypotheses

### 1.1 Working definitions

Let a system have internal state `x`, environment `e`, organizational structure `G`, inherited parameters `theta`, observations `o`, and available actions `a`. A local controller implements a bounded policy `a = pi_theta(o, x)` and an update to `x`. Development is the trajectory of `(x,G,e)`; evolution changes inherited `theta` and initial conditions across descendants. Adaptation during life is a change to state, policy, or structure that is not caused by a new generation of evolutionary selection.

A **competency** is an experimentally demonstrated ability to produce a useful outcome across a defined family of conditions, above appropriate baselines, at measured resource cost. An ability is not a competency merely because it was observed once. A competency record includes its test distribution, environmental interface, failure modes, confidence intervals, and the interventions establishing its causal contribution.

A **competent material** is a collection of components with local adaptive dynamics that contribute to organism-level functional outcomes. A **collective agent** is operationally defined by a persistent, intervention-supported boundary, coordinated control of outcomes, and competencies not reproduced by independently operating components under matched resources. These are graded engineering definitions; they are not claims of phenomenal experience.

A **cognitive horizon** is the measured spatial extent, time horizon, or organizational distance over which a perturbation can be perceived and compensated for by an adaptive policy. Mere propagation of a signal is insufficient.

An **evolutionary ratchet** is a repeatable increase in accessible useful heritable innovations attributable to accumulated component competencies, at comparable cost and across multiple rounds of novel challenges. A one-time fitness improvement does not qualify.

### 1.2 Hypotheses and falsifiers

| ID | Hypothesis | Positive evidence | Evidence against in the tested regime |
|---|---|---|---|
| H1 | Small regulatory dynamics support latent memory and adaptation | Controlled stimulus-history and task-transfer effects | Effects disappear with matched history, clocks, or passive-dynamics controls |
| H2 | Distributed physiological state can encode persistent organizational targets | Same genome, reproducible alternative regeneration outcomes after temporary intervention | Outcomes depend on residual intervention, surviving template, or genotype change |
| H3 | Adaptive components improve evolutionary innovation | More retained, useful innovations per matched total compute across repeated challenge rounds | Gains vanish after cost matching or reduce to robustness only |
| H4 | Selective stress sharing enables larger effective goals | Distant compensatory action and collective task improvement dependent on communication | Uniform diffusion explains performance or stronger coupling causes collapse |
| H5 | Existing competencies can be recontextualized | Frozen-genome novel organizations outperform matched random and unevolved materials | Only the original evolved context works |
| H6 | Functional identity can survive structural self-modification | Damaged or rewired topology restores held-out behavior by alternative structure | Only hardcoded repair templates succeed |
| H7 | Competencies recur across embodiments | Causal motif or behavioral transfer survives changes of substrate | Similar performance depends entirely on substrate-specific implementation |
| H8 | Competencies can compose into recurring adaptive scaling | Multiple independently validated cycles of innovation, retention and higher-level reuse | Growth is driven by resource increases, fixed curricula, or measurement loopholes |

Every hypothesis is conditional on the tested class of systems. A failure of H3, for instance, cannot prove that competency-based evolution is impossible in general.

### 1.3 Separate the three types of selection

1. **Diagnostic evaluation:** a frozen system is probed by an external test harness. Test metrics never enter its observation vector.
2. **Laboratory evolution:** explicit selection for known tasks is permitted to bootstrap and isolate mechanisms. Such systems are not evidence of endogenous goal formation.
3. **Ecological selection:** agents reproduce or persist because of local resource flows and their own actions. External metrics remain read-only. This is the regime relevant to the final OEE claim.

Keep these modes separate in code and report labels. Every run declares which mode it uses. The evaluator must not quietly become a global developmental oracle.

## 2. Software architecture

### 2.1 Stack and implementation constraints

- C++20, CMake >= 3.24, AppleClang/Clang or GCC; CTest; standard library threads or a small thread pool. Use a pinned version of a JSON library such as nlohmann/json and a test framework such as doctest. Avoid dependencies beyond those needed.
- Python 3 standard library plus optional NumPy/SciPy/matplotlib for offline analysis. The simulation does not depend on Python. Store raw data as CSV/JSONL and checkpoints as binary; generate a single Markdown run report plus optional plots.
- raylib viewer is a separate executable, disabled by default. Headless mode is the reference implementation. Render snapshots, never mutate state from the renderer.
- CPU first: parallelize independent seeds and candidate evaluations. Fixed-size dense or sparse local network updates are suitable for later Metal or SIMD acceleration. Do not attempt GPU rewriting until profiling establishes a need.
- Default to `float` or fixed-point state for simulations, `double` for statistics. First fixtures use double precision and a specified update order; any faster backend must pass numerical-tolerance and behavioral equivalence tests.

### 2.2 Repository layout

```text
agential-materials/
  CMakeLists.txt
  README.md
  configs/
    smoke/              # tiny deterministic test runs
    pilot/              # tune operating regimes only
    confirm/            # preregistered frozen comparisons
    scaling/            # optional larger runs
  include/am/
    core/               # IDs, RNG, resources, step clock, checkpoint
    substrate/          # world interfaces, capabilities, adapters
    controller/         # GRN, local policy, plasticity, genome
    evaluation/         # probes, interventions, metrics, controls
    evolution/          # population, mutation, selection, archive
    ecology/            # resource flows, reproduction, death
    organization/       # collective detection, causal perturbations
    analysis/           # metrics and report schema
  src/
    core/ substrate/ controller/ evaluation/ evolution/
    ecology/ organization/ analysis/
    substrates/         # grn, boolean, ca, tissue, graph, hypergraph
    experiments/        # e01 through e09, final ecology
  apps/
    am_run/             # CLI run and resume
    am_probe/           # run probes on saved system
    am_report/          # consolidated report and comparisons
    am_view/            # optional raylib
  tests/
    unit/ fixtures/ property/ integration/ replay/
  tools/                # batch orchestration and plotting
  data/reference/       # small published-model fixtures, licenses
  runs/                 # ignored by git
  docs/                 # protocols, ADRs, hypothesis registry
```

### 2.3 Common abstractions

Use a type-erased substrate interface at experiment boundaries; use contiguous typed storage and specialized loops internally. Never perform a virtual call per cell per timestep in the hot loop.

```cpp
using Tick = uint64_t;
using AgentId = uint64_t;
struct Budget { uint64_t work_left; double energy_left; };
struct StepResult { uint64_t work; double energy_used; uint32_t events; };
struct Seed { uint64_t value; };
struct Intervention { /* target IDs, channel, value, time, duration */ };
struct ProbeSpec { /* protocol ID, stimulus schedule, action interface */ };
struct Snapshot { /* typed, versioned state and read-only metadata */ };

class ISubstrate {
public:
  virtual ~ISubstrate() = default;
  virtual void reset(const InitSpec&, Seed) = 0;
  virtual StepResult step(Budget&) = 0;
  virtual void intervene(const Intervention&) = 0;
  virtual Observation observe(const ProbeSpec&) const = 0;
  virtual Snapshot snapshot() const = 0;
  virtual void restore(const Snapshot&) = 0;
  virtual SubstrateCapabilities capabilities() const = 0;
};
```

`InitSpec`, `Observation`, and the remaining types are defined by the project, not supplied libraries. `capabilities()` advertises which protocols can legitimately be run. Missing affordances are `not_applicable`, not zero scores. A probe cannot read hidden global state and make decisions on behalf of the agent; it may inspect state afterward for scientific measurement. Substrate adapters translate external stimuli and outcomes through fixed, documented ports.

Core components:

| Module | Responsibility | Required properties |
|---|---|---|
| `RunContext` | Immutable manifest, seeds, clocks, work accounting | All random sources reproducible |
| `Controller` | Local state and actions | No direct evaluator/fitness access |
| `ResourceLedger` | Resource, energy and operation accounting | Conservation and finite budgets |
| `InterventionEngine` | Stimuli, ablations, lesions, resets | Snapshot-replay and sham controls |
| `ProbeRunner` | Protocol schedules, measurements | Same interface for all variants |
| `EvolutionEngine` | Selection, mutation, inheritance, archives | Explicitly track heritable vs acquired state |
| `OrganizationAnalyzer` | Candidate groups and causal validation | Read-only except cloned interventions |
| `ExperimentRegistry` | Factories for E1–E9 | Versioned protocol IDs |
| `Reporter` | Raw observations, summaries, manifests | Never changes simulation decisions |

### 2.4 Simulation tick contract

The default synchronous step is:

1. Apply external scheduled perturbations and environmental sources.
2. Freeze read buffers; collect local observations using old state.
3. Update physiological and regulatory states, including message passing.
4. Propose actions using the resulting state. Debit computation work.
5. Resolve resource conflicts, moves, births, deaths, and structural edits in a deterministic order; debit energy before committing.
6. Commit new buffers and process environment transport/decay; record source/sink balances.
7. Emit events and metrics at configured intervals.

All phases use stable IDs and deterministic tie-breaking based on a keyed seed, not thread execution order. A candidate action rejected by a conflict still costs its computation, but not its unperformed physical action. Explicitly test asynchronous updates as a separate variant, using a recorded schedule. No zero-time unbounded feedback loops.

### 2.5 Resource and compute accounting

Maintain two distinct ledgers:

- **Ecological energy/resource units:** conserved except documented external sources, sinks and conversion losses. Each cell has maintenance, communication, movement and construction costs. Artificial energy is a modeling quantity, not a measured thermodynamic joule.
- **Compute work units:** counts weighted by actual operation category, not just simulation ticks. Count controller multiply-accumulates, nonlinearities, messages, neighborhood reads, diffusion updates, graph matches, edit attempts, optimizer evaluations and learning updates. Record a raw vector and a calibrated scalar estimate. Always include training, developmental search, candidate evaluation and selection costs in the relevant total.

Use measured process CPU time and wall time as secondary checks. The work scalar is an approximation: if ranking reverses under CPU-time matching or reasonable work-weight variations, report that sensitivity. Evaluate diagnostic probes using a separate explicitly reported budget; do not let extra probes provide free selection information. For ecological experiments, resource supply and compute caps are both fixed per comparison arm.

### 2.6 Randomness, storage and reproducibility

Use one specified RNG implementation with fixed test vectors (e.g., PCG32); derive streams from `(master_seed, experiment, replicate, entity, purpose)` using a stable hash. Do not rely on implementation-defined `std::hash`, platform-dependent distribution routines or shared mutable RNGs. Use common exogenous environment seeds for paired arms, but separate algorithm streams; divergent agents must not shift the external scenario sequence.

Every run directory:

```text
runs/<experiment>/<run_id>/
  manifest.json       # config hash, git commit, machine, compiler, protocol versions
  config.resolved.json
  metrics.csv         # sampled scalar/vector metrics, tidy form
  events.jsonl        # births, edits, perturbations, lineage links, anomalies
  probes.csv          # one row per system/probe/trial/control
  lineages.csv        # parent/offspring IDs, genotype hash, ancestry
  checkpoints/       # atomic snapshots, RNG state, ledger, event cursor
  artifacts/         # selected phenotypes and snapshots
  report.md          # aggregate human-readable analysis
```

Use schema versions, monotonically increasing ticks, explicit units and stable metric names. `metrics.csv` columns: `run_id,replicate,arm,tick,generation,scope,entity_id,metric_id,value,unit,valid`. `probes.csv` adds `protocol_version,split,scenario_id,intervention_id,trial,work,energy,outcome,pass`. Log `NaN` as invalid with reason, not silently as zero. For topology, report sparse node/edge type histograms and their change through time with exact count checks.

Default logs every 32–128 ticks, not every cell every tick. Store snapshots only for selected lineages, intervention points and checkpoints. Atomically write checkpoints via temporary file and rename; checksum content. A resumed run must reproduce the uninterrupted run in the same build. Cross-platform float differences are reported, not hidden.

### 2.7 CLI contract

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAM_VIEWER=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure
./build/am_run validate --config configs/smoke/e04.json
./build/am_run run --config configs/pilot/e04.json --seed 101
./build/am_run batch --config configs/confirm/e04.json --seeds 1001:1030 --jobs 6
./build/am_run resume --run runs/e04/<run_id>
./build/am_probe --checkpoint <path> --suite heldout_memory_v1
./build/am_report compare --runs <run_directory> --output report.md
```

These are proposed commands, not presently existing software. Batch scheduling should stop at the next safe checkpoint on SIGINT, record failed replicates, and support bounded concurrency. Keep dependencies fixed in a lock or vendored release manifest.

## 3. Common competency evaluator

### 3.1 Probe protocols

Use standard episodes of baseline, stimulus, washout, test, and optional counterfactual intervention. Normalize to each substrate's fixed input/output interface and declare the correspondence before seeing results. For passive systems, test state responses separately from goal-directed control; do not classify the former as the latter.

| Probe | Protocol | Main measure | Essential controls |
|---|---|---|---|
| P01 Stability | Run unperturbed, then perturb internal state | Boundedness, recovery area, time | Random dynamics, passive relaxation |
| P02 Habituation | Repeated stimulus with interval, then rest and new stimulus | Declining response + recovery, stimulus specificity | Fatigue, saturation, equal energy/time |
| P03 Sensitization | Repeated or conditioning stimulus | Increased response on test | Drift, nonspecific gain |
| P04 Association | Pairing screen followed by counterbalanced cue assignment | Cue preference follows contingency | Equal-probability, backward, separated, sham, gain probes |
| P05 Delay memory | Binary/analog input, delay with distractor, decode later | Held-out accuracy or normalized error vs delay | Clock-only, last-input, state reset |
| P06 Reversal | Switch stimulus-response or reward mapping | Adaptation speed, reversal errors | Frozen policy, time schedule randomization |
| P07 Generalization | Train in one set of tasks; evaluate disjoint scenarios | Retained performance and transfer gain | No-training, training-only overfit, matched optimizer |
| P08 Regeneration | Remove cells/nodes or change edges | Recovery of structure and function | Sham, equal surviving biomass, template reset |
| P09 Causal cooperation | Partition or selectively silence messages | Drop in collective success relative to sham | Resource matched, random partition, reduced-load control |
| P10 Recontextualization | Place frozen components in new arrangements | New capability and retention | Unevolved, shuffled, controller-size matched |
| P11 Functional repair | Damage computational topology | Held-out input-output restoration | Exact template, no repair, resource-matched search |
| P12 Composition | Combine two independently identified competencies | Joint and prerequisite-dependent task performance | Isolated systems, randomized wiring, simple concatenation |

Define `response` before running a test: e.g. baseline-subtracted integrated output over 8 ticks after CS, not whichever output node later happens to show an effect. If many output mappings are explored, count that as discovery search and confirm on a new split.

### 3.2 Metrics and definitions

For a task with normalized score `q in [0,1]`, use `gain = q_after - q_baseline` and report absolute performance as well as gain. Robustness: average normalized performance over a fixed perturbation distribution. Recovery: time to reach 90% of undamaged baseline and stay there for a fixed window, plus integrated loss; failures are censored at the episode limit. Do not treat an agent that was already nonfunctional as a successful recovery.

For pairing-sensitive history use a difference-in-differences screen

`A = (R_CS,post - R_CS,pre)_paired - (R_CS,post - R_CS,pre)_unpaired`.

The screen alone establishes no cue specificity. Use §5.2 for confirmation. Evaluate delay readouts on held-out sequences by delay and readout size. Diagnostic decoders may enter agents only if training and deployment are charged.

For evolutionary mutation neighborhoods, sample K independent mutations of declared type from each archived genome:

- `rho = viable mutants / K`.
- `nu_screen = viable mutants passing the parent-relative new-function screen / K`. Also report novelty conditional on viability and a joint preservation measure. Reserve confirmed acquisitions for the descendant test in §7.5.
- `rho_preserve = mutants preserving prior competencies / K`.
- Also record phenotype distances, resource costs and distribution of effects, not only pass/fail.

For causal integration, start with intervention-dependent behavioral synergy: `Q_intact - Q_partitioned` under matched resources and observation access. Compare against isolated agents, rewired networks and nonadaptive coupled controls. This is not integrated information (Phi). Optionally implement exact effective information for tiny finite-state systems with a specified uniform intervention distribution, compare to a predeclared coarse-graining, and report estimator sensitivity; do not extrapolate it to large systems without validation.

For cognitive horizon, perturb site `i` and measure whether distant site `j` changes an action that causally improves the original disturbance. Plot success against graph distance, Euclidean distance and delay. Require that removing the remote action or communication path diminishes compensation. Define horizon as the maximum distance/time range satisfying a predeclared effect threshold across repeated probes. Do not use raw cross-correlation or signal spread as the horizon.

### 3.3 Competency archive and anti-Goodhart design

The archive is a read-only scientific artifact unless an experiment explicitly enables laboratory archive selection. Each record has:

```json
{
  "competency_id": "p04.association.v1",
  "system_hash": "...",
  "substrate": "grn_continuous",
  "interface_version": "stimulus2_response1_v1",
  "protocol_version": "1.0",
  "discovery_split": "train",
  "confirmation_split": "heldout",
  "effect": {"estimate": 0.18, "ci95": [0.09, 0.26]},
  "resource_profile": {"work": 12000, "energy": 2.4},
  "controls": ["unpaired", "state_reset"],
  "dependencies": [],
  "status": "confirmed"
}
```

Example values are illustrative only. A competency signature consists of probe outcome distributions, causal interventions and interface constraints. Deduplicate within measurement uncertainty; different structures producing identical functions are interesting structural diversity, not automatically new competencies. Label promising discoveries `candidate` until confirmation.

Track independent dimensions rather than a universal weighted fitness. If stage-specific objectives need an aggregate, record their weights and report each component. Reserve at least one task family never used for selection and one independent environment generator. Avoid repeatedly tuning against the same held-out set; use a new lockbox for follow-up confirmations. No structural-growth bonuses in final ecology.

### 3.4 Statistical protocol and gates

- Unit of replication is the independent evolutionary or system-generation seed, not cells, frames, episodes, or offspring from one lineage. Use seed-level summaries and paired comparisons where valid.
- Suggested initial pilot: 6 seeds/arm, smoke: 2, confirm: 30. These are starting allocations, not a power guarantee. Estimate variance in pilots, predeclare a minimum meaningful effect and sample size before confirmation. Use 10,000 seed-level bootstrap resamples for confidence intervals if adequate; use exact/permutation tests for small samples when applicable.
Use paired seed-level estimates with prespecified 95% intervals and simultaneous coverage for claims selected from multiple contrasts. Treat exploratory searches separately. Decide sample sizes using pilot-only data. No optional extensions after opening confirmation.

**Freeze the following decisions before confirmation.** Six and thirty seeds are planning assumptions only.

| Decision | Recommended rule |
|---|---|
| What counts once? | Define the functional classes, pass and fail bands, transfer tests, retention horizon and permissible combinations before looking at results. Group equivalent implementations under one class. Count a lost and rediscovered skill as reacquisition. Use a separate exploratory archive for unanticipated behaviors. |
| Which contrast wins? | Pick one primary C–B contrast and an absolute minimum useful difference δ in retained solves per fixed panel. Report the 20% relative comparison secondarily when defined. Lock other comparisons in a testing order or use simultaneous intervals. Avoid selecting a winning controller, two favorable rounds, and a delay on the confirmation data. |
| What would change the decision? | For a claim of gain exceeding δ, require the confidence interval's lower bound above δ. If its upper bound is below δ, exclude that size of gain in this regime. Otherwise report inconclusive. For the proposed 10-point retention tolerance, require the lower bound on C minus B retention above −0.10. Specify retention on common earlier skills and report both arms' absolute scores. |
| What is independent? | Pair on exogenous scenarios and use one summary per independently generated network or evolutionary run. Resample whole paired runs with all their descendants, tasks, windows and interventions together. Generate independent task panels across seed blocks if generalizing beyond a fixed panel. World seeds remain the units for multiple groups or lineages from the same world. |
| How much evidence is feasible? | Simulate the full decision rule over plausible paired differences, rare outcomes, failed runs and retention correlations before fixing sample size. With independent draws and a 1% per-mutant event rate, 32 draws miss every hit with probability `0.99^32 ≈ 72.5%`. Zero qualifying runs in 30 independent runs still allows a one-sided 95% upper probability of `1 − 0.05^(1/30) ≈ 9.5%`. A bootstrap on all zeros hides that uncertainty. |
| How are failures handled? | Freeze seeds, budgets, stopping, and deterministic resume rules. Extinction or a task timeout is a scientific outcome. Corrupt logs, broken invariants and unstarted runs have unknown outcomes. Retain each scheduled row, report missingness by arm, and bound its effect on the decision. A failed integrity check prevents confirmation. Use a fresh registration and untouched data for substantive repairs. |

**Two sampling issues deserve explicit tests.**

- **Screening.** For one nominated network, fresh schedules estimate conditional reliability. For prevalence, audit a random subset of rejects in every parameter stratum with known nonzero sampling probabilities. If a stratum has N draws, H confirmed hits among all nominees, R rejects and h hits among r randomly audited rejects, estimate the pass fraction as `(H + R×h/r)/N` when R and r are positive. Combine using the target stratum weights and propagate audit uncertainty. This estimates passage of the frozen assay. Use known negative controls to estimate false positives separately. An incomplete stratum with no reject audit has no point estimate without assumptions.
- **Exposure.** Equal work can produce different numbers of world ticks, resource arrivals, births and disturbances. For isolation of a mechanism, use a common duration and source schedule with a per-tick compute allowance and specified behavior when exhausted. For practical efficiency, keep the equal-total-work comparison and report realized opportunities, cumulative inputs, CPU time and residual work. Charge training, prior library acquisition, tuning and interventions used for selection. Report diagnostic branches separately and include their cost when claiming an end-to-end discovery rate.
- A gate requires successful fixtures, no resource leakage, at least one relevant intervention, held-out generalization, and an effect not explained by the declared controls.

## 4. Stage 0: Infrastructure and positive/negative fixtures

### 4.1 Build order

1. Core types, deterministic RNG, resource ledger, snapshot, config validation, CLI.
2. Continuous GRN implementation and a tiny Boolean network adapter.
3. Probe runner with exact stimulus schedules and clone/restore.
4. Test fixtures, CSV schema, manifest, consolidated Markdown reporter.
5. Population optimizer, parallel candidate evaluation, checkpoint/resume.
6. Optional viewer only when tissue geometry is implemented.

### 4.2 Fixtures

| Fixture | Expected result |
|---|---|
| Constant output | Fails learning and memory probes |
| Leaky integrator | Passes short persistence but fails association with adequate controls |
| Fatigue/saturation circuit | Can mimic habituation; fails specificity/recovery criteria as designed |
| Latch / bistable toggle | Stores one bit after stimulus, resets under state intervention |
| Explicit associative state machine | Passes paired/unpaired difference and reversal under designed conditions |
| Feedforward delayed-copy shift register | Passes delay memory; no autonomous learning |
| Fixed relaxation grid | Recovers simple perturbations without learning |
| Two complementary agents | Pass joint task only when communication is available |
| Synchronized identical agents | Fails synergy under matched independent control |
| Exact template repair | Passes structural restoration but is labeled hardcoded baseline |
| Deliberate budget leak | Triggers invariant failure |
| Four-node gain switch in Appendix A | Passes pairing screen, fails cue-specific confirmation |
| Unchanging damaged shape and redundant damaged network | Score survival separately and credit zero rebuilding |
| Adjacent sorter | Exact inversion accounting on every swap |
| Synthetic ancestry | Exclude entry solutions, missing follow-up, unrelated winners and lost prior skills from retained acquisitions |

Run each fixture as its dependent evaluator is built. Test intervention isolation, conservation, ID uniqueness, finite values, incidence consistency, resource exhaustion and reproducible resume. Cross-check optimized code with small independent references.

**Exit gate** — Before scientific use of a module, require its positive and negative fixtures, exact same-build resume, complete work charges, report reconciliation and invalid-input tests. The initial slice may run fixtures while this gate remains open.

## 5. Stage 1: E4 competency mining and E7 non-neural learning

### 5.1 E4A: Start with continuous regulatory networks

A network has `n` bounded continuous variables, sparse directed weights `W`, biases `b`, time constants `tau`, and fixed input port matrix `B`. Dynamics:

`x_i(t+1) = clip(x_i + dt/tau_i * (-x_i + tanh(sum_j W_ij*x_j + b_i + sum_k B_ik*u_k)), -1, 1)`.

Start with `dt=0.1`, `tau in [0.5, 2]`, `n in {4,8,16,32}`, mean indegree `{2,4}` capped at n, weights symmetric uniform scaled by `1/sqrt(indegree)`, bias uniform `[-0.5,0.5]`. Self-links allowed; store explicit adjacency. Sample spectral/weight gains `{0.5,1,2,4}` as a pilot factor. Ports: two stimulus inputs and one preassigned response node; alternate input/output mappings count as separate discovery attempts. No external reward or plasticity initially. A washout does not reset internal state; a separate reset intervention does.

Initialize state from seeded uniform values in `[-0.1,0.1]`, burn in 128 steps, then run probes P01–P06. Record fixed points, oscillations, response stability and numerical anomalies. A simple cheap screening sequence narrows candidates; full controls run on all nominated candidates and a random sample of rejected ones to estimate selection bias. Confirm selected networks with new schedules and initial conditions.

Use 32 networks for smoke and provisionally 1,000 stratified draws for the pilot. Randomize balanced blocks, declare remainder allocation, and reserve enough work for complete control sets. Use the audit estimator in §3.4. Do not expand to 10,000 before profiling and assessing hit rates.

### 5.2 Memory assay v1.1

**Pairing screen.** Use the full timing in Appendix A instead of a shortened screen. Burn in 128 ticks, settle 64, pretest for 8 on a disposable clone, advance the training branch 8 blank ticks and wash out for 64. Use 12 slots of 28 ticks with 11 intervening gaps of 32. CS and US last eight ticks each at amplitude 0.8. Their zero-based onsets are (16,20) paired, (0,20) separated and (20,16) backward. Add CS-only, US-only and sham. Wait 64 ticks plus 128 after the last slot. Test for eight ticks on separate clones. For each input subtract the immediately preceding baseline and divide the mean by the output range. Report absolute traces too.

A screening candidate has paired-minus-separated change at least 0.10 provisionally. Check generalization at CS amplitude 0.4 and report the US contrast. Test reset to the pretraining snapshot, matched shuffle and feedback silencing. Confirm only on new initializations and schedules. Use a separate random audit of screen rejects. A broad gain switch qualifies as a history effect.

**Cue confirmation.** Use the following procedure.

- Present six trials each of two distinguishable cues A and B. Across cloned histories assign the same six outcome slots to A, to B, or equally to both. Balance cue order, last exposure, total stimulation, and idle time across blocks. The equal-probability condition separates predictiveness from simple pairing frequency, following the [contingency-control principle](https://www.appstate.edu/~steelekm/classes/psy5150/Documents/Rescorla1968.pdf). Use a fixed two-cue encoding, such as opposite signs on the cue input, and verify that the interface can discriminate them.
- Probe A, B, no cue, and the US on separate clones. Define `d = change in response to A − change in response to B`. Test `(d_A-predicts − d_B-predicts)/2` in a prespecified direction, require the preference to follow the assignment in both directions, and bound the zero-contingency effect. Keep backward and explicitly unpaired controls. Prespecify one held-out delay and amplitude or adjust for trying several.

For the fixture use opposite signs, six outcomes and twelve slots. Randomize outcome positions once per seed. In the equal-probability history select three A cues in each outcome stratum. Use the same time grid as the screen. Compare changes from cloned pretests for each cue. Fixture tolerances require d above +0.10 and below −0.10 under the respective assignments and absolute d at most 0.05 under zero contingency. These engineering checks carry no population inference. For confirmation use independent blocks with counterbalanced orders, vary gaps from 24 to 48, and freeze effect and equivalence margins before testing. Require simultaneous interval support for both directions and equivalence to zero within the control margin. Reserve the additional 512-tick delay at amplitude 0.4 for transfer. Report 32 ticks separately.

**Accounting.** The old 512-tick limit cannot contain the full paired schedule. At fixed spacing a single training path through one test costs 264 + 336 + 352 + 192 + 8 = 1,152 ticks excluding the disposable pretest. Allow 2,048 ticks per path at these settings. Charge every clone separately after its fork. Use a second aggregate work limit for the entire set, preflight the resolved schedule and invalidate incomplete sets. Scale path limits explicitly for slower schedules.

### 5.3 E4B: Expand substrates one at a time

| Adapter | Initial state | Update | Port mapping |
|---|---|---|---|
| Boolean network | n=8,16,32 bits | Local K-input lookup tables, K=2,3 | Clamp two input bits, one output bit |
| Continuous CA | 16x16 grid, 1–4 channels | Shared local stencil, bounded tanh update | Fixed small stimulus patches, output patch mean |
| RNN | n=8–32 | Same mathematical dynamics as GRN with matched controls | Identical port semantics |
| Graph rewriting | 16–64 typed vertices | Bounded local rewrite events | Stimulus changes designated node types; count output events |
| Artificial chemistry | 8–32 species, integer populations | Bounded stochastic reaction events | Add designated species; read output concentration |
| Small programs | 16–64 instructions | Sandboxed register VM, fuel-limited | Input registers, output register |

RNN vs GRN labels do not automatically identify distinct computational classes; their matched variants should give equivalent results. A CA output patch mean uses a fixed sensor interface, not arbitrary learned decoding. For chemistry, enforce mass accounting with declared reservoirs; no unbounded reactions. Only implement Boolean and continuous GRN in first milestone; postpone others until a confirmed signal or informative null result.

Deliver `competency_atlas.jsonl`, hit-rate by substrate with intervals and cost, control audit, representative snapshots, and motif inspection. A high hit-rate of passive memory is not a high hit-rate of adaptive agency.

### 5.4 E7: Evolve reusable learning mechanisms

Use E4 networks and randomly sampled matched networks as seeds. Three controller arms:

- L0: fixed dynamics, no lifetime parameter changes.
- L1: fixed weights, persistent internal slow variables, `z <- z + dt/tau_z * (f(x,u)-z)`; `tau_z` between 8 and 64.
- L2: local plasticity, weights change within lifetime: `w_ij <- clip(w_ij + eta_ij * m_i * x_j*x_i - decay*(w_ij-w0_ij), -wmax, wmax)`, with local modulatory state `m_i` derived only from observations and internal states. Evolve eta, decay and modulation. Reset acquired weights at offspring birth by default.

Match active state capacity and useful parameter budgets as well as charged work. Cross E4-selected versus random origins within controller type. For E7, randomize which mapping pays off. Compare identical test observations after informative, irrelevant, reversed and reset histories of equal duration. Score actions before further feedback. Fixed-weight recurrent L0 can adapt through state. First establish whether experience helps within each arm, then ask whether slow state or plasticity adds useful performance per work. Inert parameters do little to match usable memory.

Task episodes: two cue associations, one delayed binary recall, one reward-contingent action, reversal of mapping, distractors. Use task-specific ports fixed across arms, random cue meanings each episode, variable episode lengths. Rewards delivered as a local input scalar only for instrumental tasks. For associative learning, no explicit error label during test. Fit to a distribution of random task instances, not a single schedule. Held-out split uses new cue pairs, delay distributions, reversal times, and at least one structural task variation.

Optimizer: `(mu+lambda)` evolutionary strategy, mu=16, lambda=48, 100 generations pilot, 3–5 training episodes/candidate; mutate 1–5 parameters with Gaussian noise (sigma=0.05–0.2) and optional edge toggle probability 0.02. Select by fixed mean normalized training task success, with a declared resource penalty or hard cap; no held-out scores. For paired run arms use common environment draws per generation. Track candidate evaluations, operations, number of learned tasks, and retention after switching. Full confirmation can use 30 seeds at pilot-frozen budget, or smaller predeclared powered design if resources constrain it.

**E7 success** — Verify experience dependence within each arm first. Freeze two task families and one comparison before confirmation. For a claim of added plasticity value, require a lower confidence bound above the chosen meaningful margin (initially 0.10) against a pilot-selected active recurrent control in both families. Report the simpler successful controller even when plasticity adds no benefit. Diagnose interface and optimizer limitations with oracle controls.

**Stage 1 exit:** validated evaluator, reproducible memory findings or clearly bounded nulls, at least one controllable adaptive primitive for later stages (can be an explicit fixture if discovery fails; label it as engineered). Continue E2 with engineered materials if necessary, but do not describe those primitives as emergent discoveries.

## 6. Stage 2: E1 bioelectric automata and distributed anatomical memory

### 6.1 Model specification

Use a square lattice, initially 32x32, with at most one cell per site, Moore neighborhood for local sensing and von Neumann neighborhood for transport. Empty sites may hold environmental resource but not physiological cell states. Each cell has a stable ID, lineage ID, type (0–3), inherited controller, energy, voltage `v`, 4–8 regulatory variables `x`, 2 slow variables `z`, local adhesion parameters, and up to four symmetric gap conductances `g`. Start from a seed of one cell or a 3x3 patch; preassembled patterns are fixtures only. The controller is shared across cells of a genotype, not a lookup table indexed by absolute position.

Voltage is an abstract electrical signaling variable in [-1,1], not calibrated membrane potential. For each occupied site:

`v_i' = clip(v_i + dt/C * (I_theta(x_i,v_i,o_i) - leak*v_i + sum_j g_ij*(v_j-v_i)), -1,1)`.

Use `C=1`, `dt=0.05`, leak=0.2, conductances in [0,1], and symmetric pair conductance `g_ij=min(g_i->j,g_j->i)`. Check `dt*(leak+sum g)/C <= 1` for the passive explicit step; substep if later models exceed it. Record clipping frequency; frequent clipping indicates bad parameterization. Gap flux contributions cancel pairwise before leakage and clipping. There is no claim that this simplified voltage model conserves electrical charge in biological units.

The local controller consumes own state, mean and directional neighbor voltage, occupancy and cell type, resource concentration, local stress and external cue. Output bounded pump current, conductance proposals, differentiation logits, movement/division/death gates, adhesion and slow-state update. A compact starting implementation is a shared 16–32 hidden-unit tanh MLP plus recurrent GRN state; begin with a smaller fixed-rule controller for fixtures. No absolute coordinate, target image, centralized count or global fitness input. A laboratory cue may be broadcast transiently during training, but must be removed before retesting.

### 6.2 Growth, resource and action semantics

World resources `r` diffuse over the grid and replenish from explicit sources: `r' = r + D*dt*laplacian(r) + source - uptake - decay*r`, with `4*D*dt + decay <= 1` for a four-neighbor stencil. Uptake is limited by available resource, converted to cell energy with efficiency <=1. Suggested normalized values: resource cap 5/site, replenishment 0.02/tick at source sites, uptake max 0.05/cell/tick, maintenance 0.002, division cost 0.8, movement cost 0.02, pump cost 0.005*abs(I), message/conductance cost 0.001*g per edge endpoint. Use per-tick decay, source and uptake, check positivity and ledger balance before clipping. Tune these in pilots to prevent all-growth or all-death; freeze per confirmation.

Division requires an unoccupied neighboring site and energy >= 1.6; pay 0.8 construction cost and split remaining energy between parent and daughter, inheriting genotype and declared fraction of physiological state. Daughter voltage and state can be copied, reset or perturbed as an explicit experimental variable. Movement proposes an adjacent empty site; conflicts resolved by seeded priority. Death releases a declared fraction of energy/resources into environment; remaining quantity is sink. No cells overlap, and no spontaneous resource appears. Cap at 512 cells in initial trials (1024 grid sites) and account attempted births after cap. A cap hit is a censored resource-limited outcome, not evidence of stable form.

### 6.3 E1A: Develop and regenerate

Use small, distinct target classes: asymmetric bar, T-like form, ring with empty lumen, two-lobed form. Start with target footprint 40–100 cells. Score laboratory growth using translation alignment anchored at initial seed, optional declared rotations, occupancy IoU and type-map accuracy; include viability/maintenance and excess-cell penalty. Avoid a bounding-box-only score. Evaluate growth for 512 ticks and maintenance for another 256. Select controllers via ES as in E7 (mu=16, lambda=48, 100–200 generations pilot). Evaluate 3 stochastic episodes per candidate. Optionally use gradient-trained NCA as a separate reference, with its training budget included and a documented interface; do not require it in C++ MVP.

Damage protocol: randomly remove 10%, 30%, 50% of cells, a contiguous 3x3/5x5 patch, or a terminal half (where viable); compare to sham and equal surviving cell count at different locations. Damage at randomized ticks after growth; retest 512 ticks. Hold out lesion shapes and locations. Compare active voltage vs voltage-disabled, fixed conductance vs adaptive, and no recurrence vs recurrence. Match initial energy of surviving cells and explicit external supply; deleted-cell energy policy identical across arms.

E1A requires undamaged score ≥0.8 and late damaged score ≥0.7 provisionally. Also require positive restoration beyond repair-disabled dynamics and a meaningful advantage over an active fixed baseline on held-out lesions. A perfect 100-cell shape immediately scores 0.70 after 30 deletions.

Measure function before the lesion, immediately afterward, and at a fixed late window. For sequence tasks, use a clone with repair disabled for the immediate functional test. Report three quantities separately.

| Quantity | Measurement |
|---|---|
| Resistance | Function spared immediately after damage |
| Recovery | Improvement from the damaged state, beyond change in a matched clone with repair disabled |
| Adequacy | Sustained final performance above an absolute floor and chance, within a specified tolerance of undamaged sham performance |

Report all assigned lesions. Classify negligible initial loss as resistance. Use the same damaged snapshot for both repair branches. Include a sham lesion to measure ordinary growth or drift. For E8, disable the specific **new** route after recovery, compare a matched irrelevant edit, and restore the route. An unchanged working core plus an irrelevant new edge would be structurally different.

### 6.4 E1B: Reprogram morphology without genotype change

Train for two shapes under a brief distinguishing developmental cue (A or B), using same controller and initial genotype. Remove cue, allow at least 256 ticks of maintenance. Starting from a mature A form, perturb only voltage or local conductance for 16–64 ticks, then remove intervention. Search a limited set of perturbation patterns (global pulse, localized patch, boundary pulse, selected feedback path); count interventions as discovery search and freeze one protocol for confirmation. No continued cue, controller mutation, or changes to environment between arms. After washout, amputate comparable fragments from A and B, and measure whether regenerative targets differ.

Critical tests:

- Genome hashes equal throughout. Snapshot and inspect all possible persistent state channels, including environmental gradients and scheduler state.
- Transplant matched surviving patches into identical fresh environments, preserve physiology vs reset physiology. Clear extracellular signals and any stimulus flags.
- Preserve geometry but swap voltage/slow-state vectors between forms where mapping permits; control with random same-marginal state swaps.
- Compare tissue turnover at 10%, 25%, 50% cumulative replacement over time, with topology and resource policy held fixed. Track original cell IDs rather than assuming turnover occurred.
- Test repeated damage cycles (at least 3). Alternative stable form must persist without stimulation and regenerate repeatedly.
- Use sham pulses and energy-matched nonspecific disturbances. A switch caused solely by physical survival of a particular cell type is not proof of electrical memory; use matched composition and residual morphology controls.

E1B requires both alternatives to score ≥0.7 through three lesion cycles, with a signed B-minus-A match outside a frozen ambiguity band and a substantial change from sham. Repeated lesions within one lineage remain repeated measures. Cross voltage-only and slow-state-only interventions during induction, maintenance and recall. Require restoration controls and exclude storage by a small surviving patch before claiming distributed memory. A pulse may trigger a switch stored elsewhere. Classify switching between pretrained targets as learned multistability. Test acquisition of arbitrary new shapes separately.

### 6.5 E1 deliverables

`TissueWorld`, `VoltageField`, `CellPolicy`, `LesionProtocol`, and state-swap/replay tools. A raylib viewer can display occupancy/type, voltage heatmap, regulatory channels, gap junctions, energy, lesion regions and target score; hotkeys only emit logged interventions when the run is explicitly interactive. Export voltage and morphology time series at key checkpoints. Document alternative-attractor persistence even if memory cannot be attributed to voltage alone.

## 7. Stage 3: E2 evolutionary competency ratchet (priority experiment)

### 7.1 E2A: Minimal sorting benchmark

Before evolving full tissues, reproduce the principle of Shreesha and Levin's 2023 artificial embryogeny model with a transparent benchmark. The published experiment uses a positional ordering task and a separate developmental competency parameter; exact replication requires following the paper's methods and supplement. The following is an independently specified minimal analogue, not an exact reproduction.

Genome is a permutation of unique ranks 0 through n−1 with n = 32 or 50 and comparison budget k. Mutate by exchanges or segment reversal. Use F = 1 − inversions / M. Score before and after development. Start with perfect, reversed and random fixtures.

Arms: A direct fixed k=0; B fixed k=8; C evolvable k in [0,64]; D draws k independently from a frozen pilot C distribution. Use local comparison-and-swap; all attempts charged, including ineffective ones. Add a compute-matched arm that can spend the development budget on more genetic mutation/evaluation instead. Measure structural fitness, phenotype fitness, competence allele, mutation acceptance, search work to threshold 0.9, and mutation neighborhood statistics. Run 1000 generations or fixed total work, whichever first; pilot 100 generations, population 64. Repeat at multiple n and cost for comparisons. Sorting is an externally specified single objective and cannot establish broad intelligence.

Use unique ranks throughout. Let `M = n(n−1)/2` and `S` count swaps of adjacent inverted pairs. Every such swap removes exactly one inversion because the two entries keep their order relative to every other entry. This gives an exact check for every scored genome.

```text
F_after − F_before = S / M        with 0 ≤ S ≤ min(k, initial inversions)
```

| Length | Pairs | Maximum direct gain at k = 8 | Maximum direct gain at k = 64 |
|---:|---:|---:|---:|
| 32 | 496 | 0.01613 | 0.12903 |
| 50 | 1,225 | 0.00653 | 0.05224 |

Freeze the comparison order and distinguish attempts from successful swaps. The [motivating paper, Methods §§2.3–2.6](https://www.mdpi.com/1099-4300/25/1/131), describes competency using bubble-sort swaps. The plan charges attempted comparisons, so these bounds can be loose. If all candidates instead receive the same number of successful swaps up to sorting, the score becomes `min(1, F_before + k/M)`. A ranking-based selector then sees exactly the same order below saturation, even though the population can reach 0.9 sooner.

Use a cyclic left-to-right scan beginning at index zero. Charge failed comparisons too. Evaluate each archived genome at k=0, 8 and native k. Report rank reversals, work and successful swaps. Use any contemporaneous shuffled C values only as paired diagnostics. This benchmark checks the ledger and direct developmental effects.

### 7.2 E2B: Modular developmental worlds

Construct a small 24x24 or 32x32 tissue arena using E1 components. Each genotype has two separate parts:

- `G_structure`: 8–32 developmental tokens describing seed states, cell-type tendencies, connection and differentiation biases. Never encode an externally indexed target image in the agent's observations. Begin with fixed-length vectors; permit bounded duplication/deletion in a separate arm.
- `G_competency`: shared local controller parameters, slow-state time constants, plasticity/modulatory parameters, and local resource tradeoffs. Evolve both with independent mutation rates. Costs for parameter storage and execution are explicit.

A developmental task scenario provides a local seed, resources, obstacle geometry, interaction affordances and initial cues. Run fixed growth/operation budgets; evaluate externally. Develop one scenario in a lifetime, then present damage or a changed condition. Retain inherited genotype, not trained physiological state, unless an explicit inheritance arm is enabled.

Four primary populations:

| Arm | Controller | Adaptation |
|---|---|---|
| A passive | Fixed feedforward local mapping | No state-dependent repair beyond fixed local rules; evolves structure only |
| B reactive | Evolving local mapping, explicit feedback | Can correct local disturbances, no slow memory/plasticity |
| C adaptive | Evolving controller with slow state or local plasticity | Learns or adapts during lifetime |
| D compositional | Same as C plus bounded local reusable module calls | Shared control modules can be reused in different contexts |

B should have similar parameter capacity to C using nonplastic recurrent controls where possible. Distinguish local feedback (already a kind of competency) from lifetime learning. D starts with one module and may duplicate a controller subgraph, change wiring or reuse it. A module has typed inputs/outputs and bounded runtime; it cannot access other modules except local message ports. Begin with a maximum of 8 modules, 32 state variables total, and depth 2 calls, no recursion. Each module invocation is charged. In the main comparison, do not grant D a manually curated library not available to others; an engineered-library arm may quantify the value of prior information separately.

### 7.3 Task suite and progression

Every task is implementable through common local observations and actions. Begin with two tasks at a time; do not implement every one before obtaining initial results.

| Family | Environment / objective | Measure | Scaling variable |
|---|---|---|---|
| T1 maintenance | Patch survives fluctuating resource distribution | Survival and resource efficiency | fluctuation amplitude and timescale |
| T2 repair | Damage or obstruction after growth | functional recovery | lesion size, location, repeated injuries |
| T3 transport | Source and sink separated by obstacles; transport via agents or local transfers | delivered resource, loss | distance, bottlenecks, branching |
| T4 locomotion | Motile cluster moves toward variable resource | net uptake/displacement | obstacle novelty, moving source |
| T5 construction | Build path between local terminals; conduct resource along path | throughput, construction cost | gaps, multiple sources/sinks |
| T6 coordination | Two or more separated resource types must be combined in time | completed conversions | dependency depth, delays |

Implement T1 and T2 first. T3/T5 use a graph of adjacent cells with finite transfer capacity; throughput is credited only for units actually received by sinks. T4 uses movement on lattice, no teleportation. T6 requires conversions using conserved input tokens, not a fitness bonus for co-location. Task IDs and global target descriptors are not observable except fixed local cues; a controller must infer from local conditions.

Predeclare rounds R0–R3: base tasks T1/T2; R1 adds unseen damage and transport; R2 adds novel geometry and coordination; R3 combines independent tasks with resource scarcity. Train on random scenarios from each round, keep previous task samples (25% episode budget) to assess retention, and test held-out generators and recombinations. For independent confirm runs, use a fixed round transition by work budget rather than success-triggered promotion; optional curriculum variant advances after a gate but cannot be used to claim spontaneous OEE. Use the same exogenous progression across arms.

### 7.4 Evolution and fair comparison

Start population 64, offspring 64 per generation, tournament size 3, elitism 2. Structural mutation: token perturbation or duplication/deletion (if allowed); controller mutation: Gaussian noise sigma 0.1, edge/module mutation 0.02. Tune rates once in pilots, compare matched mutation effort per mutable parameter and per offspring. Preserve ancestry, genotype hash and costs. No crossover initially. If using archive-based selection, keep the same archive protocol for all arms; primary selection uses task scores and fixed resource cap only.

Match mainline history work across arms. Reserve a separate fixed W for each diagnostic branch. Calibrate the per-round budget from pilot B with e.g. 20 generations and 3 episodes per individual; target 4 rounds of that budget initially, then scale if justified. A also gets a compute-matched evolutionary-search arm that can use savings for additional mutations/evaluations. Secondary comparisons match evaluated offspring count and wall/CPU time. Separate test-probe budgets and run identical probes on periodic archives for all arms. Record any task switching costs.

Pseudo-code:

```text
for each replicate and arm:
    population = initialize(seed, arm)
    for round in frozen_round_schedule:
        while round_work_remaining:
            scenarios = next_training_scenarios(round, shared_env_seed)
            evaluate population with ledger and same task protocol
            select parents from training results only
            offspring = mutate(parent.structure, parent.controller)
            evaluate offspring under remaining work cap
            replace by specified selection policy
            checkpoint elites and random lineage samples at work milestones
        freeze candidate archive; run held-out diagnostic probes separately
        sample mutation neighborhoods and preserve complete results
```

Avoid evaluating an arm's last partial batch differently: stop before a complete evaluation if work is insufficient and report unused budget. If dynamic episodes have variable cost, allocate fixed per-candidate maximum and use exact charged work, but truncate symmetrically; penalize incomplete tasks only per predeclared scoring.

### 7.5 Ratchet measurement and intervention

#### 7.5.1 Direct test of future adaptation

R0–R3 change the task, difficulty, and accumulated experience together. An increase across those rounds cannot establish that later lineages have become better at evolving. The same issue arises if the first time a task is *tested* is counted as its first *acquisition*. A useful precedent is the [digital evolution study of adaptation to familiar and new environments](https://pmc.ncbi.nlm.nih.gov/articles/PMC11725885/), which measured future adaptation separately from mutation neighborhoods and found that the two types of environment could favor different mechanisms.

#### 7.5.2 Paired comparisons

1. **Choose one contrast.** Start with reactive B versus C with *one* specified addition, such as slow state. Match useful controller capacity, input history available from the world, initialization, optimizer tuning effort and total charged work. Give B a real opportunity to spend its savings on offspring. Test plasticity separately and compare D to C for module reuse. A remains useful for measuring the value of feedback.
2. **Save early and late founders.** At two fixed work milestones, for example after R0 and R2, take one genome per arm and seed by a training-only rule with deterministic ties. Initialize each diagnostic population as copies of that genome, with fresh physiology and environment. This estimates future adaptation from a selected founder. A separate whole-population replay would include standing genetic diversity.
3. **Give all founders the same fresh challenges.** Reserve a small panel of distinct functional objectives absent from every history. Use one independent branch per objective. Each branch has training scenarios and a sealed evaluation generator. Pair the scenarios across arms and milestones. Branches never feed the main lineage or each other. Keep returning tasks, new instances of a familiar task, and genuinely new objectives in separate results.
4. **Measure the starting point.** Test the founder through a full lifetime with adaptation enabled before any new selection. Compare a branch with mutation and selection to one with the genome frozen under the same external schedule. Restart every scored lifetime from the declared inherited state. Apply the behavioral pass/fail rule to both. Apparent acquisitions in the frozen branch would expose noisy threshold crossings or hidden inheritance.
5. **Fix the opportunities and follow-up.** Allow the same additional work per branch. At the final checkpoint choose a winner by training score only and trace its direct ancestors at the preceding two equal-work checkpoints. Score all three from fresh starts on held-out cases. Require actual descendant births for a heredity claim. Reserve those two follow-up intervals for every arm. Score later discoveries separately as awaiting follow-up.

**Primary outcome.** For each seed at the late milestone, let `Y` be the fraction of all scheduled objectives for which the founder clearly failed, a genetically changed descendant passed, and the same lineage passed at both subsequent checkpoints while meeting fixed earlier-skill requirements. Count each objective once. Freeze pass and fail margins, the treatment of ambiguous scores, and the earlier skills in advance. The denominator includes every scheduled objective. Record entry successes separately. This measures retained acquisitions per fixed opportunity and budget in a selected lineage.

| Question | Comparison | Evidence it would support |
|---|---|---|
| Which system is most useful? | Entry and final held-out coverage, plus work to sustained success with entry successes at zero and unsolved cases charged the cap | Immediate transfer and practical efficiency |
| Does C deliver more new heritable solutions? | Paired mean of `Y_C − Y_B` at the late milestone, with a retention safeguard | H3 for the tested panel and budget |
| Does that advantage grow with experience? | Compare the late C–B difference with the early C–B difference on the same panel. Also require C itself to improve | Evidence for increasing acquisition ability, subject to comparable room for improvement |
| Did an earlier skill help a later one evolve? | Intervene during the search for the later skill and separately during its final test | A specific causal route to cumulative improvement |

Report how many tasks were already solved and the distribution of starting scores. Check floor and ceiling effects in pilots with separate tasks. If the arms have very different room to improve, the fixed-denominator result still describes yield, but an intrinsic evolvability ranking is unresolved. A secondary analysis can use tasks both founders failed, with its narrower population made explicit. Never select a convenient subset after seeing descendants.

#### 7.5.3 Testing reuse during search and execution

Also cross ancestral and evolved controllers with ancestral and evolved structures. Record incompatibilities separately. Disabling a component in a successful descendant tests whether the descendant needs it *now*. A shared power supply would pass that test too.

For a nominated dependency X → Y, branch from the same pre-Y ancestor. During search, compare selective blockade of X with a cost-matched sham. Remove direct rewards for performing X from both diagnostic branches so that disabling it carries no automatic scoring penalty. At evaluation, test descendants from both histories with X available and blocked, including restoration of X. Match unrelated abilities, viability, input bandwidth, and expenditure. A broad collapse or incompatible transplant makes attribution inconclusive.

- A loss only when X is blocked at test supports dependence in execution.
- Less acquisition when X was blocked during search, with X restored for both final tests, supports a contribution to discovery. Check whether an unrelated edit of similar severity gives the same result.
- For two successive cycles require X → Y → Z along one ancestry, with each link supported separately, retention, and transfer to a fresh combination. Report the fraction of independent runs qualifying. Two isolated successes or two branches using X are different findings.

Use the 25% old-task allocation for diagnostic clones only. A training replay arm measures retention with rehearsal separately.

#### 7.5.4 Survival, local novelty and realized acquisition

The mutation metric factors exactly as `nu_screen = P(viable) × P(novel | viable)`. Raising viability from 0.50 to 0.80 with the conditional novelty probability fixed at 0.02 raises nu_screen from 0.010 to 0.016. That is a 60% increase with no change in novelty among survivors. The extra viable variants may be valuable. They alone cannot resolve the robustness-only explanation in H3.

Report both factors, their joint rate, and the joint rate that also preserves designated prior abilities. The conditional fraction is undefined with no viable draws. Compare identical structural edits where the representation permits, then report each arm's native mutation operator separately. Controller-only mutations have no natural counterpart in fixed A. A one-generation mutant screen measures accessibility. Confirmation of descendant persistence requires actual descendants.

**Initial design.** Use R0 and R2 for the founder draws, slow-state C versus B, and ten sampled genomes per run for separate neighborhood diagnostics with 32 draws per applicable mutation type. The primary founder is the training winner. Break ties by stable ID. Use the same fixed panel within each paired seed block. Use common R0 anchor skills throughout. Pilot delayed conditional routing and ordered delivery through a changing bottleneck, with observations restricted to local signals. For the narrow history comparison use maintenance and repair in R0, simple transport in R1 and obstacle detours in R2. Defer coordination in training until after these forks. Reserve their defining rules from all mainline training. Require an interface-matched positive solver and measurable room for improvement before confirmation.

At fixed branch work W evaluate the final winner and its ancestors at W/2, 3W/4 and W. Require a changed genome by W/2 and a descendant birth in each subsequent interval. Require all three to pass the objective and anchors. Divide qualifying objectives by all scheduled objectives. Bound missing results both ways before any decision. Define δ in fraction-of-panel units. Use §3.4 for the primary late C−B contrast and retention tolerance. Test change in advantage next in a fixed order. Freeze W, panel, margins, operating costs, branch count, seed blocks and analysis before opening the confirmation generator. Report full search cost including diagnostic evolution separately from evaluation-only work. A positive acquisition result alone does not earn a ratchet claim.

### 7.6 Failure matrix and decision rules

| Observed result | Next action |
|---|---|
| Sorting identity or work invariant fails | Repair and repeat engineering checks. A valid scientific null leaves E2B open. |
| B beats A, C adds no gain | Use reactive materials; reduce complexity, test task diversity |
| C beats A only at equal generations | Count as extra lifetime compute, not improved search efficiency |
| Competence masks mutations | Reduce correction strength, introduce temporary release of homeostasis, measure novel mutant survival |
| D grows modules without new capabilities | Charge storage/execution, remove module-count reward, test ablation |
| Gains disappear on held-out tasks | Treat as overfit, revise task generator once, use fresh confirmation split |
| True multi-round gain | Promote only the causally supported components to Stage 4 |

### 7.7 E2 deliverable

Report the paired late acquisition difference, entry coverage, losses, follow-up, earlier-skill retention, decision intervals and the early-to-late interaction. Include genotype vs phenotype trajectories, work-to-threshold survival curves, innovation curves, mutation-neighborhood distributions, retained competencies, lineage dependency diagrams, controller/structure transplant effects, and a decision on H3. Store the top 5 and randomly selected 5 checkpoints per replicate for downstream material reuse. A bounded null at equal work is an acceptable final result for this stage.

## 8. Stage 4A: E6 stress-sharing ecology

### 8.1 Ecological model

Use a 64x64 lattice, initial 64–128 independent agents, local controllers from Stages 1–3 or engineered controls. Allow resource movement, reproduction, death, local adhesion and selective communication; no organism-level identity is supplied to controllers. Environment has food A, feedstock B and waste, with local sources and sinks. Each agent maintains preferred ranges for energy, structural integrity, waste exposure and optional resource ratio. Compute local nonnegative errors normalized to [0,1]: `e_i^k=clip(distance(y_i^k, target_interval_i^k)/scale_k,0,1)`.

Share a distinct stress state for each channel:

`s_i^k(t+1)=clip((1-lambda)*s_i^k + lambda*e_i^k + D*sum_j g_ij^k*(s_j^k-s_i^k),0,1)`.

Initial lambda=0.1, D=0.1, g in [0,1]; enforce `lambda + D*sum g <= 1`. Symmetric conductance baseline; asymmetric signaling is a later variant. Keep own stress and communicated stress separate in observations to avoid erasing local source information. A controller can respond with resource transfer, motility, local repair, adhesion or changed connection. Messages and actions have explicit costs. Sharing has no direct fitness reward.

Resource tradeoffs: A replenishes diffusely; B available at sparse sites; both needed for division. Set initial reproduction threshold energy 1.6 plus B>=1, offspring receives half remaining energy and one declared inherited resource allotment, cost charged. Maintenance and waste accumulation create genuine tradeoffs. Introduce exogenous environmental disturbances at randomized times. Use nonstationary disturbances only in designated arms; stationary controls establish baseline ecology.

### 8.2 Comparisons

- S0: no message or stress sharing.
- S1: fixed uniform local coupling.
- S2: adaptive coupling for stress channels.
- S3: adaptive generic messages of equal bandwidth and cost, with no explicit stress semantics.
- S4: shuffled stress messages with same marginal distribution and timing, disconnected from actual sender need.
- S5 diagnostic: global aggregate stress oracle, explicitly nonlocal upper baseline, not eligible for emergent-agency claims.

Each arm has same initial resources, genotype capacity where possible, input bandwidth, maintenance cost rules, and compute budget. In communication-disabled controls, report both savings-allowed and cost-matched sham versions. Allow evolution to alter target ranges only if resource survival provides a counterpressure; otherwise agents can choose to report zero stress. Track actual physical deficits separately from communicated stress.

### 8.3 Primary probe: distant compensation

Choose pairs of sites at graph distances 1,2,4,8,16. Damage local resource inflow at source site; observe distant actions and recovery. In cloned replay, block the candidate message path, block only distant compensatory action, or apply sham blockade elsewhere. Hold resources, total message capacity and exogenous environment equal. Quantify extra resource delivered or integrity restored at affected site by remote actions, not simply stress correlation. Vary delay and resource scarcity. Compute horizon from the last distance with reliable compensation above a pilot-frozen minimum.

Also record lineage diversity, mixing, component sizes, modularity, synchronization (mean pairwise state correlation), stress gradients, cooperation vs competition, and per-capita cost. A large connected graph with no complementary behavior is not collective intelligence. Track whether stress reduces source deficit or simply spreads error everywhere.

Pilot 6 seeds/arm, 10k ticks, grid 48–64, max 512–1024 agents; confirm at fixed work with 30 seeds or powered sample. Test no-diffusion and neutral diffusion fixtures. E6 gate: adaptive sharing outperforms uniform and shuffled controls on held-out compensation or resource recovery, with causal message ablation; horizon increases without synchronized collapse. If generic messages outperform stress semantics, keep generic messaging and report that stress-specific mechanism was not supported.

## 9. Stage 4B: E3 expandable selves

### 9.1 Do not program the desired hierarchy

Use E6's agents and allow dynamic, local, costly bonds. Each edge is a bilateral agreement with type, strength, age, conductance, resource-transfer permission and maintenance cost. Proposals created from local observations, accepted by both endpoints, dissolved by either. Initially only neighboring cells can bind; later graph embodiment may allow nonlocal links with length/bandwidth costs. No `organism_id` in observations, no group-wide reward, no group reproduction primitive. The analyzer may assign retrospective group IDs for measurement only.

Create task environments where spatial coordination has value: distributed resource sources, barriers, delayed conversions, moving disruptions. A useful collective may require a division of labor: acquire A, transport A, acquire B, convert A+B, protect conversion sites. Use a fixed mass-balance conversion rule (e.g., 1 A + 1 B -> 1 product + declared waste) and credit actual resource products, not nominal task completion. Agents can trade resources without knowing a collective's identity. Birth/death and migration allow boundaries to change.

### 9.2 Organization detection

At snapshot intervals build a weighted interaction graph from sustained resource transfers, communication, adhesion and causal action dependencies over sliding windows (e.g., 128–512 ticks). Propose candidate groups using connected components after thresholding, followed by optional multilevel community detection with fixed parameters. Use multiple window lengths and compare to degree-preserving rewired nulls. Graph modularity alone is not agency.

Candidate tracking: match groups between windows by membership overlap, shared lineage, spatial continuity and behavioral signature; handle splits and merges as events. Persistent identity requires function and interaction signature continuity despite turnover, not just shared IDs. Track normalized Jaccard overlap, birth/death, membership changes and duration. Groups may overlap; if a partition method cannot represent overlaps, label this limitation and use explicit candidate lists for causal tests.

### 9.3 Intervention-supported group criteria

Each candidate is tested in cloned state:

1. Isolate constituents while preserving per-agent resource availability and local task interface as closely as possible; compare total performance to intact group.
2. Disrupt candidate-specific interconnections, compare to random equal-cost edge removals.
3. Replace fraction of constituents with matched new agents or remove/recruit naturally; examine retention of collective function.
4. Perturb one region and test coordinated compensation by other regions.
5. Challenge group with a novel task and compare to sum of independent controllers and a passive synchronized network.

Declare a Level-1 candidate only if it persists >=4 windows, has substantial turnover or replacement tolerance, shows complementary behavior not explained by more agents, and causal intervention damages group-level task performance. Initial threshold: >=0.10 normalized task synergy beyond strongest matched isolated/rewired baseline, with uncertainty assessed across independent seeds. Compare equal population count, work, resources, observation and time. A collective can be a real functional agent without reproducing; classify collective reproduction separately.

Level-2 candidate: identify Level-1 groups independently; construct graph of between-group resource/message interactions; propose supergroups; test group-level partition and replacement without destroying lower group internals; demonstrate a task impossible or much less efficient for independent Level-1 groups under matched resources. Repeat criterion at higher scales, no fixed maximum imposed except computation. Do not count graph community hierarchy as functional hierarchy without these interventions.

### 9.4 Optional individual-to-collective evolution transition

After groups exist, observe natural fission, budding, and reassembly. For collective heredity, track parent group signature, daughter signature and group-level competency retention across repeated splitting events; compare to random aggregations and shared individual-genotype explanations. Do not grant group reproduction as the default. A later explicit multilevel selection arm may select groups by ecological output and reproduce them; label it engineered multilevel evolution, not spontaneously emergent individuality.

### 9.5 E3 outcomes

Primary outcomes: number of independently validated organizational levels, collective task synergy, persistent boundaries, horizon and turnover tolerance. Run at three population budgets (128,512,2048 if affordable), equal per-capita resources and separate fixed-total-resource sensitivity. Increasing levels with size alone is not evidence of adaptive scaling. If large homogeneous blobs dominate, first test costs of long-range communication, heterogeneous resource distributions, finite bandwidth and local selective coupling. Do not inject a bonus for modularity or arbitrary group size. If none work, report collapse regime and revisit primitives.

## 10. Stage 4C: E5 artificial Anthrobots (recontextualization)

### 10.1 Materials and factorial design

Select frozen genomes/controllers from Stage 3 or 4 using a declared rule: top and median performing lineages, plus random survivors; do not select based on recontextualization test. Obtain matched unevolved controls (same architecture, weight distribution, parameter count), shuffled-controller controls preserving marginal weights, and evolved but task-specialized controls. Test genotype only and genotype+acquired state separately. Do not mutate during the core assay.

Reassemble 16, 32, 64 or 128 cells in predeclared initial conditions: disconnected singletons, compact clusters, ring, random sparse patch, elongated strand, mixed cell types, random adjacency, original configuration. Preserve total energy and resource budgets; control for geometry with matched random genomes. If acquired state is retained, use same physiological state distribution in controls where feasible. Move agents into fresh environments to eliminate external memory.

Test locomotion, repair, transport, cooperative construction and kinematic assembly. For assembly, environment contains finite loose cells of known genome; group may push, bind or collect them via ordinary local actions. A new aggregate counts only if physically separate, stable, performs an independent task, and is not just debris. Track donor cells and material usage. No free manufacturing of cells. Multiple assembly cycles require replenished material explicitly reported; kinematic assembly is not equivalent to autonomous biological replication.

### 10.2 Novelty criterion

A new organization qualifies as a novel competency when it solves a predeclared held-out task not solved by its source organization under equal conditions, and beats unevolved, shuffled and geometry-only controls. Test after reinitializing state to distinguish inherited controller competency from retained physiological memory. Test cross-lineage mixtures separately; compare to equally diverse random mixtures. Record whether source competency remains accessible after reassembly.

Use a blocked factorial (material source x arrangement x state inheritance x environment). Pilot 6 lineages per class, 4 arrangements, 3 environments, 3 seeds each; expand after power analysis. Treat independent evolved lineages as replicates, not every reassembly trial. Correct multiple testing; freeze nominated combinations for confirmation. E5 pass: reliable new capability attributable to evolved material, not initial geometry alone. An informative negative is that evolved material is highly specialized and loses function on reassembly.

## 11. Stage 5: E8 morphogenetic hypergraphs

### 11.1 Integration strategy

Reuse the existing hypergraph engine only through an adapter; inspect its actual API before committing to a storage layout. The interface below is a proposed design, not a claim about existing implementation. If integrating costs more than building a small indexed prototype, begin with the prototype (up to 1k vertices); use the same common evaluator and migrate later. Do not require recursive hypergraph support or arbitrary global pattern matching in v1.

A typed hypergraph `H=(V,E)` has vertices with controller state, energy, type and local ports. Each hyperedge has unique ID, ordered or role-labeled endpoints, type, bounded conductance, message buffers, resource capacity, creation cost and age. Begin with arity 2–4, max incidence degree 8, max 1024 vertices and 2048 edges. These are safety/performance caps; log hits and vary them in scaling tests.

Represent adjacency with stable integer handles, generational IDs, packed structure-of-arrays for vertex states, edge endpoint arrays, free lists and reverse incidence. For graph matching, index by edge type and local incidence, not global scan. Each vertex observes its incident edge summaries and local endpoint states only. Hyperedge communication uses a declared aggregator (mean, sum with normalization, role-directed message, or finite-capacity transfer). For passive diffusion on a hyperedge `e`, use `g_e*(mean_e(v)-v_i)` for each incident vertex; contributions sum to zero for equal weights. Adaptive directed messaging is a separate paid action. Physiology and topology co-evolve.

### 11.2 Local action and rewrite model

In v1, vertex policy chooses from a finite, typed action vocabulary:

```text
NOP
SEND(edge_id, channel, value)
TRANSFER(edge_id, resource, amount)
SET_CONDUCTANCE(edge_id, bounded_value)
SPAWN(type, inherited_state_fraction)
JOIN(local_endpoint_handles, edge_type)
LEAVE(edge_id)
CHANGE_TYPE(vertex_id, new_type)    # self only initially
DUPLICATE_MODULE(local_module_id)
DIE
```

Actions reference only locally observable handles. `JOIN` requires consent or declared edge-type rule; no arbitrary global handle access. `SPAWN` pays creation cost, requires local feedstock, inherits bounded genome/controller, and creates a new local edge only when paid. `DIE` releases resources by explicit ledger. Structural rewrites are transactions: validate incidence, types, energy, quotas, permissions, and nonoverlapping write set; then commit atomically or reject. Rejection consumes search work. Multiple concurrent edits resolved by deterministic priority; no dangling edges or stale handles. Maintain event DAG (parent event IDs and affected objects) for causal lineage, separate from physiological graph; avoid treating temporal causality as identical to edge adjacency.

In v2 allow bounded local rewrite programs with typed match patterns of up to 4 vertices and 3 edges, guard predicates on state, and edit sequences <=8 operations. Use a fuel-limited interpreter, no recursion, unrestricted allocation or global searches. Evolve program tokens and local parameters. Count matching attempts and interpreter instructions. Add higher-order rewriting only after v2 shows meaningful functional repair; use immutable versioned rule definitions and bounded rule-creation costs. No arbitrary exponential rule expansion.

### 11.3 Functional identity benchmark

Build small computational organizations with fixed sensor/actuator interface. Start with three tasks: two-bit XOR or parity, delayed copy, and conditional routing of resource tokens. XOR alone is a trivial diagnostic, not adaptive intelligence. Train or evolve networks to perform them; then combine into task chains. Input ports remain stable environmental interfaces independent of vertex IDs. Output score compares actual outputs to held-out sequences or delivered resources. No evaluator error vector is provided unless training mode explicitly allows local feedback.

Damage tests: remove random vertices (10–30%), targeted relay edges, specific high-centrality nodes, split graph, or add misleading edges. Compare exact template repair (oracle baseline), no repair, random paid rewrite, fixed local repair and adaptive local repair. Preserve external ports and equal surviving resource budgets. Repeat across topologically different initial networks solving same function. After damage, measure behavioral error and recovery while tracking graph edit distance / graph isomorphism. A functionally equivalent new topology should perform held-out sequences and differ by more than mere vertex relabeling; use exact isomorphism for tiny graphs and conservative graph fingerprints plus sampled verification for larger ones.

Challenge v2: allow topology mutations during life and select for maintaining function under changing resource conditions. Separate acquired state from inherited rule changes. Test whether a system can replace a previously useful subsystem with an alternative cheaper one without losing the other competencies. For a true functional repair claim, remove exact templates and compare to controller-only adaptation with fixed graph; demonstrate edit ablation impairs recovery.

### 11.4 Scaling and failure prevention

| Risk | Mitigation / observation |
|---|---|
| Graph becomes dense homogeneous blob | Charge edge maintenance and bandwidth; cap arity/degree; measure functional modules, not size |
| Fragmentation | Require actual transport/task dependencies; track component viability and interactions |
| Exponential expansion | Resource conservation, transaction quotas, fuel and node caps; count cap hits |
| Rewriting search dominates | Local indexed matching, bounded patterns, profile candidate attempts |
| Template memorization | Held-out topology, port mappings, lesions, and function families |
| Self-modification destroys skills | Track preservation and lineage; allow local redundancy/repair, not automatic global rollback in ecology |

Start 64–128 vertices, 256 edges, 1024 ticks/episode; expand to 512/1024 vertices only if profiler and baseline performance justify it. Gate: adaptive rewrite arm restores >=80% of prelesion held-out performance after 20% node loss in a nontrivial fraction of trials, beats matched no-repair/random/fixed-topology controls, and produces independently verified structurally alternative solutions. Apply the immediate-loss and recovery controls of §6.3. Require evidence that blocking the new route removes recovered function and restoring it rescues performance relative to an irrelevant edit. Freeze exact thresholds after pilot. If functional repair works only with hardcoded templates, stop expansion and revisit E1/E7. If repair works, integrate stress sharing and competency modules behind optional feature flags, test each alone before combinations.

## 12. Stage 6A: E9 search across embodiments

### 12.1 Research question

Are some adaptive competencies accessible through multiple very different substrates, and can a causal organizational motif be transferred without copying a complete implementation? This is a computational question, not a test of nonphysical pattern ingress. Similar behavior can result from ordinary shared mathematical structure.

Choose three mature competencies: delayed memory, distributed repair and coordinated resource routing. Start with GRN, CA and graph/hypergraph adapters; add chemistry or programs only when the shared interface is valid. Use fixed action/observation semantics, normalized time/latency and measured compute budgets. A substrate that cannot express a task interface is not a failed solver; record it as not applicable.

### 12.2 Discovery and transfer protocols

For each competency, independently search each compatible substrate at equal work with the same training and held-out problem families. Include random discovery, evolutionary search and engineered baseline. For each successful system, record its input/output behavior, perturbation response, dependency graph, memory timescales, feedback motifs and coarse state transitions. Identify candidate motifs by intervention, not only statistical correlation.

Construct a portable competency specification:

```yaml
id: delayed_memory_v1
ports: [write_signal, recall_signal, response]
state_requirements: [persistent_distinguishable_state]
behavior_contract: {delay_min: 32, delay_max: 128, accuracy_min: 0.8}
causal_requirements: [write_changes_state, reset_removes_memory, recall_depends_on_state]
resource_limits: {work_max_per_episode: 20000}
```

This is an illustrative schema, not a measured implementation. The abstract spec may guide the target search but cannot contain source-specific weights or hidden outputs. Compare four arms: target search from scratch, target search with matched generic structural prior, motif-guided target search, and direct parameter copying where meaningful. Match the cost of extracting and translating motifs, reporting both amortized and first-transfer cost. Test negative controls by scrambling motif edges while keeping degree and parameter count. Test held-out interfaces and perturbations after transfer.

E9 success: motif-guided transfer reliably reduces work to confirmed competency or improves performance at equal work in at least two different substrate pairs, and the predicted causal dependency survives intervention. If only tasks with nearly identical dynamics transfer, record that narrow result. Functional similarity across substrates is not sufficient evidence of a common mechanism.

Deliver `competency_contracts/`, source-to-target translation recipes, causal motif records and transfer matrices. Treat the library as a scientific result first; using it in evolution is a separate engineered-prior treatment.

## 13. Stage 6B: Integrated open-ended adaptive ecology

### 13.1 Integration principle

The final experiment should not be a kitchen sink. Build from the simplest earlier substrate that demonstrates the necessary mechanisms. Default to the lattice ecology if hypergraph repair fails or is too expensive; use the hypergraph world only if E8 supplies a real advantage. Enable only individually tested capabilities and add them factorially. No external archive-driven fitness or continuously increasing curriculum in the primary ecological run.

An agent inherits a bounded local controller, a structural/developmental specification and optional reusable modules. It can acquire resources, maintain itself, build or dissolve local connections, exchange information, reproduce, learn and repair. The local physical environment defines opportunity, not a global task score.

### 13.2 World mechanics: a minimal constructive ecology

Three conserved abstract feedstocks `A,B,C` enter at explicit localized sources. Agents may move, store or transfer resources and construct durable artifacts or conduits with costs. Start with a small fixed set of reactions (example: A+B -> product P + waste; P+C -> structural material S + waste, with masses and energy changes declared in a reaction table). A product can enable more efficient local conversion, storage or transport, but only through observable physical properties. Each action has a capacity and maintenance cost. Durable structures persist beyond the cell that constructed them, can obstruct or aid other agents, and can decay or be dismantled with loss.

Do not initially permit evolving arbitrary reaction stoichiometry. Later, if artifact diversity proves limiting, allow new typed compositions of existing reactions as bounded local programs: no free energy, no new undefined matter types, no unlimited throughput. A composition must be physically realized in a local structure and pay construction/operation cost. Evolution can invent organizations within the material semantics; the researcher must not hand-code an ever-growing menu of high-level skills to guarantee novelty.

Environmental structure creates opportunities for niches: source geometry, periodic but randomized resource variation, finite transport radius, construction opportunities and waste removal. Primary runs use a fixed stationary generator and bounded supplies. Secondary runs may have scheduled changes, with a stationary control and declared exogenous novelty. Track resource input per tick, total work, density, deaths and unused resources. Increase world size only as a separate scaling experiment, not automatically when novelty declines.

### 13.3 Inheritance, reuse and novelty opportunities

Individual birth inherits genetic parameters and permitted local module definitions. Acquired physiological state is inherited only according to a declared fraction; default comparisons include reset and partial state inheritance. Material artifacts persist in environment as ecological inheritance and are independently tracked. Horizontal exchange is a later arm: copying a module requires actual communication, encoding and resource costs, receiver consent and type compatibility. No direct transfer from the evaluator archive.

Allow bounded module duplication, mutation, composition and deletion, with costs. Start with max 8 modules per controller, 32–64 state variables and finite instruction budget; compare an expansion arm that relaxes caps at explicitly increased cost. There is no reward for genome length, number of modules or hierarchy depth. When caps are reached, record whether the constraint genuinely prevents a viable innovation; do not silently expand the cap mid-confirmation.

Potential positive feedback: evolved repair supports more reliable resource conduits; conduits allow specialization; specialization enables new resource-processing organizations; these organizations may create a new ecological niche for other lineages. This is a hypothesized chain, not a scripted sequence. Competencies must be detected retrospectively and challenged in clone-based assays. For every claimed innovation, establish its functional dependency and relation to earlier abilities.

### 13.4 Main factorial study

| Arm | Material competency | Communication | Constructive topology | Module reuse |
|---|---|---|---|---|
| O0 | Reactive fixed baseline | Fixed local | Fixed affordances | No |
| O1 | Adaptive | Fixed local | Fixed affordances | No |
| O2 | Adaptive | Selective | Fixed affordances | No |
| O3 | Adaptive | Selective | Adaptive structural edits | No |
| O4 | Adaptive | Selective | Adaptive structural edits | Yes |
| O5 | As O4 | As O4 | As O4 | Plus paid horizontal transfer (optional) |

These are cumulative arms, not a complete factorial. For causal attribution, add leave-one-out ablations of the successful final arm (remove adaptation, selective communication, structural edits, or reuse individually), with costs and interfaces matched as far as possible. If resources constrain runs, begin O0/O1/O4 and defer remaining arms until a signal appears. Avoid comparing O4 with a deliberately crippled O0; use best earlier fixed policy and a compute-matched alternative search/control.

Seed initial population from evolved materials or from common randomized primitives in separate arms. Track all pretraining work; for seeded arms report both total pipeline cost and ecology-only cost. A seeded competent-material ecology may legitimately demonstrate benefits of accumulated competence, but not spontaneous emergence from a blank substrate.

### 13.5 Run phases and evaluation

Pilot: 64x64 or 256–512 vertices, 64–128 initial agents, 20k ticks maximum or work cap, 6 seeds per selected arm. Confirm: fixed work equivalent to e.g. 100k ticks in pilot baseline, 20–30 independent seeds if feasible; assess power and throughput before committing. Scaling: 4x work horizon and separately 2–4x spatial capacity (not combined without controls). Long runs have checkpoint interval 1k–5k ticks and sampled archive at equal-work milestones. Limit disk and memory before starting. Do not plan multi-day high-cap runs until throughput is measured.

Divide each run into eight equal-work observation windows. At each window, sample candidate organisms/groups by fixed stratified procedure (random survivors, dominant lineages, new behavioral signatures) under same diagnostic budget. Probe in cloned environments, so external testing cannot feed future evolution. Keep random background samples to estimate missed novelty. Maintain a retrospective competency dependency graph and trace acquired, lost, retained, and reappearing skills. Report external task novelty separately from ecologically observed innovations.

Primary metrics:

- `I(w)`: cumulative distinct confirmed functional competencies by work w, with uncertainty and saturation-aware discovery sampling.
- `R(w)`: retained prior competency fraction, plus losses and replacements; replacement may be adaptive, so distinguish retention from performance of obsolete traits.
- `V(w)`: viable new-function screen fraction and preservation of previously acquired skills.
- `D(w)`: depth of longest causally supported competency-dependency chain.
- `H(w)`: highest intervention-supported organizational level, plus number of distinct groups at each level.
- `C(w)`: cognitive horizon across space/time/organizational distance.
- `E(w)`: efficiency and actual ecological performance per resource/compute.
- Structural diversity, phenotype entropy, lineage turnover, type histograms and compressibility are secondary descriptive metrics, not proxies for cognition.

For finite-run evidence of continued novelty, compare innovation rates in the first and second halves after burn-in; inspect whether late-window innovations still require genuine new dependencies and are not variants of known behaviors. Fit simple saturating and nonsaturating descriptive models on early windows and test predictive adequacy on late windows. A better nonsaturating fit over a finite interval does not establish asymptotic OEE. If metric saturation is due to a finite probe battery, report evaluator ceiling; add new exploratory probes on archived systems and confirm with new held-out scenarios, not retrospective metric changes that favor one arm.

### 13.6 Adaptive scaling claims ladder

| Tier | Evidence | Permitted claim |
|---|---|---|
| 0 | Larger structures or more activity | Growth only |
| 1 | New confirmed functional competencies | Functional innovation |
| 2 | Retention and reuse after mutation/damage | Cumulative competency |
| 3 | Repeated causally supported dependency chains at matched work | Candidate evolutionary ratchet |
| 4 | New collective organizational levels with independent causal validation | Multiscale adaptive scaling in tested regimes |
| 5 | Continued innovation through extended horizons, fixed resources, replicated controls and no clear plateau | Finite empirical evidence consistent with OEE, not proof of indefinite OEE |

The ambitious gate for Stage 6 is at least Tier 3 with repeated innovations in several independent replicates, advantage over matched controls and no hidden external curriculum. Tier 4 or 5 are research outcomes, not requirements to call the implementation complete. A null result at Tier 1 or 2 still constrains the theory. Always distinguish evidence obtained in diagnostic probes, laboratory selection and ecological selection.

### 13.6.1 Required controls across extension studies

| Stage and source | Main alternative explanation | Required design |
|---|---|---|
| **E6 · §§8.2–8.3** | Adaptive communication helps regardless of what messages mean. Long distances are tested only in unusually connected survivors. | Require S2 versus equal-bandwidth generic S3 for a stress-specific claim. Preselect pairs before damage. Report how many are reachable and compensation both overall and given reachability. Cross message blockade with remote-action blockade while keeping physical transport available. Use a prespecified distance or simultaneous uncertainty bands across distances. |
| **E3 · §§9.2–9.4** | Groups chosen for strong interactions look causal when those same connections are cut. Cutting transport itself can make the task impossible. | Detect groups in an earlier window, freeze boundaries, then test on independent future disturbances. Match cuts on flow, bridge position, degree, and resource access. Include a passive routing control. Report the fraction of worlds with qualifying groups, including worlds with no candidates. Preserve lower-level function in supergroup tests. |
| **E5 · §10** | A favorable arrangement improves every material equally. | Estimate the interaction `(new − original arrangement)_evolved − (new − original arrangement)_control`. Also require absolute success, evidence that the original organization fell below the success criterion, and replication on independently evolved sources. Keep genotype-only and state-preserving trials separate. |
| **E9 · §12** | The portable specification supplies the solution. | Give all arms the same behavioral specification. Compare the extracted motif to an equally informative generic prior and a scrambled motif, with equal tuning. Count failed source searches, extraction, translation and target search. Report first-use and amortized costs, and intervene on the predicted dependency in the target. Count identical GRN/RNN equations as one substrate class. |
| **Integrated ecology · §§13.4–13.6** | Sampling a static, diverse population can reveal apparently new skills in all eight windows. Cumulative discovery cannot decline. | Run the identical discovery process on repeated samples of a frozen diverse archive and a world with heritable changes disabled. Measure new retained dependencies per eligible late window at fixed sampling effort. Reserve follow-up equally, include extinct worlds, and separate first observation from lineage origin. Compare fixed-work and fixed-opportunity results. |

For the final ecology, O0/O1/O4 can test the value of a package. To claim that adaptation and reuse reinforce one another, cross each on/off while holding communication and topology fixed. Estimate the interaction directly. Leave-one-out tests show what the complete system relies on. They cannot by themselves establish that the two mechanisms amplify each other.

### 13.7 Stagnation taxonomy and intervention policy

Adopt a read-only evaluator first, following a fixture-first, log-only -> suggestion -> separately configured experimental intervention progression. Do not let a controller auto-modify simulation rules during confirmation. Classify observed regimes using multiple evidence channels:

| Regime | Signs | Candidate follow-up (new run only) |
|---|---|---|
| Frozen | Low actions, no adaptation, few births | Test initial resource/maintenance feasibility |
| Chaos | High turnover, low persistent function | Reduce coupling/gain or improve local stability |
| Growth treadmill | More material/edges, same functional signatures | Charge maintenance, inspect type histograms and competency rate |
| Fragmented isolation | Small viable groups with no cross-group dependencies | Test shared resource opportunities and communication costs |
| Synchronization | High correlation and low complementary function | Selective bandwidth, local stress heterogeneity |
| Canalization | High repair and viability, low useful mutation fraction | Temporary local release of homeostasis, measure novelty cost |
| Monoculture | Dominant genotype and narrow functional behavior | Inspect ecology and resource niche diversity; no arbitrary diversity bonus in primary arm |
| Generative candidate | Confirmed new functions retained and reused | Run longer matched controls; do not automatically relax caps |

Reports should show evidence and uncertainty for each regime rather than one irreversible label. The intervention suggestion is a new hypothesis with its own config, not an automatic corrective action that contaminates the original trial.

## 14. Implementation milestones and runbook

### 14.1 Milestones (deliverable-based, not calendar promises)

| Milestone | Implementation work | Definition of done |
|---|---|---|
| M0 | CMake, CLI, RNG, budgets, logging, checkpoints | Invariants and replay tests pass |
| M1 | GRN/Boolean adapters, P01–P06 fixtures | Positive and negative controls distinguished |
| M2 | E4 screening and confirmation, atlas | Frozen protocol and reproducible report |
| M3 | E7 ES, plasticity/slow-state controllers | Matched-budget learning comparison |
| M4 | Tissue grid, resource transport, lesion tool | E1A recovery comparison |
| M5 | Temporary voltage/state interventions | E1B same-genome memory assay |
| M6 | E2A sorting benchmark, mutation-neighborhood tool | Structural vs phenotype report, compute control |
| M7 | E2B T1/T2, then T3–T6 and dependency probes | Multi-round ratchet assessment |
| M8 | Selective stress communication, ecology | E6 causal horizon comparison |
| M9 | Group detector, boundary and synergy interventions | E3 functional hierarchy report |
| M10 | Reassembly protocols, frozen genome tests | E5 material x geometry comparison |
| M11 | Hypergraph adapter, transactions, repair benchmarks | E8 functional repair validation |
| M12 | Transfer protocols and motif library | E9 cross-substrate transfer report |
| M13 | Integrated ecology, ablations and extended runs | Claims-ladder classification and limitations |

1. **Validate the evaluator.** Add the four-node example below, a cue-specific positive control, an unchanging damaged shape, a redundant network that survives damage, and the sorting identity. Check that each earns only the claims its construction warrants.
2. **Check feasibility cheaply.** Resolve the screen budget, confirm usable task headroom with weak and capable fixtures, and calibrate charged work. Keep E2A as an accounting test. A null from randomly sampled networks need not prevent testing H3 with explicitly engineered components.
3. **Run the smallest informative H3 comparison next.** Use B and one C mechanism, two history milestones and the common challenge panel. Pilot the acquisition and retention measurements together. Only expand to D and the two-link causal test once the assay can resolve a useful effect.
4. **Let the evidence set the claim.** Immediate competence without additional acquisitions supports transfer. Better survival without additional acquisitions supports robustness. More retained acquisitions at equal cost supports improved search in that regime. Repeated experimentally supported effects of earlier abilities on later discovery warrant a ratchet candidate. None of these finite results establishes indefinite evolution.

M6 can follow M1 directly. The narrow M7 comparison needs only minimal local dynamics and working probes. Use the M3 or M4 components required by those probes. Full tissue reprogramming and hypergraphs remain conditional.

### 14.2 Required experiment list

Create one versioned config per row and a paired smoke/confirm version. The numbers below are starting pilot sizes, not completed runs or performance estimates. W = calibrated charged work. Use fixed W within a comparison, seed manifest and frozen task generator. Each run should write a report even if aborted or inconclusive.

| Config ID | Arms / design | Pilot runs | Maximum scale / question |
|---|---|---:|---|
| s00-fixtures | All positive/negative fixtures | 2 seeds each | Tiny; deterministic correctness |
| e04a-grn-screen | n, indegree, gain grid | 1,000 networks total | <=32 nodes; latent memory |
| e04b-grn-confirm | Nominated + random rejected; controls | power-based | Frozen associations / memory |
| e04c-boolean | Random Boolean vs continuous | 1,000 networks total | Matched ports/work |
| e07a-learning | L0/L1/L2 | 6 seeds each | 100 generations pilot; learning transfer |
| e01a-growth | Voltage active/off, recurrence controls | 6 seeds each | 32x32, 512 cells |
| e01b-lesion | Lesion types + sham | 6 independent controllers/arm | Held-out damage |
| e01c-reprogram | Voltage intervention, resets/swaps, sham | 6 controllers/arm | Same-genome alternative targets |
| e02a-sort | A/B/C/D + compute matched search | 6 seeds each | n=32,50; 100–1000 gens |
| e02b-reactive | B vs slow-state C, R0/R2 founder forks, frozen-genome controls | 6 paired blocks | Retained new objectives per fixed panel |
| e02c-ratchet | Search × expression blockade, restoration, D vs C | pilot powered separately | Two linked dependencies |
| e06a-stress | S0–S4 (+S5 diagnostic) | 6 seeds each | 10k ticks or W |
| e06b-horizon | Path/action ablation and shams | cloned independent seeds | Held-out distances/delays |
| e03a-boundaries | Bonding ecology vs coupling controls | 6 seeds each | 128/512 agents |
| e03b-hierarchy | Validated groups and supergroup ablations | power-based | 2k agents optional |
| e05a-reassembly | Material x arrangement x state x environment | 6 lineages/class | 16–128 cells |
| e05b-assembly | Novel aggregate vs matched controls | 6 lineages/class | Finite loose cells |
| e08a-graph-repair | Fixed/random/adaptive rewrite, template oracle | 6 seeds each | 64–128 vertices |
| e08b-hypergraph | Arity/degree variants, lesion protocols | 6 seeds each | 512–1024 optional |
| e09a-transfer | Scratch/generic/motif/direct copy | 6 seeds per pair | GRN/CA/graph |
| oee-a-core | O0/O1/O4 | 6 seeds each | 20k ticks or W |
| oee-b-ablations | O2/O3, leave-one-out | 6 seeds each | Matched W |
| oee-c-confirm | Best candidate vs strongest baselines | 20–30 seeds or powered design | 100k-equivalent W |
| oee-d-horizon | Extend W, separate world-size scaling | power-based | 4x W; no automatic cap changes |

For each row: run smoke -> pilot -> analyze fixtures/costs -> preregister confirm config -> run confirmation -> write decision record. Repeat pilot only with documented change; reserve new seeds for every confirmation. Do not silently discard failed runs. Optional branches are not required to launch the next independent experiment.

### 14.3 First coding task: narrow MVP

Start with a vertical slice of M0 and M1. Implement a headless fixed-weight network, deterministic streams, work ceilings, isolated clones, pairing and cue fixtures and a machine-readable report. Include arithmetic checks for damage, sorting and synthetic lineage outcomes. Verify the four-node example against Appendix A.

Complete M0 replay and reporting invariants and M1 positive and negative controls before scientific screening. Next profile the full assay, run a separately configured 32-network smoke, and estimate the cost of a complete pilot. Register any pilot separately. Proceed to the small B/C comparison as described above. The example below is for future screening.

Example initial config:

```json
{
  "schema_version": 1,
  "experiment": "e04a-grn-screen",
  "mode": "diagnostic",
  "seed": 101,
  "network": {"sizes": [4, 8, 16, 32], "indegree": [2, 4], "gains": [0.5, 1, 2, 4], "dt": 0.1},
  "sampling": {"count": 1000, "burnin_ticks": 128},
  "probe": {"id": "pairing_screen_v1.1", "paired_trials": 12, "pulse_ticks": 8, "washout_ticks": 64},
  "budget": {"max_work": 1000000000, "max_episode_ticks": 2048},
  "output": {"checkpoint_every": 100, "save_candidates": true}
}
```

This config is a proposed default, with a hard work ceiling; if it cannot evaluate all 1,000 networks under the ceiling, log the attempted count and truncation. Distribute samples across parameter strata in seeded balanced order to avoid a truncated run containing only one class. `max_work` is illustrative until actual operation-count calibration. Complete paired/control episodes together or mark incomplete; never use partially evaluated protocols to confirm a candidate.

### 14.4 Performance and compute strategy

On M1 Pro, benchmark independent worker counts 1,2,4,6,8 (adjust to actual core count and thermal behavior), rather than assuming maximum concurrency wins. Use thread-local scratch storage, contiguous arrays, no allocations inside inner GRN loop, compact adjacency and reused buffers. For population work, parallelize candidate/seed evaluations with deterministic reductions. For lattice steps, tile only when profiling shows benefit; avoid fine-grained synchronization. Record peak RSS, CPU time, work/sec and checkpoint time.

Start with a 2 GiB process memory target and configurable 5 GiB per batch disk quota; these are conservative engineering defaults, not measurements of available RAM/disk. Keep simulation state small and stream results. Profile Release, then use sanitizers in Debug fixtures. Use Instruments or sampling profiler on macOS. Do not optimize a backend before identifying actual hot spots.

Estimated workload example: 1,000 networks x 2,000 ticks x 16 nodes x 4 edges is 128 million edge updates before control repetitions and nonlinearities. This is an operation count illustration, not a runtime promise. Record actual throughput from a short benchmark and compute remaining expected work offline. If an experiment is impractical, reduce parameter grid or use sequential staged screening before increasing compute. Never reduce confirmation rigor only for a favored arm.

GPU roadmap, conditional: use Metal for batched fixed-topology GRN/CA updates with many homogeneous candidates, verify against CPU reference, report numerical tolerances and transfer overhead. Keep graph edits and irregular matching on CPU initially. GPU results must match distribution-level behavior and fixture outcomes; bitwise CPU/GPU equality is not generally expected.

### 14.5 Report template

Every report should contain:

```text
# Experiment ID / protocol version
- Hypothesis and predeclared primary comparison
- Configuration hash, code commit, seed list and failed runs
- Resource and compute budgets (planned and actual)
- Fixture status, numerical anomalies, cap hits
- Primary outcomes with effect sizes and intervals
- Secondary metrics, held-out tasks and interventions
- Baseline comparison and sensitivity to work accounting
- Representative positive and negative cases
- Regime classification and evidence
- Decision: advance / repeat with specified change / inconclusive / stop
- Next exact config IDs and reason
- Limitations and deviations from preregistration
```

Generate tables directly from raw CSV/JSONL with tested aggregation. Include explicit column/schema checks, lineage count reconciliation and type-histogram checks. Report missing data rather than inferring it. Treat generated Markdown as the primary human-readable artifact, CSV as the canonical quantitative data.

## 15. Major design risks and boundaries of interpretation

| Risk | Consequence | Required safeguard |
|---|---|---|
| Competence is outsourced to an oracle | Apparent emergence is designer intelligence | Local observations only, oracle arms labeled |
| More compute looks like better evolution | Misleading ratchet | Work, CPU time, resource matching and alternative search baseline |
| Agent label is preassigned | Hierarchy is manufactured | Retrospective groups with causal interventions |
| Test battery finite or overfit | Novelty saturates or is gamed | Holdouts, new lockboxes, independent scenario generators |
| Dynamics mimic learning | False attribution of cognition | Matched histories, state resets, reversal and clock controls |
| Memory is stored in surviving geometry | False voltage-memory claim | Fresh environment, state swap/reset and composition controls |
| Homeostasis suppresses innovation | Robust but stagnant organisms | Mutation-neighborhood novelty and retention measured jointly |
| Hidden caps drive result | False plateau or apparent growth | Report cap hits, separate scaling tests |
| Seeded module library supplies solution | False spontaneous innovation | Prior-information and pretraining cost disclosure |
| Ecological goals are scripted | External optimization masquerades as agency | Local resource viability, no external fitness in primary ecology |

Three unresolved scientific issues deserve emphasis:

1. There is no universal operational definition of intelligence or novelty. The evaluator is a set of falsifiable, finite competency tests, not an exhaustive mindspace measure.
2. Biological competency reflects billions of years of prior evolution. Providing artificial materials with engineered skills might solve a practical bottleneck but cannot establish that those skills arise spontaneously; retain separate randomized-origin and engineered-seed treatments.
3. Finite experiments cannot establish indefinite adaptive scaling. The best attainable outcome here is progressively stronger, replicated evidence that useful novelty continues, that earlier skills become causal prerequisites for later skills, and that the effect is not explained by simply increasing available resources or computation.

## 16. Scientific anchors and reference implementations

The following primary publications motivate the program. The protocols and thresholds in this document are original engineering proposals, unless specifically labeled as a published-model reproduction. Consult complete methods and supplements before claiming an exact replication; check code licenses and archive versions before importing.

1. Shreesha, L. & Levin, M. (2023). *Cellular Competency during Development Alters Evolutionary Dynamics in an Artificial Embryogeny Model*. Entropy 25, 131. https://doi.org/10.3390/e25010131 — foundation for E2; published model is a simple ordering task with developmental competency, not proof of an open-ended ratchet.
2. Levin, M. (2023). *Darwin's agential materials: evolutionary implications of multiscale competency in developmental biology*. Cellular and Molecular Life Sciences 80, 142. https://doi.org/10.1007/s00018-023-04790-z — conceptual motivation for adaptive materials.
3. *Gene regulatory networks exhibit several kinds of memory: quantification of memory in biological and random transcriptional networks* (2021). iScience 24, 102131. https://doi.org/10.1016/j.isci.2021.102131 — E4/E7 assay motivation; computational models, not proof of general-purpose learning.
4. Pigozzi, F., Goldstein, A. & Levin, M. (2025). *Associative conditioning in gene regulatory network models increases integrative causal emergence*. Communications Biology 8, 1027. https://doi.org/10.1038/s42003-025-08411-2 — association and causal integration; consult its 2026 correction (https://doi.org/10.1038/s42003-026-09668-x) before reproducing quantitative claims.
5. Mordvintsev, A., Randazzo, E., Niklasson, E. & Levin, M. (2020). *Growing Neural Cellular Automata*. Distill. https://distill.pub/2020/growing-ca/ — regenerative local-controller reference, with implementation and interactive examples.
6. Shreesha, L. & Levin, M. (2024). *Stress sharing as cognitive glue for collective intelligences: A computational model of stress as a coordinator for morphogenesis*. Biochemical and Biophysical Research Communications 731, 150396. https://pubmed.ncbi.nlm.nih.gov/39018974/ — E6 motivation.
7. Zhang, T., Goldstein, A. & Levin, M. (2024). *Classical Sorting Algorithms as a Model of Morphogenesis: self-sorting arrays reveal unexpected competencies in a minimal model of basal intelligence*. https://arxiv.org/abs/2401.05375 — E4 and E2 minimal distributed-agent benchmarks.
8. Levin, M. (2022). *Technological Approach to Mind Everywhere: An Experimentally-Grounded Framework for Understanding Diverse Bodies and Minds*. https://doi.org/10.3389/fnsys.2022.768201 — operational framework for E3, cognitive horizons and graded agency.

Additional biological references for E1 and E5 should be selected during implementation of those experiments; the present design deliberately abstracts away from biological ion channels, real cellular differentiation and actual xenobot construction. This is not a comprehensive literature review or a claim that every proposed experiment is unprecedented.

## 17. Final recommendation

Prioritize the common challenge comparison in §7.5 after validating the evaluator. Keep discovery, engineered solutions and ecological emergence distinct throughout.

If it works, the next objective is to discover whether the competency can become a substrate for another competency: a robust tissue becomes material for a collective, a collective becomes material for a larger organization, and an evolved computational structure can be altered without losing the functions accumulated along its history.

The program succeeds scientifically if it establishes where this proposed ratchet works, where it breaks, and what resources or mechanisms govern the transition. The eventual aspiration is not merely a world containing many interesting organisms, but a world in which accumulated problem-solving capacity can itself be repeatedly reorganized into new problem-solving capacity.

## Appendix A — reproducible P04 counterexample

The following deterministic Python calculation uses the update in §5.1 with `dt = 0.1`, all `tau = 0.5`, two inputs, four nodes and a fixed response node. The weights are hand-chosen to test specificity. The bounded update is a convex combination, so clipping is inactive. Identical pretests on disposable copies cancel algebraically and are omitted. The training branch advances by the same amount with no pretest stimulus. Differences are calculated before rounding.

Each trial uses 28 ticks followed by a 32-tick gap except after the last trial. The outcome ends at the same instant in the paired and unpaired histories. This is the fixed engineering schedule in §5.2. Confirmation requires separate schedules.

```python
from math import tanh

def tick(s, c=0.0, u=0.0):
    p, q, h, r = s
    drive = (0.1*p - 0.05*q + 2*c,
             0.1*q - 0.05*p + 2*(c+u),
             2.45*h + 1.8*p - 0.35 + 1.65*u,
             -1.2*h + 0.48 + 2*q)
    return tuple(0.8*x + 0.2*tanh(z) for x, z in zip(s, drive))

def idle(s, n):
    for _ in range(n):
        s = tick(s)
    return s

def history(cs_on, us_on):
    s = idle((0., 0., 0., 0.), 128 + 64 + 8 + 64)
    for trial in range(12):
        for t in range(28):
            s = tick(s, 0.8*(cs_on <= t < cs_on+8),
                        0.8*(us_on <= t < us_on+8))
        if trial < 11:
            s = idle(s, 32)
    return idle(s, 64 + 128)

def response(s, c, u, clamp=False):
    initial = s
    total = 0.
    for _ in range(8):
        p, q, h, r = tick(s, c, u)
        s = (p, q, initial[2] if clamp else h, r)
        total += r - initial[3]
    return total / 16

paired, unpaired = history(16, 20), history(0, 20)
for probe in [(0.8, 0.), (0.4, 0.), (0., 0.8), (0.8, 0., True)]:
    a, b = response(paired, *probe), response(unpaired, *probe)
    print(f"{a:.6f} {b:.6f} {a-b:.6f}")
for onsets in [(20, 16), (16, 99), (99, 20), (99, 99)]:
    print(f"{response(history(*onsets), 0.8, 0.):.6f}")
```

Expected differences in order are `0.172326`, `0.121448`, `0.171156`, and `0.174217`. The four control histories each give a CS response of `0.012750`. The last contrast holds h at each history's own resting value during the test. A simple change in the operating point of the common readout accounts for nearly all the measured gain.
