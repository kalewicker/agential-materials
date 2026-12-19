"""E7-011 synthetic decision and accounting checks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_correction import choose, transitions, gate, cost, MAPS, require

require(choose([0], [[-1,3],[0,1],[1,4]],1,4)==(0,1),'half saves tie')
require(choose([-1], [[0,0],[-1,-1],[0,-4]],-1,4)==(2,1),'negative margin')
require(choose([1], [[1,1],[1,2],[1,4]],1,4)==(0,0),'prefer D')
require(choose([], [[0],[0],[4]],1,4)==(2,2),'fallback')
require(transitions(3, 5, 15)==(2,8),'lost and entrenched')
require(cost()==23772,'work')
w = [dict(qualifies=1)]*2
h = (95*16*MAPS+99)//100
require(gate(h,MAPS,1,0,w) and not gate(h-1,MAPS,1,0,w)
        and not gate(h,MAPS-1,1,0,w) and not gate(h,MAPS,0,0,w)
        and not gate(h,MAPS,1,-1,w) and not gate(h,MAPS,1,0,w[:1]),'gate')
