"""E2B-025. Test standard versus restricted inheritance under both tie policies."""
import argparse
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e2b_inheritance import (ROOT, Q, REPLICATION, SEEDS, Random, challenge, csv_output,
                             digest, mean, pack, replay, require, score_all, summarize)
from e2b_repeatability import tail

PANEL = range(3701, 3749)
POLICIES = ('index', 'shuffled')


def audit(records, seeds):
    searches = []
    for seed in seeds:
        rng = Random(seed)
        start = [pack(rng.below(256), [rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
        for slow in (0, 1):
            founder, _ = replay(records, seed, slow, 0, start)
            for branch in range(10, 14):
                for shuffled, policy in enumerate(POLICIES):
                    for restricted in (0, 1):
                        data = challenge(records, seed, slow, branch, restricted, founder,
                                         shuffled=shuffled)
                        data[0]['policy'] = policy
                        searches.append(data)
    require(len(searches) == 32*len(seeds) and not records.read(), 'search count')
    return searches


def batch(job):
    dst, seeds = job
    dst.mkdir()
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([ROOT/'build/am_inheritance', 'compare'],
                       input=''.join(f'{s}\n' for s in seeds), text=True, stdout=f, check=True)
    print('Completed searches', seeds[0], seeds[-1], flush=True)
    with raw.open() as f:
        searches = audit(f, seeds)
    print('Replayed', seeds[0], seeds[-1], flush=True)
    rows = score_all(searches, ROOT/'build/am_census', dst)
    print('Timing verified', seeds[0], seeds[-1], flush=True)
    return rows


def stats(name, values):
    pos = sum(v > 0 for v in values)
    neg = sum(v < 0 for v in values)
    drops = [(sum(values)-v)/(len(values)-1) for v in values]
    p = supported = ''
    if name == 'shuffled':
        prob = tail(pos, neg)
        p = format(float(prob), '.12g')
        supported = int(sum(values) > 0 and prob <= Q(1, 20))
    return dict(contrast=name, delta=mean(values), positive=pos, negative=neg,
                tied=values.count(0), drop_min=min(drops), drop_max=max(drops),
                p=p, supported=supported)


def analyze(rows):
    require(len(rows) == 1536 and sum(r['evaluations'] for r in rows) == 3735552 and
            sum(r['proposals'] for r in rows) == 3523584 and
            sum(r['work'] for r in rows)+96*4423680 == 117244428288, 'budget')
    groups, blocks = [], []
    for policy in POLICIES:
        subset = [r for r in rows if r['policy'] == policy]
        overall = summarize('all', subset)
        require(overall['pairs'] == 384, 'paired denominator')
        groups.append(dict(policy=policy, **overall))
        for field in ('arm', 'task', 'schedule', 'seed'):
            for value in sorted({r[field] for r in subset}):
                group = summarize(value, [r for r in subset if r[field] == value])
                groups.append(dict(policy=policy, **group))
                require(group['pairs'] == (8 if field == 'seed' else 192), 'subgroup budget')
    index = {(g['policy'], g['group']): g['delta'] for g in groups}
    for seed in PANEL:
        a, b = (index[policy, seed] for policy in POLICIES)
        blocks.append(dict(seed=seed, index=a, shuffled=b, interaction=b-a))
    effects = [stats(k, [b[k] for b in blocks]) for k in (*POLICIES, 'interaction')]
    require(all(e['delta'] == index[e['contrast'], 'all'] for e in effects[:2]) and
            effects[2]['delta'] == effects[1]['delta']-effects[0]['delta'], 'block weighting')
    return groups, blocks, effects


def run(dst):
    require(len(PANEL) == 48 and set(PANEL).isdisjoint([*SEEDS, *REPLICATION]), 'seeds')
    dst.mkdir(parents=True)
    jobs = [(dst/str(PANEL[i]), PANEL[i:i+12]) for i in range(0, len(PANEL), 12)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [r for result in pool.map(batch, jobs) for r in result]
    groups, blocks, effects = analyze(rows)
    for name, records in [('groups', groups), ('slots', rows), ('blocks', blocks),
                          ('effects', effects)]:
        csv_output(dst/(name+'.csv'), records)
    audit_data = dict(runner=digest(Path(__file__)), search=digest(ROOT/'build/am_inheritance'),
                      census=digest(ROOT/'build/am_census'), seeds=list(PANEL),
                      files={str(p.relative_to(dst)): digest(p) for p in sorted(dst.rglob('*'))
                             if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(audit_data, indent=2)+'\n')
    print('Replay and scoring passed', len(rows), 'searches')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    run(parser.parse_args().destination)
