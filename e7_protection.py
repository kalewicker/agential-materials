"""E7-007. Full correction against protection of the closest prior cue."""
import argparse
import json
import random
import struct
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from e7_load import BITS, LOADS, MAPS, csv_output, digest, interval, passage, require

ZERO = (0,)*8
RULES = ('full','protected')
RECORD = struct.Struct('<HH')


def books():
    pool = [x for x in product((-1,0,1),repeat=8)
            if sum(map(abs,x))==4 and next(v for v in x if v)==1]
    require(len(pool)==560, 'cue pool')
    random.Random(7007).shuffle(pool)
    return pool[:16],pool[16:32]


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def direction(history, s, protect):
    best, selected = 0, None
    for i,cue in enumerate(history):
        value = dot(cue,s)
        if selected is None or abs(value)>abs(best):
            best,selected = value,i
    require(abs(best)<4, 'collinear')
    q = ZERO if selected is None else history[selected]
    a = best*protect
    return selected,best,16-a*a,tuple(4*v-a*w for v,w in zip(s,q))


def write(memory, denom, y, prior, factor, vector):
    residual = denom*y-prior
    updated = tuple(factor*m+residual*v for m,v in zip(memory,vector))
    # A conservative bound on inputs to the next dot, scaling and residual.
    require(max(denom*factor,max(map(abs,updated)))<2**115, 'arithmetic bound')
    return updated,denom*factor


def independent(cues,protect):
    # Predictions are reconstructed by updating the entire Gram column.
    gram = [[sum(cue[k]*other[k] for k in range(8)) for other in cues] for cue in cues]
    plan = []
    for t,row in enumerate(gram):
        q = min(range(t),key=lambda i:(-abs(row[i]),i)) if t else None
        a = row[q] if protect and t else 0
        gain = [4*v-(a*gram[q][j] if t else 0) for j,v in enumerate(row)]
        require(gain[t]==16-a*a and (not t or not protect or gain[q]==0), 'projection')
        plan.append((q,gain))
    return plan


