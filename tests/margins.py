"""Synthetic E7-004 controls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_margins import UNIT, loss, observation, require, terms

require(loss(0,-1,False) and not loss(0,1,False) and not loss(0,-1,True),'tie')
require(loss(-1,1,True) and not loss(1,-1,False),'strict')
require(terms(8,6,3,2)==dict(margin=4.5,shift=1.5,interaction=1),'swaps')
for y in (-1,1):
    for overlap in (0,1):
        for b in (1,2):
            blank = [0]*39
            blank[12:14] = y, y*UNIT
            blank[25] = y*UNIT
            blank[36:38] = -y,y*UNIT
            loaded = blank.copy()
            write = -y*(UNIT+b*UNIT//2)
            loaded[37] += write
            loaded[25] += overlap*write//2
            o = observation(blank,loaded,b,overlap)
            require(o.margin==UNIT and o.shift==-overlap*abs(write)//2,'projection')
            for idx in (12,25,37):
                bad = loaded.copy()
                bad[idx] += 1
                try:
                    observation(blank,bad,b,overlap)
                except ValueError:
                    continue
                raise AssertionError('corrupt pairing accepted')
