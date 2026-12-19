"""E7-009. Longitudinal directional protection with certified prediction signs."""
import argparse
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isqrt
from pathlib import Path

from e7_load import LOADS
from e7_protection import (BITS, MAPS, RECORD, ZERO, books, csv_output, digest,
                           direction, dot, independent, interval, passage, recount, require)

RULES = ('F','D','P')
Q = 1 << 96
ROOTS = {d:isqrt(d*Q*Q) for d in (7,12,15,16)}
# Independent square-root basis generators 3, 5, 7, indexed by subset mask.
RAD = (1,3,5,15,7,21,35,105)
ROOT_MASK = {7:(4,1),12:(1,2),15:(3,1),16:(0,4)}


def fresh():
    prior = {x for book in books() for x in book}
    pool = [x for x in product((-1,0,1),repeat=8) if sum(map(abs,x))==4
            and next(v for v in x if v)==1 and x not in prior]
    require(len(pool)==528,'fresh pool')
    random.Random(9009).shuffle(pool)
    return pool[:16],pool[16:32]


def exact_sign(coeff):
    """Sign of an integer sum of basis radicals by enclosing each square root."""
    if not any(coeff):
        return 0
    scale = 1 << 64
    while True:
        lower = sum(c*isqrt(r*scale*scale) for c,r in zip(coeff,RAD))
        if abs(lower)>sum(map(abs,coeff)):
            return 1 if lower>0 else -1
        scale *= scale


def ideal(plan,code,k):
    # Replay a D prefix without any square-root approximation.
    denom = 1
    values = [[0]*8 for _ in range(k)]
    for i in range(k):
        gain = plan[i][1]
        d = gain[i]
        mask,mult = ROOT_MASK[d]
        error = [-c for c in values[i]]
        error[0] += denom*(1 if code>>i&1 else -1)
        term = [0]*8
        for j,c in enumerate(error):
            term[j^mask] = c*mult*RAD[j&mask]
        values = [[4*d*v+g*w for v,w in zip(row,term)] for row,g in zip(values,gain)]
        denom *= 4*d
    return [exact_sign(v) for v in values]


def certified(scores,denom,plan,code):
    # In unit cue coordinates the approximate D direction has norm <= 1
    # and error <= 1/Q. At depth j memory norm <= 2^j-1. Propagating
    # error by at most 2 per step gives <= j*2^(j-1)/Q, below 2^-48.
    if any(abs(v)<<48 <= denom for v in scores):
        return ideal(plan,code,len(scores)),1
    return scores,0


def simulate(cues,rule):
    protect = rule!='F'
    plan = independent(cues,protect)
    totals = {k:Counter() for k in (4,8,12,16)}
    overlaps = defaultdict(Counter)
    losses = Counter()
    raw = bytearray()
    steps = []
    for t,s in enumerate(cues):
        q,a,d,v = direction(cues[:t],s,protect)
        selected,gain = plan[t]
        require(selected==q and gain[t]==d and dot(v,v)==4*d and
                [dot(x,v) for x in cues]==gain,'direction')
        coeff = ROOTS[d] if rule=='D' else 4*Q
        require(rule!='D' or coeff**2<=d*Q**2<(coeff+1)**2,'root')
        steps.append((q,abs(a),d,v,coeff))

    def visit(t,m,denom,pred,code,kept,immediate):
        s = cues[t]
        q,overlap,d,v,scale = steps[t]
        gain = plan[t][1]
        prior = dot(m,s)
        require(prior==pred[t],'prior')
        k = t+1
        reps = MAPS>>k
        block = overlaps[overlap]
        factor = 4*d*Q
        den = denom*factor
        for bit in (0,1):
            y = 2*bit-1
            labels = code+(bit<<t)
            error = (denom*y-prior)*scale
            state = tuple(factor*u+error*x for u,x in zip(m,v))
            require(max(den,max(map(abs,state)))<1<<2040,'state bound')
            scores = [dot(state,x) for x in cues[:k]]
            future = [factor*p+error*g for p,g in zip(pred,gain)]
            require(scores==future[:k], 'prediction replay')
            if protect and t:
                require(scores[q]==pred[q]*factor,'protected drift')
            if rule!='D':
                require(scores[t]==y*den,'full correction')
            signs,fallback = certified(scores,den,plan,labels) if rule=='D' else (scores,0)
            correct,alive = passage(kept,labels,signs)
            hit = int(bool(correct & (1<<t)))
            acquired = immediate+hit
            block['writes'] += reps
            block['before'] += reps*int((prior>=0)==bit)
            block['misses'] += reps*(1-hit)
            block['margin'] += reps*(y*scores[t]/den)
            block['exact_prefixes'] += fallback
            if t:
                selected = 1<<q
                lost = kept & ~alive
                losses['selected_risk'] += reps*bool(kept&selected)
                losses['others_risk'] += reps*BITS[kept&~selected]
                losses['selected_lost'] += reps*bool(lost&selected)
                losses['others_lost'] += reps*BITS[lost&~selected]
            if k in totals:
                raw.extend(RECORD.pack(correct,alive))
                row = totals[k]
                old = BITS[alive%(1<<(k-4))]
                for name,n in dict(maps=1,immediate=acquired,sustained=BITS[alive],
                        final=BITS[correct],first_four=BITS[alive&15],perfect=int(BITS[alive]==k),
                        survivors=old,additions=BITS[alive]-old,reset=BITS[labels]).items():
                    row[name] += reps*n
            if k<16:
                visit(k,state,den,future,labels,alive,acquired)
    visit(0,ZERO,1,[0]*16,0,0,0)
    misses = sum(c['misses'] for c in overlaps.values())
    require(sum(c['writes'] for c in overlaps.values())==16*MAPS and
            all(2*c['before']==c['writes'] for c in overlaps.values()),'pre-write chance')
    require(not protect or losses['selected_lost']==0,'protected first failure')
    require(totals[16]['immediate']==16*MAPS-misses and
            losses['selected_lost']+losses['others_lost']==totals[16]['immediate']-totals[16]['sustained'],
            'credit partition')
    return totals,overlaps,losses,raw


