"""E2B-027. Separate reproductive selection from final founder selection."""
import argparse
import hashlib
import json
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e2b_prior_selection import (ROOT, Q, Random, csv_output, decision, digest, effective,
                                 endpoints, evaluate, mean, pack, replay, require, score)

SEEDS = range(3901, 3949)
CELLS = ('SS', 'SF', 'FS', 'FF')
CONTRASTS = ('SS-FS', 'SF-FF', 'SS-SF', 'FS-FF', 'SS-FF')


def choices(last):
    selected = max(range(len(last)), key=lambda i: (last[i][1], -last[i][3]))
    flat = min(range(len(last)), key=lambda i: last[i][3])
    return selected, flat


def audit(f, seeds):
    founders, searches = [], []
    for seed in seeds:
        rng = Random(seed)
        start = [pack(rng.below(256), [rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
        for slow, arm in enumerate('BC'):
            seen = {}
            for flat in (0, 1):
                last = []
                old, _, _ = replay(f, seed, slow, flat, 0, start, last=last, choice=2)
                slots = choices(last)
                require(len(last) == 64 and old == last[slots[flat]][0], '026 anchor')
                for ignore, slot in enumerate(slots):
                    code, hits, _, priority = last[slot]
                    meta = dict(seed=seed, arm=arm, cell='SF'[flat]+'SF'[ignore],
                                slot=slot, priority=priority, founder=code, r0_hits=hits,
                                r0_probe=score(code, slow, seed, 0, 1))
                    founders.append(meta)
                    for branch in range(10, 14):
                        trace = hashlib.sha256()
                        win, trained, proposals = replay(f, seed, slow, flat, branch, [code]*64,
                                                         choice=ignore, fingerprint=trace)
                        require(seen.setdefault((code, branch), trace.digest()) == trace.digest(),
                                'duplicate founder history drift')
                        generations = 36 if slow else 40
                        row = dict(**meta, task='X' if branch < 12 else 'O',
                                   schedule=('fixed','crossed')[branch%2], winner=win, hits=trained,
                                   final_probe=score(win, slow, seed, 0, 1),
                                   evaluations=64*generations, proposals=62*(generations-1),
                                   work=64*generations*128*(24+13*(16+2*slow)))
                        searches.append((row, proposals))
    require(not f.read(), 'trailing records')
    return founders, searches


def batch(job):
    dst, seeds = job
    dst.mkdir()
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([ROOT/'build/am_prior_selection', 'factorial'],
                       input=''.join(f'{s}\n' for s in seeds), text=True, stdout=f, check=True)
    print('Search complete', seeds[0], seeds[-1], flush=True)
    with raw.open() as f:
        founders, searches = audit(f, seeds)
    print('Replay passed', seeds[0], seeds[-1], flush=True)
    policies = {(r['arm'],r['task'],effective(c)) for r, codes in searches
                for c in [r['founder'], r['winner'], *codes]}
    rates = evaluate(sorted(policies), ROOT/'build/am_census', dst)
    return founders, [endpoints(r, codes, rates) for r, codes in searches]


def contrasts(v):
    out = {name: v[name[:2]]-v[name[-2:]] for name in CONTRASTS}
    out['interaction'] = out['SS-FS']-out['SF-FF']
    require(out['interaction'] == out['SS-SF']-out['FS-FF'] and
            out['SS-FF'] == out['SS-FS']+out['FS-FF'], 'contrast identity')
    return out


def compare(group, name, contexts):
    pairs = [(ctx[name[:2]], ctx[name[-2:]]) for ctx in contexts]
    counts = Counter((a['final'], b['final']) for a, b in pairs)
    shared = [(a,b) for a,b in pairs if not a['entry'] and not b['entry']]
    return dict(group=group, contrast=name, pairs=len(pairs), left_only=counts[1,0],
                right_only=counts[0,1], both=counts[1,1], neither=counts[0,0],
                delta=Q(counts[1,0]-counts[0,1], len(pairs)), both_failed_entry=len(shared),
                shared_left=sum(a['final'] for a,b in shared),
                shared_right=sum(b['final'] for a,b in shared))


def analyze(founders, rows):
    starts = {(r['seed'],r['arm'],r['cell']): r for r in founders}
    require(len(starts) == len(founders) == 384, 'founder coverage')
    require(sum(64*(40 if a == 'B' else 36) for s,a,c in starts if c[1]=='S') == 466944
            and sum(r['evaluations'] for r in rows) == 3735552
            and sum(r['proposals'] for r in rows) == 3523584
            and sum(r['work'] for r in rows)+192*4423680 == 117669101568, 'work')
    index = {(r['seed'],r['arm'],r['task'],r['schedule'],r['cell']): r for r in rows}
    require(len(index) == len(rows) == 1536, 'challenge coverage')
    contexts = [{c:index[s,a,t,k,c] for c in CELLS}
                for s in SEEDS for a in 'BC' for t in 'XO' for k in ('fixed','crossed')]
    groups, blocks, effects = [], [], []
    for c in CELLS:
        data = [ctx[c] for ctx in contexts]
        origin = [starts[s,a,c] for s in SEEDS for a in 'BC']
        other = [starts[s,a,c[0]+('F' if c[1]=='S' else 'S')] for s in SEEDS for a in 'BC']
        group = dict(cell=c, founders=len(origin), searches=len(data))
        for field in ('slot','founder'):
            group['same_'+field] = sum(x[field]==y[field] for x,y in zip(origin, other))
        for field in ('entry','final','gained','lost','discovery'):
            group[field] = sum(r[field] for r in data)
        for field in ('entry_min','final_min','r0_hits','r0_probe','final_probe','hits'):
            group[field] = mean(r[field] for r in data)
        require(group['final']-group['entry']==group['gained']-group['lost'], 'pass partition')
        groups.append(group)
    for seed in SEEDS:
        subset = [x for x in contexts if x['SS']['seed']==seed]
        require(len(subset)==8, 'seed coverage')
        rates = {c:mean(x[c]['final'] for x in subset) for c in CELLS}
        blocks.append(dict(seed=seed, **rates, **contrasts(rates)))
    pairs = [compare('all', name, contexts) for name in CONTRASTS]
    for field in ('arm','task','schedule'):
        for value in sorted({r[field] for r in rows}):
            pairs.append(compare(value, 'SS-FS', [x for x in contexts if x['SS'][field]==value]))
    totals = contrasts({r['cell']:Q(r['final'],384) for r in groups})
    require(all(r['delta']==totals[r['contrast']] for r in pairs if r['group']=='all'),
            'pair accounting')
    for name, delta in totals.items():
        stats = decision([b[name] for b in blocks])
        require(stats['delta']==delta, 'block weighting')
        if name != 'SS-FS':
            stats['p'] = stats['supported'] = ''
        effects.append(dict(contrast=name, **stats))
    return groups, blocks, pairs, effects


def run(dst):
    dst.mkdir(parents=True)
    jobs = [(dst/str(SEEDS[i]), SEEDS[i:i+12]) for i in range(0, len(SEEDS), 12)]
    founders, rows = [], []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for starts, challenges in pool.map(batch, jobs):
            founders.extend(starts)
            rows.extend(challenges)
    groups, blocks, pairs, effects = analyze(founders, rows)
    for name, records in [('founders', founders), ('slots', rows), ('groups', groups),
                          ('blocks', blocks), ('pairs', pairs), ('effects', effects)]:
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
