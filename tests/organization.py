"""E7-005 geometry and synthetic preflight."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_organization import (CODES, codebook, neighbors, validate, run, classify,
                             Recurrent, Plastic, require, UNIT)

for name, expected in zip(CODES, (10,10,20,0)):
    rows, graph = codebook(name), neighbors(name)
    validate(rows,graph)
    require(sum(map(len,graph))==expected,'degree sum')

def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('accepted corruption')

reject(lambda:validate(codebook('ring'),neighbors('clustered')))
reject(lambda:classify([UNIT]*11+[0,0],[1]*13,0,2))
for cls in (Recurrent,Plastic):
    scores = run(cls,codebook('orthogonal'),[1,2,3,0,0,4],[1]*5,1,1,2)
    targets = [1]*4+[-1,1,1,1]*2+[1]
    require(scores==[UNIT*t for t in targets],'corrected probes')
    require(classify(scores,targets,1,2)['joint_e'],'full retention')
    scores[11] *= -1
    damaged = classify(scores,targets,1,2)
    require(damaged['lost'] and not damaged['joint_e'] and not damaged['kept_D'],'role loss')
