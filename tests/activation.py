"""Synthetic preflight without experimental streams."""
import io
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2b_activation import (WEIGHTS, BIT, audit, behavior, divergence, activation,
                            expressed, evaluate, outcome, require, read_tree)
from e2b_schedules import pack

def code(w):
    return pack(247,[3,1,0,w,0,0,0,0])


codes = {w:code(w) for w in WEIGHTS}
solver = code(-3)|BIT
base = code(-3)
require(behavior(expressed(solver,False))[0]==128 and
        behavior(expressed(solver,True))[0]==64,'expression controls')
with TemporaryDirectory() as tmp:
    keys = [('C','X',expressed(solver,b)) for b in (False,True)]
    rates = evaluate(keys,sys.argv[3],Path(tmp))
    require(rates[keys[0]]==1 and rates[keys[1]]==.5,'restored scoring')

def fixture():
    requests = ''.join(f'1024 {b} {codes[w]}\n' for w in WEIGHTS for b in (0,1))
    return subprocess.check_output([sys.argv[1]],text=True,input=requests)


raw = fixture()
require(raw==fixture(),'determinism')
original = subprocess.check_output([sys.argv[2],'fresh'],text=True,
                                    input=f'3212 1 10 1024 {base} {code(-2)}\n')
lines = raw.splitlines(True)
require(''.join(lines[:832]+lines[1664:2496])==original,'ordinary mode drift')
keys,events,starts = audit(io.StringIO(raw),codes,[1024])
require(len(starts)==6 and events[1]['gate_round']=='','blocked divergence')
lines[100] = ' '.join(lines[100].split()[:-1]+['999'])+'\n'
try:
    read_tree(io.StringIO(''.join(lines)),1024,False,base)
except ValueError:
    pass
else:
    raise AssertionError('accepted corrupt training score')

# Activation in a different branch precedes activation on the successful ancestry.
pop = [(0,code(-1),64)]*64
tree = [pop.copy() for _ in range(4)]
tree[1][8] = (0,code(-1)|BIT,64)
tree[2][9] = (1,code(-1)|BIT,64)
tree[3][5] = (9,code(-2)|BIT,128)
good = {expressed(code(-2)|BIT,False)}
r = outcome(tree,good,False)
require(activation(tree)[0]==(1,8) and r['ancestry_mask_round']==2 and r['first_round']==3,
        'lineage activation')
require(not outcome(tree,good,True)['discovery'],'clamped discovery')
