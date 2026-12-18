# Progress review through E2B-028

**We have a reproducible way to study search in a small routing problem. The main scientific question remains open.** Does adding a paid, fading memory trace help evolution acquire and retain new skills as experience accumulates? I recommend pausing the clone-only follow-up proposed in [028](e2b-028.md) and returning to the paired acquisition and retention design in [plan §7.5](../docs/levin_inspired_research_program_v1.1.md).

This is a retrospective review. All registered decisions stand. No new evolutionary runs or hypothesis tests were performed.

## Where the evidence is strongest

- **Assay quality.** The [P04 replay](e04a-matched-002.md) found that the one apparent pairing success among 32 development networks failed the stronger controls. In routing, [003](e2b-003.md) and [004](e2b-004.md) separated sensitivity to background noise, cue length and waiting time. Keep the exact timing checks, paired seeds, independent replay and published failures.
- **Search strategy.** Allowing changed offspring to survive a training-score tie with their parent helped search find robust solutions in [009](e2b-009.md), [010](e2b-010.md) and [025](e2b-025.md). With shuffled challenge ties the counts were 55/384 versus 24/384. Only nine of 48 blocks differed. Restriction also cut average retained diversity from 56 to five genotypes per generation. The intervention supports keeping standard inheritance. It cannot isolate the value of any particular neutral mutation.
- **Prior selection.** [026](e2b-026.md) found 94/384 robust winners after fitness-based selection on maintenance and repair versus 45/384 after flat ranking. That comparison changed both reproduction and the choice of founder. With fitness-based founder choice in both groups, [027](e2b-027.md) was inconclusive at 55 versus 36. These are different comparisons on fresh blocks. Subtracting the effects would give a misleading estimate of the contribution of founder choice.
- **Further evolution after mastery.** In [028](e2b-028.md), all 96 initial populations in each arm already contained a perfect training solution. Late founders produced 127/768 new passes versus 121/768 initially, a difference of +0.78 percentage points. Thirty blocks favored late founders, 29 favored initial founders and 37 tied. Equivalence remains unresolved. Of 16 extra final passes, ten came from keeping more solutions already present at entry.

## A recurring gap between discovery and the final winner

The following counts use the fitness-selected histories from [026](e2b-026-slots.csv) and [027](e2b-027-slots.csv) and both choices from [028](e2b-028-slots.csv). Each row excludes entry passes solely to follow new solutions through search. B reads the current cue and physical gate. C replaces a duplicate cue input with a fading trace.

| Panel and founder | Arm | Failed at entry | Found a robust proposal | Robust final winner | Found one but finished without a robust winner |
|---|---|---:|---:|---:|---:|
| 026 selected | B | 192 | 60 | 60 | 0 |
| 026 selected | C | 192 | 40 | 34 | 6 |
| 027 fitness for reproduction and choice | B | 192 | 31 | 31 | 0 |
| 027 fitness for reproduction and choice | C | 192 | 32 | 24 | 8 |
| 028 initial | B | 384 | 92 | 92 | 0 |
| 028 initial | C | 380 | 50 | 29 | 21 |
| 028 late | B | 376 | 96 | 94 | 2 |
| 028 late | C | 380 | 61 | 33 | 28 |

In 028 late, the 61-winner gap splits into 35 fewer searches finding a robust proposal with C and 26 more ending without a robust winner despite finding one. **Even choosing a passing C proposal whenever one appeared would yield only 61 new passes, below B's observed 94.** Improving final selection alone has limited potential on these exact histories.

A passing proposal can disappear, leave descendants that fail, or survive alongside a higher-ranked or tied failing winner. The table cannot distinguish these routes. The rows share tasks within seeds, and the 028 choices share histories. The arm comparison is descriptive. B had 2,418 proposals per search and C had 2,170 at slightly different modeled costs. The registered 028 comparison kept all 384 opportunities per arm and choice.

## What to do next

**Make the next experiment a bounded feasibility pilot for retained acquisition.** The proposed clone comparison fixes an ancestry ambiguity since only 23/192 late founders descended from the reserved initial winner. It is worth doing if the specific question is what happens within one already successful lineage. Repeating the same mastered task with a final-winner endpoint would still leave the main question open.

1. **Check what the tasks measure.** Both existing challenges admit the [same simple rule](../tests/census.py) that sets the gate from the cue, holds it and reverses on a pulse. In [002](e2b-002.md), both retained successes came from one block and the successful C lineage had zero effective trace weight. Keep these tasks as benchmarks. Pilot two objectives with different decision requirements, each achievable by both arms. Include a separate positive control where the gate is reset after the cue and paired opposite cues have identical subsequent inputs. Check that a known trace reader can recover the cue and loses that ability when the trace is clamped. Exclude this deliberately asymmetric control from the comparison.
2. **Restore the full outcome from [002](../docs/e2b-002.md).** Use early and late milestones separated by a distinct training objective. Pair B and C on fresh scenarios, use the same work cap, report unused work and proposal counts, and run frozen controls. Count each scheduled challenge once. Require clear entry failure, genetic change, and target plus earlier-skill passage from reset on the final winner's direct ancestry at halfway, three quarters and the end. Record births and unchanged elite copies separately. Record entry transfer, discovery, survival in the final population and winner selection so the table above can be explained.
3. **Set a decision before spending more.** Use development blocks to check headroom, frozen false positives and achievable precision. Stop if the controls fail or the planned budget cannot distinguish a worthwhile gain. Before confirmation, lock a minimum useful difference, block count, earlier-skill safeguard and fresh challenge families. Use a paired interval over whole seed blocks for the late C minus B retained acquisition rate. Claim a useful gain only if the lower bound exceeds the minimum and the earlier-skill safeguard passes. Require a positive early-to-late change in that advantage and improvement within C for a claim of increasing ability. If the upper bound excludes a useful benefit, retire this trace for that regime. An interval spanning the threshold leaves the result unresolved.

The current work covers a reduced junction model. Tissue repair, general learning, and cumulative causal reuse across successive skills remain open. A successful pilot would justify a fresh comparison. Causal reuse would still need separate interventions during search and execution.

<details>
<summary>Reproduce the descriptive table from the repository root</summary>

```python
import csv

for panel, field, choice in [
    ("026", "history", "selected"), ("027", "cell", "SS"),
    ("028", "choice", "initial"), ("028", "choice", "late"),
]:
    with open(f"reports/e2b-{panel}-slots.csv", newline="") as source:
        rows = [r for r in csv.DictReader(source) if r[field] == choice]
    for arm in "BC":
        failed = [r for r in rows if r["arm"] == arm and r["entry"] == "0"]
        assert all(int(r["gained"]) <= int(r["discovery"]) for r in failed)
        found = sum(int(r["discovery"]) for r in failed)
        won = sum(int(r["gained"]) for r in failed)
        print(panel, choice, arm, len(failed), found, won, found - won)
```

</details>
