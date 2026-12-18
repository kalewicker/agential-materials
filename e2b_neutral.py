"""E2B-011. Sample tied transitions before comparing one-call access."""
import argparse
import hashlib
import json
import subprocess
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import groupby
from pathlib import Path

from e2b_census import ROOT, PASS, csv_output, digest, effective, evaluate, require
from e2b_generalization import mean
from e2b_neighbors import distribution
from e2b_schedules import audit

SEEDS = range(3101,3125)
COUNT = 64
active = lru_cache(65536)(effective)


def sample(identity,records,*,experiment='E2B-011',count=COUNT):
    history = {}
    eligible = []
    proposals = 0
    prefix = experiment+'/{seed}/{arm}/{task}/{schedule}'.format(**identity)
    for t,i,parent,code,hits in records:
        if t>1 and i>=2:
            proposals += 1
            old,score = history[t-1,parent]
            if code!=old and hits==score:
                token = hashlib.sha256(f'{prefix}/{t}/{i}'.encode('ascii')).hexdigest()
                eligible.append((token,t,i,parent,old,code,hits))
        history[t,i] = code,hits
    pairs = [dict(identity,generation=t,index=i,parent_index=p,parent=a,offspring=b,hits=h,
                  sample_hash=token) for token,t,i,p,a,b,h in sorted(eligible)[:count]]
    return pairs,dict(identity,proposals=proposals,eligible=len(eligible),sampled=len(pairs))


def freeze(path,dst,*,seeds=SEEDS,experiment='E2B-011',count=COUNT):
    with path.open() as f:
        slots = audit(f,seeds)
    pairs,ledger = [],[]
    with path.open() as f:
        for (seed,slow,b),rows in groupby((tuple(map(int,line.split())) for line in f),
                                           key=lambda x:x[:3]):
            if not b:
                continue
            context = dict(seed=seed,arm='BC'[slow],task='X' if b<12 else 'O',
                           schedule='crossed' if b%2 else 'fixed')
            require(all(slots[len(ledger)][k]==v for k,v in context.items()),'context order')
            selected,summary = sample(context,(r[3:] for r in rows),
                                      experiment=experiment,count=count)
            pairs.extend(selected)
            ledger.append(summary)
    require(len(ledger)==192 and sum(r['proposals'] for r in ledger)==440448,'sample budget')
    require(all(r['sampled']==min(count,r['eligible']) for r in ledger),'sample count')
    csv_output(dst/'ledger.csv',ledger)
    csv_output(dst/'sample.csv',pairs)
    sha = digest(dst/'sample.csv')
    (dst/'sample.sha256').write_text(sha+'\n')
    print('Frozen',len(pairs),'events',sha,flush=True)
    return pairs,sha


def checked_mass(code,line):
    values = list(map(int,line.split()))
    require(values and values[0]==code and len(values)%2==1,'bad mass record')
    entries = list(zip(values[1::2],values[2::2]))
    require(entries==sorted(distribution(code).items()),'operator mismatch')
    return entries


def access(context,codes,dst,operator,census):
    # Enumerate from the original genotype before masking inactive weights.
    # A toggle can expose a previously inactive weight.
    arm,task = context
    directory = dst/(arm+task)
    directory.mkdir()
    raw = directory/'mass.txt'
    with raw.open('x') as f:
        subprocess.run([operator,'mass'],input=''.join(f'{c}\n' for c in codes),
                       text=True,stdout=f,check=True)
    keys = set()
    with raw.open() as f:
        for c in codes:
            keys.update(active(x) for x,_ in checked_mass(c,f.readline()))
        require(not f.read(),'extra mass record')
    rates = evaluate([(arm,task,k) for k in sorted(keys)],census,directory)
    good = {k for (_,_,k),v in rates.items() if v>=PASS}
    result = {}
    with raw.open() as f:
        for c in codes:
            values = list(map(int,f.readline().split()))
            units = sum(n for x,n in zip(values[1::2],values[2::2]) if active(x) in good)
            result[arm,task,c] = (int(active(c) in good),units)
    print('Verified',arm+task,len(codes),'genotypes,',len(keys),'effective keys',flush=True)
    return result


def contrast(pair,scores):
    arm,task = pair['arm'],pair['task']
    a,x = scores[arm,task,pair['parent']]
    b,y = scores[arm,task,pair['offspring']]
    require(0<=x-896*a<=3200 and 0<=y-896*b<=3200,'conditional mass')
    return dict(pair,parent_pass=a,offspring_pass=b,parent_units=x,offspring_units=y,
                delta_units=y-x,changed_delta_units=y-x-896*(b-a))


