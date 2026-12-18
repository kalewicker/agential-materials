"""E2B-026. Matched prior-task selection and flat-ranking control."""
import argparse
import json
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from e2b_audit import score
from e2b_inheritance import (ROOT, PASS, Q, Random, csv_output, digest, effective,
                             evaluate, fitness, mean, mutate, pack, require, tape)
from e2b_repeatability import tail

SEEDS = range(3801, 3849)
HISTORIES = ('selected', 'flat')
base_hits = lru_cache(65536)(score)


def replay(f, seed, slow, flat, branch, start, *, last=None, choice=None, fingerprint=None, observe_parents=None):
    draws = Random(tape(seed, slow, 0, branch & ~1))
    ties = Random(tape(seed, slow+2, 0, branch & ~1))
    arm, task = 'BC'[slow], 'X' if branch < 12 else 'O'
    horizon = 36 if slow else 40
    previous, proposals = [], set()
    for t in range(1, horizon+1):
        if previous:
            rank = lambda j: (-previous[j][2], previous[j][3])
            elite = sorted(range(64), key=rank)[:2]
        priority = list(range(64))
        for j in range(63, 0, -1):
            k = ties.below(j+1)
            priority[j], priority[k] = priority[k], priority[j]
        current = []
        parents = []
        for i in range(64):
            fields = list(map(int, f.readline().split()))
            if choice is not None:
                require(len(fields) == 12 and fields.pop() == choice, 'choice order')
            *identity, parent, c, actual, assigned, order = fields
            if fingerprint is not None:
                fingerprint.update(bytes((parent, actual, assigned, order)) + c.to_bytes(5, 'big'))
            require(identity == [seed, slow, flat, branch, t, i], 'record order')
            require(order == priority[i], 'priority drift')
            if previous:
                p = elite[i] if i < 2 else min((draws.below(64) for _ in range(3)), key=rank)
                expected = previous[p][0]
                if i >= 2:
                    expected = mutate(expected, draws)
                    if branch:
                        proposals.add(c)
            else:
                p, expected = 0, start[i]
            require((parent, c) == (p, expected), 'birth drift')
            hits = (fitness(effective(c), arm, task, seed, branch%2) if branch
                    else base_hits(c, slow, seed, 0, 0))
            require(actual == hits and assigned == (0 if flat and not branch else hits),
                    'score drift')
            if observe_parents is not None:
                parents.append(parent)
            current.append((c, actual, assigned, order))
        if observe_parents is not None:
            observe_parents(t, parents)
        previous = current
    if last is not None:
        last.extend(previous)
    champion = max(previous, key=lambda item: (item[2], -item[3]))
    return champion[0], champion[1], proposals


