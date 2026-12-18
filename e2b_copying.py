"""E2B-024. Partition final mutation depth by the timing of elite copies."""
import argparse
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path

from e2b_factorial import (MODES, N, Q, ROOT, RULES, contrasts, csv_output, digest,
                           matched, panel, requests, require, streams)
from e2b_lineage import read_tree
from e2b_rescore import checked

HASHES = {
    'births.txt': 'cca682d7de052e36c61cbe1ccf331e9727196599be65f37e1f5776ee536942d7',
    'assignments.txt': 'd17170114f1c101451489680111a79b9ee91c725070a8ff0797af253cb6c113c',
    'streams.csv': '5370cf5c012d2c8ec6db0b6c10f08f412230d669f37b146b2e7f49be4f42c867',
}
FIELDS = ('depth', 'changes', 'initial', 'before_change', 'reverted', 'other')
METRICS = (*FIELDS, 'later', 'short_rounds', 'long_rounds', 'long_fraction')


def expectation(rule):
    # E[t] is the marginal probability that the path occupies slot 0 or 1 at t.
    elite = Q(1) if rule[0] == 'I' else Q(2, 64)
    tournament = 1-Q(62, 64)**3 if rule[1] == 'I' else Q(2, 64)
    e = [Q(0)]*13
    for t in range(11, 0, -1):
        e[t] = e[t+1]*elite + (1-e[t+1])*tournament
    # To reach prefix k, all earlier slots from k-1 down to 1 must also be elite.
    tails = [Q(1)] + [e[k]*elite**(k-1) for k in range(1, 13)]
    mass = [a-b for a, b in zip(tails, tails[1:])]
    require(sum(mass) == 1 and min(mass) >= 0, 'prefix probabilities')
    initial = sum(tails[1:])
    return mass, dict(depth=12-sum(e), initial=initial, later=sum(e)-initial,
                      long_fraction=tails[6], long_rounds=sum(k*mass[k] for k in range(6, 12)))


def backward(tree, index):
    path = []
    for t in range(12, 0, -1):
        parent, code, _ = tree[t][index]
        path.append((index, code))
        index = parent
    start = previous = tree[0][index][1]
    depth = changes = initial = before = reverted = other = 0
    for i, code in reversed(path):
        if i >= 2:
            depth += 1
            changes += code != previous
        else:
            require(code == previous, 'changed elite')
            if not depth:
                initial += 1
            elif not changes:
                before += 1
            elif code == start:
                reverted += 1
            else:
                other += 1
        previous = code
    return depth, changes, initial, before, reverted, other


def forward(tree):
    start = tree[0][0][1]
    histories = [(0,)*6]*64
    for prev, pop in zip(tree, tree[1:]):
        children = []
        for i, (p, code, _) in enumerate(pop):
            values = list(histories[p])
            if i >= 2:
                values[0] += 1
                values[1] += int(code != prev[p][1])
            else:
                require(code == prev[p][1], 'elite drift')
                slot = 2 if not values[0] else 3 if not values[1] else 4 if code == start else 5
                values[slot] += 1
            children.append(tuple(values))
        histories = children
    return histories[2:]


def check_partition(v, total):
    require(v['depth']+v['initial']+v['later'] == total and
            v['later'] == v['before_change']+v['reverted']+v['other'] and
            v['initial'] == v['long_rounds']+v['short_rounds'], 'copy partition')


def measure(tree, prior_depth):
    paths = [backward(tree, i) for i in range(2, 64)]
    require(paths == forward(tree), 'ancestry drift')
    hist = Counter()
    for d, c, k, b, r, o in paths:
        require(0 <= c <= d and d >= 1 and d+k+b+r+o == 12, 'path count')
        hist[k] += 1
    v = {name: Q(sum(column), 62) for name, column in zip(FIELDS, zip(*paths))}
    require(f"{float(v['depth']):.10f}" == prior_depth, '023 depth drift')
    v['later'] = v['before_change']+v['reverted']+v['other']
    v['long_fraction'] = Q(sum(hist[k] for k in range(6, 12)), 62)
    v['long_rounds'] = Q(sum(k*hist[k] for k in range(6, 12)), 62)
    v['short_rounds'] = v['initial']-v['long_rounds']
    check_partition(v, 12)
    return v, hist


