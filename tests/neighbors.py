"""Synthetic one-call probability and ranking checks."""
import io
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_neighbors import (distribution, evaluate, pack, require, summarize, verify_training)

solver = pack(255,[3,1,0,-3,0,0,0,0])
zero = pack(255,[0]*8)
edge = pack(0,[7,-7]+[0]*6)
mass = distribution(edge)
require(len(mass)==135 and mass[edge]==896,'reflection support')
require(mass[edge^(1<<32)]==16 and mass[edge+16**6]==336,'single edit')
require(mass[(edge-16**7)^(1<<39)]==6,'joint reflection')
require(len(distribution(zero))==153,'interior support')
row = dict(seed=95,arm='C',task='O',schedule='crossed')
for code in (edge,solver,zero):
    raw = subprocess.check_output([sys.argv[1]],input=f'95 1 4 1 {code}\n',text=True)
    mass,hits = verify_training(row,code,io.StringIO(raw))
    if code==edge:
        continue
    with TemporaryDirectory() as tmp:
        rates = evaluate([('C','O',c) for c in mass],sys.argv[2],Path(tmp))
        floors = {c:rates['C','O',c] for c in mass}
    stats,_ = summarize(code,mass,hits,floors,Counter({code:1}))
    require(stats['parent_pass']==stats['observed_robust']==int(code==solver),'controls')
    if code==solver:
        require(stats['unchanged_units']==896 and stats['equal_units']>=896,'no change')
    else:
        require(not stats['access'],'negative neighborhood')
for field in (1,2,3):
    first,other = raw.split('\n',1)
    fields = first.split()
    fields[field] = str(int(fields[field])+1)
    try:
        verify_training(row,code,io.StringIO(' '.join(fields)+'\n'+other))
    except ValueError:
        continue
    raise AssertionError('accepted corruption')
