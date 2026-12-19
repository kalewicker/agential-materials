"""E7-014 independent longitudinal direction learners."""
import argparse
import json
import struct
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e7_directions import (HEADER, REPORTS, BITS, MAPS, LOADS, Q, ROOTS, RECORD,
                           ZERO, candidates, csv_output, digest, direction, dot,
                           fresh, passage, require, select, signs)
from e7_load import interval
from e7_protection import recount

RULES = ('D','C','U','A')
# Pre-write sign, chosen direction ID, correctness, continuous credit, movement squared.
STEP = struct.Struct('<BBHHd')


def work(rule):
    return dict(proposals=sum(t+2 for t in range(16)),
                comparisons=sum(t*(t+1) for t in range(16)),
                needed_proposals=136 if rule=='A' else 16,
                needed_comparisons=1360 if rule=='A' else 0,
                prior_cues=120,commits=16,probes=136,reset_probes=40)


def gate(last,windows):
    a = last['A']
    return int(100*a['immediate']>=95*16*MAPS and
               a['sustained']>=last['D']['sustained']+MAPS and
               all(a['sustained']>last[r]['sustained'] for r in ('C','U')) and
               all(a['final']>=last[r]['final'] for r in RULES) and
               len(windows)==2 and all(w['qualifies'] for w in windows))


def geometry(cues,t):
    s = cues[t]
    q,_,_,_ = direction(cues[:t],s,True)
    c = q+1 if t else 0
    options = candidates(cues,t)
    vs = []
    for j,x in enumerate([ZERO,*cues[:t]]):
        a = dot(s,x)
        vs.append(tuple(4*u-a*w for u,w in zip(s,x)))
    return c,options,[d for d,_ in options],vs


def proposals(plan,prior,den,y):
    """Only current state predictions and current target are available here."""
    c,options,ds,vs = plan
    before = signs(prior[:-1])
    deficit = max(0,den-4*y*prior[-1])
    flips,rows = [],[]
    for z,gains in options:
        scores = [4*z*x+y*deficit*g for x,g in zip(prior,gains)]
        scores.append(4*z*prior[-1]+y*deficit*z)
        require(y*scores[-1]>=z*den,'margin')
        rows.append(scores)
        flips.append(before^signs(scores[:-1]))
    a = select(flips,ds,c)[0]
    require(a==min(range(len(options)),key=lambda j:(BITS[flips[j]],j!=c,j)),'selection')
    d,gains = options[c]
    factor = 4*d*Q
    delta = ROOTS[d]*(y*den-prior[-1])
    drow = [factor*x+delta*g for x,g in zip(prior,[*gains,d])]
    def margin(j):
        return j,4*ds[j],y*deficit,rows[j]
    return dict(D=(c,factor,delta,drow),C=margin(c),U=margin(0),A=margin(a))


def credit(old,kept,never_recovered,now,t):
    # Never-recovered errors either persisted or first appeared at this write.
    lost = old&~now
    recovered = now&~old&((1<<t)-1)
    first = kept&lost
    miss = (1<<t)&~now
    stuck = (never_recovered|first|miss)&~now
    return stuck,dict(first_loss=BITS[first],lost=BITS[lost],recovered=BITS[recovered],
                      wrong_risk=t-BITS[old],persistent=t-BITS[old]-BITS[recovered])


