"""E7-002 synthetic checks only."""
import sys
from io import StringIO
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_interference import Plastic, Recurrent, audit, half, require, simulate

cues = [tuple(2*int(j==i) for j in range(4)) for i in range(4)]
for model,cls in enumerate((Recurrent,Plastic)):
    for rule in (0,1):
        # No write leaves the negative target unlearned.
        blocked = cls(rule)
        for cue in cues:
            blocked.observe(cue, 0)
        require(sum((blocked.read(x)>=0)==(y>0) for x,y in zip(cues,[-1,1,1,-1]))==2,
                'blocked writes must score chance')
        scores,work = simulate(model,rule,cues,[-1,1,1,-1],1,1,0)
        require(scores==[-1024,1024,-1024,1024,1024,-1024,1024*rule,1024,1024,-1024]
                and work==165,'overwrite or retention')
        scores,work = simulate(model,rule,cues,[-1,1,1,-1],0,0,2)
        require(scores==[0]*6 and work==157, 'reset')
for call in (lambda:half(3),lambda:audit(StringIO('0 0 1 2 3 0 0 0 0 0 0 133 999\n'))):
    try:
        call()
    except ValueError:
        continue
    raise AssertionError('accepted corruption')
