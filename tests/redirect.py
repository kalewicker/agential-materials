"""Synthetic E7-008 controls."""
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_redirect import (direction, dot, masks, radical, measure, summarize, require, reconcile)

for a,b,d,expected in [(1,-4,16,0),(-1,4,16,0),(1,-4,15,-1),(-2,5,7,-1),
                       (1,-2,7,1),(0,-1,12,-1),(0,0,16,0)]:
    require(radical(a,b,d)==expected,'radical sign')
q = (1,1,1,1,0,0,0,0)
for s in [(1,1,1,0,1,0,0,0),(-1,-1,-1,0,1,0,0,0),(0,0,0,0,1,1,1,1)]:
    _,a,d,v = direction([q],s,True)
    require(dot(v,v)==4*d and dot(v,q)==0 and dot(v,s)==d,'norm')
    wrong = masks([4,a],-4-a,[4*a,16],[0,d],d,1)
    require(not (wrong[1]&1 or wrong[2]&1),'protected cue')
    if not a:
        require(wrong==[0,0,0],'independent')
require(masks([0],0,[16],[16],16,0)==[1,1,1],'tie')
c = Counter()
measure(c,7,7,0,[3,4,6],8,1,False,2)
r = summarize(dict(book=0,order='fixture'),c)
require(r['direction_others']==0 and r['rescale_others']==2 and r['direction_total']==-2,'loss')
require(reconcile(r,r)['history']==0,'history')
c['P_total'] += 1
try:
    summarize({},c)
except ValueError:
    pass
else:
    raise AssertionError('corruption accepted')
