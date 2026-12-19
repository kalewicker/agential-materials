"""E7-012. Exact local sign patterns on frozen D correction segments."""
import argparse
import json
import struct
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path

from e7_correction import (REPORTS, MAPS, BITS, LOADS, Q, ROOTS, RECORD, ZERO,
                           choose, csv_output, digest, direction, dot, fresh,
                           independent, passage, replay, require, signs)

# depth, stream-order labels, risk, D/M/R/grid/segment loss masks, patterns, D margin miss
TRACE = struct.Struct('<B7HBB')


def segment(start, end, unit, y, code, alive):
    """All scores share unit. Sample boundaries and open cells by mediants."""
    cuts = {Fraction(0), Fraction(1)}
    for a,b in zip(start,end):
        if a!=b and min(a,b)<=0<=max(a,b):
            cuts.add(Fraction(a,a-b))
    incoming = y*start[-1]
    require(y*end[-1]==unit, 'P endpoint')
    if 4*incoming<unit:
        cuts.add(Fraction(unit-4*incoming,4*(unit-incoming)))
    points = sorted(cuts)
    samples = [(p.numerator,p.denominator) for p in points]
    samples.extend((a.numerator+b.numerator,a.denominator+b.denominator)
                   for a,b in zip(points,points[1:]))
    patterns = set()
    for n,d in samples:
        if 4*((d-n)*incoming+n*unit)>=unit*d:
            patterns.add(signs([(d-n)*a+n*b for a,b in zip(start,end)]))
    masks = {(p^code)&alive for p in patterns}
    best = min(masks,key=BITS.__getitem__)
    # At the first admissible step the unnormalized score is proportional
    # to 3*unit*start + (unit-4*incoming)*end if a correction is needed.
    deficit = max(0,unit-4*incoming)
    direct = 0
    for j,(a,b) in enumerate(zip(start[:-1],end[:-1])):
        score = 3*unit*a+deficit*b
        if (score>=0)!=bool(code & (1<<j)):
            direct |= 1<<j
    require(best==direct&alive and all(best&m==best for m in masks),'minimum mask')
    return best,len(patterns)


def priority(rows):
    require(len(rows)==4 and all(r['M']>0 for r in rows),'decision coverage')
    majority = [2*r['segment']>=r['M'] for r in rows]
    return 'direction' if all(majority) else 'magnitude' if not any(majority) else 'mixed'


def fit_counts(book,reverse):
    packed = bytes.fromhex((REPORTS/f'e7-010-patterns{book}.hex').read_text())
    counts = [Counter() for _ in range(17)]
    for m in range(MAPS):
        if packed[m//8]>>(m%8)&1:
            code = int(f'{m:016b}'[::-1],2) if reverse else m
            for k in range(17):
                counts[k][code% (1<<k)] += 1
    require(counts[0][0]==(27874 if book==1 else 24414),'fit subset')
    return counts


def batch(job):
    book,reverse,cues,dst = job
    order = 'reverse' if reverse else 'listed'
    name = f'{book}-{order}'
    if reverse:
        cues = cues[::-1]
    fit = fit_counts(book,reverse)
    plan = independent(cues,True)
    steps = [direction(cues[:t],s,True) for t,s in enumerate(cues)]
    totals = {key:Counter() for key in ('all','fit','partial')}
    raw, checkpoints = bytearray(), bytearray()

    def visit(t,m,den,pred,code,alive):
        k = t+1
        q,_,d,v = steps[t]
        selected,gain = plan[t]
        before = [dot(m,x) for x in cues[:k]]
        require(q==selected and before==pred[:k] and d==gain[t],'pre-write replay')
        factor = 8*d*Q
        scale = den*factor
        for bit in (0,1):
            y = 2*bit-1
            labels = code | bit<<t
            rows,control,winner = replay(pred,gain,t,y,den)
            probes = [r[:k] for r in rows]
            require(choose(before[:-1],probes,y,scale)==(control,winner),'proposal choice')
            delta = (y*den-before[t])*2*ROOTS[d]
            state = tuple(factor*x+delta*u for x,u in zip(m,v))
            require([dot(state,x) for x in cues[:k]]==probes[0],'D replay')
            correct,kept = passage(alive,labels,probes[0])
            if k in LOADS:
                checkpoints.extend(RECORD.pack(correct,kept))
            # Use d*den units for the segment, independent of the Q table.
            start = [d*x for x in before]
            end = [a+(y*den-before[t])*dot(v,x) for a,x in zip(start,cues)]
            require([a*8*Q for a in end]==probes[2],'P replay')
            best,n = segment(start,end,den*d,y,labels,alive)
            loss = [(signs(r)^labels)&alive for r in probes]
            grid = min((loss[i] for i,r in enumerate(probes) if 4*y*r[t]>=scale),
                       key=BITS.__getitem__)
            D,M,R = loss[0],loss[control],loss[winner]
            require(D==alive&~kept and best&grid==best and grid&M==grid and grid&R==grid,
                    'loss nesting')
            miss = int(control==2)
            raw.extend(TRACE.pack(k,labels,alive,D,M,R,grid,best,n,miss))
            values = dict(writes=1,risk=BITS[alive],patterns=n,D_margin_misses=miss,
                          D_initial_errors=1-(correct>>t),D=BITS[D],M=BITS[M],R=BITS[R],
                          grid=BITS[grid],segment=BITS[best],forced_writes=int(bool(best)),
                          grid_saved=BITS[M]-BITS[grid],extra_saved=BITS[grid]-BITS[best],
                          R_saved=BITS[R]-BITS[best],D_sustained16=BITS[kept] if k==16 else 0)
            count = fit[k][labels]
            for key,w in [('all',MAPS>>k),('fit',count),('partial',(MAPS>>k)-count)]:
                for field,value in values.items():
                    totals[key][field] += value*w
            if k<16:
                visit(k,state,scale,rows[0],labels,kept)

    visit(0,ZERO,1,[0]*16,0,0)
    pinned = json.loads((REPORTS/'e7-009-manifest.json').read_text())['hashes']
    path = dst/f'{name}-D.bin'
    path.write_bytes(checkpoints)
    require(digest(path)==pinned[path.name] and len(raw)==TRACE.size*(2*MAPS-2),'D hashes')
    trace = dst/f'{name}.bin'
    trace.write_bytes(raw)
    rows = []
    for key,r in totals.items():
        maps = {'all':MAPS,'fit':fit[0][0],'partial':MAPS-fit[0][0]}[key]
        require(r['writes']==16*maps==r['D_initial_errors']+r['D']+r['D_sustained16']
                and r['M']==r['grid_saved']+r['extra_saved']+r['segment'],'partition')
        rows.append(dict(book=book,order=order,subset=key,maps=maps,**r))
    require(totals['all']==totals['fit']+totals['partial'],'strata')
    return rows,{p.name:digest(p) for p in (path,trace)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    jobs = [(b,r,x,dst) for b,x in enumerate(fresh(),1) for r in (False,True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(batch,jobs))
    rows = [r for group,_ in results for r in group]
    csv_output(dst/'counts.csv',rows)
    decision = dict(priority=priority([r for r in rows if r['subset']=='all']),
                    hashes={k:v for _,h in results for k,v in h.items()})
    (dst/'decision.json').write_text(json.dumps(decision,indent=2)+'\n')
    print(decision['priority'])


if __name__=='__main__':
    main()
