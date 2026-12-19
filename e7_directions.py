"""E7-013 frozen D replay and direction comparisons."""
import argparse
import json
import struct
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e7_segment import (TRACE, REPORTS, BITS, MAPS, LOADS, Q, ROOTS, RECORD, ZERO,
                        csv_output, digest, direction, dot, fresh, independent,
                        passage, require, signs, fit_counts)

ARMS = ('C','U','A','O','A_equal','O_equal')
# depth, code, alive, currently wrong, deficit, six direction IDs, then k flip masks
HEADER = struct.Struct('<BHHHd6B')


def candidates(cues,t):
    s = cues[t]
    result = []
    for q in [ZERO,*cues[:t]]:
        a = dot(q,s)
        v = tuple(4*x-a*z for x,z in zip(s,q))
        d = 16-a*a
        gains = [4*dot(x,s)-a*dot(x,q) for x in cues[:t]]
        require(d>0 and dot(v,s)==d and dot(v,v)==4*d and dot(v,q)==0
                and gains==[dot(x,v) for x in cues[:t]],'direction geometry')
        result.append((d,gains))
    return result


def select(flips,ds,c):
    # Observable choices are made without access to any correctness mask.
    ids = [c]+[j for j in range(len(ds)) if j!=c]
    equal = [j for j in ids if ds[j]==ds[c]]
    key = lambda j: BITS[flips[j]]
    return min(ids,key=key),min(equal,key=key)


def decision(rows):
    require(len(rows)==4 and all(r['C'] for r in rows),'denominator')
    if any(4*r['O']>3*r['C'] for r in rows):
        return 'reconsider directions'
    if all(4*r['A']<=3*r['C'] and 2*r['A']<=r['C']+r['O'] and r['A']<r['U']
           and r['errors_A']<=min(r['errors_C'],r['errors_U']) for r in rows):
        return 'longitudinal'
    return 'selector diagnosis'


def metrics(f,base,alive,wrong,length):
    return dict(first=BITS[f&alive],avoided=BITS[base&alive&~f],added=BITS[f&alive&~base],
                lost=BITS[f&~wrong],recovered=BITS[f&wrong],blocked=BITS[base&wrong&~f],
                extra=BITS[f&wrong&~base],errors=BITS[f^wrong],squared=length)


def batch(job):
    b,rev,cues,src,dst = job
    order = 'reverse' if rev else 'listed'
    name = f'{b}-{order}'
    if rev:
        cues = cues[::-1]
    fits = fit_counts(b,rev)
    pinned = json.loads((REPORTS/'e7-012-decision.json').read_text())['hashes']
    source = src/f'{name}.bin'
    require(digest(source)==pinned[source.name],'012 evidence')
    records = TRACE.iter_unpack(source.read_bytes())
    raw,checkpoints = bytearray(),bytearray()
    totals = {key:[Counter() for _ in ARMS] for key in ('all','fit','partial')}
    plan = independent(cues,True)
    steps = []
    for t,s in enumerate(cues):
        q,_,d,v = direction(cues[:t],s,True)
        options = candidates(cues,t)
        ds = [x[0] for x in options]
        c = 0 if q is None else q+1
        require(plan[t][0]==q and ds[c]==min(ds)==d,'closest')
        steps.append((c,d,v,options,ds,len({tuple(g) for z,g in options if z==d})>1))

    def visit(t,m,den,code,alive):
        k = t+1
        c,d,v,options,ds,distinct = steps[t]
        prior = [dot(m,x) for x in cues[:t]]
        incoming = dot(m,cues[t])
        old = signs(prior)
        wrong = code^old
        require(not wrong&alive,'risk')
        for bit in (0,1):
            y = 2*bit-1
            labels = code | bit<<t
            deficit = max(0,den-4*y*incoming)
            gap = deficit/(4*den)
            flips = [0]*k
            if deficit:
                for j,(z,gains) in enumerate(options):
                    scores = [4*z*x+y*deficit*g for x,g in zip(prior,gains)]
                    require(4*z*y*incoming+deficit*z==den*z,'margin')
                    flips[j] = old^signs(scores)
            a,ae = select(flips,ds,c)
            o,oe = select([f&alive for f in flips],ds,c)
            choices = (c,0,a,o,ae,oe)
            record = next(records)
            require(record[:3]==(k,labels,alive) and record[7]==flips[c]&alive,'012 mask')
            raw.extend(HEADER.pack(k,labels,alive,wrong,gap,*choices))
            raw.extend(struct.pack(f'<{k}H',*flips))
            fit = fits[k][labels]
            reps = MAPS>>k
            for i,j in enumerate(choices):
                values = metrics(flips[j],flips[c],alive,wrong,4*gap*gap/ds[j])
                values.update(writes=1,risk=BITS[alive],wrong=BITS[wrong],
                              matched_opportunity=int(distinct and deficit>0))
                for key,w in [('all',reps),('fit',fit),('partial',reps-fit)]:
                    row = totals[key][i]
                    for field,x in values.items():
                        row[field] += w*x
            factor = 4*d*Q
            delta = ROOTS[d]*(y*den-incoming)
            state = tuple(factor*x+delta*z for x,z in zip(m,v))
            correct,kept = passage(alive,labels,[dot(state,x) for x in cues[:k]])
            if k in LOADS:
                checkpoints.extend(RECORD.pack(correct,kept))
            if k<16:
                visit(k,state,den*factor,labels,kept)

    visit(0,ZERO,1,0,0)
    require(next(records,None) is None,'coverage')
    path = dst/source.name
    path.write_bytes(raw)
    cp = dst/f'{name}-D.bin'
    cp.write_bytes(checkpoints)
    require(digest(cp)==pinned[cp.name],'checkpoint hash')
    rows = []
    for subset,counts in totals.items():
        for arm,row in zip(ARMS,counts):
            require(row['first']==counts[0]['first']-row['avoided']+row['added']
                    and row['errors']==row['wrong']+row['lost']-row['recovered'],'partition')
            row['mean_squared'] = row.pop('squared')/row['writes']
            rows.append(dict(book=b,order=order,subset=subset,arm=arm,**row))
    all_rows = totals['all']
    result = dict(book=b,order=order,**{a:r['first'] for a,r in zip(ARMS,all_rows)},
                  **{'errors_'+a:r['errors'] for a,r in zip(ARMS,all_rows[:3])})
    return rows,result,{p.name:digest(p) for p in (path,cp)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--source',type=Path,default=Path('runs/e7-012'))
    args = parser.parse_args()
    dst = args.destination
    dst.mkdir()
    jobs = [(b,r,x,args.source,dst) for b,x in enumerate(fresh(),1) for r in (False,True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(batch,jobs))
    rows = [result[1] for result in results]
    csv_output(dst/'counts.csv',[r for group,_,_ in results for r in group])
    ledger = dict(priority=decision(rows),streams=rows,
                  hashes={k:v for _,_,h in results for k,v in h.items()})
    (dst/'decision.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger['priority'])


if __name__=='__main__':
    main()