def simulate(cues,rule,history):
    plans = [geometry(cues,t) for t in range(16)]
    stats = Counter()
    totals = {k:Counter() for k in LOADS}
    trace,checkpoints = bytearray(),bytearray()
    finals = {}
    offset = 0

    def visit(t,m,den,code,old,alive,stuck,hits):
        nonlocal offset
        k = t+1
        w = MAPS>>k
        plan = plans[t]
        prior = [dot(m,x) for x in cues[:k]]
        require(signs(prior[:-1])^code==((1<<t)-1)^old,'pre-write state')
        for bit in (0,1):
            labels = code | (bit<<t)
            y = 2*bit-1
            choices = proposals(plan,prior,den,y)
            if rule=='D':
                header = HEADER.unpack_from(history,offset)
                offset += HEADER.size+2*k
                require(header[:3]==(k,labels,alive) and header[7]==choices['A'][0],'013 replay')
            j,factor,delta,row = choices[rule]
            v = plan[3][j]
            scale = factor*den
            state = tuple(factor*x+delta*u for x,u in zip(m,v))
            require(max(scale,max(map(abs,state)))<1<<2040,'bound')
            scores = [dot(state,x) for x in cues[:k]]
            require(scores==row and (not j or scores[j-1]==prior[j-1]*factor),'replay')
            correct,kept = passage(alive,labels,scores)
            new_stuck,events = credit(old,alive,stuck,correct,t)
            length = dot(v,v)*(delta/scale)**2
            hit = correct>>t
            acquired = hits+hit
            events.update(before=int((prior[-1]>=0)==bit),moves=int(delta!=0),squared=length)
            for field,n in events.items():
                stats[field] += w*n
            trace.extend(STEP.pack(int(prior[-1]>=0),j,correct,kept,length))
            if k in totals:
                checkpoints.extend(RECORD.pack(correct,kept))
                survivors = BITS[kept&((1<<(k-4))-1)]
                for field,n in dict(maps=1,immediate=acquired,sustained=BITS[kept],final=BITS[correct],
                        first_four=BITS[kept&15],perfect=int(kept==(1<<k)-1),reset=BITS[labels],
                        survivors=survivors,additions=BITS[kept]-survivors,
                        never_recovered=BITS[new_stuck]).items():
                    totals[k][field] += w*n
            if k==16:
                finals[labels] = (BITS[kept],BITS[correct])
            else:
                visit(k,state,scale,labels,correct,kept,new_stuck,acquired)
    visit(0,ZERO,1,0,0,0,0,0)
    last = totals[16]
    require(offset==len(history) and stats['before']==8*MAPS and
            stats['wrong_risk']==stats['persistent']+stats['recovered'] and
            last['sustained']==last['immediate']-stats['first_loss'] and
            last['final']==last['immediate']-stats['lost']+stats['recovered'] and
            (rule=='D' or last['immediate']==16*MAPS),'partitions')
    stats['mean_squared'] = stats.pop('squared')/(16*MAPS)
    return totals,stats,trace,checkpoints,finals


def batch(job):
    b,rev,cues,src,dst = job
    if rev:
        cues = cues[::-1]
    order = 'reverse' if rev else 'listed'
    meta = dict(book=b,order=order)
    name = f'{b}-{order}'
    hashes = {}
    pinned = json.loads((REPORTS/'e7-013-decision.json').read_text())['hashes']
    source = src/f'{name}.bin'
    require(digest(source)==pinned[source.name],'source')
    groups,windows,events,pairs = [],[],[],[]
    finals,last = {},{}
    for rule in RULES:
        arm = dict(**meta,rule=rule)
        totals,stats,trace,cp,final = simulate(cues,rule,source.read_bytes() if rule=='D' else b'')
        for ext,data in [('trace',trace),('bin',cp)]:
            path = dst/f'{name}-{rule}.{ext}'
            path.write_bytes(data)
            hashes[path.name] = digest(path)
        require(rule!='D' or hashes[path.name]==pinned[path.name],'009 baseline')
        checked = recount(cp,rev,totals)
        finals[rule] = {int(f'{m:016b}'[::-1],2) if rev else m:v for m,v in final.items()}
        require(all(finals[rule][i][0]==checked[i] for i in range(MAPS)),'physical pairing')
        last[rule] = totals[16]
        events.append(dict(**arm,**stats,**work(rule)))
        for k,row in totals.items():
            groups.append(dict(**arm,load=k,**row,mean_sustained=row['sustained']/MAPS,
                               mean_final=row['final']/MAPS))
            if k>8:
                windows.append(dict(**arm,load=k,**interval(row,totals[k-4])))
    for rule in RULES[:3]:
        for j,metric in enumerate(('sustained','final')):
            diff = [finals['A'][i][j]-finals[rule][i][j] for i in range(MAPS)]
            require(sum(diff)==last['A'][metric]-last[rule][metric],'contrast')
            pairs.append(dict(**meta,against=rule,metric=metric,better=sum(x>0 for x in diff),
                              tied=diff.count(0),worse=sum(x<0 for x in diff),gain=sum(diff)))
    decision = dict(**meta,qualifies=gate(last,[w for w in windows if w['rule']=='A']))
    return groups,windows,events,pairs,[decision],hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--source',type=Path,default=Path('runs/e7-013'))
    args = parser.parse_args()
    dst = args.destination
    dst.mkdir()
    jobs = [(b,r,x,args.source,dst) for b,x in enumerate(fresh(),1) for r in (False,True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(batch,jobs))
    for i,name in enumerate(('groups','intervals','events','pairs','decision')):
        csv_output(dst/(name+'.csv'),[row for result in results for row in result[i]])
    ledger = dict(histories=16*MAPS,writes=256*MAPS,advance=all(r[4][0]['qualifies'] for r in results),
                  hashes={k:v for result in results for k,v in result[5].items()})
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print('Advance',ledger['advance'])


if __name__=='__main__':
    main()
