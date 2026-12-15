"""Independent scalar reference for the four-node fixture and CLI contract."""
import json
import math
import subprocess
import sys

def reference(cs, us, c, u):
    p = q = h = r = 0.
    def advance(a=0., b=0.):
        nonlocal p, q, h, r
        p, q, h, r = (
            .8*p + .2*math.tanh(.1*p-.05*q+2*a),
            .8*q + .2*math.tanh(.1*q-.05*p+2*(a+b)),
            .8*h + .2*math.tanh(2.45*h+1.8*p-.35+1.65*b),
            .8*r + .2*math.tanh(-1.2*h+.48+2*q))
    for _ in range(264):
        advance()
    for t in range(688):
        i = t % 60
        advance(.8*(cs <= i < cs+8), .8*(us <= i < us+8))
    for _ in range(192):
        advance()
    baseline = r
    total = 0.
    for _ in range(8):
        advance(c,u)
        total += r-baseline
    return baseline, total/16

def run(seed, limit, status=0):
    p = subprocess.run([sys.argv[1], 'fixtures', str(seed), str(limit)],
                       capture_output=True, text=True, check=False)
    if p.returncode != status or (status and p.stdout):
        raise AssertionError(p)
    return p.stdout

out = run(101,14592)
assert out == run(101,14592)
data = json.loads(out)
assert data['checks_passed'] and data['ticks']==14592
assert data['specificity']['learner']['d']==[.5,-.5,0]
assert not data['specificity']['gain_switch']['passes']
for name, (cs,us) in dict(paired=(16,20), separated=(0,20), backward=(20,16),
                          cs_only=(16,99), us_only=(99,20), sham=(99,99)).items():
    for key, c, u in [('cs',.8,0),('weak',.4,0),('us',0,.8)]:
        baseline, expected = reference(cs,us,c,u)
        row = data['screen'][name]
        assert abs(row[key]-expected)<1e-12
        assert abs(row['baseline']-baseline)<1e-12
for seed, cap in [(101,14591), (0,0), ('-1',20000), ('4x',20000), (2**64,20000)]:
    run(seed,cap,2)