def run_arm(cues, protect):
    oracle = independent(cues,protect)
    totals = {k:Counter() for k in LOADS}
    risk = Counter()
    prior_hits = [0]*16
    raw = bytearray()
    steps = {}

    def visit(memory,denom,ref,t,prefix,kept):
        s = cues[t]
        q,best,d,vector = direction(cues[:t],s,protect)
        selected,gain = oracle[t]
        before = dot(memory,s)
        require(q==selected and d==gain[t] and before==ref[t], 'selection or prior')
        if t not in steps:
            steps[t] = (q,best)
        k = t+1
        repeats = 1<<(16-k)
        for bit in (0,1):
            y = 2*bit-1
            code = prefix|(bit<<t)
            prior_hits[t] += repeats*int((before>=0)==bit)
            state,scale = write(memory,denom,y,before,d,vector)
            scores = [dot(state,x) for x in cues[:k]]
            expected = [gain[t]*v + g*(y*denom-ref[t]) for v,g in zip(ref,gain)]
            require(scores==expected[:k] and scores[t]==y*scale, 'score replay')
            if t and protect:
                require(scores[q]==ref[q]*d,'protected prediction changed')
            correct,sustained = passage(kept,code,scores)
            require(sustained>>t==1,'immediate score')
            if t:
                target = 1<<q
                lost = kept & ~correct
                risk['selected_at_risk'] += repeats*int(bool(kept&target))
                risk['others_at_risk'] += repeats*BITS[kept&~target]
                risk['selected_lost'] += repeats*int(bool(lost&target))
                risk['others_lost'] += repeats*BITS[lost&~target]
            if k in LOADS:
                raw.extend(RECORD.pack(correct,sustained))
                r = totals[k]
                for field,value in dict(maps=1, sustained=BITS[sustained],final=BITS[correct],
                        first_four=BITS[sustained&15], perfect=int(BITS[sustained]==k),
                        survivors=BITS[sustained&((1<<(k-4))-1)],
                        additions=BITS[sustained>>(k-4)],reset=BITS[code]).items():
                    r[field] += repeats*value
            if k<16:
                visit(state,scale,expected,k,code,sustained)
    visit(ZERO,1,[0]*16,0,0,0)
    require(prior_hits==[MAPS//2]*16,'future information')
    require(not protect or not risk['selected_lost'],'protected loss')
    require(risk['selected_lost']+risk['others_lost']==16*MAPS-totals[16]['sustained'],
            'erasure ledger')
    return totals,risk,raw,steps


def recount(raw,reverse,totals):
    """Read checkpoint records in depth-first order, returning physical map scores."""
    records = RECORD.iter_unpack(raw)
    final = {}
    check = {k:Counter() for k in LOADS}
    for index in range(MAPS):
        for k in LOADS:
            if index%(1<<(16-k)):
                continue
            correct,kept = next(records)
            require(kept&correct==kept and correct<1<<k, 'invalid mask')
            w = 1<<(16-k)
            old = BITS[kept%(1<<(k-4))]
            check[k].update(sustained=w*BITS[kept],final=w*BITS[correct],
                            survivors=w*old,additions=w*(BITS[kept]-old),
                            first_four=w*BITS[kept%16],perfect=w*int(kept==2**k-1))
            if k==16:
                physical = index if reverse else int(f'{index:016b}'[::-1],2)
                final[physical] = BITS[kept]
    require(len(final)==MAPS and next(records,None) is None,'map coverage')
    for k,c in totals.items():
        require(c['maps']==MAPS and c['reset']==k*MAPS//2 and
                all(c[name]==v for name,v in check[k].items()),'checkpoint recount')
    return final


def batch(job):
    book,reverse,cues,dst = job
    meta = dict(book=book,order='reverse' if reverse else 'listed')
    if reverse:
        cues = cues[::-1]
    groups, intervals, losses, scores, hashes = [],[],[],[],{}
    for b,rule in enumerate(RULES):
        arm = dict(**meta,rule=rule)
        totals,risk,raw,steps = run_arm(cues,b)
        path = dst/f"{book}-{meta['order']}-{rule}.bin"
        with path.open('xb') as f:
            f.write(raw)
        scores.append(recount(path.read_bytes(),reverse,totals))
        hashes[path.name] = digest(path)
        losses.append(dict(**arm,**risk))
        for k,r in totals.items():
            groups.append(dict(**arm,load=k,**r,mean_sustained=r['sustained']/MAPS,
                               mean_final=r['final']/MAPS))
            if k>8:
                prev = totals[k-4]
                changes = interval(r,prev)
                require(changes['qualifies']==int(r['sustained']>=prev['sustained']+MAPS
                        and prev['sustained']>0 and changes['lost']*10<=prev['sustained']),
                        'interval decision')
                intervals.append(dict(**arm,load=k,**changes))
    diff = [scores[1][i]-scores[0][i] for i in range(MAPS)]
    require(sum(diff)==groups[-1]['sustained']-groups[3]['sustained'],'paired difference')
    passes = sum(diff)>=MAPS and all(r['qualifies'] for r in intervals if r['rule']=='protected')
    decision = dict(**meta,better=sum(x>0 for x in diff),worse=sum(x<0 for x in diff),
                    tied=diff.count(0),mean_delta=sum(diff)/MAPS,qualifies=int(passes))
    selections = [dict(**meta,tick=t+1,selected_tick=q+1 if t else 0,overlap=v/4)
                  for t,(q,v) in steps.items()]
    return groups,intervals,losses,[decision],selections,hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    panel = books()
    csv_output(dst/'cues.csv',[dict(book=b,id=i,**{f'x{j}':v for j,v in enumerate(x)})
                for b,cues in enumerate(panel,1) for i,x in enumerate(cues)])
    jobs = [(b,r,cues,dst) for b,cues in enumerate(panel,1) for r in (0,1)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(batch,jobs))
    for i,name in enumerate(('groups','intervals','losses','decision','selection')):
        csv_output(dst/(name+'.csv'),[row for result in results for row in result[i]])
    per = sum(8+25*t+8+71+16*(t+1) for t in range(16))+sum(16*k+9 for k in LOADS)
    require(per==16*87+120*25+176*16+36,'prices')
    ledger = dict(histories=8*MAPS,units_per_history=per,work=8*MAPS*per,
                  advance=all(result[3][0]['qualifies'] for result in results),
                  hashes={k:v for result in results for k,v in result[5].items()})
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger)


if __name__=='__main__':
    main()
