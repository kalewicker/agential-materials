"""E7-005. Role-balanced comparison of engineered cue codes."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, permutations, product
from pathlib import Path

from e7_partial import (MODELS, RULES, UNIT, ZERO, Plastic, Recurrent, csv_output,
                        digest, divide, require)

ROOT = Path(__file__).resolve().parent
CODES = ('ring','clustered','dense','orthogonal')
N = 15360
PAIRS = ((0,1),(0,2),(0,3),(1,4),(2,5))


def codebook(name):
    rows = []
    for i in range(5):
        negatives = {'ring':(i,(i+1)%5), 'dense':(i,), 'clustered':PAIRS[i],
                     'orthogonal':tuple(j for j in range(8) if bin(i&j).count('1')%2)}[name]
        rows.append(tuple(-1 if j in negatives else 1 for j in range(8)))
    return rows


def neighbors(name):
    edges = {'ring':{(0,1),(1,2),(2,3),(3,4),(0,4)},
             'clustered':{(0,1),(0,2),(1,2),(0,3),(1,4)},
             'dense':set(combinations(range(5),2)), 'orthogonal':set()}[name]
    return tuple(tuple(j for j in range(5) if (min(i,j),max(i,j)) in edges) for i in range(5))


def validate(rows, graph):
    for i,x in enumerate(rows):
        for j,y in enumerate(rows):
            inner = sum(a*b for a,b in zip(x,y))
            require(inner==(8 if i==j else 4*int(j in graph[i])), 'cue geometry')


def run(cls, cues, order, labels, reverse, load, rule):
    policy = cls(rule)
    readings = []
    work = 0
    for tick,i in enumerate(order,1):
        if tick==6 and not load:
            policy.write(ZERO,0)
        else:
            policy.write(cues[i], -labels[i] if reverse and tick==5 else labels[i])
        work += 33
        if tick>=4:
            reset = cls(rule)
            work += 8
            for x in cues[:4+int(tick==6)]:
                readings.append(policy.read(x))
                require(reset.read(x)==0, 'reset memory')
                work += 32
    require(work==638, 'work mismatch')
    return readings


def replay(graph, perm, pos, mapping, reverse, load, rule):
    # Update predictions in physical row order using the declared graph only.
    values = [0]*5
    targets = [2*((mapping>>j)&1)-1 for j in range(5)]
    scores, answers = [], []
    for t in range(6):
        if t==4 and reverse:
            targets[0] *= -1
        if t<5 or load:
            role = (0 if t==pos else t+int(t<pos)) if t<4 else (0 if t==4 else 4)
            row = perm[role]
            write = 4096*targets[role]-divide(rule*values[row],2)
            values[row] += write
            for j in graph[row]:
                values[j] += divide(write,2)
        if t>=3:
            scores.extend(values[j] for j in perm[:4+int(t==5)])
            answers.extend(targets[:4+int(t==5)])
    return scores, answers


def classify(scores, answers, load, rule):
    correct = [(x>=0)==(y>0) for x,y in zip(scores,answers)]
    a,b,c = correct[:4],correct[4:8],correct[8:12]
    require(load or scores[4:8]==scores[8:12], 'blank drift')
    require(rule!=2 or b[0], 'full immediate correction')
    joint = all(a+b+c)
    row = dict(n=1,four=all(a),five=all(b),six=all(c),corrected=b[0] and c[0],
               preserved=all(a[1:]+b[1:]+c[1:]),new_e=correct[12],joint=joint,
               joint_e=joint and correct[12],lost=all(a+b) and not all(c),
               margin_units=scores[4]*answers[4],erased=b[0] and not c[0])
    for j in range(1,4):
        row['kept_'+'BCD'[j-1]] = a[j] and b[j] and c[j]
    return row


def batch(job):
    name, first = job
    rows,graph = codebook(name),neighbors(name)
    validate(rows,graph)
    counts = defaultdict(Counter)
    reset_hits = defaultdict(Counter)
    primary = {}
    for perm in permutations(range(5)):
        if perm[0]!=first:
            continue
        cues = [rows[j] for j in perm]
        for pos,mapping,rev,load,rule in product(range(4),range(32),range(2),range(2),range(3)):
            roles = [1,2,3]
            roles.insert(pos,0)
            labels = [1 if mapping&(1<<j) else -1 for j in range(5)]
            expected, answers = replay(graph,perm,pos,mapping,rev,load,rule)
            for cls in (Recurrent,Plastic):
                result = run(cls,cues,roles+[0,4],labels,rev,load,rule)
                require(result==expected,'prediction replay')
            group = rev,load,rule
            outcomes = classify(expected,answers,load,rule)
            counts[group].update(outcomes)
            for j,y in enumerate(answers):
                reset_hits[group][j] += y>0
            if rev and load and rule==2:
                primary[''.join(map(str,perm)),pos,mapping] = tuple(result)
    for k,c in counts.items():
        require(c['n']==N//5 and set(reset_hits[k].values())=={N//10}, 'reset or group')
        require(k[1] or c['new_e']==N//10, 'unexposed E')
        if name=='orthogonal' and k[2]==2:
            require(c['joint']==N//5 and (not k[1] or c['joint_e']==N//5), 'positive control')
    return name, len(graph[first]), dict(counts), primary


def decision(pairs, totals):
    # Independently threshold saved primary predictions against the original
    # label bits. Keys contain the whole exogenous schedule.
    paired = Counter()
    recount = defaultdict(Counter)
    for (perm,pos,mapping), scores in pairs.items():
        wins = []
        for name in CODES:
            hits = []
            for i,v in enumerate(scores[name]):
                role = i%4 if i<12 else 4
                target = bool(mapping & (1<<role)) ^ (role==0 and i>=4)
                hits.append((v>=0)==target)
            wins.append(all(hits))
            tally = recount[name]
            tally.update(joint_e=all(hits),corrected=hits[4] and hits[8],new_e=hits[12],
                         preserved=all(hits[i] for i in (1,2,3,5,6,7,9,10,11)))
            for i in (1,2,3):
                tally['kept_'+'BCD'[i-1]] += all(hits[i::4])
        paired[tuple(wins[:2])] += 1
    require(len(pairs)==N, 'primary denominator')
    for name,fields in recount.items():
        require(all(totals[name,1,1,2][k]==v for k,v in fields.items()),'primary recount')
    deltas = {k:recount['clustered'][k]-v for k,v in recount['ring'].items()}
    require(deltas['joint_e']==paired[False,True]-paired[True,False], 'paired difference')
    return dict(n=N,clustered_only=paired[False,True],ring_only=paired[True,False],
                both=paired[True,True],neither=paired[False,False],**deltas,
                advance=int(deltas['joint_e']>=768 and min(deltas.values())>=-768))


def report(dst, batches):
    totals,degree = defaultdict(Counter),defaultdict(Counter)
    pairs = defaultdict(dict)
    for name,d,counts,primary in batches:
        for key,c in counts.items():
            totals[(name,*key)].update(c)
        degree[name,d].update(counts[1,1,2])
        for k,v in primary.items():
            require(name not in pairs[k], 'duplicate primary')
            pairs[k][name] = v
    require(len(totals)==48 and all(c['n']==N for c in totals.values()),'coverage')
    with (ROOT/'reports/e7-003-groups.csv').open() as f:
        for r in csv.DictReader(f):
            c = totals[r['geometry'],int(r['reverse']),int(r['load']),RULES.index(r['rule'])]
            require(all(c[k]==5*int(r[k]) for k in list(r)[5:]),'003 reproduction')
    groups = []
    for (name,rev,load,b),c in sorted(totals.items()):
        require(c['lost']==totals[name,rev,0,b]['joint']-c['joint'],'joint losses')
        groups.append(dict(code=name,reverse=rev,load=load,rule=RULES[b],**c))
    raw = dst/'primary.csv'
    with raw.open('x',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['perm','position','mapping']+[f'{name}_{i}' for name in CODES for i in range(13)])
        for k,values in sorted(pairs.items()):
            writer.writerow([*k,*[v for name in CODES for v in values[name]]])
    saved = {}
    with raw.open() as f:
        for row in csv.DictReader(f):
            key = row['perm'],int(row['position']),int(row['mapping'])
            saved[key] = {name:tuple(int(row[f'{name}_{i}']) for i in range(13)) for name in CODES}
    require(saved==pairs, 'saved scores')
    result = decision(saved,totals)
    csv_output(dst/'decision.csv',[result])
    csv_output(dst/'groups.csv',groups)
    csv_output(dst/'degree.csv',[dict(code=name,neighbors=d,**c) for (name,d),c in sorted(degree.items())])
    histories = sum(c['n'] for c in totals.values())*len(MODELS)
    require(histories==1474560, 'history count')
    ledger = dict(histories=histories,probes=histories*26,work=histories*638,primary=digest(raw))
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(result,ledger)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    with ProcessPoolExecutor(max_workers=4) as pool:
        report(dst,pool.map(batch,product(CODES,range(5))))
