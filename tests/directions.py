"""E7-013 synthetic projections, selection and gates."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_directions import candidates, select, decision, metrics, require

x = (1,1,1,1,0,0,0,0)
y = (-1,-1,-1,0,1,0,0,0)
z = (1,1,1,0,0,1,0,0)
opts = candidates([x,y,z],2)
require(opts==[(16,[12,-12]),(7,[0,-3]),(7,[3,0])],'signed overlap')
require(select([0,3,1],[16,7,7],1)==(0,2),'equal length')
require(select([1,2,4],[16,7,7],2)==(2,2),'closest tie')
require(select([1,3,4],[16,7,7],1)==(0,2),'unprojected tie')
require(select([0],[16],0)==(0,0),'empty history')
r = metrics(10,5,3,12,0)
require(r['avoided']==r['added']==r['blocked']==r['extra']==1,'exchanges')
a = dict(C=8,A=6,O=4,U=7,errors_C=5,errors_A=5,errors_U=6)
require(decision([a]*4)=='longitudinal'
        and decision([a]*3+[dict(a,errors_A=6)])=='selector diagnosis'
        and decision([dict(a,O=7,A=7)]*4)=='reconsider directions','decision')