def audit(f, seeds):
    searches, founders = [], []
    for seed in seeds:
        rng = Random(seed)
        start = [pack(rng.below(256), [rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
        for slow in (0, 1):
            for flat, history in enumerate(HISTORIES):
                c, actual, _ = replay(f, seed, slow, flat, 0, start)
                meta = dict(seed=seed, arm='BC'[slow], history=history, founder=c,
                            r0_hits=actual, r0_probe=score(c, slow, seed, 0, 1))
                founders.append(meta)
                for branch in range(10, 14):
                    win, hits, proposals = replay(f, seed, slow, flat, branch, [c]*64)
                    generations = 36 if slow else 40
                    row = dict(**meta, task='X' if branch < 12 else 'O',
                               schedule=('fixed', 'crossed')[branch%2], winner=win, hits=hits,
                               final_probe=score(win, slow, seed, 0, 1),
                               evaluations=64*generations, proposals=62*(generations-1),
                               work=64*generations*128*(24+13*(16+2*slow)))
                    searches.append((row, proposals))
    require(not f.read(), 'trailing records')
    return founders, searches


def endpoints(row, codes, rates):
    def rate(c):
        return rates[row['arm'], row['task'], effective(c)]
    start, end = rate(row['founder']), rate(row['winner'])
    entry, final = int(start >= PASS), int(end >= PASS)
    gained = int(not entry and final)
    discovery = int(any(rate(c) >= PASS for c in codes))
    require(not gained or (row['winner'] != row['founder'] and discovery), 'new pass provenance')
    return dict(**row, entry_min=start, final_min=end, entry=entry, final=final,
                gained=gained, lost=int(entry and not final), discovery=discovery)


def batch(job):
    dst, seeds = job
    dst.mkdir()
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([ROOT/'build/am_prior_selection'], input=''.join(f'{s}\n' for s in seeds),
                       text=True, stdout=f, check=True)
    print('Search complete', seeds[0], seeds[-1], flush=True)
    with raw.open() as f:
        founders, searches = audit(f, seeds)
    print('Replay passed', seeds[0], seeds[-1], flush=True)
    policies = {(r['arm'], r['task'], effective(c)) for r, codes in searches
                for c in [r['founder'], r['winner'], *codes]}
    rates = evaluate(sorted(policies), ROOT/'build/am_census', dst)
    return founders, [endpoints(r, codes, rates) for r, codes in searches]


def summarize(name, pairs):
    counts = Counter((a['final'], b['final']) for a, b in pairs)
    shared = [(a, b) for a, b in pairs if not a['entry'] and not b['entry']]
    row = dict(group=name, pairs=len(pairs), selected_only=counts[1,0], flat_only=counts[0,1],
               both=counts[1,1], neither=counts[0,0], both_failed_entry=len(shared),
               delta=Q(counts[1,0]-counts[0,1], len(pairs)))
    for i, history in enumerate(HISTORIES):
        for field in ('entry', 'final', 'gained', 'lost', 'discovery'):
            row[history+'_'+field] = sum(pair[i][field] for pair in pairs)
        for field in ('entry_min', 'final_min', 'hits', 'final_probe'):
            row[history+'_'+field] = mean(pair[i][field] for pair in pairs)
        row[history+'_shared_final'] = sum(pair[i]['final'] for pair in shared)
        net = row[history+'_final']-row[history+'_entry']
        require(net == row[history+'_gained']-row[history+'_lost'], 'transfer partition')
        row[history+'_net'] = net
    return row


def decision(values):
    pos = sum(v > 0 for v in values)
    neg = sum(v < 0 for v in values)
    p = tail(pos, neg)
    drops = [(sum(values)-v)/(len(values)-1) for v in values]
    return dict(delta=mean(values), positive=pos, negative=neg, tied=values.count(0),
                drop_min=min(drops), drop_max=max(drops), p=format(float(p), '.12g'),
                supported=int(p <= Q(1,20) and sum(values) > 0))


def analyze(founders, rows):
    require(len(founders) == len({(r['seed'], r['arm'], r['history']) for r in founders}) == 192,
            'founder count')
    require(sum(64*(40 if r['arm']=='B' else 36) for r in founders) == 466944 and
            sum(r['evaluations'] for r in rows) == 1867776 and
            sum(r['proposals'] for r in rows) == 1761792 and
            sum(r['work'] for r in rows)+192*4423680 == 59259224064, 'budget')
    index = {(r['seed'], r['arm'], r['task'], r['schedule'], r['history']): r for r in rows}
    require(len(rows) == len(index) == 768, 'challenge coverage')
    pairs = [(index[s,a,t,k,'selected'], index[s,a,t,k,'flat'])
             for s in SEEDS for a in 'BC' for t in 'XO' for k in ('fixed', 'crossed')]
    groups = [summarize('all', pairs)]
    for field in ('arm', 'task', 'schedule', 'seed'):
        for value in sorted({r[field] for r in rows}):
            groups.append(summarize(value, [p for p in pairs if p[0][field] == value]))
    blocks = groups[-48:]
    stats = decision([b['delta'] for b in blocks])
    require(all(b['pairs'] == 8 for b in blocks) and [b['group'] for b in blocks] == list(SEEDS)
            and stats['delta'] == groups[0]['delta'], 'block accounting')
    return groups, stats


def run(dst):
    dst.mkdir(parents=True)
    jobs = [(dst/str(SEEDS[i]), SEEDS[i:i+12]) for i in range(0, len(SEEDS), 12)]
    founders, rows = [], []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for starts, challenges in pool.map(batch, jobs):
            founders.extend(starts)
            rows.extend(challenges)
    groups, stats = analyze(founders, rows)
    for name, records in [('founders', founders), ('slots', rows), ('groups', groups),
                          ('decision', [stats])]:
        csv_output(dst/(name+'.csv'), records)
    manifest = dict(runner=digest(Path(__file__)), search=digest(ROOT/'build/am_prior_selection'),
                    census=digest(ROOT/'build/am_census'), seeds=list(SEEDS),
                    files={str(p.relative_to(dst)): digest(p) for p in sorted(dst.rglob('*'))
                           if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Replay and timing checks passed', len(rows), 'searches')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    run(parser.parse_args().destination)
