"""E2B-026 preflight on fixture 95 only."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_prior_selection import Q, audit, decision, effective, endpoints, pack, require

raw = subprocess.check_output([sys.argv[1], 'fixture'], text=True)
founders, searches = audit(io.StringIO(raw), [95])
require(len(founders)==4 and len(searches)==16, 'fixture coverage')
records = [list(map(int, line.split())) for line in raw.splitlines()]
for slow in (0, 1):
    a, b = [[r for r in records if r[1:3]==[slow, flat]] for flat in (0, 1)]
    require(len(a)==len(b)==5*64*(36 if slow else 40), 'equal work')
    require(all(x[3:6]==y[3:6] and x[10]==y[10] for x,y in zip(a,b)), 'priorities')
    require([x[7] for x in a[:64]]==[x[7] for x in b[:64]], 'initial genomes')
    require(len({x[8] for x in b[:64]})>1 and all(x[9]==0 for x in b if x[3]==0),
            'flat despite unequal scores')
    require(all(x[8]==x[9] for x in b if x[3]!=0) and any(x[9] for x in b if x[3]!=0),
            'challenge selection')
records[64][6] = (records[64][6]+1)%64
try:
    audit(io.StringIO('\n'.join(' '.join(map(str,r)) for r in records[:65])), [95])
except ValueError as exc:
    require(str(exc)=='birth drift', 'wrong rejection')
else:
    raise AssertionError('accepted corrupt record')
fail, good = [pack(255, [i]*8) for i in (1, 2)]
rates = {('B','X',effective(fail)):Q(79,100), ('B','X',effective(good)):Q(4,5)}
for start, win, gained, lost in [(fail,good,1,0),(good,fail,0,1),(good,good,0,0),(fail,fail,0,0)]:
    row = endpoints(dict(arm='B', task='X', founder=start, winner=win), {win}, rates)
    require((row['gained'],row['lost'])==(gained,lost), 'entry partition')
require(decision([Q(1,8)]*5+[0]*43)['supported']==1 and
        decision([0]*48)['p']=='1' and not decision([-1]*48)['supported'], 'decision')
