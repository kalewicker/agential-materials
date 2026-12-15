"""Test the public CLI in separate processes and independently simulate cell 0."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
binary = Path(sys.argv[1])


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
    rng = pcg(row['seed'])
    def draw():
        return next(rng)/2**32
    nodes = []
    initial = []
    for i in range(4):
        bias = draw()-.5
        rate = .1/(.5+1.5*draw())
        initial.append(.2*draw()-.1)
        edges = []
        ids = list(range(4))
        for j in range(2):
            size = 4-j
            x = next(rng)
            while x < 2**32 % size:
                x = next(rng)
            k = j+x%size
            ids[j],ids[k] = ids[k],ids[j]
            edges.append((ids[j],.5/math.sqrt(2)*(2*draw()-1)))
        nodes.append((bias,rate,edges))

    def step(x,c=0,u=0):
        return [v+rate*(math.tanh(b+port+sum(w*x[j] for j,w in edges))-v)
                for v,(b,rate,edges),port in zip(x,nodes,(c,u,0,0))]
    def probe(x,observed,c,u):
        for y in observed:
            assert abs(x[-1]-y)<1e-12
            x = step(x,c,u)
    for t in range(264):
        if t==192:
            probe(initial,row['pre'],.8,0)
        initial = step(initial)
    for i,(cs,us) in enumerate([(16,20),(0,20),(20,16),(16,99),(99,20),(99,99)]):
        x = initial
        for t in range(880):
            k = t%60 if t<688 else -1
            x = step(x,.8*(cs<=k<cs+8),.8*(us<=k<us+8))
        for trace,(c,u) in zip(row['traces'][i],[(.8,0),(.4,0),(0,.8)]):
            probe(x,trace,c,u)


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
