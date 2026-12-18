"""E2B-009 preflight. Only synthetic cases and fixture block 95."""
from collections import Counter
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_inheritance import audit, decision, endpoints, require, score_all, summarize

def fixture(binary):
    return subprocess.check_output([binary,'fixture'],text=True)


raw = fixture(sys.argv[1])
require(raw==fixture(sys.argv[1]),'determinism')
standard = ''.join(' '.join(fields[:8])+'\n' for fields in map(str.split,raw.splitlines())
                   if len(fields)==8 or fields[8]=='0')
require(standard==fixture(sys.argv[2]),'005 standard replay')
searches = audit(io.StringIO(raw),[95])
require(len(searches)==16 and all(r['blocked']>0 for r,*_ in searches[1::2]),'blocking')
with TemporaryDirectory() as tmp:
    rows = score_all(searches,sys.argv[3],Path(tmp))
require(summarize('fixture',rows)['pairs']==8,'pairs')

# The only robust proposal was blocked, then the retained winner failed.
case = (dict(founder=1,winner=1),{2:3,1:2},{2},Counter({2:1}),{1})
r = endpoints(case,{2})
require(r['first']==3 and r['discovery']==r['robust_blocked']==r['changed_discovery']==1
        and not r['retained_pass'] and not r['winner_pass'],'pre-replacement score')
require(not endpoints(case,set())['discovery'],'no discovery')
require(not endpoints((case[0],{2:3},{2},Counter(),{1,2}),{1})['discovery'],'elite exclusion')
require(decision(1,2,1)=='replicate' and decision(-1,1,2)=='investigate cost'
        and decision(1,2,2)=='diagnose','decision')

lines = raw.splitlines()
j = next(i for i,line in enumerate(lines) if len(line.split())==10 and
         line.split()[6]!=line.split()[9])
for field in (6,7,9):
    fields = lines[j].split()
    fields[field] = str(int(fields[field])+1)
    try:
        audit(io.StringIO('\n'.join(lines[:j]+[' '.join(fields)])),[95])
    except ValueError as e:
        require(str(e) in ('proposal replay','training hits','inheritance mismatch'),'wrong rejection')
        continue
    raise AssertionError('accepted corruption')
