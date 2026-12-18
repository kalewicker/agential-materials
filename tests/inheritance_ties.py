"""E2B-025 fixture block and decision tests only."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_inheritance_ties import PANEL, POLICIES, Q, audit, require, stats

raw = subprocess.check_output([sys.argv[1], 'compare-fixture'], text=True)
legacy = subprocess.check_output([sys.argv[1], 'fixture'], text=True)
lines = [line.split() for line in raw.splitlines()]
index = ''.join(' '.join(f[:10])+'\n' for f in lines if len(f) == 8 or f[10] == '0')
require(index == legacy, 'index fixture drift')
searches = audit(io.StringIO(raw), [95])
require(len(searches) == 32 and all(r['blocked'] > 0 for r, *_ in searches[1::2]), 'fixture')
for slow in (0, 1):
    for branch in (10, 12):
        parents = {}
        for f in lines:
            if len(f) == 11 and int(f[1]) == slow and int(f[2]) in (branch, branch+1) and f[3]=='2':
                parents.setdefault((f[2], f[8], f[10]), []).append(f[5])
        for rule in ('0', '1'):
            paths = {tuple(v) for k, v in parents.items() if k[2] == rule}
            require(len(paths) == 1, 'initial clone parent mismatch')
        require(len({tuple(v) for v in parents.values()}) == 2, 'permutation inactive')
j = next(i for i, f in enumerate(lines) if len(f)==11 and f[10]=='1' and f[3]=='2')
lines[j][5] = str((int(lines[j][5])+1)%64)
try:
    audit(io.StringIO('\n'.join(' '.join(f) for f in lines[:j+1])), [95])
except ValueError as exc:
    require(str(exc)=='proposal replay', 'wrong corruption rejection')
else:
    raise AssertionError('corrupt shuffled parent accepted')
require(len(PANEL)==48 and stats('shuffled', [0]*48)['p']=='1', 'ties')
require(stats('shuffled', [Q(1,8)]*5+[0]*43)['supported']==1, 'positive')
require(stats('shuffled', [Q(1,8)]*7+[-1]+[0]*40)['supported']==0, 'mean direction')
require(stats('interaction', [1]*48)['p']=='', 'secondary test')
