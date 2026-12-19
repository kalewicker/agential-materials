"""E7-006. Reconstruct the prefix tree in prediction space and count sustained answers."""
import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path

from e2b_audit import require
from e2b_generalization import csv_output, digest

ROOT = Path(__file__).resolve().parent
UNIT = 2**48
MAPS = 65536
LOADS = (4,8,12,16)
ORDERS = ('blocked','interleaved')
RULES = ('additive','partial','full')
BITS = [bin(i).count('1') for i in range(MAPS)]


def stream(order):
    return list(range(16)) if not order else [j for i in range(8) for j in (i,i+8)]


def gram(i,j):
    # Four times the inner product. Flipping the first three coordinates
    # removes twice their old signed contributions across the two bases.
    if i//8==j//8:
        return 4*int(i==j)
    return 4*int(i%8==j%8) + 2*int(bool((i^j)&1)) + 2*int(bool((i^j)&2)) - 3


def passage(previous, target, scores):
    prediction = sum(1<<i for i,x in enumerate(scores) if x>=0)
    newest = 1<<(len(scores)-1)
    correct = (prediction^target)^((newest<<1)-1)
    return correct, (previous|newest)&correct


def validate_line(src, identity, prior, expected):
    row = list(map(int,src.readline().split()))
    require(row==[*identity,prior,*expected], 'prefix or score mismatch')


def tree(src, order, rule):
    ids = stream(order)
    matrix = [[gram(i,j) for j in ids] for i in ids]
    totals = {k:Counter() for k in LOADS}
    final = {}
    prior_hits = [0]*16

    def visit(values, depth, prefix, kept, immediate, old):
        k = depth+1
        repeats = 1<<(16-k)
        before = values[depth]
        for bit in (0,1):
            label = 2*bit-1
            code = prefix+(bit<<depth)
            # The full 16-dimensional vector includes predictions for unseen cues.
            twice = 2*UNIT*label-rule*before
            require(twice%8==0, 'projection precision')
            delta = twice//8
            updated = [v+delta*g for v,g in zip(values,matrix[depth])]
            probes = updated[:k]
            validate_line(src,(order,rule,k,code),before,probes)
            prior_hits[depth] += repeats*int((before>=0)==bit)
            correct, sustained = passage(kept,code,probes)
            hits = immediate+int((probes[-1]>=0)==bit)
            require(rule!=2 or probes[-1]==label*UNIT, 'full correction')
            require(order or k>8 or BITS[sustained]==k, 'blocked orthogonal prefix')
            prior = old
            if k in LOADS:
                row = totals[k]
                boundary = (1<<(k-4))-1
                require(sustained&boundary == sustained&old, 'recovered answer recounted')
                for name,number in (
                    ('maps',1), ('immediate',hits), ('sustained',BITS[sustained]),
                    ('final',BITS[correct]), ('perfect',int(BITS[sustained]==k)),
                    ('first_four',BITS[sustained&15]), ('survivors',BITS[sustained&old]),
                    ('additions',BITS[sustained>> (k-4)]), ('reset',BITS[code])):
                    row[name] += repeats*number
                prior = sustained
            if k==16:
                # Return to physical cue IDs before matching the two orders.
                physical = sum(1<<i for j,i in enumerate(ids) if code>>j&1)
                require(physical not in final, 'duplicate physical map')
                final[physical] = BITS[sustained]
            else:
                visit(updated,k,code,sustained,hits,prior)

    visit([0]*16,0,0,0,0,0)
    require(prior_hits==[MAPS//2]*16 and len(final)==MAPS, 'pre-write information or coverage')
    return totals,final


def interval(row,prev):
    old = prev['sustained']
    kept = row['survivors']
    gain = row['sustained']-old
    require(kept<=old and row['sustained']==kept+row['additions'], 'interval partition')
    return dict(old=old, lost=old-kept, gain=gain, mean_gain=gain/MAPS,
                retention=kept/old if old else None,
                qualifies=int(old>0 and gain>=MAPS and 10*kept>=9*old))


def audit(src):
    groups, intervals, comparisons = [], [], []
    blocked = {}
    for o,order in enumerate(ORDERS):
        for b,rule in enumerate(RULES):
            totals,final = tree(src,o,b)
            for k,r in totals.items():
                require(r['maps']==MAPS and r['reset']==k*MAPS//2, 'reset or coverage')
                require(r['sustained']==r['survivors']+r['additions'] and
                        r['sustained']<=min(r['immediate'],r['final']), 'count mismatch')
                meta = dict(order=order,rule=rule,load=k)
                groups.append(dict(**meta,**r,mean_sustained=r['sustained']/MAPS,
                                   sustained_rate=r['sustained']/(k*MAPS),
                                   mean_final=r['final']/MAPS, immediate_rate=r['immediate']/(k*MAPS)))
                if k in (12,16):
                    intervals.append(dict(**meta,**interval(r,totals[k-4])))
            if not o:
                blocked[b] = final
            else:
                diff = [final[i]-blocked[b][i] for i in range(MAPS)]
                comparisons.append(dict(rule=rule,interleaved_better=sum(v>0 for v in diff),
                                        blocked_better=sum(v<0 for v in diff),tied=diff.count(0),
                                        mean_difference=sum(diff)/MAPS))
    require(not src.read(), 'trailing records')
    primary = [row for row in intervals if row['rule']=='full']
    require(len(primary)==4,'missing primary')
    return groups, intervals, comparisons, all(r['qualifies'] for r in primary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    raw = dst/'predictions.txt'
    binary = ROOT/'build/am_load'
    with raw.open('x') as out:
        subprocess.run([binary,'panel'],stdout=out,check=True)
    with raw.open() as src:
        groups,intervals,orders,advance = audit(src)
    histories = MAPS*2*2*3
    reads = sum(range(1,17))+sum(LOADS)
    ledger = dict(histories=histories, prefix_records=6*(2*MAPS-2),
                  reads=reads*histories,work=histories*(33*16+16*reads+8*4),
                  binary=digest(binary),predictions=digest(raw),advance=advance)
    for name,rows in [('groups',groups),('intervals',intervals),('orders',orders)]:
        csv_output(dst/(name+'.csv'),rows)
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger)


if __name__=='__main__':
    main()
