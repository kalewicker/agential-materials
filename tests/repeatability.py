"""Synthetic enrollment, matched stream and inference checks only."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_repeatability import N, Q, match, starts, tail, holm, summarize, require
from e2b_delayed import trace, requests
from e2b_schedules import pack

base = dict(seed=95,arm='B',task='X',schedule='fixed',parent=pack(0,[0]*8),
            offspring=pack(1,[0]*8),hits=64,parent_discovery=0,offspring_discovery=0,
            original_stream=180,branch=10)
case = dict(base,sample_hash='a',parent_discovery=1)
control = dict(base,sample_hash='d')
require(list(match([case,dict(base,sample_hash='b',parent=2),
                    dict(base,sample_hash='c',hits=63),control]))==[(case,control)],'exact match')
panel = [dict(base,case=i,role=r) for i in range(1,7) for r in ('case','control')]
runs = starts(panel)
require(runs[0]['stream']==runs[N]['stream']==1024 and runs[-1]['stream']==1791,'fresh keys')
def fixture():
    return subprocess.check_output([sys.argv[1],'fresh'],input=requests([runs[0]],fresh=True),text=True)
raw = fixture()
require(raw==fixture(),'determinism')
f = io.StringIO(raw)
for side in ('parent','offspring'):
    trace(f,runs[0],side)
require(not f.read(),'budget')
lines = raw.splitlines()
for i in range(64,128):
    left,right = [list(map(int,lines[j].split())) for j in (i,i+832)]
    require(left[5]==right[5] and left[6]^right[6]==base['parent']^base['offspring'],'matched draws')
try:
    trace(io.StringIO(raw[:100]),runs[0],'parent')
except ValueError:
    pass
else:
    raise AssertionError('accepted truncated stream')
require(tail(0,0)==1 and tail(3,1)==Q(5,16) and tail(8,0)==Q(1,256),'exact tail')
require(holm({1:Q(1,100),2:Q(1,100),3:Q(9,10)})=={1:Q(3,100),2:Q(3,100),3:Q(9,10)},'Holm')
require(holm({1:Q(3,4),2:Q(4,5)})=={1:1,2:1},'Holm cap')
rows = [dict(stream=i,parent_discovery=int(i<8),offspring_discovery=0,
             parent_winner_pass=0,offspring_winner_pass=0,parent_diversity=1,offspring_diversity=1)
        for i in range(N)]
for sign,p in ((-1,Q(1,256)),(1,1)):
    require(summarize(dict(role='case',predicted=sign),rows)['p']==p,'direction')

from tempfile import TemporaryDirectory
from e2b_repeatability import write_results
with TemporaryDirectory() as tmp:
    path = Path(tmp)/'tiny.csv'
    write_results(path,[dict(role='case',p=tail(96,2),adjusted=6*tail(96,2))])
    require(all(float(x)>0 for x in path.read_text().splitlines()[1].split(',')[1:]),
            'small tails preserved')
