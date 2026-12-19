"""E7-009 synthetic tests without either new book."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_longitudinal import (work_per_history, exact_sign, ideal, certified, gate, MAPS, independent, direction,
                              dot, require, passage, recount, ROOTS, Q)

require(exact_sign([0]*8)==0 and exact_sign([2,-1])==1 and exact_sign([-3,0,0,0,1])==-1,'signs')
for d,v in ROOTS.items():
    require(v*v<=d*Q*Q<(v+1)**2,'sqrt')
old = (1,1,1,1,0,0,0,0)
for x in ((1,1,1,0,1,0,0,0),(-1,-1,-1,0,1,0,0,0),(0,0,0,0,1,1,1,1)):
    q,a,d,v = direction([old],x,True)
    require(dot(v,old)==0 and dot(v,v)==4*d and dot(v,x)==d,'norm')
    plan = independent([old,x],True)
    code = 1 if a>=0 else 3
    require(ideal(plan,code,2)==[1,-1 if a>=0 else 1],'opposing update')
    require(certified([0,1],1,plan,code)[1]==1,'near tie fallback')
require(passage(0,3,[0,1])==(3,2),'no credit on recovery')
threshold = (95*16*MAPS+99)//100
windows = [dict(qualifies=1)]*2
require(gate(threshold,MAPS,windows) and not gate(threshold-1,MAPS,windows)
        and not gate(threshold,MAPS-1,windows) and not gate(threshold,MAPS,windows[:1]),'gate')
try:
    recount(bytes([0,0,1,0]),False,{})
except ValueError:
    pass
else:
    raise AssertionError('corrupt checkpoint accepted')

require(work_per_history()==7388,'work ledger')
