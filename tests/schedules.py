"""E2B-005 fixture block only."""
from collections import Counter
import io
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_schedules import audit, bank, endpoints, require, summary

for task in 'XO':
    fixed,crossed = [Counter({}) for _ in range(2)]
    for mode,counter in enumerate((fixed,crossed)):
        for (d,w,s),inputs in bank(95,task,mode).items():
            counter[d,w] += len(inputs)
        require(sum(counter.values())==128,'episode budget')
    for axis in (0,1):
        require(Counter(k[axis] for k in fixed.elements())==
                Counter(k[axis] for k in crossed.elements()),'marginal mismatch')
    require(len(fixed)==3 and len(crossed)==9,'timing support')
    for length in (3,4,5):
        require(sum(v*(-1)**w for (d,w),v in crossed.items() if d==length)==0,'parity')


def fixture():
    return subprocess.check_output([sys.argv[1],'fixture'],text=True)


raw = fixture()
require(raw==fixture(),'replay')
rows = audit(io.StringIO(raw),[95])
with tempfile.TemporaryDirectory() as tmp:
    cells = endpoints(rows,sys.argv[2],Path(tmp))
    require(len(cells)==8 and summary(rows)['pairs']==4,'endpoints')
for field in (5,6,7):
    first = raw.splitlines()[0].split()
    first[field] = str(int(first[field])+1)
    try:
        audit(io.StringIO(' '.join(first)+'\n'+raw.split('\n',1)[1]),[95])
    except ValueError:
        continue
    raise AssertionError('accepted corrupted birth')
