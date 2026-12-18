"""Synthetic frozen proposal checks without experimental data."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_rescore import (BIT, GRID, LOCUS, PASS, Q, active, checked, components,
                         evaluate, overwrite, require, rescore)
from e2b_schedules import pack

solver = pack(255,[3,1,0,-3,0,0,0,0])
off = solver & ~BIT
for c in (solver,off):
    for w in GRID:
        require(not ((overwrite(c,w)^c)&~LOCUS),'other bits changed')
        if c==off:
            require(active(overwrite(c,w))==active(c),'disabled drift')
with TemporaryDirectory() as tmp:
    dst = Path(tmp)
    rates = evaluate(sorted({('C','X',active(overwrite(c,w))) for c in (solver,off)
                             for w in GRID}),sys.argv[1],dst)
    good = {c for (_,_,c),rate in rates.items() if rate>=PASS}
    def lookup(c):
        return [w for w in GRID if overwrite(c,w) in good]
    r = rescore([off]*62+[solver,solver],off,good,lookup)
    require(r[-3]['passing']==2 and r[-3]['first_round']==2 and r[-3]['first_index']==2
            and not r[-3]['winner_pass'] and r[-3]==r['inherited'],'positive, mask and copies')
    require(not r[0]['discovery'] and not r[7]['discovery'],'negative')
    try:
        checked(dst/'counts.txt','wrong')
    except ValueError:
        pass
    else:
        raise AssertionError('accepted hash mismatch')
v = components({(-3,-3):Q(1),(-3,-1):Q(1,4),(-1,-3):Q(1,2),(-1,-1):Q(0),
                (-3,'inherited'):Q(3,4),(-1,'inherited'):Q(0)})
require(v['scoring']==Q(5,8) and v['history']==Q(3,8) and v['interaction']==Q(1,4)
        and v['residual']==-Q(1,4),'contrasts')
