"""Synthetic E2B-028 checks and fixture seed 95 only."""
import io
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e2b_ceiling import audit, eligible, population, reserve, require, summarize
from e2b_recount_025 import final_order

start = population(95)
records = [reserve(95, a, start) for a in (0, 1)]
require(eligible(records) and not eligible([records[0], (0, start[0], 7, 0)]), 'enrollment')
for arm, (i, c, hits, n) in enumerate(records):
    tied = reserve(95, arm, [c]*64)
    require(n > 1 and tied == (final_order(95,arm,0,1).index(0), c, 8, 64), 'initial tie')

raw = subprocess.check_output([sys.argv[1], 'ceiling-fixture'], text=True)
old = subprocess.check_output([sys.argv[1], 'factorial-fixture'], text=True)
def anchor(text):
    return [f for f in map(str.split, text.splitlines()) if f[2]=='0' and f[-1]!='1']
require(anchor(raw) == anchor(old), '027 selected branch')
founders, searches = audit(io.StringIO(raw), {95:records})
require(len(founders)==4 and len(searches)==16 and all(r['r0_hits']==8 for r in founders),
        'fixture coverage')
for founder in founders:
    arm = 'BC'.index(founder['arm'])
    path = [r for r in anchor(raw) if int(r[1])==arm and r[3]=='0']
    slot = founder['slot']
    if founder['choice']=='late':
        for g in range(len(path)//64-1, 0, -1):
            slot = int(path[g*64+slot][6])
    require(slot==founder['source_slot'], 'ancestry')
fields = raw.splitlines()[0].split()
fields[10] = '-1'
try:
    audit(io.StringIO(' '.join(fields)), {95:records})
except ValueError as exc:
    require(str(exc)=='priority drift', 'wrong rejection')
else:
    raise AssertionError('corrupt priority accepted')


def example(entry, final):
    return dict(entry=entry, final=final, gained=int(final and not entry),
                lost=int(entry and not final), discovery=final, entry_min=entry,
                final_min=final, r0_probe=32, final_probe=32, hits=64)


summary = summarize('test', [(example(1,1),example(0,1)), (example(0,1),example(0,0))])
require(summary['delta']==0 and summary['both_failed_entry']==1 and
        summary['late_final']==2 and summary['late_gained']==1, 'entry denominator')
