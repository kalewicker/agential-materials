"""E7-014 synthetic transitions and thresholds."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_adaptive import credit, gate, MAPS, require, proposals, geometry, work

x = (1,1,1,1,0,0,0,0)
y = (-1,-1,-1,0,1,0,0,0)
plan = geometry([x,y],1)
require(proposals(plan,[1,1],4,1)['A'][:3]==(1,28,0),'satisfied margin tie')
p = proposals(plan,[1,-1],4,1)
require(p['A'][0]==1 and p['C'][3]==[28,28] and p['U'][3][0]<0,'protect')
require(credit(1,1,0,0,1)[0]==3,'loss and miss')
require(credit(0,0,3,7,2)[0]==0 and credit(7,4,0,8,3)[0]==4,'recovery and relapse')
w = work('A')
require((w['proposals'],w['comparisons'],w['needed_proposals'])==(152,1360,136),'budget')
last = {r:dict(sustained=MAPS,final=2*MAPS,immediate=16*MAPS) for r in 'DCUA'}
last['A']['sustained'] = 2*MAPS
windows = [dict(qualifies=1)]*2
require(gate(last,windows) and not gate(last,windows[:1]),'window')
for r in 'DCU':
    last[r]['final'] += 1
    require(not gate(last,windows),'final floor')
    last[r]['final'] -= 1
last['D']['sustained'] += 1
require(not gate(last,windows),'D gain')
