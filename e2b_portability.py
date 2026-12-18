"""E2B-015. Test inactive weights across a prospectively enrolled R0 panel."""
import argparse
import json
import subprocess
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

from e2b_activation import (ROOT, BIT, WEIGHTS, READOUTS, PASS, access, active, audit,
                            behavior, csv_output, digest, evaluate, mean, outcome, require, tail)
from e2b_schedules import Random, pack, replay

SEEDS = range(3501,3597)
N = 16
LOCUS = 15<<16


def streams(seed):
    start = 4096+N*(seed-SEEDS.start)
    return range(start,start+N)


def variants(code):
    require(not code & BIT,'active founder')
    codes = {w:(code & ~LOCUS)|((w+7)<<16) for w in WEIGHTS}
    require(len({active(c) for c in codes.values()})==1 and behavior(active(code))[0]==64,
            'initial expression')
    return codes


def enroll(records,seeds):
    rows = []
    for seed in seeds:
        rng = Random(seed)
        initial = [pack(rng.below(256),[rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
        code,hits = replay(records,seed,1,0,initial)
        rows.append(dict(seed=seed,founder=code,r0_hits=hits,enrolled=int(not code & BIT)))
    require(not records.read(),'extra R0 rows')
    return rows


def freeze(dst):
    raw = dst/'r0.txt'
    with raw.open('x') as f:
        subprocess.run([ROOT/'build/am_schedules','founders'],stdout=f,check=True)
    with raw.open() as f:
        rows = enroll(f,SEEDS)
    csv_output(dst/'panel.csv',rows)
    sha = digest(dst/'panel.csv')
    (dst/'panel.sha256').write_text(sha+'\n')
    print('Frozen',sum(r['enrolled'] for r in rows),'of',len(rows),'founders',sha,flush=True)
    return {r['seed']:variants(r['founder']) for r in rows if r['enrolled']}


def sign_stats(deltas):
    n = len(deltas)
    positive = sum(d>0 for d in deltas)
    negative = sum(d<0 for d in deltas)
    p = tail(positive,negative)
    drops = [(sum(deltas)-d)/(n-1) for d in deltas] if n>1 else []
    return dict(n=n,positive=positive,negative=negative,tied=n-positive-negative,
                delta=mean(deltas) if n else '',drop_min=min(drops,default=''),
                drop_max=max(drops,default=''),p=format(float(p),'.12g'),
                supported=int(sum(deltas)>0 and p<=Q(1,20)) if n else '')


def summarize(panel,units,rows):
    index = {(r['seed'],r['stream'],r['weight'],r['readout']):r for r in rows}
    require(len(rows)==len(index)==len(panel)*N*9,'readout count')
    founders,groups = [],[]
    for seed,codes in panel.items():
        data = dict(seed=seed,background=codes[-2] & ~LOCUS,
                    zero_access=int(all(units[c]==0 for c in codes.values())))
        for w,c in codes.items():
            data[f'units{abs(w)}'] = units[c]
        for mode in READOUTS:
            for w in WEIGHTS:
                batch = [index[seed,s,w,mode] for s in streams(seed)]
                for k in ('discovery','winner_pass'):
                    data[f'{mode}_{k}{abs(w)}'] = sum(r[k] for r in batch)
            a,b,c = (data[f'{mode}_discovery{i}'] for i in (3,2,1))
            data[mode+'_delta'] = Q(a-c,N)
            data[mode+'_strict'] = int(a>b>c)
            data[mode+'_reversal'] = int(a<b or b<c)
            data[mode+'_zero'] = int(a+b+c==0)
        founders.append(data)
    for label,subset in [('all',founders),('zero_access',[f for f in founders if f['zero_access']])]:
        for mode in READOUTS:
            for left,right in ((-3,-1),(-3,-2),(-2,-1)):
                counts = Counter()
                deltas = []
                for f in subset:
                    seed = f['seed']
                    paired = [(index[seed,s,left,mode]['discovery'],index[seed,s,right,mode]['discovery'])
                              for s in streams(seed)]
                    counts.update(paired)
                    deltas.append(Q(sum(a-b for a,b in paired),N))
                stats = sign_stats(deltas)
                if (label,mode,left,right)!=('all','ordinary',-3,-1):
                    stats.update(p='',supported='')
                require(not deltas or stats['delta']==Q(counts[1,0]-counts[0,1],len(subset)*N),
                        'weighting mismatch')
                groups.append(dict(panel=label,mode=mode,left=left,right=right,**stats,
                                   left_only=counts[1,0],right_only=counts[0,1],
                                   both=counts[1,1],neither=counts[0,0]))
    return founders,groups


def execute(dst,panel):
    codes = sorted({c for variants in panel.values() for c in variants.values()})
    scores = access(('C','X'),codes,dst,ROOT/'build/am_neighbors',ROOT/'build/am_census')
    require(all(not passed for passed,_ in scores.values()),'initial robustness')
    units = {c:scores['C','X',c][1] for c in codes}
    requested = [(s,b,codes[w]) for seed,codes in panel.items() for s in streams(seed)
                 for w in WEIGHTS for b in (0,1)]
    require(len(set(s for s,_,_ in requested))==N*len(panel) and len(requested)==96*len(panel),
            'assignment count')
    requests = ''.join('%d %d %d\n'%item for item in requested)
    (dst/'assignments.txt').write_text(requests)
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([ROOT/'build/am_activation'],input=requests,text=True,stdout=f,check=True)
    keys,events,starts = set(),[],[]
    with raw.open() as f:
        for seed,codes in panel.items():
            subkeys,divergence,measurements = audit(f,codes,streams(seed),check_end=False)
            keys.update(subkeys)
            events.extend(dict(seed=seed,**r) for r in divergence)
            starts.extend((seed,s,w,b,v) for (s,w,b),v in measurements.items())
        require(not f.read() and len(starts)==len(requested),'archive length')
    rates = evaluate([('C','X',k) for k in sorted(keys)],ROOT/'build/am_census',dst)
    require(all(v==Q(1,2) for (_,_,k),v in rates.items() if (k>>16)&15==7),'pulse-free floor')
    good = {k for (_,_,k),v in rates.items() if v>=PASS}
    rows = []
    with raw.open() as f:
        for seed,s,w,b,metrics in starts:
            tree = [[tuple(map(int,next(f).split()[5:])) for _ in range(64)] for _ in range(13)]
            for mode in (('blocked','restored') if b else ('ordinary',)):
                result = outcome(tree,good,mode=='blocked',allow_first=units[panel[seed][w]]>0)
                rows.append(dict(seed=seed,stream=s,weight=w,readout=mode,**metrics,**result))
        require(not f.read(),'trailing records')
    founders,groups = summarize(panel,units,rows)
    for name,data in [('streams',rows),('divergence',events),('founders',founders),('groups',groups)]:
        csv_output(dst/(name+'.csv'),data)
    return groups[0]['supported'],len(keys)


def run(dst):
    dst.mkdir(parents=True)
    panel = freeze(dst)
    support,policies = execute(dst,panel) if panel else (None,0)
    require(digest(dst/'panel.csv')==(dst/'panel.sha256').read_text().strip(),'panel changed')
    n = len(panel)
    manifest = dict(supported=support,founders=n,searches=96*n,evaluations=79872*n,
                    proposals=71424*n,policies=policies,work=4423680*len(SEEDS)+79872*n*128*258,
                    runner=digest(Path(__file__)),
                    binaries={k:digest(ROOT/'build'/('am_'+k)) for k in
                              ('activation','schedules','census','neighbors')},
                    files={str(p.relative_to(dst)):digest(p) for p in sorted(dst.rglob('*')) if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed, directional support:',support)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    run(parser.parse_args().destination)
