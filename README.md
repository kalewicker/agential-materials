# Agential Materials

[Research plan v1.1](docs/levin_inspired_research_program_v1.1.md) asks whether accumulated abilities make the next heritable solution easier to acquire. The first implementation covers part of M0 and M1. It tests the evaluator on engineered examples.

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

## Next milestone

Finish M0 with replay from versioned disk checkpoints, operation-level cost accounting, independent audit of raw trial logs and manifest reconciliation. Extend M1 with the remaining P01–P06 controls, Boolean adapter and randomized schedule checks. Then profile the 32-network smoke protocol. The lineage scorer currently accepts synthetic observations. No evolutionary optimizer, population pilot or confirmation is included.