def gate(hits,gain,windows):
    return int(100*hits>=95*16*MAPS and gain>=MAPS and len(windows)==2 and
               all(w['qualifies'] for w in windows))


def batch(job):
    b,rev,cues,dst = job
    if rev:
        cues = cues[::-1]
    meta = dict(book=b,order='reverse' if rev else 'listed')
    groups,windows,parts,erasures,paired = [],[],[],[],[]
    finals,hashes = {},{}
    for rule in RULES:
        arm = dict(**meta,rule=rule)
        totals,overlaps,losses,raw = simulate(cues,rule)
        path = dst/f"{b}-{meta['order']}-{rule}.bin"
        with path.open('xb') as out:
            out.write(raw)
        finals[rule] = recount(path.read_bytes(),rev,totals)
        hashes[path.name] = digest(path)
        for k,r in totals.items():
            groups.append(dict(**arm,load=k,**r,accuracy=r['immediate']/(k*MAPS),
                               mean_sustained=r['sustained']/MAPS,mean_final=r['final']/MAPS))
            if k>8:
                previous = totals[k-4]
                change = interval(r,previous)
                require(change['qualifies']==int(previous['sustained']>0 and
                    10*change['lost']<=previous['sustained'] and change['gain']>=MAPS),'gate')
                windows.append(dict(**arm,load=k,**change))
        erasures.append(dict(**arm,**losses))
        for overlap,c in sorted(overlaps.items()):
            parts.append(dict(**arm,overlap=overlap/4,writes=c['writes'],misses=c['misses'],
                              accuracy=1-c['misses']/c['writes'],mean_margin=c['margin']/c['writes'],
                              exact_prefixes=c['exact_prefixes']))
    for other in ('F','P'):
        diff = [finals['D'][i]-finals[other][i] for i in range(MAPS)]
        paired.append(dict(**meta,against=other,better=sum(d>0 for d in diff),
                           tied=diff.count(0),worse=sum(d<0 for d in diff),gain=sum(diff),
                           mean_gain=sum(diff)/MAPS))
    last = {r['rule']:r for r in groups if r['load']==16}
    require(all(r['gain']==last['D']['sustained']-last[r['against']]['sustained']
                for r in paired),'pairing')
    w = [r for r in windows if r['rule']=='D']
    decision = dict(**meta,accuracy=last['D']['accuracy'],gain_vs_F=paired[0]['mean_gain'],
                    qualifies=gate(last['D']['immediate'],paired[0]['gain'],w))
    return groups,windows,parts,erasures,paired,[decision],hashes


def work_per_history():
    return sum(8+25*t+8+71+9+16*(t+1) for t in range(16))+sum(16*k+9 for k in LOADS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    panel = fresh()
    csv_output(dst/'cues.csv',[dict(book=b,id=i,**{f'x{j}':v for j,v in enumerate(x)})
                for b,cues in enumerate(panel,1) for i,x in enumerate(cues)])
    jobs = [(b,r,cues,dst) for b,cues in enumerate(panel,1) for r in (0,1)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(batch,jobs))
    for i,name in enumerate(('groups','intervals','overlap','losses','pairs','decision')):
        csv_output(dst/(name+'.csv'),[row for result in results for row in result[i]])
    per = work_per_history()
    require(per==7388 and len(results)==4,'work')
    ledger = dict(histories=12*MAPS,units_per_history=per,work=12*MAPS*per,
                  advance=all(result[5][0]['qualifies'] for result in results),
                  hashes={k:v for result in results for k,v in result[6].items()})
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger)


if __name__=='__main__':
    main()
