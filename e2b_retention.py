"""E2B-018. Separate final absence from original training rank on frozen archives."""
import argparse
import csv
import json
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

from e2b_pinned import MODES, WEIGHTS, assignments, panel
from e2b_rescore import (ROOT, PASS, active, checked, csv_output, digest, evaluate,
                         observation, overwrite, require, winner)

HASHES = {
    'births.txt': 'cc1c76755670c475bc9bbf9285a07c722a234d139c50725553e0e06ae04f4295',
    'assignments.txt': 'c0b0069b253d768fa07daedbd6a78a81134d4daa3e717cfb855dfcf4e5b8c117',
    'streams.csv': '7ac908bf7a03626afb8077dfb9dad78d3850d0155b5f8da1e13cd9174130cd5b',
}
STATES = ('none', 'absent', 'deficit', 'tie', 'winner')


@lru_cache(65536)
def keys(code):
    return tuple(active(overwrite(code, w)) for w in WEIGHTS)


def archives(source, founders):
    raw = checked(source/'births.txt', HASHES['births.txt'])
    plan = checked(source/'assignments.txt', HASHES['assignments.txt'])
    prior = checked(ROOT/'reports/e2b-017-streams.csv', HASHES['streams.csv'])
    jobs = list(assignments(founders))
    require(plan.read_text() == ''.join(f'{s} {b} {c}\n' for _, s, b, _, c in jobs),
            'assignment drift')
    with raw.open() as f, prior.open() as records:
        rows = csv.DictReader(records)
        for seed, s, b, w, start in jobs:
            ref = next(rows)
            require((seed, s, MODES[b], w) == (int(ref['seed']), int(ref['stream']),
                    ref['mode'], int(ref['training'])), 'stream order')
            proposals = []
            for t in range(13):
                pop = []
                for i in range(64):
                    bank, arm, branch, g, j, p, c, hits = map(int, f.readline().split())
                    require((bank, arm, branch, g, j) == (3212, 1, 10, t+1, i), 'birth order')
                    require((c >> 16 & 15) == w+7 and (not b or hits == 64), 'training drift')
                    if t == 0:
                        require(c == start, 'initial clone')
                    elif i >= 2:
                        proposals.append(keys(c))
                    pop.append((p, c, hits))
            best = winner(pop)
            require((best, *pop[best][1:]) == tuple(int(ref[k]) for k in
                    ('winner_index', 'winner', 'training_hits')), 'winner drift')
            require(len(proposals) == 744, 'proposal count')
            yield ref, proposals, pop
        require(not f.read() and next(rows, None) is None, 'trailing data')


def classify(indices, final, hits):
    order = sorted(range(len(hits)), key=lambda i: (-hits[i], i))
    passed = [i for i in order if i in final]
    require(not passed or indices, 'final passage without discovery')
    best = passed[0] if passed else None
    top = order[0]
    if not passed:
        state = 'absent' if indices else 'none'
    elif best == top:
        state = 'winner'
    else:
        state = 'tie' if hits[best] == hits[top] else 'deficit'
    return dict(**observation(indices, best == top),
                last_round=indices[-1]//62+1 if indices else '',
                final_pass=int(bool(passed)), final_count=len(passed),
                best_index=best if passed else '', best_hits=hits[best] if passed else '',
                state=state)


def readouts(data, good):
    rows = []
    for ref, proposals, pop in data:
        hits = [h for _, _, h in pop]
        for j, w in enumerate(WEIGHTS):
            indices = [i for i, pair in enumerate(proposals) if pair[j] in good]
            final = {i for i, (_, c, _) in enumerate(pop) if keys(c)[j] in good}
            obs = classify(indices, final, hits)
            if w == -3:
                require(all(str(obs[k]) == ref[k] for k in
                            ('discovery', 'first_round', 'first_index', 'passing', 'winner_pass')),
                        '017 outcome drift')
            if ref['mode'] == 'restored' and ref['training'] == '-1':
                require(all(rows[-2][k] == v for k, v in obs.items()), 'blocked drift')
            rows.append(dict(seed=int(ref['seed']), stream=int(ref['stream']), mode=ref['mode'],
                             training=int(ref['training']), score=w,
                             winner_index=ref['winner_index'], training_hits=ref['training_hits'],
                             **obs))
    return rows


def counts(values, n):
    c = Counter(v['state'] for v in values)
    d, f, w = (sum(v[k] for v in values) for k in ('discovery', 'final_pass', 'winner_pass'))
    require(len(values) == n and 0 <= w <= f <= d <= n and
            (n-d, d-f, f-w, w) == (c['none'], c['absent'], c['tie']+c['deficit'], c['winner']),
            'stage accounting')
    return dict(n=n, discovery=d, final=f, outranked=f-w, **{s: c[s] for s in STATES})


def summarize(rows, founders):
    index = {(r['mode'], r['score'], r['stream'], r['training']): r for r in rows}
    require(len(index) == len(rows) == 8192, 'readout count')
    ids = {seed: [] for seed in founders}
    for seed, s, b, w, _ in assignments(founders):
        if not b and w == -3:
            ids[seed].append(s)
    streams = [s for group in ids.values() for s in group]
    require(len(set(streams)) == 1024, 'pair count')
    groups, details, pairs = [], [], []
    for mode, score in product(MODES, WEIGHTS):
        def cell(s, w):
            return index[mode, score, s, w]
        for w in WEIGHTS:
            meta = dict(mode=mode, score=score, training=w)
            groups.append(dict(**meta, **counts([cell(s, w) for s in streams], 1024)))
            for seed, group in ids.items():
                details.append(dict(**meta, seed=seed, **counts([cell(s, w) for s in group], 32)))
        a, b = groups[-2:]
        require(a['winner']-b['winner'] == a['discovery']-b['discovery'] +
                b['absent']-a['absent'] + b['outranked']-a['outranked'], 'gap identity')
        table = Counter((cell(s, -3)['state'], cell(s, -1)['state']) for s in streams)
        if mode == 'ordinary' and score == -3:
            require(sum(table['winner', v] for v in ('absent', 'deficit', 'tie')) == 19,
                    'shared discovery disagreement')
        for u, v in product(STATES, repeat=2):
            pairs.append(dict(mode=mode, score=score, train_minus3=u, train_minus1=v,
                              streams=table[u, v]))
    return groups, details, pairs


def run(source, dst):
    founders = panel()
    dst.mkdir(parents=True)
    data = list(archives(source, founders))
    require(len(data) == 4096, 'archive count')
    policies = {c for _, proposals, _ in data for pair in proposals for c in pair}
    policies.update(k for _, _, pop in data for _, c, _ in pop for k in keys(c))
    binary = ROOT/'build/am_census'
    rates = evaluate([('C', 'X', k) for k in sorted(policies)], binary, dst)
    rows = readouts(data, {k for (_, _, k), rate in rates.items() if rate >= PASS})
    groups, details, pairs = summarize(rows, founders)
    for name, records in [('groups', groups), ('founders', details), ('pairs', pairs),
                          ('streams', rows)]:
        csv_output(dst/(name+'.csv'), records)
    audit = dict(inputs=HASHES, policies=len(policies), runner=digest(Path(__file__)),
                 binary=digest(binary), files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print('Audit passed', len(policies), 'policies', len(rows), 'readouts')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--source', type=Path, default=ROOT/'runs/e2b-017')
    args = parser.parse_args()
    run(args.source, args.destination)
