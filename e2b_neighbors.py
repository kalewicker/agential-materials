"""E2B-007. Exact mutation probabilities around frozen E2B-005 endpoints."""
import argparse
import json
import subprocess
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from e2b_audit import decode, require
from e2b_census import (BIRTH_SHA, SLOT_SHA, KEYS, PASS, ROOT, archive,
                        csv_output, digest, effective, evaluate)
from e2b_generalization import mean
from e2b_schedules import SEEDS, fitness, pack

RANKS = ('better','equal','worse')
EDITS = ('unchanged','mask','weight','both')


def distribution(code):
    mask,weights = decode(code)
    toggles = {mask:56, **{mask^(1<<i):1 for i in range(8)}}
    steps = Counter({tuple(weights):16})
    for j,old in enumerate(weights):
        for delta in (-1,1):
            w = weights.copy()
            w[j] = old+delta if -7<=old+delta<=7 else old-delta
            steps[tuple(w)] += 3
    outcomes = {pack(m,w):a*b for m,a in toggles.items() for w,b in steps.items()}
    require(sum(outcomes.values())==4096 and outcomes[code]==896,'mutation mass')
    return outcomes


def verify_training(row,code,lines):
    mass = distribution(code)
    hits = {}
    for child in sorted(mass):
        parent,c,n,h = map(int,lines.readline().split())
        require((parent,c,n)==(code,child,mass[child]),'operator mismatch')
        value = fitness(effective(c),row['arm'],row['task'],int(row['seed']),
                        row['schedule']=='crossed')
        require(h==value,'fitness mismatch')
        hits[c] = h
    return mass,hits


def observed(path,slots):
    # Count nonelite calls by the parent's packed genotype, including
    # copies occupying different indices. Never count elite copies.
    calls = defaultdict(Counter)
    populations = {}
    total = 0
    with path.open() as f:
        for line in f:
            seed,slow,branch,t,i,p,code,_ = map(int,line.split())
            if not branch:
                continue
            k = 8*(seed-SEEDS.start)+4*slow+branch-10
            if t>1 and i>=2:
                parent = populations[k,t-1][p]
                calls[k,parent][code] += 1
                total += 1
            populations.setdefault((k,t),[]).append(code)
    require(total==sum((int(s['candidates'])//64-1)*62 for s in slots),'draw count')
    return calls


def summarize(code,mass,hits,floors,calls):
    require(set(calls)<=mass.keys(),'observed child outside support')
    robust = {c for c in mass if floors[c]>=PASS}
    metrics = dict(parent=code,hits=hits[code],parent_pass=int(code in robust),
                   outcomes=len(mass),robust=len(robust),access=int(bool(robust)),
                   units=sum(mass[c] for c in robust),draws=sum(calls.values()),
                   observed_robust=sum(calls[c] for c in robust))
    metrics['probability'] = Q(metrics['units'],4096)
    metrics['given_change'] = Q(metrics['units']-896*metrics['parent_pass'],3200)
    counts,units = Counter(),Counter()
    details = []
    for c in sorted(robust):
        rank = 'equal' if hits[c]==hits[code] else 'better' if hits[c]>hits[code] else 'worse'
        diff = c^code
        edit = EDITS[int(bool(diff>>32))+2*int(bool(diff&0xffffffff))]
        for name in (rank,edit):
            counts[name] += 1
            units[name] += mass[c]
        details.append(dict(child=c,units=mass[c],hits=hits[c],floor=floors[c],
                            rank=rank,edit=edit,observed=calls[c]))
    for names in (RANKS,EDITS):
        require(sum(units[n] for n in names)==metrics['units'],'partition')
        for name in names:
            metrics[name] = counts[name]
            metrics[name+'_units'] = units[name]
    return metrics,details


def groups(rows):
    for role,passed in [('founder',0),('winner',0),('winner',1)]:
        subset = [r for r in rows if r['role']==role and r['parent_pass']==passed]
        labels = ['all','fixed','crossed']+[t+a for t,a in product('XO','BC')]+list(map(str,SEEDS))
        for label in labels:
            part = [r for r in subset if label in ('all',r['schedule'],r['task']+r['arm'],r['seed'])]
            if not part:
                continue
            out = dict(role=role,parent_pass=passed,group=label,n=len(part))
            for k in ('access','outcomes','robust','units','draws','observed_robust'):
                out[k] = sum(r[k] for r in part)
            for name in RANKS+EDITS:
                out[name+'_units'] = sum(r[name+'_units'] for r in part)
            for k in ('probability','given_change'):
                out[k] = mean(r[k] for r in part)
            yield out


def run(path,dst,operator,census):
    dst.mkdir(parents=True)
    slots,forks = archive(path)
    calls = observed(path,slots)
    starts = [(i,s,role,int(s[role])) for i,s in enumerate(slots) for role in ('founder','winner')]
    requests = ''.join(f"{s['seed']} {int(s['arm']=='C')} {7 if s['task']=='X' else 4} "
                       f"{int(s['schedule']=='crossed')} {c}\n" for _,s,_,c in starts)
    raw = dst/'training.txt'
    with raw.open('x') as f:
        subprocess.run([operator],input=requests,text=True,stdout=f,check=True)
    with raw.open() as f:
        banks = [verify_training(s,c,f) for _,s,_,c in starts]
        require(not f.read(),'trailing rows')
    keys = sorted({(s['arm'],s['task'],effective(child))
                   for (_,s,_,_),(mass,_) in zip(starts,banks) for child in mass})
    scores = evaluate(keys,census,dst)
    rows,details = [],[]
    for (i,s,role,c),(mass,hits) in zip(starts,banks):
        floors = {x:scores[s['arm'],s['task'],effective(x)] for x in mass}
        require(hits[c]==(forks[i][0][2] if role=='founder' else int(s['hits'])),'parent hits')
        require(int(floors[c]>=PASS)==int(s[role+'_pass']),'parent classification')
        if role=='winner':
            require(abs(floors[c]-Q(s['floor']))<Q(1,10**9),'old floor')
        identity = dict({k:s[k] for k in KEYS},role=role)
        metrics,passing = summarize(c,mass,hits,floors,calls[i,c])
        rows.append(dict(identity,**metrics))
        details.extend(dict(identity,parent=c,**entry) for entry in passing)
    summaries = list(groups(rows))
    require([r['n'] for r in summaries if r['group']=='all']==[96,90,6],'denominators')
    either = sum(a['access'] or b['access'] for a,b in zip(rows[::2],rows[1::2])
                 if not b['parent_pass'])
    for name,data in [('parents',rows),('groups',summaries),('robust',details)]:
        csv_output(dst/(name+'.csv'),data)
    manifest = dict(births=BIRTH_SHA,slots=SLOT_SHA,operator=digest(operator),census=digest(census),
                    runner=digest(Path(__file__)),effective_keys=len(keys),either_failed=either,
                    files={p.name:digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',len(keys),'effective keys, either endpoint in',either,'failed searches')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    parser.add_argument('--births',type=Path,default=ROOT/'runs/e2b-005/births.txt')
    args = parser.parse_args()
    run(args.births,args.destination,ROOT/'build/am_neighbors',ROOT/'build/am_census')
