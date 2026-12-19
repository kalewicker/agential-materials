"""E7-002 fixed engineered panel and separate cue-space replay."""
import argparse
import json
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path

from e2b_audit import require
from e2b_generalization import csv_output, digest

SCALE = 1024
BLANK = (0,)*4
MODELS = ('L0', 'L2')
CONDITIONS = ('informative', 'inverted', 'reset')
GEOMETRIES = ('orthogonal', 'altered')


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def half(value):
    require(value%2==0, 'inexact state')
    return value//2


class Recurrent:
    def __init__(self, feedback):
        self.feedback = feedback
        self.state = BLANK

    def observe(self, cue, outcome):
        # Fixed self-connections with scalar feedback gated by the current cue.
        drive = outcome*SCALE - self.feedback*half(dot(self.state, cue))
        self.state = tuple(s+half(x*drive) for s,x in zip(self.state,cue))

    def read(self, cue):
        return half(dot(self.state, cue))


class Plastic:
    def __init__(self, feedback):
        self.feedback = feedback
        self.weights = [0]*4

    def observe(self, cue, outcome):
        residual = outcome*SCALE - self.feedback*self.read(cue)
        for j,x in enumerate(cue):
            self.weights[j] += half(residual*x)

    def read(self, cue):
        return half(dot(cue,self.weights))


def schedule():
    return product(range(2), permutations(range(4)), range(16), range(2), range(2),
                   range(2), range(2), range(3))


def simulate(model, feedback, cues, labels, loaded, reversal, condition):
    policy = (Recurrent,Plastic)[model](feedback)
    readings = []
    for t,i in enumerate((0,1,2,3,0),1):
        blank = i>=2 and not loaded
        sign = -1 if (t==5 and reversal) else 1
        policy.observe(BLANK if blank else cues[i],
                       0 if blank else labels[i]*sign*(-1 if condition==1 else 1))
        values = policy.weights if model else policy.state
        require(all(-32768<=s<32768 for s in values), 'state overflow')
        if t in (2,4,5):
            for x in cues[:4 if loaded and t>2 else 2]:
                probe = (Recurrent,Plastic)[model](feedback) if condition==2 else policy
                readings.append(probe.read(x))
    return readings, 85+len(readings)*(12 if condition==2 else 8)


def generate(dst):
    for key in schedule():
        geometry, order, mapping, load, reverse, model, feedback, condition = key
        cues = [tuple(-1 if (bin(i&j).count('1')%2 or geometry and i==j==0) else 1
                      for j in range(4)) for i in order]
        labels = [1 if mapping>>j&1 else -1 for j in range(4)]
        readings, work = simulate(model,feedback,cues,labels,load,reverse,condition)
        print(geometry,*order,*key[2:],work,*readings,file=dst)


def reference(key):
    # In cue space an update changes every probe by the cue inner product
    # times the scalar teaching signal. No simulated states or weights needed.
    geometry, order, mapping, load, reverse, _, feedback, condition = key
    scores = [0]*4
    answers = [2*((mapping//2**i)%2)-1 for i in range(4)]
    probes = {}
    for step,role in enumerate('ABCDA',1):
        i = 'ABCD'.index(role)
        if step==5 and reverse:
            answers[0] *= -1
        if load or i<2:
            signal = answers[i]*(-1024 if condition==1 else 1024)
            if feedback:
                signal -= scores[i]
            scores[i] += signal
            if geometry:
                for j in range(4):
                    if j!=i and 0 in (order[i],order[j]):
                        scores[j] -= signal//2
        if step in (2,4,5):
            for j in range(4 if step!=2 and load else 2):
                probes[step,j] = (0 if condition==2 else scores[j], answers[j])
    return probes


def audit(src):
    counts = defaultdict(Counter)
    endpoints = defaultdict(Counter)
    ledger = Counter()
    for key in schedule():
        geometry, order, mapping, load, reverse, model, feedback, condition = key
        row = list(map(int,src.readline().split()))
        require(row[:11]==[geometry,*order,*key[2:]], 'history identity')
        probes = reference(key)
        cost = 85+(10 if load else 6)*(12 if condition==2 else 8)
        require(row[11:]==[cost,*[v for v,_ in probes.values()]], 'score or cost mismatch')
        ledger.update(histories=1, probes=len(probes), work=cost, reset_writes=4*len(probes)*(condition==2))
        group = (GEOMETRIES[geometry],load,reverse,MODELS[model],('add','residual')[feedback])
        ok = {}
        for idx,(value,target) in probes.items():
            tick,j = idx
            passed = (value>=0)==(target==1)
            ok[idx] = passed
            counts[group+(CONDITIONS[condition],tick,'ABCD'[j])][passed] += 1
        if condition==0:
            endpoints[group].update(n=1, ab4=ok[4,0] and ok[4,1], a5=ok[5,0], b5=ok[5,1],
                                    ab5=ok[5,0] and ok[5,1], lost_b=ok[2,1] and not ok[5,1],
                                    all5=all(ok[5,j] for j in range(4)) if load else 0)
    require(not src.read(), 'extra histories')
    require(ledger['histories']==36864 and ledger['probes']==294912, 'census size')
    fields = ('geometry','load','reverse','model','rule')
    groups = []
    for key,c in counts.items():
        geom,load,rev,model,rule,condition,tick,query = key
        require(sum(c.values())==384, 'group size')
        if condition=='reset':
            require(c[True]==192, 'reset control')
        elif geom=='orthogonal':
            if rev and rule=='add' and tick==5 and query=='A':
                require(c[True]==192, 'additive control')
            else:
                require(c[condition=='informative']==384, 'orthogonal control')
        groups.append(dict(zip(fields+('condition','tick','query'),key), correct=c[True], total=384))
    results = []
    for key,r in endpoints.items():
        geom,load,rev,model,rule = key
        require(r['n']==384 and r==endpoints[geom,load,rev,'L2' if model=='L0' else 'L0',rule],
                'matched controllers')
        results.append(dict(zip(fields,key),**r))
        if not load:
            results[-1]['all5'] = None
    contrasts = []
    for geom,model,rule in product(GEOMETRIES,MODELS,('add','residual')):
        busy = endpoints[geom,1,1,model,rule]
        blank = endpoints[geom,0,1,model,rule]
        contrasts.append(dict(geometry=geom, model=model, rule=rule,
                              interference=(busy['ab4']-blank['ab4'])/384,
                              joint=busy['ab5']/384, all_four=busy['all5']/384,
                              residual_minus_add=(busy['ab5']-endpoints[geom,1,1,model,'add']['ab5'])/384
                              if rule=='residual' else None))
    return groups, results, contrasts, dict(ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    dst = parser.parse_args().destination
    dst.mkdir()
    raw = dst/'scores.txt'
    with raw.open('x') as out:
        generate(out)
    with raw.open() as src:
        groups, results, contrasts, ledger = audit(src)
    for name, rows in [('groups',groups), ('endpoints',results), ('contrasts',contrasts)]:
        csv_output(dst/(name+'.csv'),rows)
    ledger.update(scores=digest(raw))
    (dst/'manifest.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger)


if __name__=='__main__':
    main()
