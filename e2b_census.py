"""E2B-006. Read-only census of E2B-005 challenge populations."""
import argparse
import csv
import json
import subprocess
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from e2b_audit import decode, require
from e2b_generalization import csv_output, digest
from e2b_schedules import SEEDS, audit, pack
from e2b_timing import reference, count

ROOT = Path(__file__).resolve().parent
SLOTS = ROOT/'reports/e2b-005-slots.csv'
BIRTH_SHA = '24de53e61daa94a8bfe4c72dd2624550b3e083f5379df43743899de195f4840b'
SLOT_SHA = '65f11f3feb4e3b4181c9e1118728f950e5518f5269bca9b09fd9fab7b4f6dc85'
GRID = list(product((1,2,6,7),(0,1,6,7)))
PASS = Q(4,5)
LABELS = ('selected','absent','lower','tie_lost','tie_present')
KEYS = ('seed','arm','task','schedule')


def effective(code):
    mask,weights = decode(code)
    return pack(255,[w if mask>>j&1 and j!=2 else 0 for j,w in enumerate(weights)])


def check(key,line):
    arm,task,code = key
    fields = line.split()
    require(len(fields)==19 and fields[:3]==list(map(str,key)),'candidate order')
    row = dict(arm=arm,task=task,winner=code)
    # Both tasks have 2^(d+w+5) cases including physical conditions.
    rates = {}
    for (d,w),hits in zip(GRID,map(int,fields[3:])):
        total = 1<<(d+w+5)
        require(0<=hits<=total,'invalid count')
        rates[d,w] = Q(hits,total)
    for (d,w),rate in rates.items():
        if rate<PASS or min(rates.values())>=PASS:
            hits = sum(count(reference(row,d,w,s,'intact')[2])
                       for s in range(8 if task=='X' else 4))
            require(rate==Q(hits,1<<(d+w+5)),'bit-set mismatch')
            if rate<PASS:
                break
    return min(rates.values())


def evaluate(keys,binary,dst):
    raw = dst/'counts.txt'
    with raw.open('x') as f:
        subprocess.run([binary],input=''.join('%s %s %d\n'%k for k in keys),
                       stdout=f,text=True,check=True)
    with raw.open() as f:
        scores = {k:check(k,f.readline()) for k in keys}
        require(not f.read(),'extra counts')
    return scores


def classify(records,robust,winner):
    # Input is in generation and population-index order.
    scores,leaders,first,last = {},{},{},{}
    copies = Counter()
    final = records[-1][0]
    for t,code,hits in records:
        require(scores.setdefault(code,hits)==hits,'inconsistent training score')
        leaders[t] = max(leaders.get(t,-1),hits)
        first.setdefault(code,t)
        last[code] = t
        copies[code] += 1
    require(winner in scores and last[winner]==final and scores[winner]==max(scores.values()),
            'elitism failure')
    require(robust<=scores.keys(),'unknown candidate')
    tied = {c for c in robust if scores[c]==scores[winner]}
    survivors = {c for c in robust if last[c]==final}
    if winner in robust:
        label = 'selected'
    elif not robust:
        label = 'absent'
    elif not tied:
        label = 'lower'
    elif tied & survivors:
        label = 'tie_present'
    else:
        label = 'tie_lost'
    summary = dict(category=label,records=len(records),distinct=len(scores),robust=len(robust),
                   robust_lower=len(robust-tied),robust_tied=len(tied),final_robust=len(survivors),
                   first_robust=min((first[c] for c in robust),default=''),
                   first_leader=next((t for t,c,h in records if c in robust and h==leaders[t]),''),
                   winner=winner,hits=scores[winner],best_robust=max((scores[c] for c in robust),default=''))
    details = [dict(code=c,hits=scores[c],first=first[c],last=last[c],copies=copies[c],
                    final=int(c in survivors),winner=int(c==winner)) for c in sorted(robust)]
    return summary,details


def archive(path):
    require(digest(path)==BIRTH_SHA and digest(SLOTS)==SLOT_SHA,'source hash')
    with path.open() as f:
        verified = audit(f,SEEDS)
    with SLOTS.open() as f:
        slots = list(csv.DictReader(f))
    require(len(slots)==len(verified)==96,'fork count')
    forks = [[] for _ in slots]
    for row,r in zip(slots,verified):
        require(all(row[k]==str(v) for k,v in r.items()),'endpoint replay')
    with path.open() as f:
        for line in f:
            seed,slow,branch,t,_,_,code,hits = map(int,line.split())
            if branch:
                forks[8*(seed-SEEDS.start)+4*slow+branch-10].append((t,code,hits))
    require(sum(map(len,forks))==233472,'record count')
    return slots,forks


def group(name,rows):
    counts = Counter(r['category'] for r in rows)
    return dict(group=name,forks=len(rows),failed=len(rows)-counts['selected'],
                discovered=len(rows)-counts['absent'],
                missed=sum(counts[k] for k in LABELS[2:]),
                **{k:counts[k] for k in LABELS})


def run(path,dst,binary):
    dst.mkdir(parents=True)
    slots,forks = archive(path)
    mappings = [{code:(row['arm'],row['task'],effective(code)) for code in {c for _,c,_ in records}}
                for row,records in zip(slots,forks)]
    keys = sorted({k for m in mappings for k in m.values()})
    scores = evaluate(keys,binary,dst)
    rows,details = [],[]
    for slot,records,mapping in zip(slots,forks,mappings):
        identity = {k:slot[k] for k in KEYS}
        robust = {c for c,k in mapping.items() if scores[k]>=PASS}
        winner,founder = int(slot['winner']),int(slot['founder'])
        require(len(records)==int(slot['candidates']) and records[0][1]==founder,'fork alignment')
        require(abs(scores[mapping[winner]]-Q(slot['floor']))<Q(1,10**9)
                and int(winner in robust)==int(slot['winner_pass'])
                and int(founder in robust)==int(slot['founder_pass']),'old scores')
        summary,passing = classify(records,robust,winner)
        require(summary['hits']==int(slot['hits']),'winner hits')
        rows.append(dict(identity,**summary))
        details.extend(dict(identity,**r,floor=scores[mapping[r['code']]]) for r in passing)
    groups = [group('all',rows)]
    for schedule in ('fixed','crossed'):
        subset = [r for r in rows if r['schedule']==schedule]
        groups.append(group(schedule,subset))
        for task,arm in product('XO','BC'):
            groups.append(group(schedule+'_'+task+arm,
                                [r for r in subset if r['task']==task and r['arm']==arm]))
        for seed in SEEDS:
            groups.append(group(f'{seed}_{schedule}',[r for r in subset if r['seed']==str(seed)]))
    for name,data in [('groups',groups),('forks',rows),('robust',details)]:
        csv_output(dst/(name+'.csv'),data)
    manifest = dict(births=BIRTH_SHA,slots=SLOT_SHA,binary=digest(binary),runner=digest(Path(__file__)),
                    effective_keys=len(keys),files={p.name:digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',len(keys),groups[0])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    parser.add_argument('--births',type=Path,default=ROOT/'runs/e2b-005/births.txt')
    args = parser.parse_args()
    run(args.births,args.destination,ROOT/'build/am_census')
