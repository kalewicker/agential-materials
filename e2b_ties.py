"""E2B-021. Paired index and shuffled priorities with identical search draws."""
import argparse
import json
import subprocess
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

from e2b_lineage import STATES, trace
from e2b_pinned import (MODES, PASS, Q, ROOT, active, csv_output, digest, evaluate,
                        overwrite, panel, replay, require, sign_stats)
from e2b_schedules import Random, tape

N = 64
RULES = ('index', 'random')


def streams(seed):
    start = 16384 + N*(seed-3501)
    return range(start, start+N)


def priorities(stream):
    rng = Random(tape(3212, 2, 0, stream))
    result = []
    for _ in range(12):
        order = list(range(64))
        for i in range(63, 0, -1):
            j = rng.below(i+1)
            order[i], order[j] = order[j], order[i]
        result.append(order)
    return result


def read(f, stream, blocked, code, orders):
    tree = []
    replay(f, 3212, 1, 10, [code]*64, stream=stream, horizon=13,
           observe=lambda t, pop: tree.append(pop), expression_mask=247 if blocked else 255,
           pin_pulse=-1, priorities=orders)
    require(all(h == 64 for _, _, h in tree[0]), 'initial scores')
    if blocked:
        require(all(h == 64 for pop in tree for _, _, h in pop), 'blocked score')
    return tree


@lru_cache(65536)
def key(code):
    return active(overwrite(code, -3))


def outcome(tree, good):
    passing = [{i for i, (_, c, _) in enumerate(pop) if key(c) in good} for pop in tree]
    births = [(t, i) for t, pop in enumerate(passing) for i in sorted(pop) if t and i >= 2]
    require(not passing[0] and not passing[1], 'unexpected one-step pass')
    if births:
        summary, _ = trace([[p for p, _, _ in pop] for pop in tree], passing)
        state = summary['outcome']
        descendants = summary['descendants']
    else:
        require(not any(passing), 'unrooted passage')
        state, descendants = 'none', 0
    return dict(discovery=int(bool(births)), first_round=births[0][0] if births else '',
                passing_births=len(births), descendants=descendants,
                final_count=len(passing[-1]), final=int(bool(passing[-1])), state=state)


def audit(raw, founders, good):
    rows = []
    with raw.open() as f:
        for seed, variants in founders.items():
            for stream in streams(seed):
                orders = priorities(stream)
                first = None
                for b, mode in enumerate(MODES):
                    for random, rule in enumerate(RULES):
                        tree = read(f, stream, b, variants[-1], orders if random else None)
                        gen = [c for _, c, _ in tree[1]]
                        if first is None:
                            first = gen
                        require(first == gen, 'first-round draw drift')
                        rows.append(dict(seed=seed, stream=stream, mode=mode, rule=rule,
                                         **outcome(tree, good)))
        require(not f.read(), 'trailing records')
    return rows


def contrast(pairs):
    result = {}
    for rule, side in zip(RULES, zip(*pairs)):
        counts = Counter(side)
        require(sum(counts[k] for k in STATES) == len(pairs), 'state partition')
        result[rule+'_discovery'] = len(pairs)-counts['none']
        for state in STATES[1:]:
            result[rule+'_'+state] = counts[state]
    for endpoint in ('discovery', 'present', 'extinct', 'loss'):
        result['delta_'+endpoint] = Q(result['random_'+endpoint]-result['index_'+endpoint], len(pairs))
    gains = sum(a != 'present' and b == 'present' for a, b in pairs)
    losses = sum(a == 'present' and b != 'present' for a, b in pairs)
    require(result['delta_present'] == Q(gains-losses, len(pairs)) ==
            result['delta_discovery']-result['delta_extinct']-result['delta_loss'], 'gap')
    return dict(streams=len(pairs), **result, gains=gains, losses=losses)


def summarize(rows, founders):
    index = {(r['mode'], r['stream'], r['rule']): r['state'] for r in rows}
    require(len(index) == len(rows) == 8192, 'panel coverage')
    groups, details, tables = [], [], []
    for mode in MODES:
        all_pairs, deltas = [], []
        for seed in founders:
            pairs = [(index[mode, s, 'index'], index[mode, s, 'random']) for s in streams(seed)]
            stats = contrast(pairs)
            details.append(dict(mode=mode, seed=seed, **stats))
            deltas.append(stats['delta_present'])
            all_pairs.extend(pairs)
        counts = Counter(all_pairs)
        for a, b in product(STATES, repeat=2):
            tables.append(dict(mode=mode, index=a, random=b, streams=counts[a, b]))
        group = contrast(all_pairs)
        signs = sign_stats(deltas)
        require(len(all_pairs) == 2048 and signs.pop('delta') == group['delta_present'], 'mean')
        if mode == 'restored':
            signs['p'] = signs['supported'] = ''
        groups.append(dict(mode=mode, **group, **signs))
    return groups, details, tables


def run(dst):
    founders = panel()
    jobs = [(s, b, variants[-1], r) for seed, variants in founders.items()
            for s in streams(seed) for b, r in product(range(2), repeat=2)]
    require(len(jobs) == 8192 and len({j[0] for j in jobs}) == 2048, 'assignment count')
    dst.mkdir(parents=True)
    binary, census = ROOT/'build/am_activation', ROOT/'build/am_census'
    requests = ''.join(f'{s} {b} {c} {r}\n' for s, b, c, r in jobs)
    (dst/'assignments.txt').write_text(requests)
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([binary, 'ties'], input=requests, text=True, stdout=f, check=True)
    print('Search complete', flush=True)
    with raw.open('rb') as f:
        keys = {key(int(line.split()[6])) for line in f}
    rates = evaluate([('C', 'X', c) for c in sorted(keys)], census, dst)
    print('Verified', len(keys), 'policies', flush=True)
    rows = audit(raw, founders, {c for (_, _, c), rate in rates.items() if rate >= PASS})
    groups, details, tables = summarize(rows, founders)
    for name, records in [('groups', groups), ('founders', details), ('pairs', tables),
                          ('streams', rows)]:
        csv_output(dst/(name+'.csv'), records)
    manifest = dict(runner=digest(Path(__file__)), policies=len(keys), search=digest(binary),
                    census=digest(census), files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Audit passed', len(rows), 'archives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    run(parser.parse_args().destination)
