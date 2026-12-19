"""Synthetic E7-003 preflight without panel evaluation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e7_partial import (Recurrent, Plastic, UNIT, ZERO, require, classify, reference,
                        decide, RULES, MODELS, GEOMETRIES)

a = (1,)*8
b = (1,-1)*4
for cls in (Recurrent,Plastic):
    for strength in range(3):
        controller = cls(strength)
        controller.write(a,1)
        controller.write(b,-1)
        controller.write(a,-1)
        controller.write(ZERO,0)
        require(controller.read(a)==-strength*UNIT//2 and controller.read(b)==-UNIT,
                'orthogonal update')

# Synthetic extra row ids outside the panel for a damaged probe.
key = (0,(6,7,8,9),0,0,1,0,2,0)
record = reference(key)
classify(key,record)
record[-2] += 1
try:
    classify(key,record)
except ValueError:
    pass
else:
    raise AssertionError('accepted damage')

def panel(gain,loss):
    return [dict(geometry=g,model=m,rule=r,load=1,reverse=1,joint=500+gain*(r=='partial'),
                 corrected=900-loss*(r=='partial'),preserved=1000,new_e=1000)
            for g in GEOMETRIES for m in MODELS for r in RULES]

for gain,loss,expected in [(154,153,1),(153,153,0),(154,154,0)]:
    require(all(row['qualifies']==expected for row in decide(panel(gain,loss))), 'decision')
