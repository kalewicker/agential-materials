"""E2B-022. Paired parent use and proposal repertoires in frozen E2B-021 histories."""
import argparse
import csv
import json
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

from e2b_activation import behavior, decode
from e2b_census import GRID
from e2b_lineage import read_tree
from e2b_rescore import checked
from e2b_schedules import bank, pack
from e2b_ties import (MODES, Q, ROOT, RULES, csv_output, digest, key, panel, require,
                      streams)

HASHES = {
    'births.txt': 'bd71611a4efe7d81fc6d8cb59f25c4b0f7c0281b538b51010e5bda5426628bff',
    'assignments.txt': '8a3e81819c3aae3aa624b82381e49a9357d6327436f3a92ba40cd861f820fd8d',
    'counts.txt': '20c23ab04c2de4baa2a944e0ea93efac5779a1929668567c69412b61060afaae',
    'streams.csv': '10b923588275f0eb74d290ea23fc1de924afb764ab1b5c10e5c4c4b23603e352',
}
LEVELS = ('genotypes', 'masked', 'controllers', 'behaviors')
SCALES = dict(parents=1, early=62, elite=62, concentration=62**2, depth=62)
SCALES.update({prefix+k: 1 for prefix in ('', 'cumulative_') for k in LEVELS})


def probe():
    # One bit per episode in the same order as the scalar E2B-014 reference.
    episodes = [(d, s, noise) for (d, _, s), tapes in bank(3212, 'X', False).items()
                for noise in tapes]
    require(len(episodes) == 128, 'probe size')
    def bits(test):
        return sum(1 << j for j, e in enumerate(episodes) if test(*e))
    groups = [(d, sign, bits(lambda length, s, n: length == d and s & 1 == flag))
              for d in (3, 4, 5) for flag, sign in enumerate((-1, 1))]
    return (groups, bits(lambda d, s, n: s & 2), bits(lambda d, s, n: s & 4),
            [bits(lambda d, s, n: n >> t & 1) for t in range(9)])


PROBE = probe()


