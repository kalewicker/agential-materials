"""Read-only E7-004 diagnostic on the frozen E7-003 archive."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from typing import NamedTuple

from e7_partial import UNIT, GEOMETRIES, audit, csv_output, decide, digest, require

ROOT = Path(__file__).resolve().parent
SHA = '88e490f9dc8b081c3f67c6ae51e2ea551771ec0e326887b95d15f7cec8a7e46d'
RULES = ('partial','full')
CELLS = ('pp','pf','fp','ff')


class Observation(NamedTuple):
    margin: int
    write: int
    shift: int
    final: int


def observation(blank, loaded, b, overlap):
    # Each probe is target, intact prediction, reset prediction.
    require(blank[:24]==loaded[:24] and blank[::3]==loaded[::3], 'mismatched histories')
    y, start = loaded[12:14]
    require((start>=0)==(y==1) and start==blank[25], 'A at reversal')
    write = loaded[37]-blank[37]
    require(2*write==2*UNIT*loaded[36]-b*blank[37], 'E write')
    shift = loaded[25]-start
    require(2*shift==overlap*write, 'A projection')
    return Observation(y*start, write, y*shift, loaded[25])


def read_pairs(path):
    with path.open() as src:
        pending = {}
        for line in src:
            row = list(map(int,line.split()))
            if row[7]!=1 or row[9]==0 or row[10]!=0:
                continue
            identity = tuple(row[:7])
            if not pending:
                current = identity
            require(current==identity, 'pair order')
            load, b = row[8:10]
            require((load,b) not in pending, 'duplicate')
            pending[load,b] = row[12:]
            if len(pending)==4:
                overlap = int(row[0] or row[4] in (1,4))
                obs = [observation(pending[0,j],pending[1,j],j,overlap) for j in (1,2)]
                yield GEOMETRIES[row[0]], overlap, pending[1,1][12], obs
                pending.clear()
        require(not pending, 'incomplete pair')


def loss(score,y,strict):
    return int(score<0 or (not strict and score==0 and y<0))


def terms(pp,pf,fp,ff):
    margin = ((pp-fp)+(pf-ff))/2
    shift = ((pp-pf)+(fp-ff))/2
    require(margin+shift==pp-ff, 'decomposition')
    return dict(margin=margin,shift=shift,interaction=pp-fp-pf+ff)


def analyze(pairs):
    samples = defaultdict(list)
    bins = Counter()
    for geometry,overlap,y,obs in pairs:
        samples[geometry,'all'].append((y,obs))
        if geometry=='ring':
            samples[geometry,str(overlap)].append((y,obs))
        for name,o in zip(RULES,obs):
            bins[geometry,overlap,name,o.margin,o.shift,y] += 1
    require({k:len(v) for k,v in samples.items()}==
            {('ring','all'):3072,('ring','0'):1536,('ring','1'):1536,('dense','all'):3072},
            'paired coverage')
    summaries, contrasts = [], []
    for (geometry,overlap), sample in sorted(samples.items()):
        meta = dict(geometry=geometry,overlap=overlap,n=len(sample))
        for i,name in enumerate(RULES):
            values = [o[i] for y,o in sample]
            margins = [o.margin for o in values]
            signs = Counter((o.shift>0)-(o.shift<0) for o in values)
            summaries.append(dict(**meta,rule=name,mean_margin=sum(margins)/len(values)/UNIT,
                                  min_margin=min(margins)/UNIT,max_margin=max(margins)/UNIT,
                                  mean_abs_write=sum(abs(o.write) for o in values)/len(values)/UNIT,
                                  adverse=signs[-1],unchanged=signs[0],helpful=signs[1],
                                  strict=sum(o.margin+o.shift<0 for o in values),
                                  ties=sum(o.final==0 for o in values),
                                  tie_losses=sum(y<0 and obs[i].final==0 for y,obs in sample)))
        for strict in (False,True):
            counts = [sum(loss(o[i].margin+o[j].shift,y,strict) for y,o in sample)
                      for i,j in product(range(2), repeat=2)]
            contrasts.append(dict(**meta, convention='strict' if strict else 'original',
                                  **dict(zip(CELLS,counts)), **terms(*counts)))
    distribution = [dict(geometry=g,overlap=h,rule=r,margin_units=m,shift_units=d,target=y,n=n)
                    for (g,h,r,m,d,y),n in sorted(bins.items())]
    return summaries,contrasts,distribution


def verify(path, contrasts, old):
    # Second pass uses loaded A columns directly, without the blank E estimate.
    counts = Counter()
    with path.open() as src:
        for line in src:
            r = list(map(int,line.split()))
            if r[7:9]!=[1,1] or r[10]!=1:
                continue
            if r[9]==1:
                p = r
            elif r[9]==2:
                require(p[:9]==r[:9], 'mismatched L2 pair')
                target = 1 if not r[6]%2 else -1
                raw = (p[37],p[25]+r[37]-r[25],r[25]+p[37]-p[25],r[37])
                groups = ['all'] if r[0] else ['all',str(int(r[4]==1 or r[4]==4))]
                for group in groups:
                    for cell,value in zip(CELLS,raw):
                        counts[r[0],group,'original',cell] += (1 if value>=0 else -1)!=target
                        counts[r[0],group,'strict',cell] += value*target<0
    for row in contrasts:
        for cell in CELLS:
            require(counts[GEOMETRIES.index(row['geometry']),row['overlap'],row['convention'],cell]
                    ==row[cell], 'raw recount')
        if row['overlap']=='all' and row['convention']=='original':
            for rule,field in zip(RULES,('pp','ff')):
                ref, = [g for g in old if g['geometry']==row['geometry'] and g['reverse']
                        and g['load'] and g['model']=='L0' and g['rule']==rule]
                require(row[field]==3072-ref['corrected'], '003 loss count')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--source',type=Path,default=ROOT/'runs/e7-003/scores.txt')
    args = parser.parse_args()
    dst,path = args.destination,args.source
    dst.mkdir()
    require(digest(path)==SHA, 'wrong archive')
    with path.open() as src:
        old, ledger = audit(src)
    decision = decide(old)
    ledger.update(scores=SHA,advance=all(r['qualifies'] for r in decision))
    require(ledger==json.loads((ROOT/'reports/e7-003-manifest.json').read_text()), 'ledger')
    for name,data in [('groups',old),('decision',decision)]:
        with (ROOT/f'reports/e7-003-{name}.csv').open() as src:
            require(list(csv.DictReader(src))==[{k:str(v) for k,v in r.items()} for r in data],
                    '003 outcome mismatch')
    summaries, contrasts, distribution = analyze(read_pairs(path))
    verify(path,contrasts,old)
    for name,data in [('summary',summaries),('contrasts',contrasts),('distribution',distribution)]:
        csv_output(dst/(name+'.csv'),data)
    dominant = 'mixed'
    for a,b in [('margin','shift'),('shift','margin')]:
        if all(r[a]>max(0,r[b]) for r in contrasts if r['overlap']=='all'):
            dominant = a
    print('Verified 6144 pairs. Dominant term:',dominant)


if __name__=='__main__':
    main()
