"""Synthetic load checks."""
import sys
from io import StringIO
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_load import gram, interval, passage, validate_line, MAPS, require, stream

require(set(stream(1))==set(stream(0)) and stream(1)[:4]==[0,8,1,9], 'orders')
require(gram(0,8)==1 and gram(0,12)==-3 and gram(4,4)==4 and gram(1,2)==0, 'overlap')
_,p = passage(0,1,[0])
require(p==1 and passage(0,0,[0])==(0,0),'tie')
_,p = passage(p,1,[-1,-1])
require(p==2 and passage(p,5,[1,-1,1])==(7,6),'recovery excluded')
for kept,added,passed in [(9*MAPS,2*MAPS,1),(9*MAPS-1,3*MAPS,0),(10*MAPS,MAPS-1,0)]:
    result = interval(dict(survivors=kept,additions=added,sustained=kept+added),dict(sustained=10*MAPS))
    require(result['qualifies']==passed,'interval boundary')
try:
    validate_line(StringIO('0 1 2 3 4 5 6\n'),(0,1,2,3),4,[5,7])
except ValueError:
    pass
else:
    raise AssertionError('accepted corrupt score')

for i in range(16):
    for j in range(16):
        def vector(row):
            return [(-1)**(bin(col&row).count('1')+int(row>=8 and col<3)) for col in range(8)]
        require(2*gram(i,j)==sum(x*y for x,y in zip(vector(i),vector(j))), 'all inner products')
