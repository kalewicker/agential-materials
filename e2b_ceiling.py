"""E2B-028. Evolution after a perfect starting controller is available."""
import argparse
import hashlib
import json
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e2b_prior_selection import (ROOT, Q, Random, csv_output, decision, digest, effective,
                                 endpoints, evaluate, mean, pack, replay, require, score, tape)

SEEDS = range(4001, 4097)
CHOICES = ('late', 'initial')
BINARY = ROOT/'build/am_prior_selection'


def population(seed):
    rng = Random(seed)
    return [pack(rng.below(256), [rng.below(15)-7 for _ in range(8)]) for _ in range(64)]


def reserve(seed, slow, start):
    rng = Random(tape(seed, slow+2, 0, 0))
    priority = list(range(64))
    for i in range(63, 0, -1):
        j = rng.below(i+1)
        priority[i], priority[j] = priority[j], priority[i]
    hits = [score(c, slow, seed, 0, 0) for c in start]
    slot = max(range(64), key=lambda i: (hits[i], -priority[i]))
    return slot, start[slot], hits[slot], hits.count(8)


def eligible(records):
    return all(r[2] == 8 for r in records)


def screen(dst):
    raw = dst/'screen.txt'
    with raw.open('x') as f:
        subprocess.run([BINARY, 'screen'], stdout=f, check=True)
    panel, rows = {}, []
    with raw.open() as f:
        for seed in SEEDS:
            start = population(seed)
            records = [reserve(seed, slow, start) for slow in (0, 1)]
            keep = eligible(records)
            for slow, values in enumerate(records):
                require(tuple(map(int, f.readline().split())) == (seed, slow, *values),
                        'screen drift')
                slot, code, hits, perfect = values
                rows.append(dict(seed=seed, arm='BC'[slow], slot=slot, founder=code,
                                 hits=hits, perfect=perfect, enrolled=int(keep)))
            if keep:
                panel[seed] = records
        require(not f.read(), 'extra screening rows')
    ledger = dst/'screen.csv'
    csv_output(ledger, rows)
    sha = digest(ledger)
    (dst/'screen.sha256').write_text(sha+'\n')
    print('Frozen', len(panel), 'of', len(SEEDS), 'blocks', sha, flush=True)
    return panel


def audit(f, panel):
    founders, searches = [], []
    for seed, reserved in panel.items():
        start = population(seed)
        for slow, arm in enumerate('BC'):
            origins = list(range(64))
            def trace(t, parents):
                if t > 1:
                    origins[:] = [origins[p] for p in parents]
            last = []
            champion, hits, _ = replay(f, seed, slow, 0, 0, start, last=last, choice=2, observe_parents=trace)
            slot = max(range(64), key=lambda i: (last[i][1], -last[i][3]))
            early, initial, first_hits, _ = reserved[slow]
            require(last[slot][0] == champion and hits == first_hits == 8, 'R0 ceiling')
            seen = {}
            for tag, (i, c, source) in enumerate(((slot, champion, origins[slot]),
                                                  (early, initial, early))):
                meta = dict(seed=seed, arm=arm, choice=CHOICES[tag], slot=i, founder=c,
                            source_slot=source, source_hits=score(start[source], slow, seed, 0, 0),
                            r0_hits=8, r0_probe=score(c, slow, seed, 0, 1))
                founders.append(meta)
                for branch in range(10, 14):
                    fingerprint = hashlib.sha256()
                    win, trained, proposals = replay(f, seed, slow, 0, branch, [c]*64,
                                                     choice=tag, fingerprint=fingerprint)
                    require(seen.setdefault((c, branch), fingerprint.digest()) ==
                            fingerprint.digest(), 'duplicate history drift')
                    horizon = 36 if slow else 40
                    row = dict(**meta, task='X' if branch < 12 else 'O',
                               schedule=('fixed','crossed')[branch%2], winner=win, hits=trained,
                               final_probe=score(win, slow, seed, 0, 1),
                               evaluations=64*horizon, proposals=62*(horizon-1),
                               work=64*horizon*128*(24+13*(16+2*slow)))
                    searches.append((row, proposals))
    require(not f.read(), 'trailing records')
    return founders, searches


