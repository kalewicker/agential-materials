"""E2B-027 preflight on synthetic populations and fixture 95 only."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_founder_choice import audit, choices, compare, contrasts, require

require(choices([(42,8,0,1),(99,3,0,0)]) == (0,1), 'actual versus assigned')
require(choices([(42,8,8,1),(42,8,8,0)]) == (1,1), 'duplicate choice')
require(choices([(42,8,8,2),(90,8,8,1),(32,0,0,0)]) == (1,2), 'shuffled tie')
v = contrasts(dict(SS=5, SF=2, FS=4, FF=0))
require(v['SS-FS']==1 and v['interaction']==-1 and v['SS-FF']==5, 'factorial')
pairs = [dict(SS=dict(entry=0,final=1),FS=dict(entry=e,final=0)) for e in (0,1)]
result = compare('all','SS-FS',pairs)
require(result['left_only']==2 and result['shared_left']==result['both_failed_entry']==1,
        'entry denominator')
raw = subprocess.check_output([sys.argv[1],'factorial-fixture'],text=True)
old = subprocess.check_output([sys.argv[1],'fixture'],text=True)
lines = [line.split() for line in raw.splitlines()]
anchor = ''.join(' '.join(f[:-1])+'\n' for f in lines if f[-1]=='2' or f[2]==f[-1])
require(anchor == old, '026 anchor drift')
founders, searches = audit(io.StringIO(raw),[95])
require(len(founders)==8 and len(searches)==32, 'panel')
lines[0][-1] = '0'
try:
    audit(io.StringIO(' '.join(lines[0])), [95])
except ValueError as exc:
    require(str(exc)=='choice order', 'wrong rejection')
else:
    raise AssertionError('accepted corrupt choice')
