"""E7-011 bounded correction. Run with a fresh destination directory."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from e7_longitudinal import Q, ROOTS, fresh, work_per_history
from e7_protection import (BITS, MAPS, ZERO, LOADS, RECORD, direction, dot, independent,
                           interval, passage, recount, csv_output, digest, require)

REPORTS = Path(__file__).resolve().parent/'reports'
RULES = ('D', 'M', 'R')


def cost():
    return work_per_history()+sum(160+4*t*24+6*t+3*26+12+9 for t in range(16))


def signs(scores):
    return sum(1<<i for i,v in enumerate(scores) if v>=0)


def choose(before, proposals, y, den):
    """Indices in preference order D, half D, P. No old targets."""
    old = signs(before)
    flips = [BITS[old ^ signs(row[:-1])] for row in proposals]
    eligible = [i for i,row in enumerate(proposals) if 4*y*row[-1]>=den]
    require(2 in eligible, 'P margin')
    return 0 if 0 in eligible else 2, min(eligible,key=flips.__getitem__)


def replay(pred, gain, t, y, denom):
    # Cue-space update, including unseen entries for verification only.
    d = gain[t]
    scale = 8*d*Q
    residual = y*denom-pred[t]
    rows = []
    best = t+1
    for i,coeff in enumerate((2*ROOTS[d], ROOTS[d], 8*Q)):
        row = [scale*x+residual*coeff*g for x,g in zip(pred,gain)]
        rows.append(row)
        if y*row[t] >= scale*denom//4:
            changes = sum((row[j]<0)!=(pred[j]<0) for j in range(t))
            if changes<best:
                best, winner = changes, i
    return rows, (2 if y*rows[0][t]*4<scale*denom else 0), winner


def transitions(old, new, mask):
    return (old & ~new, mask & ~old & ~new)


def simulate(cues, rule):
    plan = independent(cues,True)
    steps = []
    for t,s in enumerate(cues):
        q,_,d,v = direction(cues[:t],s,True)
        require(q==plan[t][0] and plan[t][1][t]==d, 'projection')
        steps.append((q,8*d*Q,v,(2*ROOTS[d],ROOTS[d],8*Q)))
    raw = bytearray()
    totals = {k:Counter() for k in LOADS}
    events = Counter()
    final = {}

    def visit(t,m,den,pred,code,alive,correct,hits):
        k = t+1
        reps = MAPS>>k
        q,factor,v,coeffs = steps[t]
        scale = den*factor
        before = [dot(m,x) for x in cues[:t]]
        prior = dot(m,cues[t])
        require(before==pred[:t] and prior==pred[t], 'prior replay')
        for bit in (0,1):
            y = 2*bit-1
            labels = code | bit<<t
            states, rows = [], []
            for c in coeffs:
                delta = c*(y*den-prior)
                state = tuple(factor*a+delta*b for a,b in zip(m,v))
                require(max(scale,max(map(abs,state)))<1<<2040, 'state bound')
                states.append(state)
                rows.append([dot(state,x) for x in cues[:k]])
            margin, winner = choose(before,rows,y,scale)
            ref, control, audit = replay(pred,plan[t][1],t,y,den)
            require(rows==[row[:k] for row in ref] and (margin,winner)==(control,audit)
                    and rows[2][t]==y*scale, 'proposal replay')
            require(not t or all(r[q]==factor*before[q] for r in rows), 'protected drift')
            i = {'D':0,'M':margin,'R':winner}[rule]
            now, kept = passage(alive,labels,rows[i])
            acquired = hits+(now>>t)
            mask = (1<<t)-1
            lost, stuck = transitions(correct,now,mask)
            alt = passage(alive,labels,rows[margin])[0]
            other_loss, other_stuck = transitions(correct,alt,mask)
            for name,n in dict(before=int((prior>=0)==bit), D=int(i==0), half=int(i==1),
                    P=int(i==2), correct_risk=BITS[correct], wrong_risk=t-BITS[correct],
                    lost=BITS[lost], stayed_wrong=BITS[stuck], first_loss=BITS[alive&lost],
                    avoided_losses=BITS[other_loss&~lost], added_losses=BITS[lost&~other_loss],
                    blocked_recoveries=BITS[stuck&~other_stuck],
                    added_recoveries=BITS[other_stuck&~stuck]).items():
                events[name] += reps*n
            if k in totals:
                raw.extend(RECORD.pack(now,kept))
                old = BITS[kept & ((1<<(k-4))-1)]
                for name,n in dict(maps=1,sustained=BITS[kept],final=BITS[now],
                        immediate=acquired,first_four=BITS[kept&15],perfect=int(kept==(1<<k)-1),
                        survivors=old,additions=BITS[kept]-old,reset=BITS[labels]).items():
                    totals[k][name] += reps*n
            if k==16:
                final[labels] = BITS[now],BITS[kept]
            else:
                visit(k,states[i],scale,ref[i],labels,kept,now,acquired)
    visit(0,ZERO,1,[0]*16,0,0,0,0)
    last = totals[16]
    require(events['before']==8*MAPS and sum(events[x] for x in ('D','half','P'))==16*MAPS
            and events['correct_risk']+events['wrong_risk']==120*MAPS
            and last['immediate']-events['first_loss']==last['sustained']
            and last['immediate']-events['lost']+events['wrong_risk']-events['stayed_wrong']==last['final']
            and (rule=='D' or last['immediate']==16*MAPS), 'partitions')
    return totals, events, raw, final


def gate(hits, gain_d, gain_m, final_gap, windows):
    return int(100*hits>=95*16*MAPS and gain_d>=MAPS and gain_m>0 and final_gap>=0
               and len(windows)==2 and all(w['qualifies'] for w in windows))


def batch(job):
    b,rev,cues,dst = job
    order = 'reverse' if rev else 'listed'
    meta = dict(book=b,order=order)
    packed = bytes.fromhex((REPORTS/f'e7-010-patterns{b}.hex').read_text())
    feasible = {m for m in range(MAPS) if (packed[m//8]>>(m%8))&1}
    require(len(feasible)==(27874 if b==1 else 24414),'subset')
    pinned = json.loads((REPORTS/'e7-009-manifest.json').read_text())['hashes']
    groups, windows, events, pairs = [], [], [], []
    scores, hashes, last = {}, {}, {}
    for rule in RULES:
        arm = dict(**meta,rule=rule)
        totals, stats, raw, final = simulate(cues[::-1] if rev else cues,rule)
        path = dst/f'{b}-{order}-{rule}.bin'
        with path.open('xb') as out:
            out.write(raw)
        hashes[path.name] = digest(path)
        require(rule!='D' or hashes[path.name]==pinned[path.name], 'D baseline')
        checked = recount(path.read_bytes(),rev,totals)
        scores[rule] = {int(f'{m:016b}'[::-1],2) if rev else m:v for m,v in final.items()}
        require(all(scores[rule][m][1]==checked[m] for m in range(MAPS)), 'physical maps')
        events.append(dict(**arm,**stats))
        last[rule] = totals[16]
        for k,row in totals.items():
            groups.append(dict(**arm,load=k,**row,mean_sustained=row['sustained']/MAPS,
                               mean_final=row['final']/MAPS))
            if k>8:
                windows.append(dict(**arm,load=k,**interval(row,totals[k-4])))
    for other in ('D','M'):
        for name,ids in [('all',range(MAPS)),('fit',feasible),('partial',set(range(MAPS))-feasible)]:
            for j,metric in enumerate(('final','sustained')):
                a = [scores['R'][m][j] for m in ids]
                c = [scores[other][m][j] for m in ids]
                diff = [x-y for x,y in zip(a,c)]
                if name=='all':
                    require(sum(a)==last['R'][metric] and sum(c)==last[other][metric], 'pairs')
                pairs.append(dict(**meta,against=other,subset=name,metric=metric,maps=len(ids),
                    R=sum(a),control=sum(c),better=sum(x>0 for x in diff),tied=diff.count(0),
                    worse=sum(x<0 for x in diff),mean_gain=sum(diff)/len(ids)))
    r = last['R']
    gd, gm = [r['sustained']-last[x]['sustained'] for x in ('D','M')]
    gap = r['final']-max(last[x]['final'] for x in ('D','M'))
    decision = dict(**meta,gain_D=gd/MAPS,gain_M=gm/MAPS,final_gap=gap/MAPS,
                    qualifies=gate(r['immediate'],gd,gm,gap,[w for w in windows if w['rule']=='R']))
    return groups,windows,events,pairs,[decision],hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    jobs = [(b,r,x,dst) for b,x in enumerate(fresh(),1) for r in (False,True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(batch,jobs))
    for i,name in enumerate(('groups','intervals','events','pairs','decision')):
        csv_output(dst/(name+'.csv'),[row for result in results for row in result[i]])
    ledger = dict(histories=12*MAPS,units_per_history=cost(),work=12*MAPS*cost(),
                  advance=all(result[4][0]['qualifies'] for result in results),
                  hashes={k:v for result in results for k,v in result[5].items()})
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print('Advance',ledger['advance'])


if __name__=='__main__':
    main()
