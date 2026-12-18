"""Standalone E2B-025 recount from integer timing counts and recorded births."""
import csv
import sys
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


@lru_cache(131072)
def policy(code):
    packed = 255
    for i in range(8):
        weight = (code >> (28-4*i)) & 15
        packed = 16*packed + (weight if i != 2 and (code >> (32+i)) & 1 else 7)
    return packed


def passing(path):
    rates = {}
    with path.open() as f:
        for line in f:
            arm, task, code, *hits = line.split()
            check(len(hits) == 16, 'timing grid')
            cells = product((1, 2, 6, 7), (0, 1, 6, 7))
            rates[arm, task, int(code)] = all(5*int(h) >= 128*(1 << (d+w))
                                              for h, (d, w) in zip(hits, cells))
    return rates


def final_order(seed, arm, branch, generations):
    # Reconstruct the final permutation directly from the C++ seed definition.
    x = (seed << 32) | ((arm+2) << 16) | (branch & ~1)
    mod = 1 << 64
    x = ((x ^ (x >> 30))*0xbf58476d1ce4e5b9) % mod
    x = ((x ^ (x >> 27))*0x94d049bb133111eb) % mod
    state = (x ^ (x >> 31)) + 109
    for _ in range(generations):
        order = list(range(64))
        for size in range(64, 1, -1):
            while True:
                state = (state*6364136223846793005+109) % mod
                v = ((state ^ (state >> 18)) >> 27) & 0xffffffff
                draw = ((v << 32 | v) >> (state >> 59)) & 0xffffffff
                if draw >= (1 << 32) % size:
                    break
            j = draw % size
            order[size-1], order[j] = order[j], order[size-1]
    return order


def recount(dst):
    with (dst/'slots.csv').open() as f:
        rows = iter(list(csv.DictReader(f)))
    changes = Counter()
    for start in range(3701, 3749, 12):
        folder = dst/str(start)
        rates = passing(folder/'counts.txt')
        with (folder/'births.txt').open() as f:
            for seed, arm in product(range(start, start+12), range(2)):
                generations = 36 if arm else 40
                for _ in range(generations*64):
                    check(next(f).split()[2] == '0', 'R0 order')
                for branch, shuffled, restricted in product(range(10, 14), range(2), range(2)):
                    row = next(rows)
                    a, task = 'BC'[arm], 'XO'[branch >= 12]
                    expected = (str(seed), a, task, ('fixed', 'crossed')[branch%2],
                                ('index', 'shuffled')[shuffled], ('standard', 'restricted')[restricted])
                    check(tuple(row[k] for k in ('seed','arm','task','schedule','policy','rule'))
                          == expected, 'slot order')
                    first = ''
                    blocked = retained = 0
                    order = final_order(seed, arm, branch, generations) if shuffled else range(64)
                    for t in range(1, generations+1):
                        pop = []
                        for i in range(64):
                            sid, slow, b, g, j, p, c, h, r, inherited, sh = map(int, next(f).split())
                            check((sid, slow, b, g, j, r, sh) ==
                                  (seed, arm, branch, t, i, restricted, shuffled), 'record order')
                            pop.append((h, -order[i], inherited))
                            if t > 1:
                                if i >= 2 and rates[a, task, policy(c)]:
                                    first = first or str(t)
                                    blocked += int(c != inherited)
                                retained |= int(rates[a, task, policy(inherited)])
                    hits, _, winner = max(pop)
                    check(row['first'] == first and int(row['discovery']) == bool(first), 'discovery')
                    check((hits, winner, int(rates[a, task, policy(winner)]), retained, blocked) ==
                          tuple(int(row[k]) for k in ('hits','winner','winner_pass','retained_pass',
                                                      'robust_blocked')), 'secondary outcomes')
                    changes[seed, shuffled] += int(bool(first))*(1-2*restricted)
            check(not f.read(), 'trailing births')
    check(next(rows, None) is None and len(changes) == 96, 'slot count')
    with (dst/'blocks.csv').open() as f:
        blocks = list(csv.DictReader(f))
    check(len(blocks) == 48, 'block count')
    for seed, row in enumerate(blocks, 3701):
        a, b = changes[seed, 0], changes[seed, 1]
        check(int(row['seed']) == seed and [8*float(row[k]) for k in
              ('index','shuffled','interaction')] == [a, b, b-a], 'block contrast')
    delta = [changes[s, 1] for s in range(3701, 3749)]
    n = sum(v != 0 for v in delta)
    pos = sum(v > 0 for v in delta)
    p = sum(comb(n, i) for i in range(pos, n+1))/2**n
    with (dst/'effects.csv').open() as f:
        primary = next(row for row in csv.DictReader(f) if row['contrast'] == 'shuffled')
    check(abs(float(primary['p'])-p) < 1e-10 and
          int(primary['supported']) == (sum(delta) > 0 and p <= 0.05), 'decision')
    print('Verified 1536 searches and 48 contrasts', sum(delta)/384, p)


if __name__ == '__main__':
    recount(Path(sys.argv[1]))