def census(paths, founders):
    jobs = [(seed, s, codes[-1]) for seed, codes in founders.items() for s in streams(seed)]
    require(len(jobs) == len({s for _, s, _ in jobs}) == 1024 and
            paths['assignments.txt'].read_text() == requests(jobs), 'assignments')
    rows, hist = [], Counter()
    with paths['births.txt'].open() as f, paths['streams.csv'].open() as prior:
        refs = csv.DictReader(prior)
        for seed, s, code in jobs:
            seen = {}
            for b, mode in enumerate(MODES):
                for rule in RULES:
                    meta = dict(seed=seed, stream=s, mode=mode, rule=rule)
                    ref = next(refs)
                    require(all(str(v) == ref[k] for k, v in meta.items()), '023 order')
                    tree = read_tree(f, code, b)
                    matched(tree, rule, b, seen)
                    values, counts = measure(tree, ref['depth'])
                    rows.append(dict(**meta, **values))
                    for k, n in counts.items():
                        hist[mode, rule, k] += n
        require(not f.read() and next(refs, None) is None, 'trailing records')
    require(len(rows) == 8192 and sum(hist.values()) == 507904, 'budget')
    return rows, hist


def summary(rows, hist, founders):
    index = {(r['mode'], r['rule'], r['stream']): r for r in rows}
    require(len(index) == 8192, 'duplicate archive')
    groups, distribution, details, effects = [], [], [], []
    for mode in reversed(MODES):
        cells = {}
        for rule in RULES:
            mass, expected = expectation(rule)
            subset = [index[mode, rule, s] for seed in founders for s in streams(seed)]
            v = {k: sum(r[k] for r in subset)/1024 for k in METRICS}
            check_partition(v, 12)
            cells[rule] = v
            groups.append(dict(mode=mode, rule=rule, archives=1024, **v,
                               **{'expected_'+k: x if mode == 'restored' else ''
                                  for k, x in expected.items()}))
            counts = [hist[mode, rule, i] for i in range(12)]
            require(sum(counts) == 63488 and sum(i*n for i, n in enumerate(counts)) ==
                    v['initial']*63488, 'histogram')
            for k, count in enumerate(counts):
                distribution.append(dict(mode=mode, rule=rule, prefix=k, paths=count,
                                         fraction=Q(count, 63488),
                                         expected=mass[k] if mode == 'restored' else ''))
        for metric in METRICS:
            means = contrasts({rule: cells[rule][metric] for rule in RULES})
            values = {name: [] for name in means}
            for seed in founders:
                subset = [contrasts({r: index[mode, r, s][metric] for r in RULES})
                          for s in streams(seed)]
                avg = {name: sum(d[name] for d in subset)/N for name in means}
                details.append(dict(mode=mode, seed=seed, metric=metric, **avg))
                for name in means:
                    values[name].extend(d[name] for d in subset)
            for name, mean in means.items():
                v = values[name]
                by_seed = [sum(v[i:i+N])/N for i in range(0, 1024, N)]
                require(len(v) == 1024 and sum(by_seed) == mean*32, 'paired contrast')
                effects.append(dict(mode=mode, metric=metric, contrast=name, delta=mean,
                                    gains=sum(x > 0 for x in v), losses=sum(x < 0 for x in v),
                                    ties=v.count(0), positive=sum(x > 0 for x in by_seed),
                                    negative=sum(x < 0 for x in by_seed), tied=by_seed.count(0),
                                    drop_min=(32*mean-max(by_seed))/31,
                                    drop_max=(32*mean-min(by_seed))/31))
        for name in means:
            check_partition({r['metric']: r['delta'] for r in effects
                             if r['mode'] == mode and r['contrast'] == name}, 0)
    return groups, distribution, details, effects


def run(source, dst):
    paths = {k: checked(ROOT/'reports/e2b-023-streams.csv' if k == 'streams.csv'
                        else source/k, sha) for k, sha in HASHES.items()}
    dst.mkdir(parents=True)
    founders = panel()
    rows, hist = census(paths, founders)
    groups, distribution, details, effects = summary(rows, hist, founders)
    for name, data in [('groups', groups), ('prefixes', distribution), ('founders', details),
                       ('effects', effects), ('streams', rows)]:
        csv_output(dst/(name+'.csv'), data)
    audit = dict(inputs=HASHES, runner=digest(Path(__file__)),
                 files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print('Audit passed', len(rows), 'archives', sum(hist.values()), 'paths')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--source', type=Path, default=ROOT/'runs/e2b-023')
    args = parser.parse_args()
    run(args.source, args.destination)
