"""Synthetic checks only. Do not read the development panel."""
import math
import sys
import tempfile
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e2b_precision as p
from e2b_audit import require


def reject(fn, arg):
    try:
        fn(arg)
    except ValueError:
        return
    raise AssertionError('accepted invalid evidence')


for vectors, ratio in [(list(product((-1,1), repeat=2)),0),
                       ([(-1,-1),(1,1)]*2,1), ([(1,-1),(-1,1)]*2,-1)]:
    m = p.moments(vectors)
    require(m['relative']==ratio and m['v']==4/3, 'task covariance')
    if ratio==-1:
        require(m['share'] is None, 'zero total variance')
    for k in p.PANELS:
        n, remainder = p.plan(k)
        require(n>=24 and n*(p.HISTORY+k*p.TASK)+remainder==p.CAP
                and 0<=remainder<p.HISTORY+k*p.TASK, 'complete blocks')
        w = p.widths(m['v'],m['c'],k)
        expected = 1.96*math.sqrt(m['v']*(1+2*ratio/k)/(n*k))
        require(math.isclose(w['independent'],expected), 'independent additions')
        shared = 1.96*math.sqrt(m['v']/n) if ratio==1 else expected
        require(math.isclose(w['shared'],shared), 'shared additions')
        if k>2:
            v, c = p.thresholds(m['v'],m['c'],k)
            for total in [2*(m['v']+m['c'])+(k-2)*v,
                          k*m['v']+2*m['c']+(k*(k-1)-2)*c]:
                require(math.isclose(1.96*math.sqrt(total/n)/k,.05), 'break-even value')
require(p.plan(2)==(192,0) and p.plan(16)[0]==24 and p.plan(17)[0]<24, 'panel range')
require(p.moments([(1,0)]*24)['relative'] is None, 'constant task')
require(p.interval([None]*10)==(None,None) and p.interval([None,*range(10000)])==(249,9749),
        'percentiles')
require(p.decision(.05,.04)=='fresh_task_check' and
        p.decision(.051,.05)=='require_low_covariance' and
        p.decision(.051,.051)=='pause' and p.decision(0,0)=='pause', 'decisions')
require(p.best({2:{'x':0},4:{'x':1},3:{'x':1}},'x')==(1,3), 'exclude baseline, break ties')

rows = [dict(seed=str(s), arm=a, stage='late', frozen='0', task=t, retained='1')
        for s,a,t in product(p.SEEDS,'BC','VP')]
require(len(p.paired(rows))==24, 'complete panel')
reject(p.paired, rows[1:])
reject(p.paired, rows+rows[:1])
reject(p.paired, [dict(rows[0],retained='2'),*rows[1:]])
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp)/'e2b-029-blocks.csv').write_text('changed')
    reject(p.inputs, Path(tmp))
