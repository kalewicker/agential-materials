"""Synthetic E7-012 boundaries."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_segment import segment, priority, require

# Simultaneous opposite crossings give a third sign pattern only at equality.
require(segment([1,-1,1],[-1,1,4],4,1,5,3)==(0,3),'interior tie')
# Both previous scores reach zero exactly at the quarter-margin boundary.
require(segment([1,-1,0],[-3,3,-4],4,-1,1,3)==(2,2),'negative incoming')
require(segment([-1,0],[0,4],4,1,2,1)==(0,2),'endpoint tie')
require(segment([0,4],[0,4],4,1,3,1)==(0,1),'constant')
require(segment([1,-4],[-1,4],4,1,3,1)==(1,1),'forced')
a,b = dict(M=2,segment=1),dict(M=3,segment=1)
require(priority([a]*4)=='direction' and priority([b]*4)=='magnitude'
        and priority([a,b]*2)=='mixed','threshold')
