"""Test the public CLI in separate processes and independently simulate the sparse network."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import subprocess
import sys

root = Path(__file__).resolve().parents[1]



def invoke(cmd, success=True):
    p = subprocess.run(cmd, capture_output=True)
    if (p.returncode == 0) != success or (not success and p.stdout):
        raise AssertionError(p)
    return p.stdout


def pcg(seed):
    mask = 2**64-1
    state = ((seed+109)*6364136223846793005 + 109) & mask
    while True:
        x = (((state >> 18)^state)>>27) & 0xffffffff
        shift = state >> 59
        yield ((x >> shift) | (x << (32-shift))) & 0xffffffff
        state = (state*6364136223846793005 + 109) & mask


def reference(row):
    cell = row['cell']
    n, degree = 4 << (cell//8), 2+2*((cell//4)%2)
    gain = .5*(1 << (cell%4))
    rng = pcg(row['seed'])
    def draw():
        return next(rng)/2**32
    nodes = []
    initial = []
    for i in range(n):
        bias = draw()-.5
        rate = .1/(.5+1.5*draw())
        initial.append(.2*draw()-.1)
        edges = []
        ids = list(range(n))
        for j in range(degree):
            size = n-j
            x = next(rng)
            while x < 2**32 % size:
                x = next(rng)
            k = j+x%size
            ids[j],ids[k] = ids[k],ids[j]
            edges.append((ids[j],gain/math.sqrt(degree)*(2*draw()-1)))
        nodes.append((bias,rate,edges))

    def accumulate(drive,edges,x):
        for j,w in edges:
            drive += w*x[j]
        return drive
    def step(x,c=0,u=0):
        return [v+rate*(math.tanh(accumulate(b+port,edges,x))-v)
                for v,(b,rate,edges),port in zip(x,nodes,[c,u]+[0.]*(n-2))]
    def probe(x,observed,c,u):
        if len(observed)!=9 or not all(math.isfinite(y) for y in observed):
            raise ValueError('invalid probe')
        for y in observed:
            if abs(x[-1]-y)>=1e-12:
                raise ValueError(f"reference mismatch at cell {cell}")
            x = step(x,c,u)
    extended = 'blocks' in row
    def verify(x, group, second):
        if len(group) != (4 if extended else 3):
            raise ValueError('invalid clone count')
        for trace,(c,u) in zip(group,[(.8,0),(second,0),(0,.8),(0,0)]):
            probe(x,trace,c,u)

    for t in range(264):
        if t==192:
            if extended:
                verify(initial,row['pre'],-.8)
            else:
                probe(initial,row['pre'],.8,0)
        initial = step(initial)
    cases = [(16,20),(0,20),(20,16),(16,99),(99,20),(99,99)]
    if extended:
        cases.append((0,99))
    if len(row['traces'])!=len(cases):
        raise ValueError('invalid history count')
    for i,(cs,us) in enumerate(cases):
        x = initial
        for t in range(880):
            k = t%60 if t<688 else -1
            x = step(x,.8*(cs<=k<cs+8),.8*(us<=k<us+8))
        verify(x,row['traces'][i],.4)
    if extended:
        order = list(range(12))
        rng = pcg(row['seed'] ^ 0x50404)
        for size in range(12,1,-1):
            v = next(rng)
            while v < 2**32 % size:
                v = next(rng)
            j = v%size
            order[size-1],order[j] = order[j],order[size-1]
        for block in range(2):
            for arm in range(3):
                for control in range(2):
                    x = initial
                    for t in range(688):
                        slot,offset = divmod(t,60)
                        index = order.index(slot)
                        outcome = (index<6) != bool(block)
                        positive = (outcome,not outcome,(index%6<3)!=bool(block))[arm]
                        c = (.8 if positive else -.8) if 16<=offset<24 else 0
                        u = .8 if not control and outcome and 20<=offset<28 else 0
                        x = step(x,c,u)
                    for _ in range(192):
                        x = step(x)
                    verify(x,row['blocks'][block][arm][control],-.8)
    return [list(j for j,w in e if w!=0) for _,_,e in nodes]


def reachable(graph, port):
    pending = [len(graph)-1]
    seen = set()
    while pending:
        i = pending.pop()
        if i == port:
            return True
        if i not in seen:
            seen.add(i)
            pending.extend(graph[i])
    return False


def audit_smoke(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if sorted(x['cell'] for x in rows)!=list(range(32)):
        raise ValueError('expected 32 distinct cells')
    both = 0
    for row in rows:
        graph = reference(row)
        flags = [reachable(graph,p) for p in (0,1)]
        both += all(flags)
        def score(i):
            t = row['traces'][i][0]
            return sum(x-t[0] for x in t[1:])/16
        if score(0)-score(1)>=.1:
            print('candidate',row['cell'],'CS/US access',flags,'paired minus CS only',score(0)-score(3))
    print('All 32 traces reproduced. Both ports reachable in',both,'networks.')


if __name__ == '__main__' and sys.argv[1]=='--audit':
    audit_smoke(Path(sys.argv[2]))
    sys.exit(0)

if __name__ == '__main__':
    binary = Path(sys.argv[1])
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        cfg = directory/'cfg.json'
        config = dict(protocol='e04a-p04-smoke-001',seed=42,cells=32,max_work=15000000)
        cfg.write_text(json.dumps(config))
        base = [sys.executable,root/'smoke.py','--config',cfg,'--binary',binary]
        full = directory/'full'
        partial = directory/'partial'
        invoke([*base,full])
        invoke([*base,partial,'--stop-after','11'])
        assert not (partial/'report.md').exists()
        checkpoint = partial/'checkpoint.json'
        original = checkpoint.read_bytes()
        corrupted = json.loads(original)
        corrupted['state']['rows'][0]['seed'] += 1
        checkpoint.write_text(json.dumps(corrupted))
        invoke([*base,partial,'--resume'],False)
        checkpoint.write_bytes(original)
        invoke([*base,partial,'--resume'])
        for name in ('checkpoint.json','report.md','trials.jsonl','manifest.json'):
            assert (full/name).read_bytes()==(partial/name).read_bytes()
        rows = [json.loads(line) for line in (full/'trials.jsonl').read_text().splitlines()]
        assert sorted(x['cell'] for x in rows)==list(range(32))
        assert sum(x['work'] for x in rows)==5696*32*77
        reference(next(x for x in rows if x['cell']==0))
        invoke([binary,'0','0',str(5696*18-1)],False)
        invoke([binary,'32','0','10000000'],False)
        cfg.write_text(json.dumps(dict(config,max_work=5696*32*77-1)))
        invoke([*base,directory/'short'],False)
        assert not (directory/'short/report.md').exists()