def signature(code):
    # Exact fixed-point trace and bit-parallel gate updates.
    _, (a, g, _, r, bias, m, n, p) = decode(code)
    groups, initial, pulse, noise = PROBE
    steps = [0]*9
    for length, sign, group in groups:
        gate = initial & group
        z = 0
        for t in range(9):
            scale = 4**(t+1)
            cue = sign if t < length else 0
            z = 3*z + cue*(scale//4)
            offset = (a*cue + bias + p*(t == 8))*scale + m*z
            new = 0
            for prev, mask in ((1, gate), (-1, group ^ gate)):
                for event in range(2 if t == 7 else 1):
                    ids = mask
                    if t == 7:
                        ids &= pulse if event else ~pulse
                    drive = offset + prev*(g+r*event)*scale
                    if drive + n*scale >= 0:
                        new |= ids & noise[t]
                    if drive - n*scale >= 0:
                        new |= ids & ~noise[t]
            gate = new
            steps[t] |= gate
    return tuple(steps)


def verified(code):
    steps = signature(code)
    words = behavior(code)[1]
    require(all(sum(((bits >> j) & 1) << (8-t) for t, bits in enumerate(steps)) == word
                for j, word in enumerate(words)), 'trajectory mismatch')
    return steps


def policies(path):
    ids, passes, classes = {}, set(), {}
    with path.open() as f:
        for line in f:
            arm, task, c, *hits = line.split()
            c = int(c)
            require((arm, task) == ('C', 'X') and len(hits) == 16 and c not in ids, 'policy')
            ids[c] = classes.setdefault(verified(c), len(classes))
            if all(5*int(h) >= 4*(1 << (5+d+w)) for h, (d, w) in zip(hits, GRID)):
                passes.add(c)
    require(len(ids) == 63069, 'policy count')
    return ids, passes


@lru_cache(131072)
def masked(code):
    mask, weights = decode(code)
    return pack(mask, [w if mask >> j & 1 else 0 for j, w in enumerate(weights)])


def parent_use(parents, depth):
    require(len(parents) == 64 and all(0 <= i < 64 for i in parents), 'parent index')
    next_depth = [depth[p] + (i >= 2) for i, p in enumerate(parents)]
    freq = Counter(parents[2:])
    return next_depth, dict(parents=len(freq), early=sum(v for k, v in freq.items() if k < 16),
                            elite=freq[0]+freq[1], concentration=sum(v*v for v in freq.values()),
                            depth=sum(next_depth[2:]))


def measure(tree, ids, passes, ref):
    cumulative = [set() for _ in LEVELS]
    depth = [0]*64
    results = []
    total = first = 0
    for t, pop in enumerate(tree[1:], 1):
        depth, row = parent_use([p for p, _, _ in pop], depth)
        codes = [c for _, c, _ in pop[2:]]
        controllers = [key(c) for c in codes]
        n = sum(c in passes for c in controllers)
        if n and not first:
            first = t
        total += n
        levels = (set(codes), set(map(masked, codes)), set(controllers),
                  {ids[c] for c in controllers})
        a, b = 62, t*62
        for name, seen, current in zip(LEVELS, cumulative, levels):
            before = len(seen)
            seen.update(current)
            require(0 < len(current) <= a and before <= len(seen) <= b, 'nested counts')
            a, b = len(current), len(seen)
            row[name], row['cumulative_'+name] = a, b
        results.append(row)
    final = sum(key(c) in passes for _, c, _ in tree[-1])
    check = dict(discovery=int(bool(total)), passing_births=total, first_round=first or '',
                 final=int(bool(final)), final_count=final)
    require(all(str(v) == ref[k] for k, v in check.items()), '021 outcome drift')
    return results


def summarize(index, random, scale):
    require(len(index) == len(random) == 2048, 'pair count')
    diff = [b-a for a, b in zip(index, random)]
    founders = [sum(diff[i:i+64]) for i in range(0, 2048, 64)]
    total = sum(diff)
    require(total == sum(founders) == sum(random)-sum(index), 'contrast identity')
    def signs(values):
        return sum(x > 0 for x in values), sum(x < 0 for x in values), values.count(0)
    pos, neg, tie = signs(diff)
    fp, fn, ft = signs(founders)
    return dict(index=Q(sum(index), 2048*scale), random=Q(sum(random), 2048*scale),
                delta=Q(total, 2048*scale), gains=pos, losses=neg, ties=tie,
                positive=fp, negative=fn, tied=ft,
                drop_min=Q(total-max(founders), 1984*scale),
                drop_max=Q(total-min(founders), 1984*scale))


def run(source, dst):
    paths = {k: checked(ROOT/'reports/e2b-021-streams.csv' if k == 'streams.csv'
                        else source/k, sha) for k, sha in HASHES.items()}
    founders = panel()
    jobs = [(seed, s, b, variants[-1], r) for seed, variants in founders.items()
            for s in streams(seed) for b, r in product(range(2), repeat=2)]
    require(len(jobs) == 8192 and paths['assignments.txt'].read_text() ==
            ''.join(f'{s} {b} {c} {r}\n' for _, s, b, c, r in jobs), 'assignments')
    dst.mkdir(parents=True)
    ids, passes = policies(paths['counts.txt'])
    print('Verified', len(ids), 'controllers', len(set(ids.values())), 'behaviors', flush=True)
    data = {}
    with paths['births.txt'].open() as f, paths['streams.csv'].open() as prior:
        refs = csv.DictReader(prior)
        for seed, s, b, code, r in jobs:
            ref = next(refs)
            require((seed, s, MODES[b], RULES[r]) ==
                    (int(ref['seed']), int(ref['stream']), ref['mode'], ref['rule']), 'order')
            tree = read_tree(f, code, b)
            initial = [c for _, c, _ in tree[1]]
            if not b and not r:
                baseline = initial
            require(initial == baseline, 'first round')
            data[b, r, s] = measure(tree, ids, passes, ref)
        require(not f.read() and next(refs, None) is None and len(data) == 8192, 'coverage')
    groups, details, paired = [], [], []
    for b in (1, 0):
        mode = MODES[b]
        for t in range(12):
            for name, scale in SCALES.items():
                values = [[], []]
                for seed in founders:
                    for r in (0, 1):
                        values[r].extend(data[b, r, s][t][name] for s in streams(seed))
                    if t == 11:
                        a, z = [Q(sum(v[-64:]), 64*scale) for v in values]
                        details.append(dict(mode=mode, seed=seed, metric=name,
                                            index=a, random=z, delta=z-a))
                groups.append(dict(mode=mode, round=t+1, metric=name, **summarize(*values, scale)))
        for seed in founders:
            for s in streams(seed):
                for r in (0, 1):
                    paired.append(dict(mode=mode, seed=seed, stream=s, rule=RULES[r],
                                       **{k: Q(v, SCALES[k]) for k, v in data[b,r,s][-1].items()}))
    for name, records in [('rounds', groups), ('founders', details), ('streams', paired)]:
        csv_output(dst/(name+'.csv'), records)
    audit = dict(inputs=HASHES, runner=digest(Path(__file__)),
                 files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print('Audit passed', len(data), 'archives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--source', type=Path, default=ROOT/'runs/e2b-021')
    args = parser.parse_args()
    run(args.source, args.destination)
