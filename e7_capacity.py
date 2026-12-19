"""E7-010. Exact offline readout ceiling and matched E7-009 outcomes."""
import argparse
import csv
import json
import math
import struct
from collections import Counter, deque
from pathlib import Path

from e2b_generalization import csv_output, digest
from e7_recount_009 import REPORTS, check, recount

ROOT = REPORTS.parent
CUE_HASH = '1c1ad1a230d2c46706846bdd73c59e1b58b9c806f0a70fc0822b1628409bfb98'
GROUP_HASH = 'f73075cbbae35998fd76b73f6daa4596fe62238c4c02fee18966ab565dcae230'
N = 1 << 16
BITS = [bin(i).count('1') for i in range(N)]
REVERSE = [int(format(i,'016b')[::-1],2) for i in range(N)]


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def primitive(v):
    g = math.gcd(*v)
    return tuple(x//g for x in v) if g>1 else tuple(v)


def chambers(rows, width):
    """One strict integer witness for every feasible output mask."""
    if not rows:
        return {0:(0,)*width}
    if any(not any(row) for row in rows):
        return {}
    normal = rows[-1]
    axis = next(i for i,x in enumerate(normal) if x)
    n = normal[axis]
    bit = 1 << (len(rows)-1)
    # On the plane use x_j = n*z_j off axis, x_axis = -sum(a_j*z_j).
    rest = [j for j in range(width) if j!=axis]
    restricted = [primitive([r[j]*n-r[axis]*normal[j] for j in rest]) for r in rows[:-1]]
    cuts = chambers(restricted,width-1)
    old = chambers(rows[:-1],width)
    check(cuts.keys()<=old.keys(),'unmatched section')
    out = {}
    for mask,w in old.items():
        if mask not in cuts:
            value = dot(w,normal)
            check(value!=0,'missed split')
            out[mask | (bit if value>0 else 0)] = w
            continue
        z = cuts[mask]
        center = [n*v for v in z]
        center.insert(axis,-sum(normal[j]*v for j,v in zip(rest,z)))
        center = primitive(center)
        # Earlier signed products are nonzero integers. Scale enough to
        # absorb either of two unit displacements along the chosen axis.
        factor = 1+max((abs(r[axis]) for r in rows[:-1]),default=0)
        for step in (-1,1):
            p = [factor*v for v in center]
            p[axis] += step
            out[mask | (bit if step*n>0 else 0)] = primitive(p)
    return out


def count_by_rank(rows):
    """Sum alternating subset nullities via incremental integer row reduction."""
    def visit(i,basis):
        if i==len(rows):
            return 1
        value = visit(i+1,basis)
        row = rows[i]
        for pivot,b in basis:
            if row[pivot]:
                row = primitive([b[pivot]*x-row[pivot]*y for x,y in zip(row,b)])
        if not any(row):
            return value-visit(i+1,basis)
        pivot = next(j for j,v in enumerate(row) if v)
        return value+visit(i+1,basis+[(pivot,row)])
    return visit(0,[])


def verify(rows,solutions):
    check(len(solutions)==count_by_rank(rows),'region count')
    complement = (1<<len(rows))-1
    for mask,w in solutions.items():
        check(len(w)==len(rows[0]) and all(abs(v).bit_length()<2048 for v in w),'weight range')
        check(mask^complement in solutions,'missing complement')
        for i,r in enumerate(rows):
            check(dot(r,w)*(1 if (mask>>i)&1 else -1)>0,'invalid witness')


def nearest(feasible,k):
    n = 1<<k
    distances = [-1]*n
    winners = [-1]*n
    queue = deque(sorted(feasible))
    for mask in queue:
        distances[mask],winners[mask] = 0,mask
    while queue:
        m = queue.popleft()
        for i in range(k):
            other = m^(1<<i)
            if distances[other]<0:
                distances[other] = distances[m]+1
                winners[other] = winners[m]
                queue.append(other)
    certify(feasible,k,distances,winners)
    return distances,winners


def certify(feasible,k,distances,winners):
    check(len(distances)==len(winners)==1<<k,'map count')
    for m,d in enumerate(distances):
        check((d==0)==(m in feasible) and winners[m] in feasible and
              BITS[m^winners[m]]==d,'nearest pattern')
        for i in range(k):
            check(abs(distances[m^(1<<i)]-d)<=1,'distance bound')


def offline(rows,book,dst):
    # Every weak sign pattern is strictly feasible using this tie perturbation.
    check(all(dot(row,(128,64,32,16,8,4,2,1))>0 for row in rows),'tie direction')
    solutions = chambers(rows,8)
    verify(rows,solutions)
    records,hist = [],[]
    for order in ('listed','reverse'):
        seq = rows if order=='listed' else rows[::-1]
        patterns = set(solutions) if order=='listed' else {REVERSE[m] for m in solutions}
        for k in (4,8,12,16):
            if order=='reverse' and k==16:
                continue
            feasible = {m% (1<<k) for m in patterns}
            if k<16:
                check(count_by_rank(seq[:k])==len(feasible),'prefix count')
            dist,optimal = nearest(feasible,k)
            meta = dict(book=book,order=order if k<16 else 'both',load=k)
            records.append(dict(**meta,maps=1<<k,perfect=len(feasible),
                                mean_best=k-sum(dist)/(1<<k),minimum=k-max(dist)))
            for errors,count in sorted(Counter(dist).items()):
                hist.append(dict(**meta,best=k-errors,maps=count))
            if k==16:
                final = dist
                # Explicit certificates allow reproducible verification without search.
                with (dst/f'book{book}.bin').open('xb') as f:
                    for m in optimal:
                        f.write(struct.pack('<H',m))
    with (dst/f'weights{book}.txt').open('x') as f:
        for m,w in sorted(solutions.items()):
            print(m,*w,file=f)
    return final,records,hist


def read_online(path, reverse, distances):
    records = struct.iter_unpack('<HH',path.read_bytes())
    observed = [None]*N
    for i in range(N):
        for k in (4,8,12,16):
            if i%(1<<(16-k))==0:
                correct,kept = next(records)
        target = REVERSE[i]
        prediction = target ^ (65535^correct)
        if reverse:
            target,prediction = REVERSE[target],REVERSE[prediction]
        check(distances[prediction]==0,'infeasible online prediction')
        check(BITS[kept]<=BITS[correct]<=16-distances[target],'ceiling violation')
        observed[target] = BITS[correct],BITS[kept]
    check(None not in observed and next(records,None) is None,'online coverage')
    return observed


def compare(source,book,distances):
    for order in ('listed','reverse'):
        for rule in 'FDP':
            online = read_online(source/f'{book}-{order}-{rule}.bin',order=='reverse',distances)
            for subset in ('all','exact','imperfect'):
                ids = [m for m,d in enumerate(distances) if subset=='all' or (d==0)==(subset=='exact')]
                size = len(ids)
                ceiling = sum(16-distances[m] for m in ids)
                final = sum(online[m][0] for m in ids)
                sustained = sum(online[m][1] for m in ids)
                attained = sum(online[m][0]==16-distances[m] for m in ids)
                yield dict(book=book,order=order,rule=rule,subset=subset,maps=size,
                           best=ceiling/size,final=final/size,sustained=sustained/size,
                           unavoidable=(16*size-ceiling)/size,additional=(ceiling-final)/size,
                           interrupted=(final-sustained)/size,optimal_maps=attained)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--source',type=Path,default=ROOT/'runs/e7-009')
    args = parser.parse_args()
    dst = args.destination
    dst.mkdir()
    source = REPORTS/'e7-009-cues.csv'
    check(digest(source)==CUE_HASH and digest(REPORTS/'e7-009-groups.csv')==GROUP_HASH,'source')
    recount(args.source)
    with source.open() as f:
        cues = list(csv.DictReader(f))
    capacities,distribution,comparison = [],[],[]
    for b in (1,2):
        records = [r for r in cues if int(r['book'])==b]
        check([int(r['id']) for r in records]==list(range(16)),'cue order')
        rows = [tuple(int(r[f'x{j}']) for j in range(8)) for r in records]
        dist,stats,hist = offline(rows,b,dst)
        capacities.extend(stats)
        distribution.extend(hist)
        comparison.extend(compare(args.source,b,dist))
    primary = [r for r in comparison if r['rule']=='D' and r['subset']=='all']
    check(len(primary)==4,'decision scope')
    action = 'mixed'
    if all(r['additional']>r['unavoidable'] for r in primary):
        action = 'online acquisition'
    if all(r['additional']<r['unavoidable'] for r in primary):
        action = 'representation'
    for name,data in [('capacity',capacities),('distribution',distribution),('comparison',comparison)]:
        csv_output(dst/(name+'.csv'),data)
    hashes = {p.name:digest(p) for p in sorted(dst.iterdir()) if p.suffix in ('.bin','.txt')}
    (dst/'decision.json').write_text(json.dumps(dict(priority=action,hashes=hashes),indent=2)+'\n')
    print(action)


if __name__=='__main__':
    main()
