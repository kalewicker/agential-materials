"""E2B-017. Matched searches with fixed training weights and a common readout."""
import argparse
import csv
import json
import subprocess
from pathlib import Path

from e2b_activation import ROOT, PASS, Q, active, csv_output, digest, evaluate, require, winner
from e2b_portability import sign_stats, variants
from e2b_rescore import EXPECTED, checked, observation, overwrite
from e2b_schedules import replay

N = 32
WEIGHTS = (-3, -1)
MODES = ('ordinary', 'restored')


def panel():
    path = checked(ROOT/'reports/e2b-015-panel.csv', EXPECTED['panel.csv'])
    with path.open() as f:
        founders = {int(r['seed']): variants(int(r['founder']))
                    for r in csv.DictReader(f) if int(r['enrolled'])}
    require(len(founders) == 32, 'enrollment')
    return founders


def assignments(founders):
    for seed, codes in founders.items():
        start = 8192 + N*(seed-3501)
        for stream in range(start, start+N):
            for b in (0, 1):
                for w in WEIGHTS:
                    yield seed, stream, b, w, codes[w]


def read(f, stream, b, w, code):
    tree = []
    replay(f, 3212, 1, 10, [code]*64, stream=stream, horizon=13,
           expression_mask=247 if b else 255, pin_pulse=w,
           observe=lambda t, pop: tree.append(pop))
    require(all(h == 64 for _, _, h in tree[0]), 'initial scores')
    return tree


def paired(left, right, blocked):
    hits_split = parent_split = None
    for t, (a, b) in enumerate(zip(left, right)):
        for (p, c, h), (q, d, k) in zip(a, b):
            if blocked:
                require(h == k == 64 and p == q, 'blocked search drift')
            if p != q and parent_split is None:
                require(hits_split is not None and hits_split < t, 'early parent split')
                parent_split = t
            if parent_split is None:
                require(c == overwrite(d, -3), 'unmatched proposals')
            if h != k and hits_split is None:
                hits_split = t
    return hits_split or '', parent_split or ''


def common(tree):
    def key(code):
        return active(overwrite(code, -3))
    proposals = [key(c) for pop in tree[1:] for _, c, _ in pop[2:]]
    require(len(proposals) == 744, 'proposal count')
    i = winner(tree[-1])
    _, code, hits = tree[-1][i]
    return proposals, key(code), dict(winner_index=i, winner=code, training_hits=hits)


def audit(f, jobs):
    archives, keys = [], set()
    for seed, stream, b, w, code in jobs:
        tree = read(f, stream, b, w, code)
        if w == -3:
            left = tree
            continue
        hs, ps = paired(left, tree, b)
        for weight, history in zip(WEIGHTS, (left, tree)):
            proposals, win, info = common(history)
            keys.update(proposals)
            keys.add(win)
            meta = dict(seed=seed, stream=stream, mode=MODES[b], training=weight,
                        hits_split=hs, parent_split=ps, **info)
            archives.append((meta, proposals, win))
    require(not f.read() and len(archives) == len(jobs), 'archive count')
    return archives, keys


def score(archives, good):
    rows = []
    for meta, proposals, win in archives:
        obs = observation([i for i, c in enumerate(proposals) if c in good], win in good)
        require(obs['discovery'] >= obs['winner_pass'], 'winner without discovery')
        require(obs['first_round'] != 1, 'one-step access on zero-access panel')
        rows.append(dict(**meta, **obs))
    return rows


def summarize(rows, founders):
    index = {(r['seed'], r['stream'], r['mode'], r['training']): r for r in rows}
    require(len(index) == len(rows) == 4096, 'readout count')
    details, totals = [], []
    for mode in MODES:
        for endpoint in ('discovery', 'winner_pass'):
            group = []
            for seed in founders:
                start = 8192 + N*(seed-3501)
                pairs = [(index[seed, s, mode, -3][endpoint], index[seed, s, mode, -1][endpoint])
                         for s in range(start, start+N)]
                if mode == 'restored':
                    require(all(a == b for a, b in pairs), 'control readout')
                a, b = map(sum, zip(*pairs))
                group.append(dict(mode=mode, endpoint=endpoint, seed=seed, n=N,
                                  minus3=a, minus1=b, only3=pairs.count((1, 0)),
                                  only1=pairs.count((0, 1)), both=pairs.count((1, 1)),
                                  neither=pairs.count((0, 0)), delta=Q(a-b, N)))
            details.extend(group)
            stats = sign_stats([r['delta'] for r in group])
            if (mode, endpoint) != ('ordinary', 'discovery'):
                stats['p'] = stats['supported'] = ''
            counts = {k: sum(r[k] for r in group)
                      for k in ('minus3', 'minus1', 'only3', 'only1', 'both', 'neither')}
            require(stats['delta'] == Q(counts['only3']-counts['only1'], 1024), 'paired mean')
            totals.append(dict(mode=mode, endpoint=endpoint, streams=1024, **counts, **stats))
    return details, totals


def run(dst):
    founders = panel()
    jobs = list(assignments(founders))
    require(len(jobs) == 4096 and len({j[1] for j in jobs}) == 1024, 'budget')
    dst.mkdir(parents=True)
    binary, census = ROOT/'build/am_activation', ROOT/'build/am_census'
    requests = ''.join(f'{s} {b} {c}\n' for _, s, b, _, c in jobs)
    (dst/'assignments.txt').write_text(requests)
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([binary, 'pin'], input=requests, text=True, stdout=f, check=True)
    with raw.open() as f:
        archives, keys = audit(f, jobs)
    rates = evaluate([('C', 'X', c) for c in sorted(keys)], census, dst)
    rows = score(archives, {c for (_, _, c), rate in rates.items() if rate >= PASS})
    details, totals = summarize(rows, founders)
    for name, data in [('streams', rows), ('founders', details), ('groups', totals)]:
        csv_output(dst/(name+'.csv'), data)
    manifest = dict(panel=EXPECTED['panel.csv'], policies=len(keys), runner=digest(Path(__file__)),
                    search=digest(binary), census=digest(census),
                    files={p.name: digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Audit passed', len(rows), 'archives', len(keys), 'policies')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    run(parser.parse_args().destination)
