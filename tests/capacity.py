"""Synthetic exact readout problems only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_capacity import chambers, verify, nearest, certify, check, dot

def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('accepted corruption')

for rows,expected in [
    ([(1,0),(0,1)],set(range(4))),
    ([(1,0),(1,0),(0,1)],{0,3,4,7}),
    ([(1,0),(0,1),(1,1)],{0,1,2,5,6,7}),
    ([(1,0),(-1,0)],{1,2}),
    ([(0,1),(0,2),(0,3)],{0,7})]:
    solutions = chambers(rows,2)
    verify(rows,solutions)
    check(set(solutions)==expected,'patterns')
    ds,ws = nearest(expected,len(rows))
    check(ds==[min(bin(m^w).count('1') for w in expected) for m in range(len(ds))],'optima')
    bad = dict(solutions)
    bad[min(expected)] = (0,0)
    reject(lambda:verify(rows,bad))
    ds[0] += 1
    reject(lambda:certify(expected,len(rows),ds,ws))

rows = [(1,-1),(0,1),(1,0)]
weak = (0,-1)
strict = tuple(8*a+b for a,b in zip(weak,(2,1)))
check(all((dot(r,weak)>=0)==(dot(r,strict)>0) for r in rows),'tie')
