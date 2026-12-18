"""Synthetic ancestry fixtures, no archive reads."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_paths import ancestry, describe, earliest, summarize, require
from e2b_schedules import pack

a = pack(0,[0]*8)
b = a^(1<<32)
c = b+1
d = c+1
e = d+1
tree = []
for t,code in enumerate((a,b,c,d,e)):
    tree.append([(0,a,5),(1,a,5),(2,code,6 if code==e else 5),(2,code,6 if code==e else 5)])
metrics = {a:(5,0,False),b:(5,3,False),c:(5,0,False),d:(5,4,False),e:(6,920,True)}
require(earliest(tree,{e})==(5,[2,3]),'simultaneous births')
indices = ancestry(tree,5,3)
require(indices==[2,2,2,2,3],'trace')
rows = describe(tree,indices,metrics,{e})
summary = summarize(rows,True,metrics)
require(summary['first_access']==2 and summary['lost_access']==1 and
        summary['neutral_edits']==3 and summary['delay']==3 and
        rows[1]['rank']==1 and not rows[1]['same_genotype'],'opening')
for bad in ((7,e,6),(2,a+5,6)):
    try:
        ancestry(tree[:-1]+[[*tree[-1][:2],bad]],5,2)
    except ValueError:
        continue
    raise AssertionError('accepted broken link')
