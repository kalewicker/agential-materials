"""Synthetic E2B-012 checks, without panel access."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_delayed import assign, endpoints, requests, summary, trace, require, FIELDS, active
from e2b_schedules import pack

a = pack(0,[0]*8)
b = a^(1<<32)
base = dict(seed=95,arm='B',task='X',schedule='fixed',parent=a,offspring=b,hits=64,
            parent_pass=0,offspring_pass=0,parent_units=0,offspring_units=0)
rows = [dict(base,sample_hash=str(i)) for i in range(6)]
rows[1]['parent_units'] = 3
pairs,counts = assign(rows[::-1])
require([r['sample_hash'] for r in pairs]==list('0234') and sum(counts.values())==5,'cap')
require(len(assign(rows[:3])[0])==2,'shortfall')
r = pairs[0]
def fixture():
    return subprocess.check_output([sys.argv[1]],input=requests([r]),text=True)
raw = fixture()
require(raw==fixture(),'determinism')
f = io.StringIO(raw)
for side in ('parent','offspring'):
    result = trace(f,r,side)
    require(not endpoints(result,set())['discovery'],'failure')
require(not f.read(),'budget')
lines = raw.splitlines()
require(len(lines)==1664,'records')
for i in range(64,128):
    left,right = [list(map(int,lines[j].split())) for j in (i,i+832)]
    require(left[5]==right[5] and left[6]^right[6]==a^b,'matched random choices')
lines[80] = lines[80]+' 0'
for bad in ('\n'.join(lines),raw[:100]):
    try:
        trace(io.StringIO(bad),r,'parent')
    except ValueError:
        continue
    raise AssertionError('accepted corruption')
try:
    endpoints(({active(a):1},a,64,1),{active(a)})
except ValueError:
    pass
else:
    raise AssertionError('accepted impossible discovery')
require(endpoints(({active(a):5},a,64,1),{active(a)})['by8']==1,'round 8')
def outcome(seed,p,o):
    return dict(seed=seed,**{s+'_'+k:v for s,v in [('parent',p),('offspring',o)] for k in FIELDS})
sample = [outcome(1,1,0),outcome(1,0,1),outcome(2,0,1)]
total,_ = summary('all',sample,[1,2])
require(total['delta_discovery']==.5 and total['decision']=='benefit','weighting')
require(summary('all',sample,[1,2,3])[0]['decision']=='withheld','empty block')