def aggregate(name,rows,seeds=SEEDS):
    blocks = []
    by_seed = defaultdict(list)
    for r in rows:
        by_seed[r['seed']].append(r)
    fields = ('parent','offspring','delta','parent_changed','offspring_changed','delta_changed')
    for seed in seeds:
        part = by_seed[seed]
        estimates = dict.fromkeys(fields,'')
        if part:
            for role in ('parent','offspring'):
                estimates[role] = mean(r[role+'_units'] for r in part)/4096
                estimates[role+'_changed'] = mean(r[role+'_units']-896*r[role+'_pass']
                                                  for r in part)/3200
            for suffix in ('','_changed'):
                estimates['delta'+suffix] = estimates['offspring'+suffix]-estimates['parent'+suffix]
        blocks.append(dict(group=name,seed=seed,n=len(part),**estimates))
    valid = [r for r in blocks if r['n']]
    signs = [r['delta'] for r in valid]
    pos,neg = sum(x>0 for x in signs),sum(x<0 for x in signs)
    means = {k:mean(b[k] for b in valid) if valid else '' for k in fields}
    drop = [(sum(signs)-x)/(len(signs)-1) for x in signs] if len(signs)>1 else []
    decision = 'withheld'
    if len(valid)==len(seeds):
        decision = 'benefit' if pos>neg and means['delta']>0 else (
            'cost' if neg>pos and means['delta']<0 else 'inconclusive')
    summary = dict(group=name,n=len(rows),blocks=len(valid),positive=pos,negative=neg,
                   tied=len(valid)-pos-neg,**means,drop_min=min(drop,default=''),
                   drop_max=max(drop,default=''),gain=sum(r['delta_units']>0 for r in rows),
                   loss=sum(r['delta_units']<0 for r in rows),
                   positive_tie=sum(r['parent_units']==r['offspring_units']>0 for r in rows),
                   zero=sum(r['parent_units']==r['offspring_units']==0 for r in rows),
                   opened=sum(r['parent_units']==0<r['offspring_units'] for r in rows),
                   closed=sum(r['offspring_units']==0<r['parent_units'] for r in rows),
                   decision=decision if name in ('primary','both_fail') else '')
    require(sum(summary[k] for k in ('gain','loss','positive_tie','zero'))==len(rows),'partition')
    return summary,blocks


def run(dst,search,operator,census):
    dst.mkdir(parents=True)
    raw = dst/'births.txt'
    with raw.open('x') as f:
        subprocess.run([search,'neutral-sample'],stdout=f,check=True)
    pairs,sha = freeze(raw,dst)
    contexts = defaultdict(set)
    for r in pairs:
        contexts[r['arm'],r['task']].update((r['parent'],r['offspring']))
    scores = {}
    for key,codes in sorted(contexts.items()):
        scores.update(access(key,sorted(codes),dst,operator,census))
    require(digest(dst/'sample.csv')==sha,'sample changed')
    rows = [contrast(r,scores) for r in pairs]
    primary = [r for r in rows if not r['parent_pass']]
    strata = dict(primary=primary,both_fail=[r for r in primary if not r['offspring_pass']],
                  direct=[r for r in primary if r['offspring_pass']],
                  passing_parent=[r for r in rows if r['parent_pass']],all=rows)
    for k,labels in [('arm','BC'),('task','XO'),('schedule',('fixed','crossed'))]:
        for label in labels:
            strata[label] = [r for r in primary if r[k]==label]
    summaries,blocks = [],[]
    for name,part in strata.items():
        summary,detail = aggregate(name,part)
        summaries.append(summary)
        blocks.extend(detail)
    for name,data in [('pairs',rows),('groups',summaries),('blocks',blocks)]:
        csv_output(dst/(name+'.csv'),data)
    manifest = dict(runner=digest(Path(__file__)),search=digest(search),operator=digest(operator),
                    census=digest(census),files={str(p.relative_to(dst)):digest(p)
                    for p in sorted(dst.rglob('*')) if p.is_file()})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',[(s['group'],s['decision']) for s in summaries[:2]])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    run(args.destination,ROOT/'build/am_schedules',ROOT/'build/am_neighbors',ROOT/'build/am_census')
