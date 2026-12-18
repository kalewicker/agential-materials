"""E2B-005. Replay every birth, then score training-selected endpoints."""
import argparse
import json
from functools import lru_cache
from pathlib import Path
import subprocess

from e2b_audit import decode, require, score, tape, winner
from e2b_generalization import csv_output, digest, mean, Q
from e2b_timing import reference, verify

SEEDS = range(2501,2513)
MASK = 2**64-1


class Random:
    """PCG32 stream 54, independent replay of probes.hpp."""
    def __init__(self,seed):
        self.state = (109+seed)&MASK
        self.draw()

    def draw(self):
        old = self.state
        self.state = (old*6364136223846793005+109)&MASK
        x = ((old^(old>>18))>>27)&0xffffffff
        rotation = old>>59
        return ((x>>rotation)|(x<<(32-rotation)))&0xffffffff

    def below(self,n):
        while True:
            x = self.draw()
            if x>=2**32%n:
                return x%n


def pack(mask,weights):
    return (mask<<32)+sum((w+7)<<(28-4*j) for j,w in enumerate(weights))


def mutate(code,rng):
    mask,weights = decode(code)
    if rng.below(8)==0:
        mask ^= 1<<rng.below(8)
    if rng.below(4)<3:
        j = rng.below(8)
        step = 2*rng.below(2)-1
        weights[j] += step if abs(weights[j]+step)<=7 else -step
    return pack(mask,weights)


@lru_cache(None)
def bank(seed,task,crossed):
    groups = {}
    for i,d in enumerate((3,4,4,5)):
        for j,other in enumerate((3,4,4,5)):
            wait = (7 if task=='X' else 8)-(other if crossed else d)
            for s in range(8):
                x = task=='X'
                key = 32*i+8*j+(s & (2 if x else 6))
                width = d+wait+(2 if x else 3)
                noise = (tape(seed,7 if x else 4,5,key)>>32)%(1<<width)
                groups.setdefault((d,wait,s if x else s%4),[]).append(noise)
    return groups


@lru_cache(4096)
def fitness(code,arm,task,seed,crossed):
    row = dict(winner=code,arm=arm,task=task)
    hits = 0
    for (d,w,s),prefixes in bank(seed,task,crossed).items():
        success = reference(row,d,w,s,'intact')[2]
        hits += sum((success>>p)&1 for p in prefixes)
    return hits


def replay(records,seed,slow,branch,start,*,stream=None,horizon=None,observe=None,
           expression_mask=255, pin_pulse=None, priorities=None, tournament_orders=None):
    # Schedule IDs 11 and 13 reuse their fixed sibling's stream.
    rng = Random(tape(seed,slow,0,branch & ~1 if stream is None else stream))
    previous = []
    for t in range(1,1+(horizon or (36 if slow else 40))):
        current = []
        if previous:
            order = priorities[t-2] if priorities is not None else range(64)
            tournament = order if tournament_orders is None else tournament_orders[t-2]
            def rank(j):
                return -previous[j][2], order[j]
            elite = sorted(range(64),key=rank)[:2]
            def tournament_rank(j):
                return -previous[j][2], tournament[j]
        for i in range(64):
            line = records.readline()
            require(bool(line),'truncated archive')
            *key,parent,code,hits = map(int,line.split())
            require(key==[seed,slow,branch,t,i],'birth order')
            if not previous:
                expected,p = start[i],0
            else:
                p = elite[i] if i<2 else min((rng.below(64) for _ in range(3)),key=tournament_rank)
                expected = previous[p][1]
                if i>=2:
                    expected = mutate(expected,rng)
                    if pin_pulse is not None:
                        mask,weights = decode(expected)
                        weights[3] = pin_pulse
                        expected = pack(mask,weights)
            require((p,expected)==(parent,code),'birth replay')
            if branch:
                mask,weights = decode(code)
                mask &= expression_mask
                active = pack(255,[v if mask>>j&1 and j!=2 else 0 for j,v in enumerate(weights)])
                value = fitness(active,'BC'[slow],'X' if branch<12 else 'O',seed,branch%2)
            else:
                value = score(code,slow,seed,0,0)
            require(hits==value,'training fitness')
            current.append((parent,code,hits))
        if observe is not None:
            observe(t,current)
        previous = current
    return previous[winner(previous)][1:]


