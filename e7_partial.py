"""E7-003. Fixed panel with integer state and independent overlap replay."""
import argparse
import json
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path

from e2b_audit import require
from e2b_generalization import csv_output, digest

UNIT = 4096
ZERO = (0,)*8
RULES = ('additive','partial','full')
GEOMETRIES = ('ring','dense')
MODELS = ('L0','L2')


def divide(value, divisor):
    result, remainder = divmod(value, divisor)
    require(not remainder, 'inexact state')
    return result


class Recurrent:
    def __init__(self, strength):
        self.state = ZERO
        self.strength = strength

    def read(self, x):
        return divide(sum(a*b for a,b in zip(x,self.state)),8)

    def write(self, x, y):
        drive = UNIT*y-divide(self.strength*self.read(x),2)
        self.state = tuple(old+drive*cue for old,cue in zip(self.state,x))
        require(all(-32768<=v<32768 for v in self.state), 'activation overflow')


class Plastic:
    def __init__(self, strength):
        self.w = [0]*8
        self.strength = strength

    def read(self, x):
        return divide(sum(x[i]*self.w[i] for i in range(8)),8)

    def write(self, x, y):
        residual = y*UNIT-divide(self.strength*self.read(x),2)
        for i in range(8):
            self.w[i] += residual*x[i]
            require(-32768<=self.w[i]<32768, 'weight overflow')


def cases():
    return product(range(2), permutations(range(1,5)), range(4), range(32),
                   range(2), range(2), range(3), range(2))


def simulate(key):
    dense, perm, position, mapping, reverse, load, b, model = key
    cues = [tuple(-1 if j==i or (not dense and j==(i+1)%5) else 1
                  for j in range(8)) for i in (0,*perm)]
    labels = [1 if mapping>>i&1 else -1 for i in range(5)]
    order = [1,2,3]
    order.insert(position,0)
    cls = (Recurrent,Plastic)[model]
    policy = cls(b)
    readings = []
    work = 0
    for tick,i in enumerate(order+[0,4],1):
        if tick==5 and reverse:
            labels[0] *= -1
        if tick==6 and not load:
            policy.write(ZERO,0)
        else:
            policy.write(cues[i],labels[i])
        work += 33
        if tick>=4:
            reset = cls(b)
            work += 8
            for j in range(4+int(tick==6)):
                readings.extend((labels[j],policy.read(cues[j]),reset.read(cues[j])))
                work += 32
    return [work,*readings]


def reference(key):
    # In prediction space only the pairwise inner products matter.
    dense, perm, position, mapping, reverse, load, b, _ = key
    roles = (0,*perm)
    y = [2*int(bit)-1 for bit in format(mapping,'05b')[::-1]]
    scores = [0]*5
    values = []
    for step in range(6):
        if step==4 and reverse:
            y[0] = -y[0]
        if step<5 or load:
            if step<4:
                i = 0 if step==position else step+int(step<position)
            else:
                i = 0 if step==4 else 4
            change = y[i]*4096 - (0,scores[i]//2,scores[i])[b]
            for j in range(5):
                if j==i:
                    scores[j] += change
                elif dense or abs(roles[i]-roles[j]) in (1,4):
                    scores[j] += change//2
        if step>=3:
            for j in range(5 if step==5 else 4):
                values.extend((y[j],scores[j],0))
    return [6*(15+2+16)+26*16+24,*values]


def classify(key, record):
    require(record==reference(key), 'prediction, target, reset or work mismatch')
    ok = [(score>=0)==(label==1) for label,score in zip(record[1::3],record[2::3])]
    before, after, final = ok[:4],ok[4:8],ok[8:12]
    if not key[5]:
        require(record[14:25:3]==record[26:37:3], 'blank drift')
    if key[6]==2:
        require(after[0], 'full overwrite failure')
    joint = all(before+after+final)
    return dict(n=1, four=all(before), five=all(after), six=all(final),
                corrected=after[0] and final[0], preserved=all(before[1:]+after[1:]+final[1:]),
                new_e=ok[12], joint=joint, joint_e=joint and ok[12],
                lost=all(before+after) and not all(final))


def generate(out):
    for key in cases():
        print(key[0],*key[1],*key[2:],*simulate(key),file=out)


def audit(src):
    totals = defaultdict(Counter)
    reset = defaultdict(Counter)
    charges = Counter()
    for key in cases():
        dense, perm, pos, mapping, rev, load, b, model = key
        row = list(map(int,src.readline().split()))
        require(row[:11]==[dense,*perm,pos,mapping,rev,load,b,model], 'missing or reordered record')
        record = row[11:]
        outcome = classify(key,record)
        if model:
            require(previous==record, 'implementation mismatch')
        previous = record
        group = dense, rev, load, b, model
        totals[group].update(outcome)
        for i,(target,z) in enumerate(zip(record[1::3],record[3::3])):
            reset[group][i] += (z>=0)==(target==1)
        charges[b,model] += record[0]
    require(not src.read() and len(totals)==48, 'panel coverage')
    groups = []
    for group,c in totals.items():
        dense, rev, load, b, model = group
        require(c['n']==3072 and list(reset[group].values())==[1536]*13, 'reset or coverage')
        require(load or c['new_e']==1536, 'unseen E')
        blank = totals[dense,rev,0,b,model]
        require(blank['joint']-c['joint']==c['lost'], 'prefix loss')
        groups.append(dict(geometry=GEOMETRIES[dense],reverse=rev,load=load,rule=RULES[b],
                           model=MODELS[model],**c))
    require(len(charges)==6 and set(charges.values())=={24576*638}, 'cost')
    return groups, dict(histories=147456, probes=147456*26, work=sum(charges.values()),
                        work_per_arm_rule=24576*638)


def decide(groups):
    result = []
    for geometry,model in product(GEOMETRIES,MODELS):
        selected = {r['rule']:r for r in groups if r['geometry']==geometry and
                    r['model']==model and r['load'] and r['reverse']}
        add,part,full = (selected[k] for k in RULES)
        row = dict(geometry=geometry,model=model,
                   vs_add=(part['joint']-add['joint'])/3072,
                   vs_full=(part['joint']-full['joint'])/3072)
        for name in ('corrected','preserved','new_e'):
            row[name] = (part[name]-full[name])/3072
        row['qualifies'] = int(min(row['vs_add'],row['vs_full'])>=.05 and
                               min(row['corrected'],row['preserved'],row['new_e'])>=-.05)
        result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    path = dst/'scores.txt'
    with path.open('x') as out:
        generate(out)
    with path.open() as src:
        groups, ledger = audit(src)
    decision = decide(groups)
    ledger.update(scores=digest(path),advance=all(r['qualifies'] for r in decision))
    csv_output(dst/'groups.csv',groups)
    csv_output(dst/'decision.csv',decision)
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger)


if __name__=='__main__':
    main()
