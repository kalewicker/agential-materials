"""Independent count of E2B-026 entry, discovery, final winners and block signs."""
import csv
import sys
from collections import Counter
from itertools import product
from math import comb
from pathlib import Path

from e2b_recount_025 import check, final_order, policy


def rates(path):
    result = {}
    with path.open() as f:
        for line in f:
            a, t, c, *hits = line.split()
            check(len(hits) == 16, 'timing counts')
            cells = product((1, 2, 6, 7), (0, 1, 6, 7))
            result[a, t, int(c)] = min(int(h)/(32 << (d+w)) for h, (d, w) in zip(hits, cells))
    return result


def recount(dst):
    with (dst/'slots.csv').open() as f:
        slots = iter(list(csv.DictReader(f)))
    with (dst/'founders.csv').open() as f:
        founders = iter(list(csv.DictReader(f)))
    differences = Counter()
    for start in range(3801, 3849, 12):
        folder = dst/str(start)
        scores = rates(folder/'counts.txt')
        with (folder/'births.txt').open() as f:
            for seed, arm, flat in product(range(start, start+12), range(2), range(2)):
                generations = 36 if arm else 40
                for branch in (0, 10, 11, 12, 13):
                    order = final_order(seed, arm, branch, generations)
                    discovery = False
                    task = 'O' if branch >= 12 else 'X'
                    a = 'BC'[arm]
                    for t in range(1, generations+1):
                        pop = []
                        for i in range(64):
                            s, b, h, k, g, j, _, c, hits, ranking, priority = map(int, next(f).split())
                            check((s,b,h,k,g,j) == (seed,arm,flat,branch,t,i), 'birth order')
                            check(ranking == (0 if flat and not branch else hits), 'ranking')
                            if branch and t == 1:
                                check(c == founder, 'challenge clone')
                            if branch and t > 1 and i >= 2:
                                discovery |= scores[a,task,policy(c)] >= .8
                            if t == generations:
                                check(priority == order[i], 'final priority')
                                pop.append((ranking, -priority, c, hits))
                    _, _, best, hits = max(pop)
                    if not branch:
                        founder = best
                        row = next(founders)
                        check((founder, hits) == (int(row['founder']), int(row['r0_hits'])), 'R0')
                        continue
                    row = next(slots)
                    check((int(row['seed']), row['arm'], row['history'], row['task'], row['schedule'])
                          == (seed, a, ('selected','flat')[flat], task, ('fixed','crossed')[branch%2]),
                          'slot order')
                    entry = scores[a,task,policy(founder)]
                    end = scores[a,task,policy(best)]
                    check(abs(float(row['entry_min'])-entry) < 1e-9 and
                          abs(float(row['final_min'])-end) < 1e-9, 'worst cells')
                    check((founder, best, hits, entry >= .8, end >= .8, discovery,
                           entry < .8 <= end, end < .8 <= entry) ==
                          tuple(int(row[k]) for k in ('founder','winner','hits','entry','final',
                                                     'discovery','gained','lost')), 'outcome')
                    differences[seed] += (1-2*flat)*int(end >= .8)
            check(not f.read(), 'trailing births')
    check(next(slots, None) is None and next(founders, None) is None and len(differences)==48,
          'denominators')
    with (dst/'groups.csv').open() as f:
        blocks = [r for r in csv.DictReader(f) if r['group'].isdigit()]
    check(len(blocks)==48 and all(differences[int(r['group'])]==8*float(r['delta'])
                                  for r in blocks), 'blocks')
    with (dst/'decision.csv').open() as f:
        result = next(csv.DictReader(f))
    n = sum(d != 0 for d in differences.values())
    pos = sum(d > 0 for d in differences.values())
    p = sum(comb(n,k) for k in range(pos,n+1))/2**n
    delta = sum(differences.values())/384
    check(abs(float(result['delta'])-delta)<1e-9 and abs(float(result['p'])-p)<1e-10
          and int(result['supported']) == (p <= .05 and delta > 0), 'decision')
    print('Verified 192 founders, 768 challenges and 48 block contrasts', delta, p)


if __name__ == '__main__':
    recount(Path(sys.argv[1]))