def audit(records,seeds):
    rows = []
    for seed in seeds:
        rng = Random(seed)
        start = [pack(rng.below(256),[rng.below(15)-7 for _ in range(8)]) for _ in range(64)]
        for slow in (0,1):
            founder,_ = replay(records,seed,slow,0,start)
            for branch in range(10,14):
                code,hits = replay(records,seed,slow,branch,[founder]*64)
                rows.append(dict(seed=seed,arm='BC'[slow],task='X' if branch<12 else 'O',
                                 schedule=('fixed','crossed')[branch%2],founder=founder,
                                 winner=code,hits=hits,perfect=int(hits==128),
                                 candidates=64*(36 if slow else 40),
                                 work=64*(36 if slow else 40)*128*(24+13*(16+2*slow))))
    require(not records.read(),'extra births')
    require(sum(r['candidates'] for r in rows)==19456*len(seeds),'candidate budget')
    for r in rows:
        require(r['work']==(76021760 if r['arm']=='B' else 76087296),'charge')
    return rows


def endpoints(rows,binary,dst):
    cache = {}
    def measure(row,code):
        key = row['arm'],row['task'],code
        if key not in cache:
            raw = subprocess.check_output([binary],text=True,
                                          input=f"{int(row['arm']=='C')} {row['task']} {code}\n")
            (dst/('%s-%s-%d.txt'%key)).write_text(raw)
            grid,_,_ = verify(dict(row,winner=code),raw)
            cache[key] = {k:v['intact_success'] for k,v in grid.items()}
        return cache[key]
    cells = []
    for row in rows:
        for stage in ('founder','winner'):
            grid = measure(row,row[stage])
            held = [grid[d,w] for d in (1,2,6,7) for w in (0,1,6,7)]
            row[stage+'_pass'] = int(min(held)>=Q(4,5))
            if stage=='winner':
                row.update(accuracy=mean(held),floor=min(held),full=int(min(grid.values())>=Q(4,5)))
                cells.append({**{k:row[k] for k in ('seed','arm','task','schedule','winner')},
                              **{f'L{d}W{w}':v for (d,w),v in grid.items()}})
        row.update(new=int(row['winner_pass']>row['founder_pass']),
                   lost=int(row['winner_pass']<row['founder_pass']))
    return cells


def summary(rows):
    fixed,crossed = rows[::2],rows[1::2]
    require(len(fixed)==len(crossed)>0,'pair count')
    for a,b in zip(fixed,crossed):
        require(all(a[k]==b[k] for k in ('seed','arm','task','founder','work'))
                and (a['schedule'],b['schedule'])==('fixed','crossed'),'pair mismatch')
    changes = [b['winner_pass']-a['winner_pass'] for a,b in zip(fixed,crossed)]
    result = dict(pairs=len(changes),delta=mean(changes),crossed_only=changes.count(1),
                  fixed_only=changes.count(-1),ties=changes.count(0))
    for group in (fixed,crossed):
        for field in ('founder_pass','winner_pass','new','lost','perfect','full','accuracy','floor'):
            aggregate = mean if field in ('accuracy','floor') else sum
            result[group[0]['schedule']+'_'+field] = aggregate(r[field] for r in group)
    return result


def run(dst,search,timing):
    dst.mkdir(parents=True)
    with (dst/'births.txt').open('x') as f:
        subprocess.run([search,'pilot'],stdout=f,check=True)
    with (dst/'births.txt').open() as f:
        rows = audit(f,SEEDS)
    cells = endpoints(rows,timing,dst)
    blocks = [dict(group=s,**summary([r for r in rows if r['seed']==s])) for s in SEEDS]
    groups = [dict(group='all',**summary(rows))]
    for task in 'XO':
        for arm in 'BC':
            groups.append(dict(group=task+arm,**summary(
                [r for r in rows if r['task']==task and r['arm']==arm])))
    for name,values in [('slots',rows),('cells',cells),('groups',groups+blocks)]:
        csv_output(dst/(name+'.csv'),values)
    positive = sum(b['delta']>0 for b in blocks)
    negative = sum(b['delta']<0 for b in blocks)
    decision = 'replicate' if groups[0]['delta']>0 and positive>negative else 'diagnose'
    manifest = dict(positive=positive,negative=negative,decision=decision,
                    search=digest(search),timing=digest(timing),runner=digest(Path(__file__)),
                    files={p.name:digest(p) for p in sorted(dst.iterdir())})
    (dst/'audit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Audit passed',decision,positive,negative)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    run(args.destination,Path('build/am_schedules'),Path('build/am_timing'))
