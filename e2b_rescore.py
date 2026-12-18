"""E2B-016. Score fixed E2B-015 proposals without changing selection or masks."""
import argparse
import csv
import json
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path

from e2b_activation import BIT, ROOT, PASS, WEIGHTS, active, csv_output, digest, evaluate, mean, require, winner
from e2b_portability import LOCUS, streams, variants

GRID = range(-7,8)
MODES = ('ordinary','restored')
EXPECTED = {
    'births.txt':'4e416de6e9feac05380af46489c6b40aae882e22d71070f4ddd802e795564b0b',
    'assignments.txt':'1804dc8989e7598beb2939aa60d84b446073533297b748062060ced804cd11c5',
    'panel.csv':'90d1ec408d995e3ee3a3c06f19bf098dc38d6acc20148a09424cb31fcf804403',
    'streams.csv':'1e55694b9d99cf810db30aaf15854fa2ea73ddcfb963a71fc2dd4abbbe47097f',
}


def checked(path,sha):
    require(digest(path)==sha,'input hash: '+path.name)
    return path


def inputs(source):
    files = {k:checked(source/k if k.endswith('.txt') else ROOT/'reports'/('e2b-015-'+k),sha)
             for k,sha in EXPECTED.items()}
    with files['panel.csv'].open() as f:
        panel = {int(r['seed']):variants(int(r['founder'])) for r in csv.DictReader(f)
                 if int(r['enrolled'])}
    with files['streams.csv'].open() as f:
        prior = {(int(r['stream']),int(r['weight']),r['readout']):r for r in csv.DictReader(f)}
    assignments = [(seed,s,h,b,codes[h]) for seed,codes in panel.items() for s in streams(seed)
                   for h in WEIGHTS for b in (0,1)]
    require(len(panel)==32 and len(prior)==4608 and len(assignments)==3072,'input totals')
    require(files['assignments.txt'].read_text()==''.join(
        f'{s} {b} {c}\n' for _,s,_,b,c in assignments),'assignment order')
    return files['births.txt'],panel,assignments,prior


def overwrite(code,w):
    require(w in GRID,'illegal weight')
    return (code & ~LOCUS) | ((w+7)<<16)


def archives(path,assignments):
    # The full birth log is byte-pinned to the independently replayed 015 run.
    with path.open() as f:
        for seed,s,h,b,start in assignments:
            proposals = []
            for t in range(13):
                pop = []
                for i in range(64):
                    bank,arm,branch,g,j,p,c,hits = map(int,f.readline().split())
                    require((bank,arm,branch,g,j)==(3212,1,10,t+1,i),'birth order')
                    if t==0:
                        require(c==start and hits==64,'start')
                    elif i>=2:
                        proposals.append(c)
                    if b:
                        require(hits==64,'blocked score')
                    pop.append((p,c,hits))
            require(len(proposals)==744,'proposal count')
            _,code,hits = pop[winner(pop)]
            yield seed,s,h,b,proposals,code,hits
        require(not f.read(),'trailing records')


def score_keys(path,assignments):
    # Mask must be checked BEFORE effective() removes inactive weights.
    enabled,disabled = set(),set()
    for _,_,_,_,proposals,win,_ in archives(path,assignments):
        for c in (*proposals,win):
            if c&BIT:
                enabled.add(active(c)&~LOCUS)
            else:
                disabled.add(active(c))
    return disabled | {overwrite(c,w) for c in enabled for w in GRID}


def observation(indices,passed):
    first = next(iter(indices),None)
    return dict(discovery=int(first is not None),first_round=first//62+1 if first is not None else '',
                first_index=first%62+2 if first is not None else '',passing=len(indices),
                winner_pass=int(passed))


def rescore(proposals,win,good,lookup):
    original = observation([i for i,c in enumerate(proposals) if active(c) in good],active(win) in good)
    locations = {w:[] for w in GRID}
    for i,c in enumerate(proposals):
        if c&BIT:
            for w in lookup(active(c)&~LOCUS):
                locations[w].append(i)
    fixed = {w:observation(locations[w],active(overwrite(win,w)) in good) for w in GRID}
    require(not fixed[0]['discovery'] and not fixed[0]['winner_pass'],'zero control')
    require(max(v['discovery'] for v in fixed.values())>=original['discovery'],'grid coverage')
    return {'inherited':original,**fixed}


def check_original(row,prior,seed,win,hits):
    require((seed,win,hits)==tuple(int(prior[k]) for k in ('seed','winner','training_hits')),
            'winner drift')
    require(all(str(row[k])==prior[k] for k in ('discovery','first_round','first_index','winner_pass')),
            'original outcome drift')


