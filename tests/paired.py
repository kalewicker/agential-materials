"""Regression checks and full cross-implementation audit of matched P04."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from replay import reference, reachable, invoke, root
sys.path.insert(0,str(root))
import smoke
import matched


def check(condition):
    if not condition:
        raise ValueError('P04 audit failed')


def verify(row):
    graph = reference(row)
    check(row['access']==[reachable(graph,i) for i in (0,1)])
    score = matched.evaluate(row)
    # Independently compute from post-test differences on individual ticks.
    def delta(group,j,k):
        return sum(group[j][t]-group[k][t] for t in range(1,9))/16
    curves = [delta(g,0,3) for g in row['traces']]
    check(abs(score['matched']-(curves[0]-curves[3]-curves[1]+curves[6]))<1e-12)
    for b,block in enumerate(row['blocks']):
        for i,(active,sham) in enumerate(block):
            for k,base in enumerate([row['pre'],sham]):
                d = delta(active,0,1)-delta(base,0,1)
                check(abs(d-score['differences'][2*b+k][i])<1e-12)
    return score


def audit(directory, old):
    raw = (directory/'trials.jsonl').read_bytes()
    previous = old.read_bytes()
    check(smoke.digest(previous)=='0e213a946cd0dd4f6f3a0e651b1dbeb8ace50b4f5f46b568bde14f3f6977bb2b')
    baseline = list(map(json.loads,previous.splitlines()))
    rows = list(map(json.loads,raw.splitlines()))
    cfg = json.loads((root/'configs/matched.json').read_bytes())
    manifest = json.loads((directory/'manifest.json').read_bytes())
    check(manifest['config']==cfg)
    saved = smoke.load(directory,manifest)
    check(len(rows)==len(baseline)==32 and rows==saved['rows'])
    check(saved['used']==sum(r['work'] for r in rows)==43425536)
    scores = []
    for prior,row,(cell,seed) in zip(baseline,rows,smoke.schedule(cfg)):
        smoke.audit(row,cell,seed,True)
        check((prior['cell'],prior['seed'])==(cell,seed))
        check(prior['pre']==row['pre'][0])
        check(prior['traces']==[h[:3] for h in row['traces'][:6]])
        scores.append(verify(row))
    check(smoke.encode(scores)==(directory/'scores.json').read_bytes())
    check(matched.report(scores,saved['used'],cfg['max_work'],smoke.digest(raw))==
          (directory/'report.md').read_bytes())
    print('Reconstructed all 32 networks, matched all original probes and reconciled the report.')


def test(binary, fixtures):
    learner, gain, flat = [matched.evaluate(json.loads(line))
                           for line in invoke([fixtures]).splitlines()]
    check(learner['joint'] and not gain['specific'] and not flat['specific'])
    check(gain['original']>.1)
    args = [binary,'11','12643680129344901958']
    cost = 17624*34
    row = json.loads(invoke([*args,str(cost),'--matched']))
    score = verify(row)
    check(score['original']>.11 and score['matched']==0 and score['timing']==score['original'])
    check(row['access']==[True,False] and not score['joint'])
    invoke([*args,str(cost-1),'--matched'],False)
    row['blocks'][0][0][0][0].pop()
    try:
        matched.evaluate(row)
    except ValueError:
        pass
    else:
        raise AssertionError('missing tick accepted')
    with TemporaryDirectory() as tmp:
        cfg = json.loads((root/'configs/matched.json').read_bytes())
        cfg['seed'] = 42
        full, split = Path(tmp)/'full', Path(tmp)/'split'
        smoke.run(full,binary,cfg)
        smoke.run(split,binary,cfg,stop=9)
        check(not (split/'scores.json').exists())
        smoke.run(split,binary,cfg,resume=True)
        for name in ['manifest.json','checkpoint.json','trials.jsonl','scores.json','report.md']:
            check((full/name).read_bytes()==(split/name).read_bytes())
        rows = list(map(json.loads,(full/'trials.jsonl').read_bytes().splitlines()))
        verify(next(r for r in rows if r['cell']==0))


if __name__=='__main__':
    if sys.argv[1]=='--audit':
        audit(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        test(Path(sys.argv[1]),Path(sys.argv[2]))
