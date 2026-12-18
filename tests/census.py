"""Synthetic census fixtures, without pilot records."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_census import check, classify, effective, evaluate, pack, require, PASS

solver = pack(255,[3,1,0,-3,0,0,0,0])
zero = pack(255,[0]*8)
require(effective(pack(0,[7]*8))==effective(pack(4,[7]*8))==zero,'inactive weights')
keys = [(a,t,c) for a in 'BC' for t in 'XO' for c in
        (solver,zero,pack(255,[1,2,0,-4,0,7,0,0]),pack(255,[1,-2,0,-4,-1,3,-2,1]))]
with tempfile.TemporaryDirectory() as tmp:
    rates = evaluate(keys,sys.argv[1],Path(tmp))
    for (_,_,code),rate in rates.items():
        if code in (solver,zero):
            require((rate>=PASS)==(code==solver),'solver or negative control')

records = [(1,0,2),(2,1,4),(2,2,4),(2,3,3),(3,1,4),(3,4,4)]
for label,passing in [('selected',{1}),('absent',set()),('lower',{3}),
                      ('tie_lost',{2,3}),('tie_present',{2,4})]:
    row,details = classify(records,passing,1)
    require(row['category']==label and len(details)==len(passing),'attribution')
    if label=='tie_lost':
        require(row['first_leader']==2 and row['robust_lower']==1,'historical tie')
for invalid in (lambda: classify(records+[(3,0,4)],set(),1),
                lambda: classify(records+[(3,9,5)],{9},1),
                lambda: check(keys[0],''),
                lambda: check(keys[0],'B X %d '%solver+'0 '*16)):
    try:
        invalid()
    except ValueError:
        continue
    raise AssertionError('accepted corruption')
