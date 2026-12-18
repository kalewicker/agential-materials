"""Synthetic signs, enrollment and first-round fixtures only."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_portability import (BIT, N, Q, READOUTS, SEEDS, active, enroll, outcome, pack, require,
                             sign_stats, streams, summarize, variants)

binary = sys.argv[1]
fixture = subprocess.check_output([binary,'founder-fixture'],text=True)
original = subprocess.check_output([binary,'fixture'],text=True)
require(fixture==''.join(line for line in original.splitlines(True) if line.startswith('95 1 0 ')),
        'R0 drift')
require(len(enroll(io.StringIO(fixture),[95]))==1,'fixture replay')
try:
    enroll(io.StringIO(fixture+'bad'),[95])
except ValueError:
    pass
else:
    raise AssertionError('extra bytes accepted')
require(len({s for seed in SEEDS for s in streams(seed)})==96*N and min(streams(3501))>2303,
        'fresh streams')
base = pack(247,[3,1,0,-2,0,0,0,0])
solver = base|BIT
try:
    variants(solver)
except ValueError:
    pass
else:
    raise AssertionError('enrolled active founder')
pop = [(0,base,64)]*64
tree = [pop,pop.copy()]
tree[1][3] = (0,solver,128)
require(outcome(tree,{active(solver)},False,allow_first=True)['first_round']==1,'access')
try:
    outcome(tree,{active(solver)},False)
except ValueError:
    pass
else:
    raise AssertionError('accepted impossible first discovery')
require(sign_stats([1]*5+[0]*10)['supported']==1 and sign_stats([0]*4)['supported']==0,'signs')
require(sign_stats([-1,1,0])['p']=='0.75','exact tail')
panel = {3501:variants(base),3502:variants(base)}
units = {c:0 for c in panel[3501].values()}
rows = [dict(seed=k,stream=s,weight=w,readout=m,discovery=int(k==3501 and w==-3 and m=='ordinary'),
             winner_pass=0) for k in panel for s in streams(k) for w in panel[k] for m in READOUTS]
founders,groups = summarize(panel,units,rows)
require(groups[0]['delta']==Q(1,2) and groups[0]['tied']==1 and len(founders)==2,'retain ties')
