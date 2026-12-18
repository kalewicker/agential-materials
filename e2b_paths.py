"""E2B-008. Reconstruct first robust births and score their direct ancestors."""
import argparse
import csv
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from e2b_audit import decode, require
from e2b_census import (BIRTH_SHA, SLOT_SHA, KEYS, PASS, ROOT, archive, csv_output,
                        digest, effective, evaluate)
from e2b_neighbors import distribution, verify_training
from e2b_schedules import SEEDS

ROBUST = ROOT/'reports/e2b-006-robust.csv'
PARENTS = ROOT/'reports/e2b-007-parents.csv'
ROBUST_SHA = '6dd571a2f29b4b6c727325d0b4611f26682a860ea600b6dba996739b78f5a167'
PARENT_SHA = 'df2a09cf8ae0e35a455702ae4a8b03de28511737d8a1543abc088f33b7db3fea'
NAMES = ('cue','gate','obstruction','pulse_gate','bias','cue_channel','noise','token')
LOW = (1<<32)-1


def key(row):
    return tuple(row[k] for k in KEYS)


def edit(a,b):
    before,x = decode(a)
    after,y = decode(b)
    changes = []
    for j,name in enumerate(NAMES):
        if (before^after)>>j&1:
            changes.append(name+('_on' if after>>j&1 else '_off'))
        if x[j]!=y[j]:
            changes.append(f'{name} {x[j]} to {y[j]}')
    return ' + '.join(changes) or 'copy'


def components(a,b):
    if (a^b)>>32 and (a^b)&LOW:
        return ((b & ~LOW)|(a & LOW),(a & ~LOW)|(b & LOW))
    return ()


# Population entries are (parent index, packed genome, training hits).
def leader(pop):
    return max(range(len(pop)),key=lambda i:pop[i][2])


def earliest(tree,passing):
    for t,pop in enumerate(tree,1):
        positions = [i for i,(_,code,_) in enumerate(pop) if code in passing]
        if positions:
            return t,positions
    return None,[]


def ancestry(tree,t,pos):
    result = []
    for gen in range(t-1,-1,-1):
        require(0<=pos<len(tree[gen]),'parent index')
        result.append(pos)
        parent,code,_ = tree[gen][pos]
        if gen:
            require(0<=parent<len(tree[gen-1]),'invalid link')
            prior = tree[gen-1][parent][1]
            require(code in distribution(prior) and (pos>=2 or code==prior),'invalid transition')
        pos = parent
    return result[::-1]