def batch(job):
    dst, panel = job
    dst.mkdir()
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([BINARY, 'ceiling'], input=''.join(f'{s}\n' for s in panel),
                       text=True, stdout=f, check=True)
    print('Search complete', dst.name, len(panel), 'blocks', flush=True)
    with raw.open() as f:
        founders, searches = audit(f, panel)
    print('Replay passed', dst.name, flush=True)
    policies = {(r['arm'], r['task'], effective(c)) for r, codes in searches
                for c in [r['founder'], r['winner'], *codes]}
    rates = evaluate(sorted(policies), ROOT/'build/am_census', dst)
    return founders, [endpoints(r, codes, rates) for r, codes in searches]


def summarize(name, pairs):
    counts = Counter((a['gained'], b['gained']) for a, b in pairs)
    shared = [(a,b) for a,b in pairs if not a['entry'] and not b['entry']]
    row = dict(group=name, pairs=len(pairs), late_only=counts[1,0], initial_only=counts[0,1],
               both=counts[1,1], neither=counts[0,0], both_failed_entry=len(shared),
               delta=Q(counts[1,0]-counts[0,1], len(pairs)))
    for i, choice in enumerate(CHOICES):
        for field in ('entry', 'final', 'gained', 'lost', 'discovery'):
            row[choice+'_'+field] = sum(pair[i][field] for pair in pairs)
        for field in ('entry_min', 'final_min', 'r0_probe', 'final_probe', 'hits'):
            row[choice+'_'+field] = mean(pair[i][field] for pair in pairs)
        row[choice+'_shared_final'] = sum(pair[i]['final'] for pair in shared)
        require(row[choice+'_final']-row[choice+'_entry'] ==
                row[choice+'_gained']-row[choice+'_lost'], 'acquisition partition')
    require(row['delta'] == Q(row['late_gained']-row['initial_gained'], len(pairs)), 'pair gap')
    return row


def analyze(panel, founders, rows):
    n = len(panel)
    require(len(founders) == len({(r['seed'], r['arm'], r['choice']) for r in founders})
            == 4*n, 'founders')
    require(sum(64*(40 if r['arm']=='B' else 36) for r in founders if r['choice']=='late')
            == 4864*n and sum(r['evaluations'] for r in rows) == 38912*n and
            sum(r['proposals'] for r in rows) == 36704*n and
            sum(r['work'] for r in rows)+2*n*4423680 == 1225719808*n, 'budget')
    index = {(r['seed'], r['arm'], r['task'], r['schedule'], r['choice']): r for r in rows}
    require(len(index) == len(rows) == 16*n, 'coverage')
    pairs = [(index[s,a,t,k,'late'], index[s,a,t,k,'initial'])
             for s in panel for a in 'BC' for t in 'XO' for k in ('fixed', 'crossed')]
    groups = [summarize('all', pairs)]
    for field in ('arm', 'task', 'schedule', 'seed'):
        for value in sorted({r[field] for r in rows}):
            groups.append(summarize(value, [p for p in pairs if p[0][field] == value]))
    blocks = groups[-n:]
    values = [b['delta'] for b in blocks]
    if n == 1:
        v = values[0]
        stats = dict(delta=v, positive=int(v>0), negative=int(v<0), tied=int(v==0),
                     drop_min='', drop_max='', p='0.5' if v>0 else '1', supported=0)
    else:
        stats = decision(values)
    require(all(b['pairs']==8 for b in blocks) and [b['group'] for b in blocks]==list(panel)
            and stats['delta']==groups[0]['delta'], 'block weighting')
    return groups, stats


def run(dst):
    dst.mkdir(parents=True)
    panel = screen(dst)
    if not panel:
        return
    jobs = [(dst/str(i), {s: panel[s] for s in list(panel)[i:i+12]})
            for i in range(0, len(panel), 12)]
    founders, rows = [], []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for starts, challenges in pool.map(batch, jobs):
            founders.extend(starts)
            rows.extend(challenges)
    groups, stats = analyze(panel, founders, rows)
    require(digest(dst/'screen.csv') == (dst/'screen.sha256').read_text().strip(), 'ledger drift')
    for name, records in [('founders', founders), ('slots', rows), ('groups', groups),
                          ('decision', [stats])]:
        csv_output(dst/(name+'.csv'), records)
    manifest = dict(runner=digest(Path(__file__)), search=digest(BINARY), seeds=list(panel),
                    census=digest(ROOT/'build/am_census'),
                    files={str(p.relative_to(dst)): digest(p) for p in sorted(dst.rglob('*'))
                           if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Replay and timing checks passed', len(rows), 'searches')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    run(parser.parse_args().destination)