def cross(path,assignments,prior,good):
    @lru_cache(None)
    def lookup(base):
        return tuple(w for w in GRID if overwrite(base,w) in good)

    rows = {}
    for seed,s,h,b,proposals,win,hits in archives(path,assignments):
        mode = MODES[b]
        cells = rescore(proposals,win,good,lookup)
        check_original(cells['inherited'],prior[s,h,mode],seed,win,hits)
        if b:
            check_original(cells[0],prior[s,h,'blocked'],seed,win,hits)
        for w,v in cells.items():
            if b and h!=-3 and w!='inherited':
                require(v==rows[mode,s,-3,w],'blocked history drift')
            rows[mode,s,h,w] = v
    require(len(rows)==3072*16,'cross budget')
    return rows


def components(score):
    a,b,c,d = (score[h,w] for h,w in ((-3,-3),(-3,-1),(-1,-3),(-1,-1)))
    inherited = score[-3,'inherited']-score[-1,'inherited']
    scoring,history = Q(a-b+c-d,2),Q(a-c+b-d,2)
    require(scoring+history==a-d,'component identity')
    return dict(inherited=inherited,diagonal=a-d,scoring=scoring,history=history,
                interaction=a-b-c+d,residual=inherited-(a-d))


def analyze(rows,panel,dst):
    matrix,founders,effects,paired,details = [],[],[],[],[]
    for mode in MODES:
        by_seed = {}
        for seed in panel:
            rates = {}
            for h in WEIGHTS:
                for w in ('inherited',*GRID):
                    values = [rows[mode,s,h,w] for s in streams(seed)]
                    rates[h,w] = mean(v['discovery'] for v in values)
                    for s,v in zip(streams(seed),values):
                        details.append(dict(mode=mode,seed=seed,stream=s,history=h,weight=w,**v))
            data = components(rates)
            if mode=='restored':
                require(data['history']==data['interaction']==0,'negative control')
            founders.append(dict(mode=mode,seed=seed,**data))
            by_seed[seed] = data
        for field in data:
            values = [v[field] for v in by_seed.values()]
            drops = [(sum(values)-v)/(len(values)-1) for v in values]
            effects.append(dict(mode=mode,contrast=field,delta=mean(values),
                                positive=sum(v>0 for v in values),negative=sum(v<0 for v in values),
                                tied=values.count(0),drop_min=min(drops),drop_max=max(drops)))
        ids = [s for seed in panel for s in streams(seed)]
        require(len(set(ids))==512,'founder streams')
        def compare(axis,fixed,left,right):
            counts = Counter((rows[(mode,s)+left]['discovery'],rows[(mode,s)+right]['discovery'])
                             for s in ids)
            paired.append(dict(mode=mode,axis=axis,fixed=fixed,left_only=counts[1,0],
                               right_only=counts[0,1],both=counts[1,1],neither=counts[0,0],
                               delta=Q(counts[1,0]-counts[0,1],len(ids))))
        for w in ('inherited',*GRID):
            compare('history',w,(-3,w),(-1,w))
            for h in WEIGHTS:
                values = [rows[mode,s,h,w] for s in ids]
                matrix.append(dict(mode=mode,history=h,weight=w,archives=len(ids),
                                   discoveries=sum(v['discovery'] for v in values),
                                   passing_proposals=sum(v['passing'] for v in values),
                                   winners=sum(v['winner_pass'] for v in values)))
        for h in WEIGHTS:
            compare('scoring',h,(h,-3),(h,-1))
            values = [[rows[mode,s,h,w] for w in GRID] for s in ids]
            matrix.append(dict(mode=mode,history=h,weight='any',archives=len(ids),
                               discoveries=sum(any(v['discovery'] for v in vs) for vs in values),
                               passing_proposals='',winners=sum(any(v['winner_pass'] for v in vs)
                                                                for vs in values)))
    for name,records in [('matrix',matrix),('founders',founders),('effects',effects),
                         ('paired',paired),('streams',details)]:
        csv_output(dst/(name+'.csv'),records)


def run(source,dst,binary):
    path,panel,assignments,prior = inputs(source)
    dst.mkdir(parents=True)
    keys = score_keys(path,assignments)
    rates = evaluate([('C','X',k) for k in sorted(keys)],binary,dst)
    require(all(rate==Q(1,2) for (_,_,c),rate in rates.items() if (c>>16)&15==7),'zero floor')
    good = {k for (_,_,k),rate in rates.items() if rate>=PASS}
    rows = cross(path,assignments,prior,good)
    analyze(rows,panel,dst)
    manifest = dict(inputs=EXPECTED,policies=len(keys),runner=digest(Path(__file__)),binary=digest(binary),
                    files={p.name:digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',len(keys),'effective policies',len(rows),'readouts')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    parser.add_argument('--source',type=Path,default=ROOT/'runs/e2b-015')
    args = parser.parse_args()
    run(args.source,args.destination,ROOT/'build/am_census')
