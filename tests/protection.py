"""Synthetic E7-007 preflight. No codebook generation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_protection import ZERO, direction, dot, independent, passage, recount, require, write

old = (1,1,1,1,0,0,0,0)
new = (1,1,1,0,1,0,0,0)
for sign in (1,-1):
    s = tuple(sign*x for x in new)
    for protect in (0,1):
        q,_,factor,v = direction([],old,protect)
        state,d = write(ZERO,1,1,0,factor,v)
        q,value,factor,v = direction([old],s,protect)
        require(q==0 and value==3*sign,'closest cue')
        m,D = write(state,d,-sign,dot(state,s),factor,v)
        require(dot(s,m)==-sign*D,'new answer')
        require(dot(old,m)==D if protect else dot(old,m)<0,'conflict')
        require(independent([old,s],protect)[1][1][1]==factor,'normalization')
require(direction([old,(1,1,1,0,0,1,0,0)],new,1)[0]==0,'earliest tie')
require(passage(0,3,[0,1])==(3,2),'zero and recovery')
for fn in (lambda:direction([old],old,1),lambda:recount(bytes([0,0,1,0]),0,{})):
    try:
        fn()
    except ValueError:
        continue
    raise AssertionError('bad evidence accepted')