def sources(path):
    require(digest(ROBUST)==ROBUST_SHA and digest(PARENTS)==PARENT_SHA,'source hash')
    slots,forks = archive(path)
    passing = defaultdict(dict)
    with ROBUST.open() as f:
        for r in csv.DictReader(f):
            passing[key(r)][int(r['code'])] = r
    with PARENTS.open() as f:
        old = {(key(r),r['role']):r for r in csv.DictReader(f)}
    require(len(old)==192 and len(passing)==6,'source counts')
    trees = [[[] for _ in range(len(fork)//64)] for fork in forks]
    with path.open() as f:
        for line in f:
            seed,slow,b,t,i,parent,c,h = map(int,line.split())
            if b:
                k = 8*(seed-SEEDS.start)+4*slow+b-10
                pop = trees[k][t-1]
                require(i==len(pop) and (t,c,h)==forks[k][(t-1)*64+i],'archive alignment')
                pop.append((parent,c,h))
    for s,tree,fork in zip(slots,trees,forks):
        good = passing[key(s)]
        counts = Counter(c for _,c,_ in fork if c in good)
        require(bool(good)==bool(int(s['winner_pass'])) and
                counts==Counter({c:int(r['copies']) for c,r in good.items()}),'passing copies')
        first = {}
        for t,c,h in fork:
            if c in good:
                first.setdefault(c,t)
                require(h==int(good[c]['hits']),'passing fitness')
        require(first=={c:int(r['first']) for c,r in good.items()},'first appearances')
        require(tree[-1][leader(tree[-1])][1]==int(s['winner']),'final winner')
    return slots,trees,passing,old


def plan(slots,trees,passing):
    paths,requests = [],set()
    for k,(s,tree) in enumerate(zip(slots,trees)):
        good = passing[key(s)]
        if not good and not passing[key(slots[k^1])]:
            continue
        require(s['arm']=='B' and key(s)[:3]==key(slots[k^1])[:3],'paired identity')
        generation,positions = earliest(tree,good)
        if not positions:
            generation,positions = len(tree),[leader(tree[-1])]
        for j,pos in enumerate(positions):
            kind = ('alternate' if j else 'primary') if good else 'failed'
            indices = ancestry(tree,generation,pos)
            paths.append((k,kind,indices))
            codes = [pop[i][1] for pop,i in zip(tree,indices)]
            require(codes[0]==int(s['founder']),'founder')
            requests.update((k,c) for c in codes)
            for a,b in zip(codes,codes[1:]):
                requests.update((k,c) for c in components(a,b))
        requests.update((k,pop[leader(pop)][1]) for pop in tree)
        requests.add((k,int(s['winner'])))
    require(Counter(kind for _,kind,_ in paths if kind!='alternate')==
            Counter(primary=6,failed=2),'path denominators')
    return paths,sorted(requests)


def measure(slots,requests,passing,old,dst,operator,census):
    data = ''.join(f"{slots[k]['seed']} 0 {7 if slots[k]['task']=='X' else 4} "
                   f"{int(slots[k]['schedule']=='crossed')} {c}\n" for k,c in requests)
    raw = dst/'training.txt'
    with raw.open('x') as f:
        subprocess.run([operator],input=data,text=True,stdout=f,check=True)
    with raw.open() as f:
        banks = {(k,c):verify_training(slots[k],c,f) for k,c in requests}
        require(not f.read(),'extra scores')
    keys = sorted({('B',slots[k]['task'],effective(x)) for (k,_),(mass,_) in banks.items()
                   for x in mass})
    floors = evaluate(keys,census,dst)
    measured = {}
    for (k,c),(mass,hits) in banks.items():
        s = slots[k]
        good = {x for x in mass if floors['B',s['task'],effective(x)]>=PASS}
        units = sum(mass[x] for x in good)
        measured[k,c] = (hits[c],units,c in good)
        for role in ('founder','winner'):
            if c==int(s[role]):
                r = old[key(s),role]
                require((c,hits[c],units,int(c in good))==
                        tuple(int(r[n]) for n in ('parent','hits','units','parent_pass')),'007 replay')
    return measured


def describe(tree,indices,metrics,good):
    rows = []
    for t,(pop,i) in enumerate(zip(tree,indices),1):
        parent,c,h = pop[i]
        j = leader(pop)
        _,best,top = pop[j]
        for code,hits in ((c,h),(best,top)):
            require(metrics[code][0]==hits and metrics[code][2]==(code in good),'006 agreement')
        prev = rows[-1] if rows else None
        require(not prev or parent==prev['index'],'broken ancestry')
        rows.append(dict(generation=t,index=i,parent_index=parent if prev else '',code=c,
                         edit=edit(prev['code'],c) if prev else 'founder',hits=h,
                         change=h-prev['hits'] if prev else '',rank=1+sum(v>h for _,_,v in pop),
                         deficit=top-h,robust=int(c in good),units=metrics[c][1],leader_index=j,
                         leader=best,leader_hits=top,leader_units=metrics[best][1],
                         same_genotype=int(c==best)))
    return rows


def summarize(rows,success,metrics):
    pre = rows[:-1] if success else rows
    require(not any(r['robust'] for r in pre) and rows[-1]['robust']==int(success),'path endpoint')
    require(pre and not pre[0]['units'],'founder access')
    if success:
        require(pre[-1]['units']>0,'missing access at direct parent')
    opening = next((r for r in pre if r['units']),None)
    start = opening['generation'] if opening else ''
    parts = components(pre[start-2]['code'],opening['code']) if opening else ()
    return dict(end_generation=len(rows),first_access=start,
                opening_edit=opening['edit'] if opening else '',
                opening_change=opening['change'] if opening else '',
                opening_units=opening['units'] if opening else '',
                opening_rank=opening['rank'] if opening else '',
                leader_at_opening=opening['leader_units'] if opening else '',
                mask_only_units=metrics[parts[0]][1] if parts else '',
                weight_only_units=metrics[parts[1]][1] if parts else '',
                lost_access=sum(a['units']>0 and not b['units'] for a,b in zip(pre,pre[1:])),
                first_leader_access=next((r['generation'] for r in pre if r['leader_units']),''),
                declines=sum(r['change']<0 for r in rows[1:]),
                neutral_edits=sum(r['change']==0 and r['edit']!='copy' for r in rows[1:]),
                delay=len(rows)-start if success else '',
                direct_parent_units=pre[-1]['units'] if success else '',
                final_edit=rows[-1]['edit'],final_change=rows[-1]['change'])


def run(path,dst,operator,census):
    dst.mkdir(parents=True)
    slots,trees,passing,old = sources(path)
    paths,requests = plan(slots,trees,passing)
    measured = measure(slots,requests,passing,old,dst,operator,census)
    summaries,steps,sequences = [],[],{}
    for k,kind,indices in paths:
        s = slots[k]
        identity = {n:s[n] for n in KEYS}
        metrics = {c:v for (fork,c),v in measured.items() if fork==k}
        rows = describe(trees[k],indices,metrics,passing[key(s)])
        seq = tuple(r['code'] for r in rows)
        identity.update(kind=kind,end_index=indices[-1],sequence=sequences.setdefault(seq,len(sequences)+1))
        summary = summarize(rows,kind!='failed',metrics)
        if kind!='failed' and not passing[key(slots[k^1])]:
            other = trees[k^1]
            def paired_units(pop):
                return measured[k^1,pop[leader(pop)][1]][1]
            for row,pop in zip(rows,other):
                row['paired_leader_units'] = paired_units(pop)
        for row in rows:
            row.setdefault('paired_leader_units','')
        summaries.append(dict(identity,**summary))
        steps.extend(dict(identity,**row) for row in rows)
    csv_output(dst/'paths.csv',summaries)
    csv_output(dst/'steps.csv',steps)
    manifest = dict(births=BIRTH_SHA,slots=SLOT_SHA,passing=ROBUST_SHA,parents=PARENT_SHA,
                    runner=digest(Path(__file__)),operator=digest(operator),census=digest(census),
                    requests=len(requests),files={p.name:digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',len(paths),'paths',len(steps),'steps')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    parser.add_argument('--births',type=Path,default=ROOT/'runs/e2b-005/births.txt')
    args = parser.parse_args()
    run(args.births,args.destination,ROOT/'build/am_neighbors',ROOT/'build/am_census')
