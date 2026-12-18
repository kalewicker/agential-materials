"""Preflight on synthetic events, with no held-out panel inputs."""
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_neutral import sample, checked_mass, aggregate, contrast, require, Q
from e2b_schedules import pack

context = dict(seed=95,arm='B',task='O',schedule='fixed')
births = [(1,0,0,1,60),(2,0,0,2,60),(2,2,0,1,60),(2,3,0,3,61)]
births += [(2,i,0,4,60) for i in range(4,84)]
selected,ledger = sample(context,births)
require(len(selected)==64 and ledger['eligible']==80 and all(r['offspring']==4 for r in selected),
        'eligibility and repeated transitions')
require(sample(context,births[:4]+births[:3:-1])[0]==selected,'ordering')
require(len(sample(context,births[:5])[0])==1,'shortfall')
code = pack(32,[-7,7,0,0,0,0,0,0])
line = subprocess.check_output([sys.argv[1],'mass'],input=f'{code}\n',text=True)
require(sum(n for _,n in checked_mass(code,line))==4096,'mass')
try:
    checked_mass(code,line+' 1 2')
except ValueError:
    pass
else:
    raise AssertionError('accepted extra outcome')


def pair(seed,x,y):
    return contrast(dict(context,seed=seed,parent=1,offspring=2),{('B','O',1):x,('B','O',2):y})


zero,small,direct = (0,0),(0,3),(1,896)
rows = [pair(1,zero,small),pair(1,small,zero),pair(2,zero,direct)]
result,_ = aggregate('primary',rows,[1,2])
require(result['delta']==Q(448,4096) and result['delta_changed']==0 and
        result['decision']=='benefit' and result['opened']==2 and result['closed']==1,'contrast')
require(aggregate('primary',rows,[1,2,3])[0]['decision']=='withheld','empty block')
require(aggregate('both_fail',[pair(1,small,zero)],[1])[0]['decision']=='cost','cost')
require(aggregate('direct',[],[1])[0]['delta']=='','empty stratum')
